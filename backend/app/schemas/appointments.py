import datetime
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator, model_validator

from app.models.clinic import (
    EstadoCita, EstadoOrdenExamen, EstadoProcesoAtencion, PrioridadExamen,
    TipoAplicacionPreventiva,
)

ClinicalExamType = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


class PetCreate(BaseModel):
    nombre: str = Field(min_length=1, max_length=100)
    especie: str = Field(min_length=2, max_length=80)
    raza: str | None = Field(default=None, max_length=100)
    sexo: str | None = Field(default=None, max_length=20)
    fecha_nacimiento: datetime.date | None = None
    peso_actual: Decimal | None = Field(default=None, ge=0, max_digits=7, decimal_places=2)
    caracteristicas: str | None = Field(default=None, max_length=2000)
    alergias: str | None = Field(default=None, max_length=5000)
    condiciones_especiales: str | None = Field(default=None, max_length=5000)

    @field_validator("fecha_nacimiento")
    @classmethod
    def birth_not_in_future(cls, value):
        if value is not None and value > datetime.date.today():
            raise ValueError("La fecha de nacimiento no puede ser futura")
        return value

    @field_validator("nombre", "especie", "raza", mode="before")
    @classmethod
    def normalize_text(cls, value: str | None) -> str | None:
        normalized = " ".join(value.split()) if value is not None else None
        return normalized or None

    @field_validator("fecha_nacimiento", "peso_actual", mode="before")
    @classmethod
    def empty_optional_values(cls, value):
        return None if value == "" else value


class PetUpdate(PetCreate):
    nombre: str | None = Field(default=None, min_length=1, max_length=100)
    especie: str | None = Field(default=None, min_length=2, max_length=80)

    @model_validator(mode="after")
    def required_identification(self):
        if any(field in self.model_fields_set and getattr(self, field) is None for field in ("nombre", "especie")):
            raise ValueError("Nombre y especie no pueden quedar vacíos")
        return self


class NoShowUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    motivo: str = Field(min_length=3, max_length=500)


class VeterinarianWalkInCreate(BaseModel):
    mascota_id: int
    servicio_id: int
    motivo: str | None = Field(default=None, max_length=500)
    es_urgente: bool = False


class PetRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nombre: str
    especie: str
    raza: str | None
    sexo: str | None
    fecha_nacimiento: datetime.date | None
    peso_actual: Decimal | None
    caracteristicas: str | None
    alergias: str | None = None
    condiciones_especiales: str | None = None
    foto_url: str | None = None


class ServiceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    codigo: str
    nombre: str
    descripcion: str | None
    precio_referencial: Decimal
    duracion_estimada_min: int


class VeterinarianPetRead(PetRead):
    cliente_id: int
    cliente_nombre: str
    cliente_correo: str
    telefono_contacto: str | None
    direccion: str | None
    citas: int
    atenciones: int
    ultima_atencion: datetime.datetime | None


class AppointmentCreate(BaseModel):
    mascota_id: int
    servicio_id: int
    veterinario_id: int
    fecha_hora_programada: datetime.datetime
    motivo: str | None = Field(default=None, max_length=500)
    es_urgente: bool = False
    telefono_contacto: str | None = Field(default=None, max_length=30)
    preferencia_contacto: str | None = Field(default=None, max_length=20)

    @field_validator("fecha_hora_programada")
    @classmethod
    def require_timezone(cls, value: datetime.datetime) -> datetime.datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("La fecha debe incluir zona horaria")
        return value

    @field_validator("motivo")
    @classmethod
    def normalize_reason(cls, value: str | None) -> str | None:
        normalized = " ".join(value.split()) if value is not None else None
        return normalized or None


class AppointmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    fecha_hora_programada: datetime.datetime
    estado: EstadoCita
    es_urgente: bool
    motivo: str | None
    fecha_creacion: datetime.datetime
    fecha_actualizacion: datetime.datetime
    fecha_hora_llegada: datetime.datetime | None
    asistencia_confirmada_en: datetime.datetime | None = None
    cancelacion_automatica_at: datetime.datetime | None
    fecha_hora_propuesta: datetime.datetime | None
    telefono_contacto: str | None
    preferencia_contacto: str | None
    nota_coordinacion: str | None
    veterinario_id: int | None
    mascota: PetRead
    servicio: ServiceRead


class AvailabilitySlot(BaseModel):
    fecha_hora: datetime.datetime
    veterinario_id: int
    veterinario_nombre: str


class VeterinarianAppointmentRead(AppointmentRead):
    tolerancia_minutos: int = 15
    cliente_id: int
    cliente_nombre: str
    cliente_correo: str


class AppointmentCoordinationUpdate(BaseModel):
    estado: EstadoCita
    fecha_hora_propuesta: datetime.datetime | None = None
    nota_coordinacion: str | None = Field(default=None, max_length=500)

    @field_validator("estado")
    @classmethod
    def require_veterinarian_state(cls, value: EstadoCita) -> EstadoCita:
        allowed = {
            EstadoCita.CONTACTANDO_CLIENTE,
            EstadoCita.ESPERANDO_RESPUESTA,
            EstadoCita.REQUIERE_OTRO_HORARIO,
            EstadoCita.CONFIRMADA,
            EstadoCita.CANCELADA,
            EstadoCita.CLIENTE_NO_RESPONDIO,
            EstadoCita.ATENDIDA,
        }
        if value not in allowed:
            raise ValueError("Estado no permitido para coordinación veterinaria")
        return value

    @field_validator("fecha_hora_propuesta")
    @classmethod
    def proposed_time_requires_timezone(
        cls, value: datetime.datetime | None
    ) -> datetime.datetime | None:
        if value is not None and (value.tzinfo is None or value.utcoffset() is None):
            raise ValueError("La fecha propuesta debe incluir zona horaria")
        return value


class AppointmentSummary(BaseModel):
    pendientes: int = 0
    confirmadas: int = 0
    atendidas: int = 0
    proximas: int = 0
    citas_hoy: int = 0
    pacientes_espera: int = 0
    atenciones_en_curso: int = 0
    resultados_pendientes: int = 0
    seguimientos_pendientes: int = 0
    hospitalizados: int = 0


class ScheduleRead(BaseModel):
    id: int
    dia_semana: int
    hora_inicio: datetime.time
    hora_fin: datetime.time
    activo: bool

    model_config = ConfigDict(from_attributes=True)


class ScheduleUpdate(BaseModel):
    dia_semana: int = Field(ge=0, le=5)
    hora_inicio: datetime.time
    hora_fin: datetime.time
    activo: bool = True

    @field_validator("hora_fin")
    @classmethod
    def end_after_start(cls, value: datetime.time, info):
        start = info.data.get("hora_inicio")
        if start is not None and value <= start:
            raise ValueError("La hora final debe ser posterior a la hora inicial")
        return value


class ScheduleBlockCreate(BaseModel):
    fecha_hora_inicio: datetime.datetime
    fecha_hora_fin: datetime.datetime
    motivo: str = Field(min_length=2, max_length=255)

    @field_validator("fecha_hora_inicio", "fecha_hora_fin")
    @classmethod
    def require_timezone(cls, value: datetime.datetime) -> datetime.datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("La fecha debe incluir zona horaria")
        return value


class ScheduleBlockRead(ScheduleBlockCreate):
    id: int

    model_config = ConfigDict(from_attributes=True)


class ClinicalRecordCreate(BaseModel):
    estado: EstadoProcesoAtencion = EstadoProcesoAtencion.CERRADA
    motivo_consulta: str | None = Field(default=None, max_length=5000)
    anamnesis: str | None = Field(default=None, max_length=5000)
    observaciones: str | None = Field(default=None, max_length=5000)
    diagnostico: str | None = Field(default=None, max_length=5000)
    tratamiento: str | None = Field(default=None, max_length=5000)
    peso: Decimal | None = Field(default=None, ge=0, max_digits=7, decimal_places=2)
    temperatura: Decimal | None = Field(default=None, gt=0, max_digits=5, decimal_places=2)
    historial_alergias: str | None = Field(default=None, max_length=5000)
    vacunas: str | None = Field(default=None, max_length=5000)
    desparasitaciones: str | None = Field(default=None, max_length=5000)
    medicamentos: str | None = Field(default=None, max_length=5000)
    procedimientos: str | None = Field(default=None, max_length=5000)
    examenes_resultados: str | None = Field(default=None, max_length=5000)
    proxima_fecha_control: datetime.date | None = None


class ClinicalResultsUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    examenes_resultados: str = Field(min_length=1, max_length=5000)


class ClinicalAttachmentRead(BaseModel):
    id: int
    tipo_examen: str
    archivo_ruta: str
    fecha_estudio: datetime.date


class ClinicalRecordRead(BaseModel):
    id: int
    cita_id: int | None
    mascota_id: int
    tipo: str
    fecha_inicio: datetime.datetime
    fecha_fin: datetime.datetime | None
    estado: str
    fecha_cierre: datetime.datetime | None
    observaciones: str | None
    motivo_consulta: str | None
    anamnesis: str | None
    diagnostico: str | None
    tratamiento: str | None
    peso: Decimal | None
    temperatura: Decimal | None
    historial_alergias: str | None
    vacunas: str | None
    desparasitaciones: str | None
    medicamentos: str | None
    procedimientos: str | None
    examenes_resultados: str | None
    proxima_fecha_control: datetime.date | None
    veterinario_id: int
    veterinario_nombre: str
    servicio_nombre: str
    archivos: list[ClinicalAttachmentRead] = Field(default_factory=list)
    diagnosticos: list[dict[str, object]] = Field(default_factory=list)
    ordenes_examen: list[dict[str, object]] = Field(default_factory=list)
    receta: dict[str, object] | None = None
    procedimientos_realizados: list[dict[str, object]] = Field(default_factory=list)
    aplicaciones_preventivas: list[dict[str, object]] = Field(default_factory=list)


class AttentionStatusUpdate(BaseModel):
    estado: EstadoProcesoAtencion


class VeterinarianClinicalRecordRead(ClinicalRecordRead):
    mascota: PetRead
    cliente_id: int
    cliente_nombre: str
    cliente_correo: str
    telefono_contacto: str | None


class DiagnosisCreate(BaseModel):
    descripcion: str = Field(min_length=1, max_length=5000)
    codigo: str | None = Field(default=None, max_length=50)
    es_principal: bool = False
    observaciones: str | None = Field(default=None, max_length=5000)


class DiagnosisRead(DiagnosisCreate):
    id: int
    proceso_id: int
    model_config = ConfigDict(from_attributes=True)


class ExamOrderCreate(BaseModel):
    tipo: str = Field(min_length=1, max_length=100)
    prioridad: PrioridadExamen = PrioridadExamen.RUTINA


class ExamOrderUpdate(BaseModel):
    estado: EstadoOrdenExamen
    resultado: str | None = Field(default=None, max_length=10000)
    interpretacion: str | None = Field(default=None, max_length=10000)


class ExamOrderRead(ExamOrderCreate, ExamOrderUpdate):
    id: int
    proceso_id: int
    veterinario_id: int
    revisado_por: int | None
    revisado_en: datetime.datetime | None
    fecha_solicitud: datetime.datetime
    model_config = ConfigDict(from_attributes=True)


class PrescriptionDetailCreate(BaseModel):
    producto_id: int | None = Field(default=None, ge=1)
    cantidad_producto: Decimal | None = Field(default=None, gt=0, le=10000, max_digits=14, decimal_places=3)
    medicamento: str = Field(min_length=1, max_length=150)
    presentacion: str | None = Field(default=None, max_length=150)
    dosis: str = Field(min_length=1, max_length=100)
    unidad: str = Field(min_length=1, max_length=50)
    via: str = Field(min_length=1, max_length=80)
    frecuencia: str = Field(min_length=1, max_length=100)
    duracion: str = Field(min_length=1, max_length=100)
    cantidad: str | None = Field(default=None, max_length=50)
    indicaciones: str | None = Field(default=None, max_length=5000)

    @model_validator(mode="after")
    def validate_product_link(self):
        if (self.producto_id is None) != (self.cantidad_producto is None):
            raise ValueError("Selecciona producto y cantidad a cobrar, o deja ambos vacíos")
        return self


class PrescriptionCreate(BaseModel):
    indicaciones_generales: str | None = Field(default=None, max_length=5000)
    detalles: list[PrescriptionDetailCreate] = Field(min_length=1)


class PrescriptionDetailRead(PrescriptionDetailCreate):
    id: int
    receta_id: int
    model_config = ConfigDict(from_attributes=True)


class PrescriptionRead(BaseModel):
    id: int
    proceso_id: int
    veterinario_id: int
    indicaciones_generales: str | None
    fecha_emision: datetime.datetime
    detalles: list[PrescriptionDetailRead]
    model_config = ConfigDict(from_attributes=True)


class ProcedureCreate(BaseModel):
    nombre: str = Field(min_length=1, max_length=150)
    fecha_realizacion: datetime.datetime | None = None
    medicamentos_materiales: list[dict[str, object]] | None = None
    observaciones: str | None = Field(default=None, max_length=5000)


class ProcedureRead(ProcedureCreate):
    id: int
    proceso_id: int
    veterinario_id: int
    fecha_realizacion: datetime.datetime
    model_config = ConfigDict(from_attributes=True)


class PreventiveNextDateUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    proxima_fecha: datetime.date | None


class PreventiveApplicationCreate(BaseModel):
    tipo: TipoAplicacionPreventiva
    producto: str = Field(min_length=1, max_length=150)
    lote: str | None = Field(default=None, max_length=100)
    fecha_vencimiento: datetime.date | None = None
    fecha_aplicacion: datetime.date | None = None
    proxima_fecha: datetime.date | None = None
    observaciones: str | None = Field(default=None, max_length=5000)


class PreventiveApplicationRead(PreventiveApplicationCreate):
    id: int
    proceso_id: int
    veterinario_id: int
    fecha_aplicacion: datetime.date
    model_config = ConfigDict(from_attributes=True)


class NotificationRead(BaseModel):
    id: int
    cita_id: int | None
    tipo: str
    titulo: str
    mensaje: str
    leida: bool
    fecha_creacion: datetime.datetime

    model_config = ConfigDict(from_attributes=True)
