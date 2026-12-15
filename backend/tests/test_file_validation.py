"""Regresiones de subida y descarga, con JWT real y archivos/base aislados."""
import asyncio
from io import BytesIO
from pathlib import Path
from unittest.mock import AsyncMock
from threading import Event, get_ident

import pytest
from fastapi import HTTPException
from httpx import ASGITransport, AsyncClient
from PIL import Image
from pypdf import PdfWriter
from pypdf.generic import DictionaryObject, NameObject, TextStringObject
from sqlalchemy import func, select

from app.models.clinic import ExamenMedicoAdjunto, FichaClinica
from app.models.operations import MensajeSalida
from app.models.user import Usuario
from app.main import app
from app.routers import admin, appointments, clinical_operations, operations as operations_router
from app.services import file_validation_service as files
from app.services.purchase_service import validate_proof
from test_admin_clinical_flows import clinic
from test_next_five_stories import start_attention
from test_priority_stories import operations


def photo(image_format="PNG"):
    output = BytesIO()
    Image.new("RGB", (20, 20), "green").save(output, format=image_format)
    return output.getvalue()


def pdf(*, active=False, encrypted=False):
    writer = PdfWriter()
    page = writer.add_blank_page(width=100, height=100)
    if active:
        # Un marcador inerte anidado verifica que se inspecciona todo el documento.
        page[NameObject("/MetadataTest")] = DictionaryObject({NameObject("/JS"): TextStringObject("")})
    if encrypted:
        writer.encrypt("test-only")
    output = BytesIO()
    writer.write(output)
    return output.getvalue()


@pytest.mark.parametrize("content", [b"", b"not an image", b"<html>Documento invalido</html>", b"%PDF-1.4 incompleto"])
def test_shared_validator_rejects_invalid_content(content):
    with pytest.raises(HTTPException) as error:
        files.validate_file(content, allowed=("JPEG", "PNG", "WEBP", "PDF"))
    assert error.value.status_code == 422


@pytest.mark.parametrize("image_format,expected", [("JPEG", ("image/jpeg", "jpg")), ("PNG", ("image/png", "png")), ("WEBP", ("image/webp", "webp"))])
def test_images_are_detected_from_content(image_format, expected):
    assert files.validate_file(photo(image_format)) == expected


def test_truncated_or_oversized_dimensions_are_rejected(monkeypatch):
    with pytest.raises(HTTPException):
        files.validate_file(photo()[:40])
    monkeypatch.setattr(files, "MAX_IMAGE_PIXELS", 100)
    with pytest.raises(HTTPException):
        files.validate_file(photo())


def test_public_images_are_recoded_and_trailing_data_is_removed():
    marker = b"TRAILING-DATA-NOT-PART-OF-IMAGE"
    clean, media, extension = files.prepare_image(photo() + marker)
    assert media == "image/png" and extension == "png" and marker not in clean
    with Image.open(BytesIO(clean)) as image:
        image.load()
        assert image.size == (20, 20)


def test_pdf_validation_is_shared_by_clinical_and_payment_uploads():
    assert files.validate_file(pdf(), allowed=("PDF",)) == ("application/pdf", "pdf")
    assert validate_proof(pdf()) == ("application/pdf", "pdf")
    for content in (pdf(active=True), pdf(encrypted=True)):
        with pytest.raises(HTTPException):
            files.validate_file(content, allowed=("PDF",))
        with pytest.raises(HTTPException):
            validate_proof(content)
    with pytest.raises(HTTPException):
        validate_proof(photo("WEBP"))


def test_upload_read_is_bounded_and_always_closes_file():
    for content, expected in ((b"", 422), (b"12345", 422), (b"1234", None)):
        upload = AsyncMock()
        upload.read.return_value = content
        if expected:
            with pytest.raises(HTTPException) as error:
                asyncio.run(files.read_upload(upload, 4))
            assert error.value.status_code == expected
        else:
            assert asyncio.run(files.read_upload(upload, 4)) == content
        upload.read.assert_awaited_once_with(5)
        upload.close.assert_awaited_once()
    upload = AsyncMock()
    upload.read.side_effect = OSError("lectura fallida")
    with pytest.raises(OSError):
        asyncio.run(files.read_upload(upload, 4))
    upload.close.assert_awaited_once()


@pytest.fixture
def upload_context(operations, tmp_path, monkeypatch):
    http, db, headers, *_ = operations
    process = start_attention(http, db, headers)
    monkeypatch.setattr(appointments, "CLINICAL_FILES_DIR", tmp_path / "clinical_private")
    monkeypatch.setattr(appointments, "PET_PHOTOS_DIR", tmp_path / "pets")
    monkeypatch.setattr(admin, "PRODUCT_IMAGES_DIR", tmp_path / "products")
    monkeypatch.setattr(operations_router, "INSTALLATIONS_DIR", tmp_path / "instalaciones")
    monkeypatch.setattr(clinical_operations, "__file__", str(tmp_path / "app" / "routers" / "clinical_operations.py"))
    yield http, db, headers, process, tmp_path


def upload_target(kind, process):
    return {
        "clinical": (f"/portal/veterinario/atenciones/{process}/imagenes?tipo_examen=Imagen&fecha_estudio=2026-12-01", "archivo", 2),
        "product": ("/admin/productos/imagen", "image", 4),
        "pet": ("/portal/mascotas/1/foto", "archivo", 1),
        "installation": ("/admin/operaciones/instalaciones", "archivo", 4),
    }[kind]


@pytest.mark.parametrize("kind", ["clinical", "product", "pet", "installation"])
def test_http_upload_rejects_fake_image_without_writing(upload_context, kind):
    http, db, headers, process, directory = upload_context
    url, field, role = upload_target(kind, process)
    before = db.scalar(select(func.count()).select_from(ExamenMedicoAdjunto))
    for content in (b"<html>Documento invalido</html>", b"", photo()[:40]):
        response = http.post(url, headers=headers[role], files={field: ("document.html", content, "image/png")})
        assert response.status_code == 422, response.text
    assert not [path for path in directory.rglob("*") if path.is_file()]
    assert db.scalar(select(func.count()).select_from(ExamenMedicoAdjunto)) == before


@pytest.mark.parametrize("kind", ["clinical", "product", "pet", "installation"])
def test_http_upload_detects_real_format_and_preserves_permissions(upload_context, kind):
    http, _, headers, process, directory = upload_context
    url, field, role = upload_target(kind, process)
    assert http.post(url, files={field: ("photo.png", photo(), "image/png")}).status_code == 401
    wrong_role = 1 if role != 1 else 5
    assert http.post(url, headers=headers[wrong_role], files={field: ("photo.png", photo(), "image/png")}).status_code == 403
    # Ni la extensión recibida ni el MIME declarado deciden cómo se almacena.
    response = http.post(url, headers=headers[role], files={field: ("untrusted.html", photo(), "application/octet-stream")})
    assert response.status_code == 200, response.text
    saved, = [path for path in directory.rglob("*") if path.is_file()]
    assert saved.suffix == (".jpg" if kind == "pet" else ".png")
    with Image.open(saved) as image:
        image.load()


@pytest.mark.parametrize("kind,limit,code", [("clinical", files.MAX_CLINICAL_BYTES, 413), ("product", files.MAX_IMAGE_BYTES, 422)])
def test_http_upload_rejects_size_limit(upload_context, kind, limit, code):
    http, _, headers, process, directory = upload_context
    url, field, role = upload_target(kind, process)
    response = http.post(url, headers=headers[role], files={field: ("photo.png", b"x" * (limit + 1), "image/png")})
    assert response.status_code == code
    assert not [path for path in directory.rglob("*") if path.is_file()]


def test_clinical_download_is_private_attachment_and_revokes_with_session(upload_context):
    http, db, headers, process, directory = upload_context
    url, field, role = upload_target("clinical", process)
    document = pdf()
    response = http.post(url, headers=headers[role], files={field: ("anything.html", document, "image/png")})
    assert response.status_code == 200, response.text
    attachment = db.get(ExamenMedicoAdjunto, response.json()["id"])
    owner = db.get(Usuario, 1)
    link = clinical_operations.attachment_url(attachment, owner)
    download = http.get(link)
    assert download.status_code == 200 and download.content == document
    assert download.headers["content-type"] == "application/octet-stream"
    assert download.headers["content-disposition"].startswith("attachment;")
    assert download.headers["cache-control"] == "private, no-store"
    assert download.headers["x-content-type-options"] == "nosniff"
    assert "sandbox" in download.headers["content-security-policy"]
    # Los adjuntos antiguos también se descargan como binario, aunque tengan .html.
    legacy = directory / "clinical_private" / "legacy.html"
    legacy.write_bytes(b"<html>Documento historico</html>")
    attachment.archivo_ruta = "/uploads/clinical/legacy.html"
    db.commit()
    legacy_response = http.get("/api" + link)
    assert legacy_response.status_code == 200
    assert legacy_response.headers["content-type"] == "application/octet-stream"
    assert legacy_response.headers["content-disposition"].startswith("attachment;")
    assert http.get(link.split("?", 1)[0]).status_code == 422
    owner.version_sesion += 1
    db.commit()
    assert http.get(link).status_code == 403


def test_clinical_upload_removes_file_if_transaction_fails(upload_context, monkeypatch):
    http, db, headers, process, directory = upload_context
    url, field, role = upload_target("clinical", process)
    monkeypatch.setattr(db, "commit", lambda: (_ for _ in ()).throw(RuntimeError("fallo aislado")))
    with pytest.raises(RuntimeError, match="fallo aislado"):
        http.post(url, headers=headers[role], files={field: ("photo.png", photo(), "image/png")})
    assert not [path for path in directory.rglob("*") if path.is_file()]
    assert db.scalar(select(func.count()).select_from(ExamenMedicoAdjunto)) == 0


@pytest.mark.parametrize("prefix", ["", "/api"])
@pytest.mark.parametrize("exam_type", ["", "   ", "\t\n", "x" * 101, "  " + "x" * 101 + "  "])
def test_clinical_exam_type_rejected_before_writes(upload_context, prefix, exam_type):
    http, db, headers, process, directory = upload_context
    models = (ExamenMedicoAdjunto, FichaClinica, MensajeSalida)
    counts = {model: db.scalar(select(func.count()).select_from(model)) for model in models}
    response = http.post(prefix + f"/portal/veterinario/atenciones/{process}/imagenes",
                         headers=headers[2], params={"tipo_examen": exam_type, "fecha_estudio": "2026-12-01"},
                         files={"archivo": ("resultado.png", photo(), "image/png")})
    assert response.status_code == 422, response.text
    assert any(error["loc"] == ["query", "tipo_examen"] for error in response.json()["detail"])
    assert not [path for path in directory.rglob("*") if path.is_file()]
    for model, count in counts.items():
        assert db.scalar(select(func.count()).select_from(model)) == count


@pytest.mark.parametrize("prefix", ["", "/api"])
@pytest.mark.parametrize("exam_type,expected", [("  Imagen clínica  ", "Imagen clínica"), ("  " + "x" * 100 + "  ", "x" * 100)])
def test_clinical_exam_type_normalizes_and_accepts_database_limit(upload_context, prefix, exam_type, expected):
    http, db, headers, process, directory = upload_context
    response = http.post(prefix + f"/portal/veterinario/atenciones/{process}/imagenes",
                         headers=headers[2], params={"tipo_examen": exam_type, "fecha_estudio": "2026-12-01"},
                         files={"archivo": ("resultado.png", photo(), "image/png")})
    assert response.status_code == 200, response.text
    attachment = db.get(ExamenMedicoAdjunto, response.json()["id"])
    assert attachment.tipo_examen == expected == response.json()["tipo_examen"]
    assert len([path for path in directory.rglob("*") if path.is_file()]) == 1


@pytest.mark.parametrize("content,expected", [(b"", 422), (b"12345", 413), (b"1234", None)])
def test_sync_upload_is_bounded_and_closes_file(content, expected):
    from starlette.datastructures import UploadFile
    upload = UploadFile(BytesIO(content))
    if expected:
        with pytest.raises(HTTPException) as error:
            files.read_upload_sync(upload, 4, status_code=413)
        assert error.value.status_code == expected
    else:
        assert files.read_upload_sync(upload, 4) == content
    assert upload.file.closed


@pytest.mark.parametrize("kind", ["image", "restore"])
def test_expensive_file_work_does_not_block_http_event_loop(upload_context, monkeypatch, kind):
    from app.routers import reports
    _, _, headers, _, _ = upload_context
    entered, release = Event(), Event()
    worker_threads = []
    original = admin.prepare_image

    def expensive_work(content):
        worker_threads.append(get_ident())
        entered.set()
        assert release.wait(5), "El bucle HTTP no pudo responder mientras se procesaba el archivo"
        return original(content) if kind == "image" else {"status": "verified"}

    monkeypatch.setattr(admin if kind == "image" else reports,
                        "prepare_image" if kind == "image" else "verify_restore", expensive_work)

    async def scenario():
        loop_thread = get_ident()
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as client:
            pending = asyncio.create_task(client.post(
                "/admin/productos/imagen" if kind == "image" else "/admin/operaciones/respaldo/verificar",
                headers=headers[4], files={"image" if kind == "image" else "archivo": ("archivo", photo())}))
            try:
                assert await asyncio.to_thread(entered.wait, 3)
                assert len(worker_threads) == 1 and worker_threads[0] != loop_thread
                health = await asyncio.wait_for(client.get("/health"), timeout=2)
                assert health.status_code == 200
            finally:
                release.set()
                response = await pending
            assert response.status_code == 200, response.text

    asyncio.run(scenario())
