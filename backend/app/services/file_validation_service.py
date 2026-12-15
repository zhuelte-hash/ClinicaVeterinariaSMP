"""Validación compartida por contenido, independiente del nombre y MIME recibido."""
import warnings
from io import BytesIO

from fastapi import HTTPException, UploadFile
from PIL import Image
from pypdf import PdfReader
from pypdf.generic import ArrayObject, DictionaryObject, IndirectObject

MAX_IMAGE_BYTES = 5 * 1024 * 1024
MAX_CLINICAL_BYTES = 10 * 1024 * 1024
MAX_IMAGE_PIXELS = 20_000_000
IMAGE_FORMATS = ("JPEG", "PNG", "WEBP")
FILE_TYPES = {
    "JPEG": ("image/jpeg", "jpg"),
    "PNG": ("image/png", "png"),
    "WEBP": ("image/webp", "webp"),
    "PDF": ("application/pdf", "pdf"),
}


async def read_upload(upload: UploadFile, max_bytes: int, *, status_code=422) -> bytes:
    try:
        content = await upload.read(max_bytes + 1)
    finally:
        await upload.close()
    check_size(content, max_bytes, status_code=status_code)
    return content


def read_upload_sync(upload: UploadFile, max_bytes: int, *, status_code=422) -> bytes:
    """Para rutas def: lectura y validación en el thread pool de FastAPI."""
    try:
        content = upload.file.read(max_bytes + 1)
    finally:
        upload.file.close()
    check_size(content, max_bytes, status_code=status_code)
    return content


def check_size(content: bytes, max_bytes: int, *, status_code=422):
    if not content or len(content) > max_bytes:
        raise HTTPException(status_code if content else 422, f"El archivo debe contener entre 1 byte y {max_bytes // (1024 * 1024)} MB")


def _validate_pdf(content):
    reader = PdfReader(BytesIO(content), strict=True)
    if reader.is_encrypted or not reader.pages:
        raise ValueError("PDF protegido o vacío")
    # Revisar también objetos anidados, no solo el catálogo y las páginas.
    forbidden = {"/OpenAction", "/AA", "/JS", "/JavaScript", "/Launch", "/Names",
                 "/EmbeddedFiles", "/EmbeddedFile", "/RichMedia", "/XFA", "/Annots"}
    actions = {"/JavaScript", "/Launch", "/SubmitForm", "/ImportData", "/GoToR", "/GoToE"}
    pending = [(reader.trailer, 0)]
    visited = set()
    count = 0
    while pending:
        value, depth = pending.pop()
        if isinstance(value, IndirectObject):
            key = (value.idnum, value.generation)
            if key in visited:
                continue
            visited.add(key)
            value = value.get_object()
        count += 1
        if count > 100_000 or depth > 100:
            raise ValueError("PDF demasiado complejo")
        if isinstance(value, DictionaryObject):
            if forbidden.intersection(value) or value.get("/S") in actions:
                raise ValueError("PDF con contenido activo o adjuntos")
            pending.extend((child, depth + 1) for child in value.values())
        elif isinstance(value, ArrayObject):
            pending.extend((child, depth + 1) for child in value)


def validate_file(content: bytes, *, max_bytes=MAX_IMAGE_BYTES, allowed=IMAGE_FORMATS):
    check_size(content, max_bytes)
    try:
        if content.startswith(b"%PDF-"):
            if "PDF" not in allowed:
                raise ValueError("PDF no permitido")
            _validate_pdf(content)
            return FILE_TYPES["PDF"]
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(BytesIO(content)) as image:
                image_format = image.format
                if image_format not in allowed or image.width * image.height > MAX_IMAGE_PIXELS:
                    raise ValueError("Formato o dimensiones no permitidos")
                image.verify()
            # verify comprueba la estructura; load detecta datos de píxeles truncados.
            with Image.open(BytesIO(content)) as image:
                image.load()
            return FILE_TYPES[image_format]
    except Exception as exc:
        formats = ", ".join("JPG" if name == "JPEG" else name for name in allowed)
        raise HTTPException(422, f"Archivo inválido: utiliza {formats} reales, sin contenido activo y con dimensiones permitidas") from exc


def prepare_image(content: bytes, *, allowed=IMAGE_FORMATS, thumbnail=None):
    """Recodifica fotografías públicas para retirar metadatos y datos adicionales."""
    media, extension = validate_file(content, allowed=allowed)
    with Image.open(BytesIO(content)) as image:
        if thumbnail:
            image.thumbnail(thumbnail)
        image_format = "JPEG" if thumbnail else image.format
        mode = "RGBA" if image_format != "JPEG" and ("A" in image.getbands() or "transparency" in image.info) else "RGB"
        # Una imagen nueva conserva píxeles, sin EXIF, comentarios ni perfiles recibidos.
        clean = Image.new(mode, image.size)
        clean.paste(image.convert(mode))
        output = BytesIO()
        clean.save(output, format=image_format, **({"quality": 85} if image_format == "JPEG" else {}))
    result = output.getvalue()
    check_size(result, MAX_IMAGE_BYTES)
    return result, *(FILE_TYPES["JPEG"] if thumbnail else (media, extension))
