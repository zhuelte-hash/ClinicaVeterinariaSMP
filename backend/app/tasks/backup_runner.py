"""Respaldos nativos PostgreSQL + archivos, cifrados por restic.

Este módulo usa solo la biblioteca estándar; se ejecuta en la imagen de respaldo.
La restauración de ensayo siempre usa una instancia PostgreSQL independiente.
"""
import argparse
from contextlib import contextmanager
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import tempfile
import time
from uuid import uuid4

TAG = "clinica-smp"


@dataclass
class BackupSettings:
    work: Path
    state: Path
    source: Path
    host: str
    interval: int
    verify_interval: int
    keep_daily: int
    keep_weekly: int
    keep_monthly: int
    timeout: int = 7200

    @classmethod
    def from_env(cls):
        def number(name, default):
            value = int(os.environ.get(name, default))
            if value < 1:
                raise ValueError(f"{name} debe ser positivo")
            return value
        return cls(Path(os.getenv("BACKUP_WORK_DIR", "/work")), Path(os.getenv("BACKUP_STATE_DIR", "/state")),
                   Path(os.getenv("BACKUP_SOURCE_DIR", "/source")), os.getenv("BACKUP_HOST_ID", "clinica-production"),
                   number("BACKUP_INTERVAL_SECONDS", 86400), number("BACKUP_VERIFY_INTERVAL_SECONDS", 604800),
                   number("BACKUP_KEEP_DAILY", 7), number("BACKUP_KEEP_WEEKLY", 4), number("BACKUP_KEEP_MONTHLY", 6))


@contextmanager
def exclusive_lock(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a+b") as handle:
        if os.name == "nt":
            import msvcrt
            if handle.tell() == 0:
                handle.write(b"0")
                handle.flush()
            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        try:
            yield
        finally:
            if os.name == "nt":
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(handle, fcntl.LOCK_UN)


def file_hash(path):
    checksum = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            checksum.update(block)
    return checksum.hexdigest()


def validate_capture(directory):
    if (directory / "manifest.json").is_symlink():
        raise ValueError("El manifiesto no puede ser un enlace simbólico")
    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    if manifest.get("version") != 1:
        raise ValueError("Versión de respaldo no admitida")
    expected = manifest["files"]
    if "database.dump" not in expected:
        raise ValueError("Falta el respaldo PostgreSQL")
    actual = set()
    for path in directory.rglob("*"):
        if path.is_symlink():
            raise ValueError("No se permiten enlaces simbólicos en el respaldo")
        if path.is_file() and path != directory / "manifest.json":
            actual.add(path.relative_to(directory).as_posix())
    if actual != set(expected):
        raise ValueError("Los archivos del respaldo no coinciden con el manifiesto")
    for name, checksum in expected.items():
        parts = PurePosixPath(name).parts
        if (not parts or ".." in parts or "\\" in name or PurePosixPath(name).is_absolute()
                or (name != "database.dump" and (len(parts) < 2 or parts[0] not in {"uploads", "clinical_private"}))):
            raise ValueError("Ruta inválida en el respaldo")
        if not re.fullmatch(r"[a-f0-9]{64}", checksum) or file_hash(directory / name) != checksum:
            raise ValueError("SHA-256 del respaldo incorrecto")
    return manifest


class BackupRunner:
    def __init__(self, settings=None):
        self.settings = settings or BackupSettings.from_env()
        self.settings.work.mkdir(parents=True, exist_ok=True)
        self.settings.state.mkdir(parents=True, exist_ok=True)
        self.state_file = self.settings.state / "last-success.json"

    def command(self, args, *, env=None):
        result = subprocess.run(args, env=env or os.environ.copy(), text=True, capture_output=True,
                                timeout=self.settings.timeout)
        if result.returncode:
            # No incluir credenciales, SQL, archivos clínicos ni mensajes del proveedor.
            raise RuntimeError(f"{Path(args[0]).name} terminó con código {result.returncode}")
        return result.stdout

    def restic(self, *args):
        return self.command(["restic", "--retry-lock", "5m", *args])

    def state(self):
        try:
            return json.loads(self.state_file.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return {}

    def write_state(self, value):
        temporary = self.state_file.with_suffix(".tmp")
        temporary.write_text(json.dumps(value), encoding="utf-8")
        temporary.replace(self.state_file)

    def capture(self, target):
        self.command(["pg_dump", "--no-password", "--format=custom", "--file", str(target / "database.dump")])
        for name in ("uploads", "clinical_private"):
            source = self.settings.source / name
            if not source.is_dir() or source.is_symlink():
                raise ValueError("Falta un directorio de archivos del sistema")
            shutil.copytree(source, target / name, symlinks=True)
        hashes = {}
        for path in target.rglob("*"):
            if path.is_symlink():
                raise ValueError("No se respaldan enlaces simbólicos")
            if path.is_file():
                hashes[path.relative_to(target).as_posix()] = file_hash(path)
        manifest = {"version": 1, "created_at": time.time(), "files": hashes}
        (target / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        validate_capture(target)

    def snapshots(self):
        return json.loads(self.restic("snapshots", "--json", "--host", self.settings.host, "--tag", TAG))

    def verify(self, snapshot="latest"):
        snapshots = self.snapshots()
        matches = snapshots if snapshot == "latest" else [item for item in snapshots if item["id"] == snapshot]
        if not matches:
            raise ValueError("No existe un snapshot de esta instalación")
        selected = max(matches, key=lambda item: item["time"])["id"]
        source_host = os.environ.get("PGHOST", "database")
        restore_host = os.environ.get("BACKUP_RESTORE_HOST", "restore-database")
        if source_host == restore_host:
            raise ValueError("El ensayo requiere una instancia PostgreSQL diferente de la operativa")
        environment = {**os.environ, "PGHOST": restore_host, "PGDATABASE": "postgres",
                       "PGUSER": os.getenv("BACKUP_RESTORE_USER", "restore"),
                       "PGPASSWORD": os.environ["BACKUP_RESTORE_PASSWORD"]}
        with tempfile.TemporaryDirectory(prefix="restore-", dir=self.settings.work) as temporary:
            self.restic("restore", selected, "--target", temporary)
            capture = Path(temporary) / self.settings.work.relative_to(self.settings.work.anchor) / "current"
            if not capture.resolve().is_relative_to(Path(temporary).resolve()):
                raise ValueError("El respaldo no pertenece al directorio esperado")
            manifest = validate_capture(capture)
            database = "backup_restore_" + uuid4().hex
            self.command(["createdb", "--no-password", "--maintenance-db=postgres", "--template=template0", database], env=environment)
            try:
                self.command(["pg_restore", "--no-password", "--exit-on-error", "--no-owner", "--no-privileges",
                              "--dbname", database, str(capture / "database.dump")], env=environment)
                query_env = {**environment, "PGDATABASE": database}
                tables = json.loads(self.command(["psql", "-XAt", "--no-password", "--command",
                    "SELECT coalesce(json_agg(json_build_array(schemaname,tablename)), '[]'::json) FROM pg_tables WHERE schemaname IN ('public','clinica_veterinaria')"], env=query_env))
                counts = {}
                for schema, table in tables:
                    identifier = ".".join('"' + name.replace('"', '""') + '"' for name in (schema, table))
                    counts[f"{schema}.{table}"] = int(self.command(["psql", "-XAt", "--no-password", "--command", f"SELECT count(*) FROM {identifier}"], env=query_env))
                if not counts:
                    raise ValueError("El respaldo no contiene tablas recuperables")
                return {"snapshot": selected, "tables": counts, "files_verified": len(manifest["files"]) - 1}
            finally:
                self.command(["dropdb", "--no-password", "--if-exists", database], env=environment)

    def retain(self):
        self.restic("forget", "--host", self.settings.host, "--tag", TAG, "--keep-last", "3",
                    "--keep-daily", str(self.settings.keep_daily), "--keep-weekly", str(self.settings.keep_weekly),
                    "--keep-monthly", str(self.settings.keep_monthly), "--prune")

    def run_once(self):
        with exclusive_lock(self.settings.state / "backup.lock"):
            current = self.settings.work / "current"
            if current.exists():
                shutil.rmtree(current)
            current.mkdir(mode=0o700)
            previous = self.state()
            try:
                self.capture(current)
                output = self.restic("backup", "--json", "--host", self.settings.host, "--tag", TAG, str(current))
                summary = [json.loads(line) for line in output.splitlines() if line.strip()]
                snapshot = next(item["snapshot_id"] for item in summary if item.get("message_type") == "summary")
                result = {**previous, "snapshot": snapshot}
                if time.time() - previous.get("last_verified", 0) >= self.settings.verify_interval:
                    self.verify(snapshot)
                    self.restic("check", "--read-data")
                    result["last_verified"] = time.time()
                self.retain()
                result["last_backup"] = time.time()
                self.write_state(result)
                return result
            finally:
                shutil.rmtree(current, ignore_errors=True)

    def healthy(self):
        last_backup = self.state().get("last_backup", 0)
        age = time.time() - last_backup
        return bool(last_backup) and 0 <= age <= self.settings.interval + self.settings.timeout


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("init", "once", "daemon", "verify", "health"))
    args = parser.parse_args()
    runner = BackupRunner()
    if args.action == "health":
        return 0 if runner.healthy() else 1
    if not os.getenv("RESTIC_REPOSITORY") or not (os.getenv("RESTIC_PASSWORD") or os.getenv("RESTIC_PASSWORD_FILE")):
        raise ValueError("Configura el repositorio cifrado y su contraseña")
    if args.action == "init":
        runner.restic("init")
    elif args.action == "verify":
        with exclusive_lock(runner.settings.state / "backup.lock"):
            print(json.dumps(runner.verify()))
    elif args.action == "once":
        print(json.dumps(runner.run_once()))
    else:
        while True:
            try:
                previous = runner.state()
                if time.time() - previous.get("last_backup", 0) >= runner.settings.interval:
                    runner.run_once()
                    print("Respaldo cifrado completado; retención aplicada.", flush=True)
                time.sleep(min(runner.settings.interval, 60))
            except Exception as error:
                print(f"Respaldo no completado ({type(error).__name__}); se conserva el último éxito.", flush=True)
                time.sleep(300)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
