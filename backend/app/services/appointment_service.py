import datetime
from zoneinfo import ZoneInfo

from sqlalchemy import func, or_, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.models.clinic import (
    BloqueoHorario,
    Cita,
    AplicacionPreventiva,
    DiagnosticoAtencion,
    DetalleReceta,
    EstadoOrdenExamen,
    EstadoProcesoAtencion,
    OrdenExamen,
    ProcedimientoRealizado,
    Receta,
    EstadoCita,
    FichaClinica,
    HorarioVeterinario,
    Mascota,
    Notificacion,
    ProcesoAtencion,
    ProcesoAtencionEstetica,
    ProcesoAtencionMedica,
    Servicio,
    TipoProcesoAtencion,
    TipoAplicacionPreventiva,
)
from app.models.user import Cliente, Usuario, Veterinario
from app.config import get_settings
from app.services.policy_service import PolicyService
from app.services.access_service import aware
from app.services.operation_utils import branch_id, process_in_branch
from app.models.operations import DerivacionClinica
from app.services.whatsapp_service import WhatsAppService
from app.schemas.appointments import (
    AppointmentCoordinationUpdate,
    AppointmentCreate,
    ClinicalRecordCreate,
    AttentionStatusUpdate,
    DiagnosisCreate,
    ExamOrderCreate,
    ExamOrderUpdate,
    PrescriptionCreate,
    ProcedureCreate,
    PreventiveApplicationCreate,
    PreventiveNextDateUpdate,
    PetCreate,
    VeterinarianPetRead,
    VeterinarianWalkInCreate,
    ScheduleBlockCreate,
    ScheduleUpdate,
)

CLINIC_TIMEZONE = ZoneInfo("America/Lima")
ACTIVE_CONFIRMED_STATES = {
    EstadoCita.CONFIRMADA,
    EstadoCita.REPROGRAMADA,
    EstadoCita.ATENDIDA,
}
ACTIVE_BOOKING_STATES = ACTIVE_CONFIRMED_STATES | {
    EstadoCita.PENDIENTE,
    EstadoCita.PENDIENTE_CONTACTO,
    EstadoCita.CONTACTANDO_CLIENTE,
    EstadoCita.ESPERANDO_RESPUESTA,
    EstadoCita.REQUIERE_OTRO_HORARIO,
}


class PetNotFoundError(Exception):
    pass


class ServiceNotFoundError(Exception):
    pass


class AppointmentConflictError(Exception):
    pass


class InvalidScheduleError(Exception):
    pass


class AppointmentNotFoundError(Exception):
    pass


class AppointmentNotCancelableError(Exception):
    pass


class AppointmentNotAcceptableError(Exception):
    pass


class CoordinationError(Exception):
    pass


class ScheduleBlockNotFoundError(Exception):
    pass


class AppointmentService:
    def __init__(self, db: Session):
        self.db = db

    def get_pets(self, client_id: int) -> list[Mascota]:
        return list(
            self.db.scalars(
                select(Mascota)
                .where(Mascota.cliente_id == client_id)
                .order_by(Mascota.nombre)
            ).all()
        )

    def create_pet(self, client: Usuario, data: PetCreate) -> Mascota:
        pet = Mascota(cliente_id=client.id, **data.model_dump())
        self.db.add(pet)
        self.db.commit()
        self.db.refresh(pet)
        return pet

    def get_veterinarian_patients(self, veterinarian_id: int, pet_id: int | None = None) -> list[VeterinarianPetRead]:
        appointments = (
            select(Cita.mascota_id, func.count(Cita.id).label("citas"))
            .where(or_(Cita.veterinario_id == veterinarian_id, Cita.veterinario_id.is_(None)))
            .group_by(Cita.mascota_id)
            .subquery()
        )
        records = (
            select(
                ProcesoAtencion.mascota_id,
                func.count(ProcesoAtencion.id).label("atenciones"),
                func.max(ProcesoAtencion.fecha_inicio).label("ultima_atencion"),
            )
            .outerjoin(ProcesoAtencion.cita)
            .outerjoin(ProcesoAtencion.proceso_medico)
            .where(process_in_branch(self.db), or_(Cita.veterinario_id == veterinarian_id, ProcesoAtencionMedica.veterinario_id == veterinarian_id, ProcesoAtencion.id.in_(select(DerivacionClinica.proceso_id).where(DerivacionClinica.receptor_id == veterinarian_id, DerivacionClinica.estado == "aceptada"))))
            .group_by(ProcesoAtencion.mascota_id)
            .subquery()
        )
        statement = (
            select(Mascota, Usuario, Cliente, appointments.c.citas, records.c.atenciones, records.c.ultima_atencion)
            .join(Mascota.cliente)
            .join(Cliente.usuario)
            .outerjoin(appointments, appointments.c.mascota_id == Mascota.id)
            .outerjoin(records, records.c.mascota_id == Mascota.id)
            .where(or_(Usuario.sucursal_id == branch_id(self.db), appointments.c.citas.is_not(None), records.c.atenciones.is_not(None)))
            .order_by(func.lower(Mascota.nombre), Mascota.id)
        )
        if pet_id is not None:
            statement = statement.where(Mascota.id == pet_id)
        return [VeterinarianPetRead(
            **{key: getattr(pet, key) for key in ("id", "nombre", "especie", "raza", "sexo", "fecha_nacimiento", "peso_actual", "caracteristicas", "alergias", "condiciones_especiales", "foto_url")},
            cliente_id=owner.id, cliente_nombre=owner.nombre, cliente_correo=owner.correo,
            telefono_contacto=client.telefono, direccion=client.direccion,
            citas=appointments_count or 0, atenciones=records_count or 0, ultima_atencion=last_record,
        ) for pet, owner, client, appointments_count, records_count, last_record in self.db.execute(statement).all()]

    def create_pet_for_client(self, client_id: int, data: PetCreate) -> Mascota:
        pet = Mascota(cliente_id=client_id, **data.model_dump())
        self.db.add(pet)
        self.db.commit()
        self.db.refresh(pet)
        return pet

    def create_walk_in_appointment(self, veterinarian: Usuario, data: VeterinarianWalkInCreate) -> Cita:
        pet = self.db.get(Mascota, data.mascota_id)
        service = self.db.get(Servicio, data.servicio_id)
        if pet is None:
            raise PetNotFoundError
        if service is None:
            raise ServiceNotFoundError
        scheduled_at = datetime.datetime.now(datetime.timezone.utc)
        duration = datetime.timedelta(minutes=service.duracion_estimada_min)
        # A walk-in still needs a cita because the clinical process keeps that traceability.
        # Move it to the next free minute instead of violating the agenda exclusion constraint.
        while True:
            scheduled_end = scheduled_at + duration
            conflict_end = self.db.scalar(
                select(Cita.fecha_hora_fin_programada)
                .where(
                    Cita.veterinario_id == veterinarian.id,
                    Cita.estado.not_in({EstadoCita.CANCELADA, EstadoCita.NO_ASISTIO}),
                    Cita.fecha_hora_programada < scheduled_end,
                    Cita.fecha_hora_fin_programada > scheduled_at,
                )
                .order_by(Cita.fecha_hora_fin_programada.desc())
                .limit(1)
            )
            if conflict_end is None:
                break
            scheduled_at = conflict_end + datetime.timedelta(minutes=1)
        appointment = Cita(
            mascota_id=pet.id,
            sucursal_id=branch_id(self.db),
            servicio_id=service.id,
            veterinario_id=veterinarian.id,
            fecha_hora_programada=scheduled_at,
            fecha_hora_fin_programada=scheduled_at + duration,
            estado=EstadoCita.CONFIRMADA,
            es_urgente=data.es_urgente,
            motivo=data.motivo,
        )
        self.db.add(appointment)
        self.db.commit()
        return self._get_appointment_with_details(appointment.id)

    def get_services(self) -> list[Servicio]:
        return list(self.db.scalars(select(Servicio).where(Servicio.activo).order_by(Servicio.nombre)).all())

    def get_appointments(self, client_id: int) -> list[Cita]:
        statement = (
            select(Cita)
            .join(Cita.mascota)
            .where(Mascota.cliente_id == client_id)
            .options(selectinload(Cita.mascota), selectinload(Cita.servicio))
            .order_by(Cita.fecha_hora_programada.desc())
        )
        return list(self.db.scalars(statement).all())

    def get_availability(
        self, service_id: int, requested_date: datetime.date
    ) -> list[dict[str, object]]:
        service = self.db.get(Servicio, service_id)
        if service is None or not service.activo:
            raise ServiceNotFoundError
        weekday = requested_date.weekday()
        schedules = self.db.execute(
            select(HorarioVeterinario, Usuario.nombre)
            .join(Usuario, Usuario.id == HorarioVeterinario.veterinario_id)
            .where(HorarioVeterinario.dia_semana == weekday, HorarioVeterinario.activo, Usuario.activo)
        ).all()
        if not schedules:
            return []
        day_start = datetime.datetime.combine(requested_date, datetime.time.min, CLINIC_TIMEZONE)
        day_end = day_start + datetime.timedelta(days=1)
        veterinarian_ids = {schedule.veterinario_id for schedule, _name in schedules}
        unavailable = {identifier: [] for identifier in veterinarian_ids}
        # Cargar los intervalos una vez evita consultas a la base remota por cada
        # franja. La reserva vuelve a validar conflictos dentro de su transaccion.
        blocks = self.db.execute(select(
            BloqueoHorario.veterinario_id, BloqueoHorario.fecha_hora_inicio, BloqueoHorario.fecha_hora_fin,
        ).where(
            BloqueoHorario.veterinario_id.in_(veterinarian_ids),
            BloqueoHorario.fecha_hora_inicio < day_end, BloqueoHorario.fecha_hora_fin > day_start,
        )).all()
        bookings = self.db.execute(select(
            Cita.veterinario_id, Cita.fecha_hora_programada, Cita.fecha_hora_fin_programada,
        ).where(
            Cita.veterinario_id.in_(veterinarian_ids), Cita.estado.in_(ACTIVE_BOOKING_STATES),
            Cita.fecha_hora_programada < day_end, Cita.fecha_hora_fin_programada > day_start,
        )).all()
        for identifier, start, end in [*blocks, *bookings]:
            unavailable[identifier].append((aware(start), aware(end)))
        policy_service = PolicyService(self.db)
        policy = policy_service.get()
        current = datetime.datetime.now(datetime.timezone.utc)
        slots: list[dict[str, object]] = []
        for schedule, veterinarian_name in schedules:
            cursor = datetime.datetime.combine(
                requested_date, schedule.hora_inicio, tzinfo=CLINIC_TIMEZONE
            )
            end = datetime.datetime.combine(
                requested_date, schedule.hora_fin, tzinfo=CLINIC_TIMEZONE
            )
            while cursor + datetime.timedelta(minutes=service.duracion_estimada_min) <= end:
                slot_end = cursor + datetime.timedelta(minutes=service.duracion_estimada_min)
                if (cursor > current and policy_service.within_hours(cursor, service.duracion_estimada_min, policy=policy)
                        and not any(start < slot_end and finish > cursor
                                    for start, finish in unavailable[schedule.veterinario_id])):
                    slots.append(
                        {
                            "fecha_hora": cursor,
                            "veterinario_id": schedule.veterinario_id,
                            "veterinario_nombre": veterinarian_name,
                        }
                    )
                cursor += datetime.timedelta(minutes=30)
        return slots

    def create_appointment(self, client: Usuario, data: AppointmentCreate) -> Cita:
        pet = self.db.get(Mascota, data.mascota_id)
        if pet is None or pet.cliente_id != client.id:
            raise PetNotFoundError
        service = self.db.get(Servicio, data.servicio_id)
        if service is None or not service.activo:
            raise ServiceNotFoundError
        veterinarian = self.db.get(Veterinario, data.veterinario_id)
        if veterinarian is None or not veterinarian.usuario.activo:
            raise InvalidScheduleError("El veterinario seleccionado no existe")
        self._validate_schedule(data.fecha_hora_programada, service.duracion_estimada_min)
        self.db.execute(text("SELECT pg_advisory_xact_lock(735291)"))
        if not self._has_schedule(
            veterinarian.usuario_id, data.fecha_hora_programada, service.duracion_estimada_min
        ):
            raise InvalidScheduleError("El veterinario no tiene disponibilidad para ese horario")
        if self._has_conflict(veterinarian.usuario_id, data.fecha_hora_programada, service):
            raise AppointmentConflictError
        client_record = self.db.get(Cliente, client.id)
        appointment = Cita(
            mascota_id=data.mascota_id,
            sucursal_id=branch_id(self.db),
            servicio_id=data.servicio_id,
            fecha_hora_programada=data.fecha_hora_programada,
            fecha_hora_fin_programada=data.fecha_hora_programada + datetime.timedelta(minutes=service.duracion_estimada_min),
            estado=EstadoCita.PENDIENTE_CONTACTO,
            veterinario_id=veterinarian.usuario_id,
            motivo=data.motivo,
            es_urgente=data.es_urgente,
            telefono_contacto=data.telefono_contacto or (client_record.telefono if client_record else None),
            preferencia_contacto=data.preferencia_contacto,
        )
        self.db.add(appointment)
        try:
            self.db.flush()
            self.db.add(
                Notificacion(
                    usuario_id=veterinarian.usuario_id,
                    cita_id=appointment.id,
                    tipo="nueva_solicitud",
                    titulo="Nueva solicitud de cita",
                    mensaje=f"{pet.nombre} tiene una solicitud para {service.nombre}.",
                )
            )
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise AppointmentConflictError from exc
        return self._get_appointment_with_details(appointment.id)

    def cancel_appointment(self, client_id: int, appointment_id: int, reason: str = "Cancelada por el propietario") -> Cita:
        appointment = self._get_owned_appointment(client_id, appointment_id, for_update=True)
        if appointment is None:
            raise AppointmentNotFoundError
        if appointment.estado == EstadoCita.CANCELADA:
            return appointment
        if appointment.estado not in ACTIVE_BOOKING_STATES - {EstadoCita.ATENDIDA} or appointment.proceso_atencion is not None:
            raise AppointmentNotCancelableError
        if aware(appointment.fecha_hora_programada) - datetime.datetime.now(datetime.timezone.utc) < datetime.timedelta(hours=PolicyService(self.db).get().horas_cancelacion):
            raise AppointmentNotCancelableError
        appointment.nota_coordinacion = reason
        appointment.estado_actualizado_por = client_id
        appointment.estado = EstadoCita.CANCELADA
        self.db.add(
            Notificacion(
                usuario_id=appointment.veterinario_id,
                cita_id=appointment.id,
                tipo="cita_cancelada",
                titulo="Cita cancelada por el cliente",
                mensaje=f"La cita de {appointment.mascota.nombre} fue cancelada.",
            )
        ) if appointment.veterinario_id else None
        self.db.commit()
        return self._get_appointment_with_details(appointment.id)

    def accept_proposed_time(self, client_id: int, appointment_id: int) -> Cita:
        appointment = self._get_owned_appointment(client_id, appointment_id, for_update=True)
        if appointment is None or appointment.estado != EstadoCita.REQUIERE_OTRO_HORARIO:
            raise AppointmentNotAcceptableError
        if appointment.veterinario_id is None or appointment.fecha_hora_propuesta is None:
            raise AppointmentNotAcceptableError
        if aware(appointment.fecha_hora_programada) - datetime.datetime.now(datetime.timezone.utc) < datetime.timedelta(hours=max(4, PolicyService(self.db).get().horas_reprogramacion)):
            raise AppointmentNotAcceptableError
        self._confirm_without_overlap(
            appointment,
            appointment.veterinario_id,
            appointment.fecha_hora_propuesta,
        )
        appointment.fecha_hora_programada = appointment.fecha_hora_propuesta
        appointment.asistencia_confirmada_en = None
        appointment.fecha_hora_fin_programada = appointment.fecha_hora_propuesta + datetime.timedelta(
            minutes=appointment.servicio.duracion_estimada_min
        )
        appointment.fecha_hora_propuesta = None
        appointment.estado = EstadoCita.REPROGRAMADA
        self.db.add(
            Notificacion(
                usuario_id=appointment.veterinario_id,
                cita_id=appointment.id,
                tipo="cita_confirmada",
                titulo="El cliente aceptó el horario",
                mensaje=f"El cliente aceptó el nuevo horario para {appointment.mascota.nombre}.",
            )
        )
        try:
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise AppointmentConflictError from exc
        return self._get_appointment_with_details(appointment.id)

    def get_veterinarian_appointments(
        self,
        veterinarian_id: int,
        requested_date: datetime.date | None = None,
        state: EstadoCita | None = None,
        search: str | None = None,
        include_closed: bool = False,
        start_date: datetime.date | None = None,
        end_date: datetime.date | None = None,
    ) -> list[Cita]:
        statement = (
            select(Cita)
            .join(Cita.mascota)
            .join(Mascota.cliente)
            .join(Cliente.usuario)
            .where((Cita.veterinario_id == veterinarian_id) | (Cita.veterinario_id.is_(None)))
            .options(
                selectinload(Cita.mascota),
                selectinload(Cita.servicio),
                selectinload(Cita.mascota).selectinload(Mascota.cliente).selectinload(Cliente.usuario),
            )
            .order_by(Cita.fecha_hora_programada)
        )
        if state is None and not include_closed:
            statement = statement.where(
                Cita.estado.not_in({EstadoCita.CANCELADA, EstadoCita.ATENDIDA, EstadoCita.NO_ASISTIO})
            )
        if requested_date:
            start = datetime.datetime.combine(requested_date, datetime.time.min, tzinfo=CLINIC_TIMEZONE)
            end = start + datetime.timedelta(days=1)
            statement = statement.where(Cita.fecha_hora_programada >= start, Cita.fecha_hora_programada < end)
        if state:
            statement = statement.where(Cita.estado == state)
        if start_date:
            start = datetime.datetime.combine(start_date, datetime.time.min, CLINIC_TIMEZONE).astimezone(datetime.timezone.utc)
            statement = statement.where(Cita.fecha_hora_programada >= start)
        if end_date:
            end = datetime.datetime.combine(end_date + datetime.timedelta(days=1), datetime.time.min, CLINIC_TIMEZONE).astimezone(datetime.timezone.utc)
            statement = statement.where(Cita.fecha_hora_programada < end)
        if search:
            term = f"%{search.strip()}%"
            statement = statement.join(Cita.servicio).where(or_(Mascota.nombre.ilike(term), Servicio.nombre.ilike(term), Usuario.nombre.ilike(term)))
        return list(self.db.scalars(statement).all())

    def coordinate_appointment(
        self,
        veterinarian: Usuario,
        appointment_id: int,
        data: AppointmentCoordinationUpdate,
    ) -> Cita:
        appointment = self._get_appointment_with_details(appointment_id, for_update=True)
        if appointment is None:
            raise AppointmentNotFoundError
        if appointment.veterinario_id not in (None, veterinarian.id):
            raise AppointmentNotFoundError
        allowed_transitions = {
            EstadoCita.PENDIENTE_CONTACTO: {
                EstadoCita.CONTACTANDO_CLIENTE,
                EstadoCita.ESPERANDO_RESPUESTA,
                EstadoCita.REQUIERE_OTRO_HORARIO,
                EstadoCita.CONFIRMADA,
                EstadoCita.CANCELADA,
                EstadoCita.CLIENTE_NO_RESPONDIO,
            },
            EstadoCita.CONTACTANDO_CLIENTE: {
                EstadoCita.ESPERANDO_RESPUESTA,
                EstadoCita.REQUIERE_OTRO_HORARIO,
                EstadoCita.CONFIRMADA,
                EstadoCita.CANCELADA,
                EstadoCita.CLIENTE_NO_RESPONDIO,
            },
            EstadoCita.ESPERANDO_RESPUESTA: {
                EstadoCita.REQUIERE_OTRO_HORARIO,
                EstadoCita.CONFIRMADA,
                EstadoCita.CANCELADA,
                EstadoCita.CLIENTE_NO_RESPONDIO,
            },
            EstadoCita.REQUIERE_OTRO_HORARIO: {
                EstadoCita.CONTACTANDO_CLIENTE,
                EstadoCita.CONFIRMADA,
                EstadoCita.CANCELADA,
            },
            EstadoCita.CONFIRMADA: {EstadoCita.CANCELADA},
        }
        if data.estado == EstadoCita.ATENDIDA:
            raise CoordinationError("Registra la atención clínica para marcarla como atendida")
        if data.estado not in allowed_transitions.get(appointment.estado, set()):
            raise CoordinationError("La transición de estado no está permitida")
        if data.estado == EstadoCita.REQUIERE_OTRO_HORARIO and data.fecha_hora_propuesta is None:
            raise CoordinationError("Debes indicar el nuevo horario propuesto")
        if data.estado == EstadoCita.CANCELADA and not (data.nota_coordinacion or "").strip():
            raise CoordinationError("Indica el motivo del rechazo o cancelación")
        if data.fecha_hora_propuesta is not None:
            self._validate_schedule(data.fecha_hora_propuesta, appointment.servicio.duracion_estimada_min)
            if not self._has_schedule(
                veterinarian.id,
                data.fecha_hora_propuesta,
                appointment.servicio.duracion_estimada_min,
            ):
                raise InvalidScheduleError("El horario propuesto no está dentro de la agenda del veterinario")
            if self._has_conflict(
                veterinarian.id,
                data.fecha_hora_propuesta,
                appointment.servicio,
                appointment.id,
            ):
                raise AppointmentConflictError
        if data.estado == EstadoCita.CONFIRMADA:
            scheduled_at = data.fecha_hora_propuesta or appointment.fecha_hora_propuesta or appointment.fecha_hora_programada
            if aware(scheduled_at) != aware(appointment.fecha_hora_programada):
                appointment.asistencia_confirmada_en = None
            self._confirm_without_overlap(appointment, veterinarian.id, scheduled_at)
            appointment.fecha_hora_programada = scheduled_at
            appointment.fecha_hora_fin_programada = scheduled_at + datetime.timedelta(
                minutes=appointment.servicio.duracion_estimada_min
            )
            appointment.fecha_hora_propuesta = None
        elif data.fecha_hora_propuesta is not None:
            appointment.fecha_hora_propuesta = data.fecha_hora_propuesta
        appointment.veterinario_id = veterinarian.id
        appointment.estado = data.estado
        if data.nota_coordinacion is not None:
            appointment.nota_coordinacion = data.nota_coordinacion
        appointment.estado_actualizado_por = veterinarian.id
        try:
            self.db.add(
                Notificacion(
                    usuario_id=appointment.mascota.cliente_id,
                    cita_id=appointment.id,
                    tipo="cambio_cita",
                    titulo="Actualización de tu solicitud",
                    mensaje=f"La solicitud de {appointment.mascota.nombre} cambió a {appointment.estado.value}.",
                )
            )
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise AppointmentConflictError from exc
        return self._get_appointment_with_details(appointment.id)

    def register_arrival(self, veterinarian: Usuario, appointment_id: int) -> Cita:
        appointment = self._get_appointment_with_details(appointment_id, for_update=True)
        if appointment is None or appointment.veterinario_id != veterinarian.id:
            raise AppointmentNotFoundError
        if appointment.estado not in {EstadoCita.CONFIRMADA, EstadoCita.REPROGRAMADA}:
            raise CoordinationError("Solo se puede registrar la llegada de una cita confirmada")
        if appointment.fecha_hora_llegada is None:
            appointment.fecha_hora_llegada = datetime.datetime.now(datetime.timezone.utc)
            self.db.add(Notificacion(usuario_id=appointment.mascota.cliente_id, cita_id=appointment.id, tipo="llegada_registrada", titulo="Llegada registrada", mensaje=f"Registramos la llegada de {appointment.mascota.nombre}."))
            self.db.commit()
        return self._get_appointment_with_details(appointment.id)

    def mark_no_show(self, veterinarian: Usuario, appointment_id: int, reason: str) -> Cita:
        appointment = self._get_appointment_with_details(appointment_id, for_update=True)
        if appointment is None or appointment.veterinario_id != veterinarian.id:
            raise AppointmentNotFoundError
        if appointment.estado == EstadoCita.NO_ASISTIO:
            return appointment
        if appointment.estado not in ACTIVE_CONFIRMED_STATES or appointment.fecha_hora_llegada is not None:
            raise CoordinationError("Solo puedes marcar una cita confirmada sin llegada registrada")
        scheduled = appointment.fecha_hora_programada
        if scheduled.tzinfo is None:
            scheduled = scheduled.replace(tzinfo=datetime.timezone.utc)
        tolerance = datetime.timedelta(minutes=get_settings().appointment_tolerance_minutes)
        if datetime.datetime.now(datetime.timezone.utc) < scheduled + tolerance:
            raise CoordinationError("Todavía no ha transcurrido el tiempo de tolerancia")
        process = appointment.proceso_atencion
        if process and process.estado in {EstadoProcesoAtencion.EN_ATENCION, EstadoProcesoAtencion.CERRADA}:
            raise CoordinationError("La cita ya tiene una atención iniciada")
        appointment.estado = EstadoCita.NO_ASISTIO
        appointment.nota_coordinacion = reason
        appointment.estado_actualizado_por = veterinarian.id
        self.db.add(Notificacion(usuario_id=appointment.mascota.cliente_id, cita_id=appointment.id,
                                 tipo="cita_no_asistio", titulo="Inasistencia registrada",
                                 mensaje=f"El veterinario registró la inasistencia de {appointment.mascota.nombre}."))
        self.db.commit()
        return self._get_appointment_with_details(appointment.id)

    def expire_unattended_appointments(self) -> list[Cita]:
        now = datetime.datetime.now(datetime.timezone.utc)
        tolerance = datetime.timedelta(minutes=get_settings().appointment_tolerance_minutes)
        candidates = list(self.db.scalars(select(Cita).where(
            Cita.estado.in_({EstadoCita.CONFIRMADA, EstadoCita.REPROGRAMADA}),
            Cita.fecha_hora_programada <= now - tolerance,
            Cita.fecha_hora_llegada.is_(None),
            Cita.cancelacion_automatica_at.is_(None),
        ).options(
            selectinload(Cita.mascota).selectinload(Mascota.cliente).selectinload(Cliente.usuario),
            selectinload(Cita.servicio), selectinload(Cita.proceso_atencion),
        ).with_for_update(skip_locked=True)).all())
        expired: list[Cita] = []
        settings = get_settings()
        for appointment in candidates:
            process = appointment.proceso_atencion
            if process is not None and process.estado in {EstadoProcesoAtencion.EN_ATENCION, EstadoProcesoAtencion.CERRADA}:
                continue
            appointment.estado = EstadoCita.NO_ASISTIO
            appointment.nota_coordinacion = "Cancelada automáticamente por inasistencia."
            appointment.cancelacion_automatica_at = now
            self.db.add(Notificacion(usuario_id=appointment.mascota.cliente_id, cita_id=appointment.id, tipo="cita_no_asistio", titulo="Cita cancelada por inasistencia", mensaje=f"La cita de {appointment.mascota.nombre} fue cancelada por inasistencia."))
            if appointment.veterinario_id:
                self.db.add(Notificacion(usuario_id=appointment.veterinario_id, cita_id=appointment.id, tipo="cita_no_asistio", titulo="Cita cancelada por inasistencia", mensaje=f"No se registró la llegada de {appointment.mascota.nombre}."))
            scheduled_at = appointment.fecha_hora_programada.astimezone(CLINIC_TIMEZONE)
            message = f"Hola, {appointment.mascota.cliente.usuario.nombre}. Tu cita para {appointment.mascota.nombre}, programada para el {scheduled_at:%d/%m/%Y} a las {scheduled_at:%H:%M}, fue cancelada porque no registramos tu llegada dentro del tiempo de tolerancia. Si deseas reservar una nueva cita, puedes hacerlo aquí: {settings.booking_url}. La nueva cita quedará pendiente de confirmación del veterinario."
            self.db.flush()
            WhatsAppService(self.db).send_once(appointment, "cita_no_asistio", message, settings.whatsapp_template_no_show, [appointment.mascota.cliente.usuario.nombre, appointment.mascota.nombre, scheduled_at.strftime("%d/%m/%Y"), scheduled_at.strftime("%H:%M"), settings.booking_url])
            expired.append(appointment)
        if expired:
            self.db.commit()
        return expired

    def get_summary(self, veterinarian_id: int) -> dict[str, int]:
        now = datetime.datetime.now(datetime.timezone.utc)
        today = now.astimezone(CLINIC_TIMEZONE).date()
        day_start = datetime.datetime.combine(today, datetime.time.min, tzinfo=CLINIC_TIMEZONE)
        day_end = day_start + datetime.timedelta(days=1)
        active = self.get_veterinarian_appointments(veterinarian_id)
        owned_process = select(ProcesoAtencion.id).outerjoin(ProcesoAtencion.cita).outerjoin(
            ProcesoAtencion.proceso_medico
        ).where(
            or_(Cita.veterinario_id == veterinarian_id, ProcesoAtencionMedica.veterinario_id == veterinarian_id)
        )
        return {
            "pendientes": sum(item.estado == EstadoCita.PENDIENTE_CONTACTO for item in active),
            "confirmadas": sum(item.estado in {EstadoCita.CONFIRMADA, EstadoCita.REPROGRAMADA} for item in active),
            "atendidas": self.db.scalar(
                select(func.count(Cita.id)).where(
                    Cita.veterinario_id == veterinarian_id, Cita.estado == EstadoCita.ATENDIDA
                )
            ) or 0,
            "proximas": sum(
                item.estado in {EstadoCita.CONFIRMADA, EstadoCita.REPROGRAMADA}
                and item.fecha_hora_programada >= now
                for item in active
            ),
            "citas_hoy": self.db.scalar(select(func.count(Cita.id)).where(
                Cita.veterinario_id == veterinarian_id,
                Cita.fecha_hora_programada >= day_start,
                Cita.fecha_hora_programada < day_end,
                Cita.estado.not_in({EstadoCita.CANCELADA, EstadoCita.NO_ASISTIO}),
            )) or 0,
            "pacientes_espera": sum(item.estado in {
                EstadoCita.CONFIRMADA, EstadoCita.REPROGRAMADA
            } and item.fecha_hora_programada <= now for item in active),
            "atenciones_en_curso": self.db.scalar(select(func.count(ProcesoAtencion.id)).where(
                ProcesoAtencion.estado == EstadoProcesoAtencion.EN_ATENCION,
                ProcesoAtencion.id.in_(owned_process),
            )) or 0,
            "resultados_pendientes": self.db.scalar(select(func.count(OrdenExamen.id)).where(
                OrdenExamen.estado == EstadoOrdenExamen.RESULTADO_DISPONIBLE,
                OrdenExamen.proceso_id.in_(owned_process),
            )) or 0,
            "seguimientos_pendientes": self.db.scalar(select(func.count(ProcesoAtencion.id)).where(
                ProcesoAtencion.proxima_fecha_control >= today,
                ProcesoAtencion.id.in_(owned_process),
            )) or 0,
            "hospitalizados": self.db.scalar(select(func.count(ProcesoAtencion.id)).join(
                ProcesoAtencion.cita
            ).join(Cita.servicio).where(
                ProcesoAtencion.estado == EstadoProcesoAtencion.EN_ATENCION,
                Cita.veterinario_id == veterinarian_id,
                func.lower(Servicio.nombre).like("%hospital%"),
            )) or 0,
        }

    def get_schedules(self, veterinarian_id: int) -> list[HorarioVeterinario]:
        return list(self.db.scalars(
            select(HorarioVeterinario)
            .where(HorarioVeterinario.veterinario_id == veterinarian_id)
            .order_by(HorarioVeterinario.dia_semana, HorarioVeterinario.hora_inicio)
        ).all())

    def create_schedule(self, veterinarian_id: int, data: ScheduleUpdate) -> HorarioVeterinario:
        from app.services.operation_utils import branch_id
        self._ensure_schedule_not_overlapping(veterinarian_id, data)
        schedule = HorarioVeterinario(veterinario_id=veterinarian_id, sucursal_id=branch_id(self.db), **data.model_dump())
        self.db.add(schedule)
        self.db.commit()
        self.db.refresh(schedule)
        return schedule

    def update_schedule(self, veterinarian_id: int, schedule_id: int, data: ScheduleUpdate) -> HorarioVeterinario:
        schedule = self.db.scalar(select(HorarioVeterinario).where(
            HorarioVeterinario.id == schedule_id,
            HorarioVeterinario.veterinario_id == veterinarian_id,
        ))
        if schedule is None:
            raise ScheduleBlockNotFoundError
        self._ensure_schedule_not_overlapping(veterinarian_id, data, schedule_id)
        for key, value in data.model_dump().items():
            setattr(schedule, key, value)
        self.db.commit()
        self.db.refresh(schedule)
        return schedule

    def _ensure_schedule_not_overlapping(
        self,
        veterinarian_id: int,
        data: ScheduleUpdate,
        excluded_schedule_id: int | None = None,
    ) -> None:
        if not data.activo:
            return
        statement = select(HorarioVeterinario).where(
            HorarioVeterinario.veterinario_id == veterinarian_id,
            HorarioVeterinario.dia_semana == data.dia_semana,
            HorarioVeterinario.activo,
            HorarioVeterinario.hora_inicio < data.hora_fin,
            HorarioVeterinario.hora_fin > data.hora_inicio,
        )
        if excluded_schedule_id is not None:
            statement = statement.where(HorarioVeterinario.id != excluded_schedule_id)
        if self.db.scalar(statement) is not None:
            raise InvalidScheduleError("El horario se cruza con otro horario activo")

    def get_blocks(self, veterinarian_id: int) -> list[BloqueoHorario]:
        return list(self.db.scalars(select(BloqueoHorario).where(
            BloqueoHorario.veterinario_id == veterinarian_id
        ).order_by(BloqueoHorario.fecha_hora_inicio)).all())

    def create_block(self, veterinarian_id: int, data: ScheduleBlockCreate) -> BloqueoHorario:
        if data.fecha_hora_fin <= data.fecha_hora_inicio:
            raise InvalidScheduleError("El final del bloqueo debe ser posterior al inicio")
        block = BloqueoHorario(veterinario_id=veterinarian_id, **data.model_dump())
        self.db.add(block)
        self.db.commit()
        self.db.refresh(block)
        return block

    def delete_block(self, veterinarian_id: int, block_id: int) -> None:
        block = self.db.scalar(select(BloqueoHorario).where(
            BloqueoHorario.id == block_id,
            BloqueoHorario.veterinario_id == veterinarian_id,
        ))
        if block is None:
            raise ScheduleBlockNotFoundError
        self.db.delete(block)
        self.db.commit()

    def create_clinical_record(
        self, veterinarian: Usuario, appointment_id: int, data: ClinicalRecordCreate
    ) -> ProcesoAtencion:
        appointment = self._get_appointment_with_details(appointment_id)
        if appointment is None or appointment.veterinario_id != veterinarian.id:
            raise AppointmentNotFoundError
        if appointment.estado not in {EstadoCita.CONFIRMADA, EstadoCita.REPROGRAMADA}:
            raise CoordinationError("La atención solo puede registrarse en una cita confirmada")
        process = appointment.proceso_atencion
        if process is None:
            process_type = (
                TipoProcesoAtencion.MEDICA if appointment.servicio.medico else TipoProcesoAtencion.ESTETICA
            )
            process = ProcesoAtencion(
                cita_id=appointment.id,
                mascota_id=appointment.mascota_id,
                tipo=process_type,
                observaciones=data.observaciones,
                motivo_consulta=data.motivo_consulta,
                anamnesis=data.anamnesis,
                proxima_fecha_control=data.proxima_fecha_control,
            )
            self.db.add(process)
            self.db.flush()
        else:
            for field in ("observaciones", "motivo_consulta", "anamnesis", "proxima_fecha_control"):
                if field in data.model_fields_set:
                    setattr(process, field, getattr(data, field))
        if process.estado in {EstadoProcesoAtencion.CERRADA, EstadoProcesoAtencion.CANCELADA}:
            raise CoordinationError("La atención ya está finalizada y no puede modificarse")
        process.estado = data.estado
        if data.estado == EstadoProcesoAtencion.CERRADA:
            process.fecha_cierre = datetime.datetime.now(datetime.timezone.utc)
        if appointment.servicio.medico:
            medical = process.proceso_medico
            if medical is None:
                medical = ProcesoAtencionMedica(proceso_id=process.id, veterinario_id=veterinarian.id)
                self.db.add(medical)
            for field in ("diagnostico", "tratamiento"):
                if field in data.model_fields_set:
                    setattr(medical, field, getattr(data, field))
            if data.model_fields_set.intersection({
                "peso", "temperatura", "historial_alergias", "vacunas",
                "desparasitaciones", "medicamentos", "procedimientos", "examenes_resultados",
            }):
                record = medical.ficha_clinica
                if record is None:
                    record = FichaClinica(proceso_medico_id=process.id)
                    self.db.add(record)
                for field in (
                    "peso", "temperatura", "historial_alergias", "vacunas",
                    "desparasitaciones", "medicamentos", "procedimientos",
                    "examenes_resultados",
                ):
                    if field in data.model_fields_set:
                        setattr(record, field, getattr(data, field))
        else:
            aesthetic = process.proceso_estetica
            if aesthetic is None:
                aesthetic = ProcesoAtencionEstetica(proceso_id=process.id)
                self.db.add(aesthetic)
            if "observaciones" in data.model_fields_set or "procedimientos" in data.model_fields_set:
                aesthetic.notas_especiales_estilista = "\n".join(filter(None, [data.procedimientos, data.observaciones])) or None
        if data.estado == EstadoProcesoAtencion.CERRADA:
            appointment.estado = EstadoCita.ATENDIDA
            appointment.estado_actualizado_por = veterinarian.id
            process.fecha_fin = datetime.datetime.now(datetime.timezone.utc)
        else:
            process.fecha_fin = None
        self._sync_pet_background(appointment.mascota, data)
        if data.estado == EstadoProcesoAtencion.CERRADA:
            self._register_vaccine_from_record(process)
            self._create_billing_order(process, veterinarian)
        self.db.commit()
        return self.get_clinical_record_for_process(process.id)

    def start_clinical_record(self, veterinarian: Usuario, appointment_id: int) -> ProcesoAtencion:
        appointment = self._get_appointment_with_details(appointment_id)
        if appointment is None or appointment.veterinario_id != veterinarian.id:
            raise AppointmentNotFoundError
        if appointment.estado not in {EstadoCita.CONFIRMADA, EstadoCita.REPROGRAMADA}:
            raise CoordinationError("La atención solo puede iniciarse en una cita confirmada")
        if appointment.proceso_atencion is not None:
            return self.get_clinical_record_for_process(appointment.proceso_atencion.id)
        process = ProcesoAtencion(
            cita_id=appointment.id,
            mascota_id=appointment.mascota_id,
            tipo=TipoProcesoAtencion.MEDICA if appointment.servicio.medico else TipoProcesoAtencion.ESTETICA,
            estado=EstadoProcesoAtencion.EN_ATENCION,
        )
        self.db.add(process)
        self.db.flush()
        if appointment.servicio.medico:
            self.db.add(ProcesoAtencionMedica(proceso_id=process.id, veterinario_id=veterinarian.id))
        else:
            self.db.add(ProcesoAtencionEstetica(proceso_id=process.id))
        try:
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise AppointmentConflictError from exc
        return self.get_clinical_record_for_process(process.id)

    def create_initial_clinical_record(
        self, veterinarian: Usuario, pet_id: int, data: ClinicalRecordCreate
    ) -> ProcesoAtencion:
        pet = self.db.get(Mascota, pet_id)
        if pet is None or not self.db.scalar(select(Cita.id).where(
            Cita.mascota_id == pet_id, Cita.veterinario_id == veterinarian.id
        ).limit(1)):
            raise AppointmentNotFoundError
        existing = self.db.scalar(
            select(ProcesoAtencion).join(ProcesoAtencion.proceso_medico).where(
                ProcesoAtencion.cita_id.is_(None),
                ProcesoAtencion.mascota_id == pet_id,
                ProcesoAtencionMedica.veterinario_id == veterinarian.id,
            )
        )
        if existing is not None:
            return existing
        process = ProcesoAtencion(
            cita_id=None,
            mascota_id=pet_id,
            tipo=TipoProcesoAtencion.MEDICA,
            observaciones=data.observaciones,
            motivo_consulta=data.motivo_consulta,
            anamnesis=data.anamnesis,
            proxima_fecha_control=data.proxima_fecha_control,
            fecha_fin=datetime.datetime.now(datetime.timezone.utc),
            estado=EstadoProcesoAtencion.CERRADA,
            fecha_cierre=datetime.datetime.now(datetime.timezone.utc),
        )
        self.db.add(process)
        self.db.flush()
        self._populate_medical_process(veterinarian, process, data)
        self._sync_pet_background(pet, data)
        self.db.commit()
        return self.get_clinical_record_for_process(process.id)

    @staticmethod
    def _sync_pet_background(pet: Mascota, data: ClinicalRecordCreate) -> None:
        if "peso" in data.model_fields_set and data.peso is not None:
            pet.peso_actual = data.peso
        # Un formulario de atención vacío no borra antecedentes del paciente.
        if data.historial_alergias and data.historial_alergias.strip():
            entries = list(dict.fromkeys(filter(None, [pet.alergias, data.historial_alergias.strip()])))
            if not pet.alergias or data.historial_alergias.strip() not in pet.alergias:
                pet.alergias = "\n".join(entries)

    def _populate_medical_process(
        self, veterinarian: Usuario, process: ProcesoAtencion, data: ClinicalRecordCreate
    ) -> None:
        medical = ProcesoAtencionMedica(proceso_id=process.id, veterinario_id=veterinarian.id)
        medical.diagnostico = data.diagnostico
        medical.tratamiento = data.tratamiento
        self.db.add(medical)
        if any(value is not None for value in (
            data.peso, data.temperatura, data.historial_alergias, data.vacunas,
            data.desparasitaciones, data.medicamentos, data.procedimientos,
            data.examenes_resultados,
        )):
            self.db.add(FichaClinica(
                proceso_medico_id=process.id,
                peso=data.peso,
                temperatura=data.temperatura,
                historial_alergias=data.historial_alergias,
                vacunas=data.vacunas,
                desparasitaciones=data.desparasitaciones,
                medicamentos=data.medicamentos,
                procedimientos=data.procedimientos,
                examenes_resultados=data.examenes_resultados,
            ))

    def get_clinical_record_for_process(self, process_id: int) -> ProcesoAtencion:
        return self.db.scalar(select(ProcesoAtencion).where(ProcesoAtencion.id == process_id).options(
            selectinload(ProcesoAtencion.cita).selectinload(Cita.servicio),
            selectinload(ProcesoAtencion.proceso_medico).selectinload(ProcesoAtencionMedica.ficha_clinica).selectinload(FichaClinica.examenes),
            selectinload(ProcesoAtencion.proceso_medico).selectinload(ProcesoAtencionMedica.veterinario).selectinload(Veterinario.usuario),
            selectinload(ProcesoAtencion.diagnosticos),
            selectinload(ProcesoAtencion.ordenes_examen),
            selectinload(ProcesoAtencion.receta).selectinload(Receta.detalles),
            selectinload(ProcesoAtencion.procedimientos_realizados),
            selectinload(ProcesoAtencion.aplicaciones_preventivas),
        ))

    def _owned_process(self, veterinarian_id: int, process_id: int) -> ProcesoAtencion | None:
        return self.db.scalar(
            select(ProcesoAtencion)
            .outerjoin(ProcesoAtencion.cita)
            .outerjoin(ProcesoAtencion.proceso_medico)
            .where(
                ProcesoAtencion.id == process_id,
                process_in_branch(self.db),
                or_(Cita.veterinario_id == veterinarian_id, ProcesoAtencionMedica.veterinario_id == veterinarian_id, ProcesoAtencion.id.in_(select(DerivacionClinica.proceso_id).where(DerivacionClinica.receptor_id == veterinarian_id, DerivacionClinica.estado == "aceptada"))),
            )
        )

    def update_attention_status(self, veterinarian: Usuario, process_id: int, data: AttentionStatusUpdate) -> ProcesoAtencion:
        process = self._owned_process(veterinarian.id, process_id)
        if process is None:
            raise AppointmentNotFoundError
        allowed = {
            EstadoProcesoAtencion.BORRADOR: {EstadoProcesoAtencion.EN_ATENCION, EstadoProcesoAtencion.CANCELADA},
            EstadoProcesoAtencion.EN_ATENCION: {EstadoProcesoAtencion.CERRADA, EstadoProcesoAtencion.CANCELADA},
            EstadoProcesoAtencion.CERRADA: set(),
            EstadoProcesoAtencion.CANCELADA: set(),
        }
        if data.estado not in allowed[process.estado]:
            raise CoordinationError("La transición de estado de la atención no está permitida")
        process.estado = data.estado
        if data.estado == EstadoProcesoAtencion.CERRADA:
            process.fecha_cierre = datetime.datetime.now(datetime.timezone.utc)
            process.fecha_fin = process.fecha_cierre
            if process.cita is not None:
                process.cita.estado = EstadoCita.ATENDIDA
                process.cita.estado_actualizado_por = veterinarian.id
            self._register_vaccine_from_record(process)
            self._create_billing_order(process, veterinarian)
        self.db.commit()
        return process

    def update_clinical_results(self, veterinarian: Usuario, process_id: int, result: str) -> ProcesoAtencion:
        process = self.get_clinical_record_for_process(process_id)
        if process is None or self._owned_process(veterinarian.id, process_id) is None:
            raise AppointmentNotFoundError
        if process.proceso_medico is None:
            raise AppointmentNotFoundError
        ficha = process.proceso_medico.ficha_clinica
        if ficha is None:
            ficha = FichaClinica(proceso_medico_id=process.id)
            self.db.add(ficha)
        previous = (ficha.examenes_resultados or "").strip()
        ficha.examenes_resultados = f"{previous}\n{result.strip()}".strip() if previous else result.strip()
        from app.services.automation_service import notify_result
        from app.services.access_service import digest
        notify_result(self.db, process, f"laboratorio:resultado:{process.id}:{digest(ficha.examenes_resultados)}")
        self.db.commit()
        return self.get_clinical_record_for_process(process_id)

    def add_diagnosis(self, veterinarian: Usuario, process_id: int, data: DiagnosisCreate) -> DiagnosticoAtencion:
        if self._owned_process(veterinarian.id, process_id) is None:
            raise AppointmentNotFoundError
        item = DiagnosticoAtencion(proceso_id=process_id, **data.model_dump())
        self.db.add(item)
        self.db.commit()
        self.db.refresh(item)
        return item

    def add_exam_order(self, veterinarian: Usuario, process_id: int, data: ExamOrderCreate) -> OrdenExamen:
        if self._owned_process(veterinarian.id, process_id) is None:
            raise AppointmentNotFoundError
        item = OrdenExamen(proceso_id=process_id, veterinario_id=veterinarian.id, **data.model_dump())
        self.db.add(item)
        self.db.commit()
        self.db.refresh(item)
        return item

    def get_exam_orders(self, veterinarian: Usuario, process_id: int) -> list[OrdenExamen]:
        if self._owned_process(veterinarian.id, process_id) is None:
            raise AppointmentNotFoundError
        return list(self.db.scalars(select(OrdenExamen).where(
            OrdenExamen.proceso_id == process_id
        ).order_by(OrdenExamen.fecha_solicitud.desc())).all())

    def update_exam_order(self, veterinarian: Usuario, order_id: int, data: ExamOrderUpdate) -> OrdenExamen:
        item = self.db.scalar(select(OrdenExamen).where(OrdenExamen.id == order_id))
        if item is None or self._owned_process(veterinarian.id, item.proceso_id) is None:
            raise AppointmentNotFoundError
        allowed = {
            EstadoOrdenExamen.SOLICITADO: {EstadoOrdenExamen.EN_PROCESO, EstadoOrdenExamen.CANCELADO},
            EstadoOrdenExamen.EN_PROCESO: {EstadoOrdenExamen.RESULTADO_DISPONIBLE, EstadoOrdenExamen.CANCELADO},
            EstadoOrdenExamen.RESULTADO_DISPONIBLE: {EstadoOrdenExamen.REVISADO, EstadoOrdenExamen.CANCELADO},
            EstadoOrdenExamen.REVISADO: set(),
            EstadoOrdenExamen.CANCELADO: set(),
        }
        if data.estado not in allowed[item.estado]:
            raise CoordinationError("La transición de estado de la orden no está permitida")
        if data.estado == EstadoOrdenExamen.RESULTADO_DISPONIBLE and not data.resultado:
            raise CoordinationError("El resultado es obligatorio al marcarlo disponible")
        if data.estado == EstadoOrdenExamen.REVISADO and not data.resultado:
            raise CoordinationError("El resultado es obligatorio al revisar la orden")
        if data.estado == EstadoOrdenExamen.REVISADO:
            item.revisado_por = veterinarian.id
            item.revisado_en = datetime.datetime.now(datetime.timezone.utc)
        item.estado = data.estado
        item.resultado = data.resultado
        item.interpretacion = data.interpretacion
        if data.estado == EstadoOrdenExamen.RESULTADO_DISPONIBLE:
            from app.services.automation_service import notify_result
            notify_result(self.db, self.db.get(ProcesoAtencion, item.proceso_id), f"laboratorio:orden:{item.id}")
        self.db.commit()
        self.db.refresh(item)
        return item

    def save_prescription(self, veterinarian: Usuario, process_id: int, data: PrescriptionCreate) -> Receta:
        process = self._owned_process(veterinarian.id, process_id)
        if process is None:
            raise AppointmentNotFoundError
        from fastapi import HTTPException
        if process.estado in {EstadoProcesoAtencion.CERRADA, EstadoProcesoAtencion.CANCELADA}:
            raise HTTPException(409, "La atención está finalizada; su receta y orden de cobro ya no se pueden modificar")
        from app.models.clinic import Producto
        from app.services.operation_utils import branch_id
        for detail in data.detalles:
            if detail.producto_id:
                product = self.db.get(Producto, detail.producto_id)
                if not product or not product.activo or product.sucursal_id != branch_id(self.db) or (not product.fraccionable and detail.cantidad_producto != detail.cantidad_producto.to_integral_value()):
                    raise HTTPException(422, "El producto de la receta no está disponible o su cantidad no es válida")
        recipe = self.db.scalar(select(Receta).where(Receta.proceso_id == process_id))
        if recipe is None:
            recipe = Receta(proceso_id=process_id, veterinario_id=veterinarian.id, indicaciones_generales=data.indicaciones_generales)
            self.db.add(recipe)
            self.db.flush()
        else:
            recipe.indicaciones_generales = data.indicaciones_generales
            recipe.veterinario_id = veterinarian.id
            recipe.detalles.clear()
        recipe.detalles = [DetalleReceta(**detail.model_dump()) for detail in data.detalles]
        self.db.commit()
        self.db.refresh(recipe)
        return recipe

    def add_procedure(self, veterinarian: Usuario, process_id: int, data: ProcedureCreate) -> ProcedimientoRealizado:
        if self._owned_process(veterinarian.id, process_id) is None:
            raise AppointmentNotFoundError
        values = data.model_dump()
        values["fecha_realizacion"] = values["fecha_realizacion"] or datetime.datetime.now(datetime.timezone.utc)
        item = ProcedimientoRealizado(proceso_id=process_id, veterinario_id=veterinarian.id, **values)
        self.db.add(item)
        self.db.commit()
        self.db.refresh(item)
        return item

    def _register_vaccine_from_record(self, process: ProcesoAtencion) -> AplicacionPreventiva | None:
        # La ficha y la aplicación se guardan en la misma transacción al cerrar.
        # No se interpreta el texto libre como lote, dosis o laboratorio.
        self.db.flush()
        medical = self.db.get(ProcesoAtencionMedica, process.id)
        record = self.db.scalar(select(FichaClinica).where(FichaClinica.proceso_medico_id == process.id))
        if medical is None or record is None or not (record.vacunas or "").strip():
            return None
        existing = self.db.scalar(select(AplicacionPreventiva).where(
            AplicacionPreventiva.proceso_id == process.id,
            AplicacionPreventiva.tipo == TipoAplicacionPreventiva.VACUNA,
        ))
        if existing is not None:
            return existing
        vaccine = record.vacunas.strip()
        item = AplicacionPreventiva(
            proceso_id=process.id,
            veterinario_id=medical.veterinario_id,
            tipo=TipoAplicacionPreventiva.VACUNA,
            producto=vaccine[:150],
            fecha_aplicacion=aware(process.fecha_inicio).astimezone(CLINIC_TIMEZONE).date(),
            proxima_fecha=process.proxima_fecha_control,
            observaciones="\n".join(filter(None, [vaccine, process.observaciones])),
        )
        self.db.add(item)
        return item

    def register_record_vaccine(self, veterinarian: Usuario, process_id: int) -> AplicacionPreventiva:
        process = self._owned_process(veterinarian.id, process_id)
        if process is None:
            raise AppointmentNotFoundError
        # Serializa reintentos de recuperación para no duplicar la aplicación.
        self.db.refresh(process, with_for_update=True)
        if process.estado != EstadoProcesoAtencion.CERRADA:
            raise CoordinationError("Guarda y cierra la atención antes de registrar la vacuna de la ficha")
        item = self._register_vaccine_from_record(process)
        if item is None:
            raise CoordinationError("La ficha clínica no contiene una vacuna para registrar")
        self.db.commit()
        self.db.refresh(item)
        return item

    def update_preventive_next_date(self, veterinarian: Usuario, process_id: int, application_id: int, data: PreventiveNextDateUpdate) -> AplicacionPreventiva:
        process = self._owned_process(veterinarian.id, process_id)
        if process is None:
            raise AppointmentNotFoundError
        if process.estado == EstadoProcesoAtencion.CANCELADA:
            raise CoordinationError("No puedes modificar una aplicación de una atención cancelada")
        item = self.db.scalar(select(AplicacionPreventiva).where(
            AplicacionPreventiva.id == application_id,
            AplicacionPreventiva.proceso_id == process_id,
        ).with_for_update())
        if item is None:
            raise AppointmentNotFoundError
        date = data.proxima_fecha
        if date is not None and (date < datetime.datetime.now(CLINIC_TIMEZONE).date() or date < item.fecha_aplicacion):
            raise CoordinationError("La próxima fecha no puede ser anterior a hoy ni a la aplicación")
        if item.proxima_fecha != date:
            item.proxima_fecha = date
            if item.tipo == TipoAplicacionPreventiva.VACUNA:
                from app.models.operations import MensajeSalida
                from app.services.notice_validity_service import VACCINE_DATE_CHANGED, cancel
                pending = self.db.scalars(select(MensajeSalida).where(
                    MensajeSalida.canal == "whatsapp", MensajeSalida.evento == "vacuna",
                    MensajeSalida.entidad_id == item.id,
                    MensajeSalida.estado.in_(["pendiente", "pendiente_manual", "pendiente_configuracion", "error"]),
                ).with_for_update()).all()
                for message in pending:
                    cancel(message, VACCINE_DATE_CHANGED)
        self.db.commit()
        self.db.refresh(item)
        return item

    def add_preventive(self, veterinarian: Usuario, process_id: int, data: PreventiveApplicationCreate) -> AplicacionPreventiva:
        if self._owned_process(veterinarian.id, process_id) is None:
            raise AppointmentNotFoundError
        values = data.model_dump()
        values["fecha_aplicacion"] = values["fecha_aplicacion"] or datetime.date.today()
        item = AplicacionPreventiva(proceso_id=process_id, veterinario_id=veterinarian.id, **values)
        self.db.add(item)
        self.db.commit()
        self.db.refresh(item)
        return item

    def get_pet_history(self, pet_id: int, *, client_id: int | None = None, veterinarian_id: int | None = None) -> list[ProcesoAtencion]:
        statement = select(ProcesoAtencion).where(ProcesoAtencion.mascota_id == pet_id)
        if client_id is not None:
            statement = statement.join(ProcesoAtencion.mascota).where(Mascota.cliente_id == client_id)
        if veterinarian_id is not None:
            statement = statement.outerjoin(ProcesoAtencion.cita).outerjoin(
                ProcesoAtencion.proceso_medico
            ).where(
                or_(
                    Cita.veterinario_id == veterinarian_id,
                    ProcesoAtencionMedica.veterinario_id == veterinarian_id,
                    ProcesoAtencion.id.in_(select(DerivacionClinica.proceso_id).where(DerivacionClinica.receptor_id == veterinarian_id, DerivacionClinica.estado == "aceptada")),
                )
            )
            statement = statement.where(process_in_branch(self.db))
        return list(self.db.scalars(statement.options(
            selectinload(ProcesoAtencion.cita).selectinload(Cita.servicio),
            selectinload(ProcesoAtencion.proceso_medico).selectinload(ProcesoAtencionMedica.ficha_clinica),
            selectinload(ProcesoAtencion.proceso_medico).selectinload(ProcesoAtencionMedica.veterinario).selectinload(Veterinario.usuario),
            selectinload(ProcesoAtencion.diagnosticos),
            selectinload(ProcesoAtencion.ordenes_examen),
            selectinload(ProcesoAtencion.receta).selectinload(Receta.detalles),
            selectinload(ProcesoAtencion.procedimientos_realizados),
            selectinload(ProcesoAtencion.aplicaciones_preventivas),
        ).order_by(ProcesoAtencion.fecha_inicio.desc())).all())

    def get_veterinarian_clinical_records(self, veterinarian_id: int | None) -> list[ProcesoAtencion]:
        statement = (
            select(ProcesoAtencion)
            .outerjoin(ProcesoAtencion.cita)
            .outerjoin(ProcesoAtencion.proceso_medico)
            .options(
                selectinload(ProcesoAtencion.mascota).selectinload(Mascota.cliente).selectinload(Cliente.usuario),
                selectinload(ProcesoAtencion.cita).selectinload(Cita.servicio),
                selectinload(ProcesoAtencion.proceso_medico).selectinload(ProcesoAtencionMedica.ficha_clinica).selectinload(FichaClinica.examenes),
                selectinload(ProcesoAtencion.proceso_medico).selectinload(ProcesoAtencionMedica.veterinario).selectinload(Veterinario.usuario),
                selectinload(ProcesoAtencion.proceso_estetica),
                selectinload(ProcesoAtencion.cita).selectinload(Cita.veterinario).selectinload(Veterinario.usuario),
                selectinload(ProcesoAtencion.diagnosticos),
                selectinload(ProcesoAtencion.ordenes_examen),
                selectinload(ProcesoAtencion.receta).selectinload(Receta.detalles),
                selectinload(ProcesoAtencion.procedimientos_realizados),
                selectinload(ProcesoAtencion.aplicaciones_preventivas),
            )
            .order_by(ProcesoAtencion.fecha_inicio.desc(), ProcesoAtencion.id.desc())
        )
        if veterinarian_id is not None:
            statement = statement.where(process_in_branch(self.db), or_(Cita.veterinario_id == veterinarian_id, ProcesoAtencionMedica.veterinario_id == veterinarian_id, ProcesoAtencion.id.in_(select(DerivacionClinica.proceso_id).where(DerivacionClinica.receptor_id == veterinarian_id, DerivacionClinica.estado == "aceptada"))))
        return list(self.db.scalars(statement).all())

    def get_notifications(self, user_id: int) -> list[Notificacion]:
        return list(self.db.scalars(select(Notificacion).where(
            Notificacion.usuario_id == user_id
        ).order_by(Notificacion.fecha_creacion.desc()).limit(50)).all())

    def mark_notification_read(self, user_id: int, notification_id: int) -> Notificacion | None:
        notification = self.db.scalar(select(Notificacion).where(
            Notificacion.id == notification_id,
            Notificacion.usuario_id == user_id,
        ))
        if notification is None:
            return None
        notification.leida = True
        self.db.commit()
        self.db.refresh(notification)
        return notification

    def _confirm_without_overlap(self, appointment: Cita, veterinarian_id: int, scheduled_at: datetime.datetime) -> None:
        scheduled_at = aware(scheduled_at)
        self._validate_schedule(scheduled_at, appointment.servicio.duracion_estimada_min)
        if not self._has_schedule(veterinarian_id, scheduled_at, appointment.servicio.duracion_estimada_min):
            raise InvalidScheduleError("El veterinario no tiene disponibilidad en ese horario")
        if self._has_block(veterinarian_id, scheduled_at, scheduled_at + datetime.timedelta(minutes=appointment.servicio.duracion_estimada_min)):
            raise InvalidScheduleError("El veterinario no está disponible en ese horario")
        if self.db.get_bind().dialect.name == "postgresql":
            self.db.execute(text("SELECT pg_advisory_xact_lock(735291)"))
        if self._has_conflict(veterinarian_id, scheduled_at, appointment.servicio, appointment.id):
            raise AppointmentConflictError

    def _has_conflict(
        self,
        veterinarian_id: int,
        start: datetime.datetime,
        service: Servicio,
        excluded_appointment_id: int | None = None,
    ) -> bool:
        start = start.astimezone(datetime.timezone.utc)
        end = start + datetime.timedelta(minutes=service.duracion_estimada_min)
        statement = select(Cita.id).where(
            Cita.veterinario_id == veterinarian_id, Cita.estado.in_(ACTIVE_BOOKING_STATES),
            Cita.fecha_hora_programada < end, Cita.fecha_hora_fin_programada > start,
        )
        if excluded_appointment_id is not None:
            statement = statement.where(Cita.id != excluded_appointment_id)
        return self.db.scalar(statement.limit(1)) is not None

    def _has_block(self, veterinarian_id: int, start: datetime.datetime, end: datetime.datetime) -> bool:
        start, end = start.astimezone(datetime.timezone.utc), end.astimezone(datetime.timezone.utc)
        return self.db.scalar(select(BloqueoHorario.id).where(
            BloqueoHorario.veterinario_id == veterinarian_id,
            BloqueoHorario.fecha_hora_inicio < end,
            BloqueoHorario.fecha_hora_fin > start,
        ).limit(1)) is not None

    def _has_schedule_for_any_veterinarian(self, start: datetime.datetime, duration_min: int) -> bool:
        weekday = start.astimezone(CLINIC_TIMEZONE).weekday()
        schedules = self.db.execute(
            select(HorarioVeterinario.id, HorarioVeterinario.veterinario_id).where(
                HorarioVeterinario.dia_semana == weekday,
                HorarioVeterinario.activo,
                HorarioVeterinario.veterinario.has(Veterinario.usuario.has(Usuario.activo)),
                HorarioVeterinario.hora_inicio <= start.astimezone(CLINIC_TIMEZONE).time(),
                HorarioVeterinario.hora_fin >= (
                    start.astimezone(CLINIC_TIMEZONE) + datetime.timedelta(minutes=duration_min)
                ).time(),
            )
        ).all()
        end = start + datetime.timedelta(minutes=duration_min)
        return any(not self._has_block(veterinarian_id, start, end) for _, veterinarian_id in schedules)

    def _has_schedule(self, veterinarian_id: int, start: datetime.datetime, duration_min: int) -> bool:
        local_start = start.astimezone(CLINIC_TIMEZONE)
        local_end = local_start + datetime.timedelta(minutes=duration_min)
        has_schedule = self.db.scalar(
            select(HorarioVeterinario.id).where(
                HorarioVeterinario.veterinario_id == veterinarian_id,
                HorarioVeterinario.veterinario.has(Veterinario.usuario.has(Usuario.activo)),
                HorarioVeterinario.dia_semana == local_start.weekday(),
                HorarioVeterinario.activo,
                HorarioVeterinario.hora_inicio <= local_start.time(),
                HorarioVeterinario.hora_fin >= local_end.time(),
            ).limit(1)
        ) is not None
        return has_schedule and not self._has_block(
            veterinarian_id,
            start,
            start + datetime.timedelta(minutes=duration_min),
        )

    def _get_owned_appointment(
        self, client_id: int, appointment_id: int, *, for_update: bool = False
    ) -> Cita | None:
        statement = select(Cita).join(Cita.mascota).where(
            Cita.id == appointment_id, Mascota.cliente_id == client_id
        )
        if for_update:
            statement = statement.with_for_update()
        return self.db.scalar(statement)

    def _get_appointment_with_details(
        self, appointment_id: int, *, for_update: bool = False
    ) -> Cita | None:
        statement = (
            select(Cita)
            .where(Cita.id == appointment_id)
            .options(
                selectinload(Cita.mascota),
                selectinload(Cita.servicio),
                selectinload(Cita.proceso_atencion),
                selectinload(Cita.mascota).selectinload(Mascota.cliente).selectinload(Cliente.usuario),
            )
        )
        if for_update:
            statement = statement.with_for_update()
        return self.db.scalars(statement).one_or_none()

    def _create_billing_order(self, process, veterinarian):
        from app.services.billing_service import BillingService
        try:
            self.db.flush()
            self.db.expire(process, ["receta", "proceso_medico"])
            has_products = process.receta and any(item.producto_id and item.cantidad_producto for item in process.receta.detalles)
            if process.cita and (process.cita.servicio.precio_referencial > 0 or has_products):
                BillingService(self.db).from_attention(veterinarian, process)
        except Exception:
            # Un rechazo de facturación no debe conservar un cierre a medias.
            self.db.rollback()
            raise

    def _validate_schedule(self, scheduled_at: datetime.datetime, duration_min: int) -> None:
        now = datetime.datetime.now(datetime.timezone.utc)
        if scheduled_at.astimezone(datetime.timezone.utc) <= now:
            raise InvalidScheduleError("La cita debe programarse en el futuro")
        if not self._within_booking_hours(scheduled_at, duration_min):
            raise InvalidScheduleError("La franja está fuera del horario de la clínica o corresponde a un cierre/excepción")

    def _within_booking_hours(self, start: datetime.datetime, duration_min: int) -> bool:
        return PolicyService(self.db).within_hours(start, duration_min)
