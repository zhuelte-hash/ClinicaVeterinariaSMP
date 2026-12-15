"""Ensayo de producción con HTTPS local y recursos Docker temporales propios.

Desde la raíz: backend/.venv/Scripts/python.exe backend/scripts/check_production.py
No lee .env ni la base operativa. Elimina sus contenedores/red/volúmenes al terminar.
"""
import argparse
import json
import os
from pathlib import Path
import secrets
import socket
import ssl
import subprocess
import tempfile
import time
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, HTTPSHandler, Request, build_opener
from uuid import uuid4


ROOT = Path(__file__).resolve().parents[2]


def free_port():
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        return listener.getsockname()[1]


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skip-build", action="store_true")
    parser.add_argument("--backups", action="store_true", help="Verificar también respaldo cifrado y restauración PostgreSQL aislada")
    args = parser.parse_args()
    project = "clinica-prod-check-" + uuid4().hex[:10]
    http_port, https_port = free_port(), free_port()
    # El certificado de localhost es de la CA efímera de Caddy, no de una CA pública.
    opener = build_opener(NoRedirect(), HTTPSHandler(context=ssl._create_unverified_context()))

    def request(path, *, method="GET", headers=None, http=False):
        origin = f"http://localhost:{http_port}" if http else f"https://localhost:{https_port}"
        try:
            response = opener.open(Request(origin + path, method=method, headers=headers or {}), timeout=12)
        except HTTPError as error:
            response = error
        with response:
            return response.status, response.headers, response.read()

    def eventually(path, expected, **kwargs):
        deadline = time.monotonic() + 90
        while time.monotonic() < deadline:
            try:
                result = request(path, **kwargs)
                if result[0] == expected:
                    return result
            except (URLError, OSError):
                pass
            time.sleep(2)
        raise AssertionError(f"{path}: no alcanzó HTTP {expected}")

    with tempfile.TemporaryDirectory(prefix=project) as temp:
        env_path = Path(temp) / "production.env"
        values = {
            "CLINIC_DOMAIN": "localhost", "ACME_EMAIL": "test@example.com",
            "SECRET_KEY": secrets.token_hex(32), "POSTGRES_PASSWORD": secrets.token_hex(32),
            "APP_IMAGE_TAG": "production-check", "CORS_ORIGINS": "[]",
            "WHATSAPP_PROVIDER": "manual", "SMTP_HOST": "", "MAIL_FROM": "",
            "HTTP_BIND_ADDRESS": "127.0.0.1", "HTTP_PORT": str(http_port), "HTTPS_PORT": str(https_port),
            "PRODUCTION_ENV_FILE": env_path.as_posix(),
            "RESTIC_REPOSITORY": "/repository", "RESTIC_PASSWORD": secrets.token_hex(32),
            "BACKUP_RESTORE_PASSWORD": secrets.token_hex(32), "BACKUP_HOST_ID": project,
        }
        env_path.write_text("".join(f"{name}={value}\n" for name, value in values.items()), encoding="utf-8")
        # Evitar que las variables locales sustituyan los secretos/puertos aislados.
        environment = {key: value for key, value in os.environ.items() if key not in values}
        compose = ["docker", "compose", "--project-name", project, "--env-file", str(env_path),
                   "--file", str(ROOT / "compose.production.yaml")]
        if args.backups:
            compose.extend(["--profile", "backups"])

        def run(*command, capture=False, check=True):
            return subprocess.run(compose + list(command), cwd=ROOT, env=environment, check=check,
                                  capture_output=capture, text=True)

        try:
            run("config", "--quiet")
            if not args.skip_build:
                run("build", "backend", *(["backup"] if args.backups else []))
            if args.backups:
                run("run", "--rm", "backup", "init")
                run("exec", "-T", "backend", "python", "-c",
                    "from pathlib import Path; from sqlalchemy import text; from app.database import engine; "
                    "Path('uploads/production-check.txt').write_text('persistent-check'); "
                    "Path('clinical_private/production-check.txt').write_text('private-check'); "
                    "connection=engine.connect(); "
                    "connection.execute(text('CREATE TABLE public.backup_probe (id integer PRIMARY KEY, value text NOT NULL)')); "
                    "connection.execute(text(\"INSERT INTO public.backup_probe VALUES (1, 'restore-check')\")); "
                    "connection.commit(); connection.close()")
            run("up", "-d", "--wait", "--wait-timeout", "180")
            eventually("/api/ready", 200)
            status, headers, body = eventually("/inicio", 200, headers={"Accept": "text/html"})
            assert b'__CLINIC_API_URL__="/api"' in body and b"<app-root" in body
            assert headers["Strict-Transport-Security"] == "max-age=31536000"
            status, headers, _ = request("/inicio", http=True)
            assert status in {301, 308} and headers["Location"].startswith("https://")
            status, headers, _ = request("/api/auth/login", method="OPTIONS", headers={
                "Origin": "https://localhost", "Access-Control-Request-Method": "POST"})
            assert status == 200 and headers["Access-Control-Allow-Origin"] == "https://localhost"
            assert request("/api/auth/login", method="OPTIONS", headers={
                "Origin": "https://unknown.example.com", "Access-Control-Request-Method": "POST"})[0] == 400
            current = run("exec", "-T", "backend", "python", "-m", "alembic", "current", capture=True)
            assert "(head)" in current.stdout
            run("exec", "-T", "worker", "python", "-m", "app.tasks.worker_health")
            run("exec", "-T", "backend", "python", "-c",
                "import os; from pathlib import Path; assert os.getuid() != 0; "
                "assert not Path('.env').exists(); "
                "Path('uploads/production-check.txt').write_text('persistent-check'); "
                "Path('clinical_private/production-check.txt').write_text('private-check')")
            assert request("/api/uploads/production-check.txt")[2] == b"persistent-check"
            assert request("/api/uploads/clinical/production-check.txt")[0] == 404
            run("restart", "backend")
            eventually("/api/ready", 200)
            assert request("/api/uploads/production-check.txt")[2] == b"persistent-check"
            run("exec", "-T", "backend", "python", "-c",
                "from pathlib import Path; assert Path('clinical_private/production-check.txt').read_text() == 'private-check'")
            run("stop", "database")
            eventually("/api/ready", 503)
            assert request("/health")[0] == 200
            run("up", "-d", "--wait", "database")
            eventually("/api/ready", 200)
            result = run("ps", "--format", "json", capture=True)
            entries = [json.loads(line) for line in result.stdout.splitlines() if line.strip()]
            assert any(entry["Service"] == "worker" and entry["Health"] == "healthy" for entry in entries)
            if args.backups:
                run("exec", "-T", "backup", "python3", "/opt/backup_runner.py", "once")
                verified = run("exec", "-T", "backup", "python3", "/opt/backup_runner.py", "verify", capture=True)
                report = json.loads(verified.stdout)
                assert report["tables"]["public.backup_probe"] == 1 and report["files_verified"] >= 2
                wrong_password = run("exec", "-T", "-e", "RESTIC_PASSWORD=invalid-test-password", "backup", "restic", "snapshots", capture=True, check=False)
                assert wrong_password.returncode != 0
                run("exec", "-T", "backup", "python3", "/opt/backup_runner.py", "health")
                print("OK: respaldo cifrado, contraseña requerida, retención, SHA-256 y restauración de tablas/archivos en PostgreSQL independiente.")
            print("OK: HTTPS local, redirección, Angular/API, CORS, migraciones, usuario sin root, worker, persistencia y caída/recuperación de PostgreSQL.")
            return 0
        finally:
            run("down", "--volumes", "--remove-orphans")


if __name__ == "__main__":
    raise SystemExit(main())
