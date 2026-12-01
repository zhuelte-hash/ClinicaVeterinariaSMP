import datetime
import secrets
from io import BytesIO
from pathlib import Path
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session
from PIL import Image, UnidentifiedImageError

from app.database import get_db
from app.models.clinic import ExamenMedicoAdjunto, FichaClinica, Mascota
from app.config import get_settings
from app.models.user import TipoUsuario, Usuario
from app.schemas.appointments import (
    AppointmentCreate,
    AppointmentCoordinationUpdate,
    AppointmentRead,
    AppointmentSummary,
    AvailabilitySlot,
    ClinicalRecordCreate,
    ClinicalRecordRead,
    ClinicalResultsUpdate,
    AttentionStatusUpdate,
    DiagnosisCreate,
    DiagnosisRead,
    ExamOrderCreate,
    ExamOrderRead,
    ExamOrderUpdate,
    PrescriptionCreate,
    PrescriptionRead,
    ProcedureCreate,
    ProcedureRead,
    PreventiveApplicationCreate,
    PreventiveApplicationRead,
    PreventiveNextDateUpdate,
    VeterinarianAppointmentRead,
    VeterinarianClinicalRecordRead,
    VeterinarianPetRead,
    PetCreate,
    PetRead,
    PetUpdate, NoShowUpdate,
    VeterinarianWalkInCreate,
    NotificationRead,
    ScheduleBlockCreate,
    ScheduleBlockRead,
    ScheduleRead,
    ScheduleUpdate,
    ServiceRead,
)
from app.schemas.user import (
    UsuarioCreate,
    UsuarioRead,
    UsuarioUpdate,
    VeterinarianClientCreate,
    VeterinarianClientUpdate,
)
from app.schemas.operations import Reason
from app.routers.clinical_operations import attachment_url
from app.security import get_current_active_user, get_current_client_user, get_current_veterinarian_user
from app.services.appointment_service import (
    AppointmentConflictError,
    AppointmentNotCancelableError,
    AppointmentNotAcceptableError,
    AppointmentNotFoundError,
    AppointmentService,
    CoordinationError,
    InvalidScheduleError,
    PetNotFoundError,
    ServiceNotFoundError,
    ScheduleBlockNotFoundError,
)
from app.services.user_service import CorreoDuplicadoError, UserService

router = APIRouter(prefix="/portal", tags=["Portal de clientes"])

DbSession = Annotated[Session, Depends(get_db)]
CurrentClient = Annotated[Usuario, Depends(get_current_client_user)]
CurrentVeterinarian = Annotated[Usuario, Depends(get_current_veterinarian_user)]
CurrentUser = Annotated[Usuario, Depends(get_current_active_user)]
PET_PHOTOS_DIR = Path(__file__).resolve().parents[2] / "uploads" / "pets"


@router.get("/mascotas", response_model=list[PetRead])
def get_pets(db: DbSession, client: CurrentClient):
    return AppointmentService(db).get_pets(client.id)


@router.post("/mascotas", response_model=PetRead, status_code=status.HTTP_201_CREATED)
def create_pet(data: PetCreate, db: DbSession, client: CurrentClient):
    return AppointmentService(db).create_pet(client, data)


def _editable_pet(pet_id: int, db: Session, user: Usuario) -> Mascota:
    pet = db.get(Mascota, pet_id)
    if user.tipo not in {TipoUsuario.CLIENTE, TipoUsuario.VETERINARIO}:
        raise HTTPException(status_code=403, detail="No puedes editar mascotas")
    if pet is None or (user.tipo == TipoUsuario.CLIENTE and pet.cliente_id != user.id):
        raise HTTPException(status_code=404, detail="Mascota no encontrada")
    return pet


@router.patch("/mascotas/{pet_id}", response_model=PetRead)
@router.patch("/veterinario/mascotas/{pet_id}", response_model=PetRead)
def update_pet(pet_id: int, data: PetUpdate, db: DbSession, user: CurrentUser):
    pet = _editable_pet(pet_id, db, user)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(pet, field, value)
    db.commit()
    db.refresh(pet)
    return pet


@router.post("/mascotas/{pet_id}/foto", response_model=PetRead)
@router.post("/veterinario/mascotas/{pet_id}/foto", response_model=PetRead)
async def upload_pet_photo(pet_id: int, db: DbSession, user: CurrentUser, archivo: UploadFile = File(...)):
    pet = _editable_pet(pet_id, db, user)
    content = await archivo.read(5 * 1024 * 1024 + 1)
    if archivo.content_type not in {"image/jpeg", "image/png", "image/webp"} or not content or len(content) > 5 * 1024 * 1024:
        raise HTTPException(status_code=422, detail="La foto debe ser JPG, PNG o WEBP y pesar hasta 5 MB")
    try:
        with Image.open(BytesIO(content)) as image:
            if image.width * image.height > 20_000_000:
                raise ValueError("Imagen demasiado grande")
            image.thumbnail((1000, 1000))
            result = BytesIO()
            image.convert("RGB").save(result, format="JPEG", quality=85)
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError) as exc:
        raise HTTPException(status_code=422, detail="El archivo no contiene una imagen válida") from exc
    directory = PET_PHOTOS_DIR
    directory.mkdir(parents=True, exist_ok=True)
    filename = f"{uuid4().hex}.jpg"
    (directory / filename).write_bytes(result.getvalue())
    pet.foto_url = f"/uploads/pets/{filename}"
    db.commit()
    db.refresh(pet)
    return pet


@router.get("/servicios", response_model=list[ServiceRead])
def get_services(db: DbSession):
    return AppointmentService(db).get_services()


@router.get("/disponibilidad", response_model=list[AvailabilitySlot])
def get_availability(
    servicio_id: int,
    fecha: datetime.date,
    db: DbSession,
):
    try:
        return AppointmentService(db).get_availability(servicio_id, fecha)
    except ServiceNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Servicio no encontrado") from exc


@router.get("/citas", response_model=list[AppointmentRead])
def get_appointments(db: DbSession, client: CurrentClient):
    return AppointmentService(db).get_appointments(client.id)


@router.get("/mascotas/{pet_id}/historial", response_model=list[ClinicalRecordRead])
def get_client_pet_history(pet_id: int, db: DbSession, client: CurrentClient):
    return [_clinical_read(item) for item in AppointmentService(db).get_pet_history(pet_id, client_id=client.id)]


@router.post("/citas", response_model=AppointmentRead, status_code=status.HTTP_201_CREATED)
def create_appointment(data: AppointmentCreate, db: DbSession, client: CurrentClient):
    try:
        return AppointmentService(db).create_appointment(client, data)
    except PetNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Mascota no encontrada") from exc
    except ServiceNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Servicio no encontrado") from exc
    except InvalidScheduleError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except AppointmentConflictError as exc:
        raise HTTPException(
            status_code=409,
            detail="Ese horario ya fue reservado. Selecciona otro.",
        ) from exc


@router.patch("/citas/{appointment_id}/cancelar", response_model=AppointmentRead)
def cancel_appointment(appointment_id: int, data: Reason, db: DbSession, client: CurrentClient):
    try:
        return AppointmentService(db).cancel_appointment(client.id, appointment_id, data.motivo)
    except AppointmentNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Cita no encontrada") from exc
    except AppointmentNotCancelableError as exc:
        raise HTTPException(status_code=409, detail="La cita ya no puede cancelarse") from exc


@router.patch("/citas/{appointment_id}/aceptar-horario", response_model=AppointmentRead)
def accept_proposed_time(appointment_id: int, db: DbSession, client: CurrentClient):
    try:
        return AppointmentService(db).accept_proposed_time(client.id, appointment_id)
    except AppointmentNotAcceptableError as exc:
        raise HTTPException(status_code=409, detail="La cita no tiene un horario propuesto aceptable") from exc
    except AppointmentConflictError as exc:
        raise HTTPException(status_code=409, detail="El horario propuesto ya no está disponible") from exc
    except InvalidScheduleError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


def _veterinarian_read(appointment):
    client = appointment.mascota.cliente.usuario
    data = AppointmentRead.model_validate(appointment).model_dump()
    data.update(
        tolerancia_minutos=get_settings().appointment_tolerance_minutes,
        cliente_id=client.id,
        cliente_nombre=client.nombre,
        cliente_correo=client.correo,
    )
    return data


@router.get(
    "/veterinario/solicitudes",
    response_model=list[VeterinarianAppointmentRead],
    tags=["Portal veterinario"],
)
def get_veterinarian_appointments(
    db: DbSession,
    veterinarian: CurrentVeterinarian,
    fecha: datetime.date | None = None,
    estado: str | None = None,
    busqueda: str | None = None,
    incluir_finalizadas: bool = False,
    fecha_inicial: datetime.date | None = None,
    fecha_final: datetime.date | None = None,
):
    if fecha_inicial and fecha_final and fecha_inicial > fecha_final:
        raise HTTPException(status_code=422, detail="El rango de fechas no es válido")
    parsed_state = None
    if estado:
        try:
            from app.models.clinic import EstadoCita

            parsed_state = EstadoCita(estado)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail="Estado no válido") from exc
    appointments = AppointmentService(db).get_veterinarian_appointments(
        veterinarian.id, fecha, parsed_state, busqueda, incluir_finalizadas, fecha_inicial, fecha_final
    )
    return [_veterinarian_read(appointment) for appointment in appointments]


@router.get(
    "/veterinario/clientes",
    response_model=list[UsuarioRead],
    tags=["Portal veterinario"],
)
def get_veterinarian_clients(
    db: DbSession,
    _veterinarian: CurrentVeterinarian,
    q: str | None = Query(default=None, max_length=100),
):
    return UserService(db).get_clients(q, limit=None)


@router.post(
    "/veterinario/clientes",
    response_model=UsuarioRead,
    status_code=status.HTTP_201_CREATED,
    tags=["Portal veterinario"],
)
def create_veterinarian_client(
    data: VeterinarianClientCreate,
    db: DbSession,
    _veterinarian: CurrentVeterinarian,
):
    try:
        payload = data.model_dump()
        payload["contrasena"] = payload["contrasena"] or secrets.token_urlsafe(16)
        return UserService(db).create(
            UsuarioCreate(tipo=TipoUsuario.CLIENTE, **payload)
        )
    except CorreoDuplicadoError as exc:
        raise HTTPException(status_code=409, detail="El correo ya esta registrado") from exc


@router.get("/veterinario/servicios", response_model=list[ServiceRead], tags=["Portal veterinario"])
def get_veterinarian_services(db: DbSession, _veterinarian: CurrentVeterinarian):
    return AppointmentService(db).get_services()


@router.post("/veterinario/clientes/{client_id}/mascotas", response_model=PetRead, status_code=status.HTTP_201_CREATED, tags=["Portal veterinario"])
def create_veterinarian_pet(client_id: int, data: PetCreate, db: DbSession, _veterinarian: CurrentVeterinarian):
    client = db.get(Usuario, client_id)
    if client is None or client.tipo != TipoUsuario.CLIENTE:
        raise HTTPException(status_code=404, detail="Propietario no encontrado")
    return AppointmentService(db).create_pet_for_client(client_id, data)


@router.get("/veterinario/clientes/{client_id}/mascotas", response_model=list[PetRead], tags=["Portal veterinario"])
def get_veterinarian_pets(client_id: int, db: DbSession, _veterinarian: CurrentVeterinarian):
    client = db.get(Usuario, client_id)
    if client is None or client.tipo != TipoUsuario.CLIENTE:
        raise HTTPException(status_code=404, detail="Propietario no encontrado")
    return AppointmentService(db).get_pets(client_id)


@router.post("/veterinario/atenciones/iniciar", response_model=AppointmentRead, status_code=status.HTTP_201_CREATED, tags=["Portal veterinario"])
def start_veterinarian_walk_in(data: VeterinarianWalkInCreate, db: DbSession, veterinarian: CurrentVeterinarian):
    try:
        return AppointmentService(db).create_walk_in_appointment(veterinarian, data)
    except PetNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Mascota no encontrada") from exc
    except ServiceNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Servicio no encontrado") from exc
    except AppointmentConflictError as exc:
        raise HTTPException(status_code=409, detail="No hay un espacio inmediato; intenta nuevamente para buscar el siguiente horario disponible.") from exc


@router.get("/veterinario/mascotas", response_model=list[VeterinarianPetRead], tags=["Portal veterinario"])
def get_veterinarian_patients(db: DbSession, veterinarian: CurrentVeterinarian):
    return AppointmentService(db).get_veterinarian_patients(veterinarian.id)


@router.get("/veterinario/mascotas/{pet_id}", response_model=VeterinarianPetRead, tags=["Portal veterinario"])
def get_veterinarian_patient(pet_id: int, db: DbSession, veterinarian: CurrentVeterinarian):
    patients = AppointmentService(db).get_veterinarian_patients(veterinarian.id, pet_id)
    if not patients:
        raise HTTPException(status_code=404, detail="Mascota no encontrada")
    return patients[0]


@router.get("/veterinario/atenciones", response_model=list[VeterinarianClinicalRecordRead], tags=["Portal veterinario"])
def get_veterinarian_clinical_records(db: DbSession, veterinarian: CurrentVeterinarian):
    records = AppointmentService(db).get_veterinarian_clinical_records(veterinarian.id)
    result = []
    for record in records:
        result.append(_patient_clinical_read(record))
    return result


@router.patch(
    "/veterinario/clientes/{client_id}",
    response_model=UsuarioRead,
    tags=["Portal veterinario"],
)
def update_veterinarian_client(
    client_id: int,
    data: VeterinarianClientUpdate,
    db: DbSession,
    _veterinarian: CurrentVeterinarian,
):
    service = UserService(db)
    client = service.get_by_id(client_id)
    if client is None or client.tipo != TipoUsuario.CLIENTE:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")
    update_data = data.model_dump(exclude_none=True)
    try:
        return service.update(client, UsuarioUpdate(**update_data))
    except CorreoDuplicadoError as exc:
        raise HTTPException(status_code=409, detail="El correo ya esta registrado") from exc


@router.get("/veterinario/resumen", response_model=AppointmentSummary, tags=["Portal veterinario"])
def get_veterinarian_summary(db: DbSession, veterinarian: CurrentVeterinarian):
    return AppointmentService(db).get_summary(veterinarian.id)


@router.post("/veterinario/solicitudes/{appointment_id}/llegada", response_model=VeterinarianAppointmentRead, tags=["Portal veterinario"])
def register_veterinarian_arrival(appointment_id: int, db: DbSession, veterinarian: CurrentVeterinarian):
    try:
        return _veterinarian_read(AppointmentService(db).register_arrival(veterinarian, appointment_id))
    except AppointmentNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Cita no encontrada") from exc
    except CoordinationError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.post("/veterinario/solicitudes/{appointment_id}/inasistencia", response_model=VeterinarianAppointmentRead)
def mark_veterinarian_no_show(appointment_id: int, data: NoShowUpdate, db: DbSession, veterinarian: CurrentVeterinarian):
    try:
        return _veterinarian_read(AppointmentService(db).mark_no_show(veterinarian, appointment_id, data.motivo))
    except AppointmentNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Cita no encontrada") from exc
    except CoordinationError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.get("/veterinario/horarios", response_model=list[ScheduleRead], tags=["Portal veterinario"])
def get_veterinarian_schedules(db: DbSession, veterinarian: CurrentVeterinarian):
    return AppointmentService(db).get_schedules(veterinarian.id)


@router.post("/veterinario/horarios", response_model=ScheduleRead, status_code=status.HTTP_201_CREATED, tags=["Portal veterinario"])
def create_veterinarian_schedule(data: ScheduleUpdate, db: DbSession, veterinarian: CurrentVeterinarian):
    try:
        return AppointmentService(db).create_schedule(veterinarian.id, data)
    except InvalidScheduleError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.patch("/veterinario/horarios/{schedule_id}", response_model=ScheduleRead, tags=["Portal veterinario"])
def update_veterinarian_schedule(schedule_id: int, data: ScheduleUpdate, db: DbSession, veterinarian: CurrentVeterinarian):
    try:
        return AppointmentService(db).update_schedule(veterinarian.id, schedule_id, data)
    except ScheduleBlockNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Horario no encontrado") from exc
    except InvalidScheduleError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.get("/veterinario/bloqueos", response_model=list[ScheduleBlockRead], tags=["Portal veterinario"])
def get_veterinarian_blocks(db: DbSession, veterinarian: CurrentVeterinarian):
    return AppointmentService(db).get_blocks(veterinarian.id)


@router.post("/veterinario/bloqueos", response_model=ScheduleBlockRead, status_code=status.HTTP_201_CREATED, tags=["Portal veterinario"])
def create_veterinarian_block(data: ScheduleBlockCreate, db: DbSession, veterinarian: CurrentVeterinarian):
    try:
        return AppointmentService(db).create_block(veterinarian.id, data)
    except InvalidScheduleError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.delete("/veterinario/bloqueos/{block_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Portal veterinario"])
def delete_veterinarian_block(block_id: int, db: DbSession, veterinarian: CurrentVeterinarian):
    try:
        AppointmentService(db).delete_block(veterinarian.id, block_id)
    except ScheduleBlockNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Bloqueo no encontrado") from exc
    return None


@router.get("/veterinario/mascotas/{pet_id}/historial", response_model=list[ClinicalRecordRead], tags=["Portal veterinario"])
def get_veterinarian_pet_history(pet_id: int, db: DbSession, veterinarian: CurrentVeterinarian):
    return [_clinical_read(item) for item in AppointmentService(db).get_pet_history(pet_id, veterinarian_id=veterinarian.id)]


@router.post("/veterinario/mascotas/{pet_id}/historial", response_model=ClinicalRecordRead, status_code=status.HTTP_201_CREATED, tags=["Portal veterinario"])
def create_initial_pet_history(
    pet_id: int,
    data: ClinicalRecordCreate,
    db: DbSession,
    veterinarian: CurrentVeterinarian,
):
    try:
        return _clinical_read(AppointmentService(db).create_initial_clinical_record(veterinarian, pet_id, data))
    except AppointmentNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Mascota no encontrada o no asignada al veterinario") from exc


@router.patch(
    "/veterinario/solicitudes/{appointment_id}",
    response_model=VeterinarianAppointmentRead,
    tags=["Portal veterinario"],
)
def coordinate_appointment(
    appointment_id: int,
    data: AppointmentCoordinationUpdate,
    db: DbSession,
    veterinarian: CurrentVeterinarian,
):
    try:
        appointment = AppointmentService(db).coordinate_appointment(
            veterinarian, appointment_id, data
        )
        return _veterinarian_read(appointment)
    except AppointmentNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Solicitud no encontrada") from exc
    except CoordinationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except InvalidScheduleError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except AppointmentConflictError as exc:
        raise HTTPException(status_code=409, detail="El horario se cruza con otra cita confirmada") from exc


@router.patch(
    "/veterinario/solicitudes/{appointment_id}/atencion",
    response_model=ClinicalRecordRead,
    tags=["Portal veterinario"],
)
def register_clinical_record(
    appointment_id: int,
    data: ClinicalRecordCreate,
    db: DbSession,
    veterinarian: CurrentVeterinarian,
):
    try:
        return _clinical_read(AppointmentService(db).create_clinical_record(veterinarian, appointment_id, data))
    except AppointmentNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Cita no encontrada o no asignada") from exc
    except CoordinationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post(
    "/veterinario/solicitudes/{appointment_id}/atencion/iniciar",
    response_model=ClinicalRecordRead,
    status_code=status.HTTP_201_CREATED,
    tags=["Portal veterinario"],
)
def start_clinical_record(appointment_id: int, db: DbSession, veterinarian: CurrentVeterinarian):
    try:
        return _clinical_read(AppointmentService(db).start_clinical_record(veterinarian, appointment_id))
    except AppointmentNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Cita no encontrada o no asignada") from exc
    except CoordinationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


def _clinical_not_found(exc: AppointmentNotFoundError) -> HTTPException:
    return HTTPException(status_code=404, detail="Atención no encontrada o no asignada al veterinario")


@router.patch("/veterinario/atenciones/{process_id}/estado", response_model=ClinicalRecordRead, tags=["Portal veterinario"])
def update_attention_status(process_id: int, data: AttentionStatusUpdate, db: DbSession, veterinarian: CurrentVeterinarian):
    try:
        process = AppointmentService(db).update_attention_status(veterinarian, process_id, data)
        return _clinical_read(AppointmentService(db).get_clinical_record_for_process(process.id))
    except AppointmentNotFoundError as exc:
        raise _clinical_not_found(exc) from exc
    except CoordinationError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.patch("/veterinario/atenciones/{process_id}/resultados", response_model=ClinicalRecordRead, tags=["Portal veterinario"])
def update_clinical_results(process_id: int, data: ClinicalResultsUpdate, db: DbSession, veterinarian: CurrentVeterinarian):
    try:
        process = AppointmentService(db).update_clinical_results(veterinarian, process_id, data.examenes_resultados)
        return _clinical_read(process)
    except AppointmentNotFoundError as exc:
        raise _clinical_not_found(exc) from exc


@router.post("/veterinario/atenciones/{process_id}/diagnosticos", response_model=DiagnosisRead, status_code=status.HTTP_201_CREATED, tags=["Portal veterinario"])
def add_diagnosis(process_id: int, data: DiagnosisCreate, db: DbSession, veterinarian: CurrentVeterinarian):
    try:
        return AppointmentService(db).add_diagnosis(veterinarian, process_id, data)
    except AppointmentNotFoundError as exc:
        raise _clinical_not_found(exc) from exc


@router.post("/veterinario/atenciones/{process_id}/ordenes-examen", response_model=ExamOrderRead, status_code=status.HTTP_201_CREATED, tags=["Portal veterinario"])
def add_exam_order(process_id: int, data: ExamOrderCreate, db: DbSession, veterinarian: CurrentVeterinarian):
    try:
        return AppointmentService(db).add_exam_order(veterinarian, process_id, data)
    except AppointmentNotFoundError as exc:
        raise _clinical_not_found(exc) from exc


@router.get("/veterinario/atenciones/{process_id}/ordenes-examen", response_model=list[ExamOrderRead], tags=["Portal veterinario"])
def get_exam_orders(process_id: int, db: DbSession, veterinarian: CurrentVeterinarian):
    try:
        return AppointmentService(db).get_exam_orders(veterinarian, process_id)
    except AppointmentNotFoundError as exc:
        raise _clinical_not_found(exc) from exc


@router.patch("/veterinario/ordenes-examen/{order_id}", response_model=ExamOrderRead, tags=["Portal veterinario"])
def update_exam_order(order_id: int, data: ExamOrderUpdate, db: DbSession, veterinarian: CurrentVeterinarian):
    try:
        return AppointmentService(db).update_exam_order(veterinarian, order_id, data)
    except AppointmentNotFoundError as exc:
        raise _clinical_not_found(exc) from exc
    except CoordinationError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.put("/veterinario/atenciones/{process_id}/receta", response_model=PrescriptionRead, tags=["Portal veterinario"])
def save_prescription(process_id: int, data: PrescriptionCreate, db: DbSession, veterinarian: CurrentVeterinarian):
    try:
        return AppointmentService(db).save_prescription(veterinarian, process_id, data)
    except AppointmentNotFoundError as exc:
        raise _clinical_not_found(exc) from exc


@router.get("/veterinario/atenciones/{process_id}/receta", response_model=PrescriptionRead, tags=["Portal veterinario"])
def get_prescription(process_id: int, db: DbSession, veterinarian: CurrentVeterinarian):
    process = AppointmentService(db)._owned_process(veterinarian.id, process_id)
    if process is None or process.receta is None:
        raise HTTPException(404, "Emite primero la receta de esta atención")
    return process.receta


@router.post("/veterinario/atenciones/{process_id}/procedimientos", response_model=ProcedureRead, status_code=status.HTTP_201_CREATED, tags=["Portal veterinario"])
def add_procedure(process_id: int, data: ProcedureCreate, db: DbSession, veterinarian: CurrentVeterinarian):
    try:
        return AppointmentService(db).add_procedure(veterinarian, process_id, data)
    except AppointmentNotFoundError as exc:
        raise _clinical_not_found(exc) from exc


@router.post("/veterinario/atenciones/{process_id}/preventivos", response_model=PreventiveApplicationRead, status_code=status.HTTP_201_CREATED, tags=["Portal veterinario"])
def add_preventive(process_id: int, data: PreventiveApplicationCreate, db: DbSession, veterinarian: CurrentVeterinarian):
    try:
        return AppointmentService(db).add_preventive(veterinarian, process_id, data)
    except AppointmentNotFoundError as exc:
        raise _clinical_not_found(exc) from exc


@router.patch("/veterinario/atenciones/{process_id}/preventivos/{application_id}/proxima-fecha", response_model=PreventiveApplicationRead, tags=["Portal veterinario"])
def update_preventive_next_date(process_id: int, application_id: int, data: PreventiveNextDateUpdate, db: DbSession, veterinarian: CurrentVeterinarian):
    try:
        return AppointmentService(db).update_preventive_next_date(veterinarian, process_id, application_id, data)
    except AppointmentNotFoundError as exc:
        raise _clinical_not_found(exc) from exc
    except CoordinationError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.post("/veterinario/atenciones/{process_id}/vacuna-desde-ficha", response_model=PreventiveApplicationRead, tags=["Portal veterinario"])
def register_record_vaccine(process_id: int, db: DbSession, veterinarian: CurrentVeterinarian):
    try:
        return AppointmentService(db).register_record_vaccine(veterinarian, process_id)
    except AppointmentNotFoundError as exc:
        raise _clinical_not_found(exc) from exc
    except CoordinationError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.post("/veterinario/atenciones/{process_id}/imagenes", tags=["Portal veterinario"])
async def upload_clinical_image(process_id: int, tipo_examen: str, fecha_estudio: datetime.date, db: DbSession, veterinarian: CurrentVeterinarian, archivo: UploadFile = File(...)):
    if archivo.content_type not in {"image/jpeg", "image/png", "image/webp", "application/pdf"}:
        raise HTTPException(status_code=415, detail="Solo se permiten imágenes JPG, PNG, WEBP o PDF")
    service = AppointmentService(db)
    process = service._owned_process(veterinarian.id, process_id)
    if process is None or process.proceso_medico is None:
        raise HTTPException(status_code=404, detail="Atención clínica no encontrada")
    ficha = process.proceso_medico.ficha_clinica
    if ficha is None:
        ficha = FichaClinica(proceso_medico_id=process.proceso_medico.proceso_id)
        db.add(ficha)
        db.flush()
    folder = Path(__file__).resolve().parents[2] / "clinical_private"
    folder.mkdir(parents=True, exist_ok=True)
    suffix = Path(archivo.filename or "imagen").suffix.lower() or ".jpg"
    filename = f"{uuid4().hex}{suffix}"
    contents = await archivo.read(10 * 1024 * 1024 + 1)
    if len(contents) > 10 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="La imagen no puede superar los 10 MB")
    (folder / filename).write_bytes(contents)
    attachment = ExamenMedicoAdjunto(ficha_clinica_id=ficha.id, tipo_examen=tipo_examen, fecha_estudio=fecha_estudio, archivo_ruta=f"/uploads/clinical/{filename}")
    db.add(attachment)
    db.flush()
    if "laborator" in tipo_examen.lower():
        from app.services.automation_service import notify_result
        notify_result(db, process, f"laboratorio:archivo:{attachment.id}")
    db.commit()
    db.refresh(attachment)
    return {"id": attachment.id, "tipo_examen": attachment.tipo_examen, "archivo_ruta": attachment.archivo_ruta, "fecha_estudio": attachment.fecha_estudio}


@router.get("/notificaciones", response_model=list[NotificationRead], tags=["Notificaciones"])
def get_notifications(db: DbSession, user: CurrentUser):
    return AppointmentService(db).get_notifications(user.id)


@router.patch("/notificaciones/{notification_id}/leer", response_model=NotificationRead, tags=["Notificaciones"])
def mark_notification_read(notification_id: int, db: DbSession, user: CurrentUser):
    notification = AppointmentService(db).mark_notification_read(user.id, notification_id)
    if notification is None:
        raise HTTPException(status_code=404, detail="Notificación no encontrada")
    return notification


def _clinical_read(process):
    medical = process.proceso_medico
    ficha = medical.ficha_clinica if medical else None
    veterinarian = medical.veterinario if medical else (process.cita.veterinario if process.cita else None)
    return ClinicalRecordRead(
        id=process.id,
        cita_id=process.cita_id,
        mascota_id=process.mascota_id,
        tipo=process.tipo.value,
        fecha_inicio=process.fecha_inicio,
        fecha_fin=process.fecha_fin,
        estado=process.estado.value,
        fecha_cierre=process.fecha_cierre,
        observaciones=process.observaciones or (process.proceso_estetica.notas_especiales_estilista if process.proceso_estetica else None),
        motivo_consulta=process.motivo_consulta,
        anamnesis=process.anamnesis,
        diagnostico=medical.diagnostico if medical else None,
        tratamiento=medical.tratamiento if medical else None,
        peso=ficha.peso if ficha else None,
        temperatura=ficha.temperatura if ficha else None,
        historial_alergias=ficha.historial_alergias if ficha else None,
        vacunas=ficha.vacunas if ficha else None,
        desparasitaciones=ficha.desparasitaciones if ficha else None,
        medicamentos=ficha.medicamentos if ficha else None,
        procedimientos=ficha.procedimientos if ficha else None,
        examenes_resultados=ficha.examenes_resultados if ficha else None,
        proxima_fecha_control=process.proxima_fecha_control,
        veterinario_id=veterinarian.usuario_id if veterinarian else 0,
        veterinario_nombre=veterinarian.usuario.nombre if veterinarian else "",
        servicio_nombre=process.cita.servicio.nombre if process.cita else "Ficha inicial",
        archivos=[{"id": item.id, "tipo_examen": item.tipo_examen, "archivo_ruta": attachment_url(item, process.mascota.cliente.usuario), "fecha_estudio": item.fecha_estudio} for item in (ficha.examenes if ficha else [])],
        diagnosticos=[{"id": item.id, "proceso_id": item.proceso_id, "descripcion": item.descripcion, "codigo": item.codigo, "es_principal": item.es_principal, "observaciones": item.observaciones} for item in process.diagnosticos],
        ordenes_examen=[{"id": item.id, "proceso_id": item.proceso_id, "veterinario_id": item.veterinario_id, "tipo": item.tipo, "prioridad": item.prioridad.value, "estado": item.estado.value, "resultado": item.resultado, "interpretacion": item.interpretacion, "revisado_por": item.revisado_por, "revisado_en": item.revisado_en, "fecha_solicitud": item.fecha_solicitud} for item in process.ordenes_examen],
        receta={"id": process.receta.id, "proceso_id": process.receta.proceso_id, "veterinario_id": process.receta.veterinario_id, "indicaciones_generales": process.receta.indicaciones_generales, "fecha_emision": process.receta.fecha_emision, "detalles": [{"id": detail.id, "receta_id": detail.receta_id, "medicamento": detail.medicamento, "presentacion": detail.presentacion, "dosis": detail.dosis, "unidad": detail.unidad, "via": detail.via, "frecuencia": detail.frecuencia, "duracion": detail.duracion, "cantidad": detail.cantidad, "indicaciones": detail.indicaciones} for detail in process.receta.detalles]} if process.receta else None,
        procedimientos_realizados=[{"id": item.id, "proceso_id": item.proceso_id, "veterinario_id": item.veterinario_id, "nombre": item.nombre, "fecha_realizacion": item.fecha_realizacion, "medicamentos_materiales": item.medicamentos_materiales, "observaciones": item.observaciones} for item in process.procedimientos_realizados],
        aplicaciones_preventivas=[{"id": item.id, "proceso_id": item.proceso_id, "veterinario_id": item.veterinario_id, "tipo": item.tipo.value, "producto": item.producto, "lote": item.lote, "fecha_vencimiento": item.fecha_vencimiento, "fecha_aplicacion": item.fecha_aplicacion, "proxima_fecha": item.proxima_fecha, "observaciones": item.observaciones} for item in process.aplicaciones_preventivas],
    )


def _patient_clinical_read(process):
    owner = process.mascota.cliente.usuario
    return VeterinarianClinicalRecordRead(
        **_clinical_read(process).model_dump(), mascota=PetRead.model_validate(process.mascota),
        cliente_id=owner.id, cliente_nombre=owner.nombre, cliente_correo=owner.correo,
        telefono_contacto=process.mascota.cliente.telefono,
    )
