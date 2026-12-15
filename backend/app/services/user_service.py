from passlib.context import CryptContext
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.models.user import Administrador, Cajero, Cliente, TipoUsuario, Usuario, Veterinario
from app.schemas.auth import ClientRegisterRequest
from app.schemas.user import UsuarioCreate, UsuarioUpdate
from app.services.operation_utils import branch_id
from app.models.operations import Sucursal
from fastapi import HTTPException
from app.passwords import validate_password_bytes

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto", bcrypt__truncate_error=True)


class CorreoDuplicadoError(Exception):
    pass


class UsuarioReferenciadoError(Exception):
    pass


class UserService:
    def __init__(self, db: Session):
        self.db = db

    def _hash_password(self, password: str) -> str:
        try:
            validate_password_bytes(password)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        return pwd_context.hash(password)

    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        try:
            validate_password_bytes(plain_password)
            return pwd_context.verify(plain_password, hashed_password)
        except ValueError:
            return False

    def get_all(self, skip: int = 0, limit: int = 100, *, solo_personal: bool = False) -> list[Usuario]:
        statement = select(Usuario)
        if solo_personal:
            statement = statement.where(Usuario.tipo != TipoUsuario.CLIENTE, Usuario.sucursal_id == branch_id(self.db))
        statement = statement.order_by(Usuario.id).offset(skip).limit(limit)
        return list(self.db.scalars(statement).all())

    def get_clients(self, search: str | None = None, *, limit: int | None = 200) -> list[Usuario]:
        statement = (
            select(Usuario)
            .where(Usuario.tipo == TipoUsuario.CLIENTE)
            .options(selectinload(Usuario.cliente))
            .order_by(Usuario.nombre)
        )
        if limit is not None:
            statement = statement.limit(limit)
        if search:
            term = f"%{search.strip()}%"
            statement = statement.where(
                Usuario.nombre.ilike(term) | Usuario.correo.ilike(term)
            )
        return list(self.db.scalars(statement).all())

    def get_by_id(self, user_id: int) -> Usuario | None:
        return self.db.get(Usuario, user_id)

    def get_by_email(self, email: str) -> Usuario | None:
        statement = select(Usuario).where(
            func.lower(Usuario.correo) == email.strip().lower()
        )
        return self.db.scalar(statement)

    def get_by_identifier(self, identifier: str) -> Usuario | None:
        return self.get_by_email(identifier)

    def create(self, data: UsuarioCreate) -> Usuario:
        self._available_branch(data.sucursal_id)
        user = Usuario(
            nombre=data.nombre,
            correo=str(data.correo),
            contrasena=self._hash_password(data.contrasena),
            tipo=data.tipo,
            sucursal_id=data.sucursal_id,
        )
        self._apply_role_profile(user, data)
        self.db.add(user)
        if user.tipo == TipoUsuario.CLIENTE:
            from app.config import get_settings
            if get_settings().whatsapp_provider == "manual":
                # Alta realizada por personal autorizado: usa la misma clave de
                # bienvenida que el registro público para conservar la unicidad.
                try:
                    self.db.flush()
                except IntegrityError as exc:
                    self.db.rollback()
                    raise CorreoDuplicadoError from exc
                from app.services.messaging_service import MessagingService
                MessagingService(self.db).to_user(user, "bienvenida", f"bienvenida:{user.id}", {"nombre": user.nombre}, entity_id=user.id)
        return self._commit(user)

    def create_client(self, data: ClientRegisterRequest, *, commit=True) -> Usuario:
        user = Usuario(
            nombre=data.nombre,
            correo=str(data.correo),
            contrasena=self._hash_password(data.password),
            tipo=TipoUsuario.CLIENTE,
            correo_verificado=False,
        )
        user.cliente = Cliente(telefono=data.telefono)
        self.db.add(user)
        if commit:
            return self._commit(user)
        try:
            self.db.flush()
        except IntegrityError as exc:
            self.db.rollback()
            raise CorreoDuplicadoError from exc
        return user

    def update(self, user: Usuario, data: UsuarioUpdate) -> Usuario:
        update_data = data.model_dump(exclude_unset=True)
        if "sucursal_id" in update_data:
            self._available_branch(update_data["sucursal_id"])
            if user.sucursal_id != update_data["sucursal_id"]:
                from app.models.clinic import Caja, Cita, EstadoCita, HorarioVeterinario
                from app.services.access_service import now
                if self.db.scalar(select(Caja.id).where(Caja.cajero_id == user.id, Caja.estado_caja == "abierta").execution_options(skip_branch_filter=True).limit(1)) or self.db.scalar(select(Cita.id).where(Cita.veterinario_id == user.id, Cita.fecha_hora_programada > now(), Cita.estado.not_in([EstadoCita.CANCELADA, EstadoCita.NO_ASISTIO, EstadoCita.ATENDIDA])).execution_options(skip_branch_filter=True).limit(1)):
                    raise HTTPException(409, "Cierra la caja o reasigna las citas futuras antes de cambiar la sede")
                for schedule in self.db.scalars(select(HorarioVeterinario).where(HorarioVeterinario.veterinario_id == user.id).execution_options(skip_branch_filter=True)).all():
                    schedule.activo = False
                user.version_sesion += 1
        if "tipo" in update_data and update_data["tipo"] != user.tipo:
            raise ValueError("El rol no se puede cambiar; crea el perfil con sus datos profesionales")
        profile_data = {
            key: update_data.pop(key, None)
            for key in ("telefono", "direccion", "colegiatura", "especialidad")
            if key in update_data
        }
        if "contrasena" in update_data:
            update_data["contrasena"] = self._hash_password(update_data["contrasena"])
            user.version_sesion += 1
        for field, value in update_data.items():
            setattr(user, field, value)
        self._apply_role_profile(user, profile_data, allow_existing=True)
        return self._commit(user)

    def _available_branch(self, identifier):
        location = self.db.get(Sucursal, identifier) if identifier else None
        if location is None or not location.activa:
            raise HTTPException(422, "Selecciona una sucursal activa")

    def delete(self, user: Usuario) -> None:
        self.db.delete(user)
        try:
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise UsuarioReferenciadoError from exc

    def _commit(self, user: Usuario) -> Usuario:
        try:
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise CorreoDuplicadoError from exc
        self.db.refresh(user)
        return user

    def _apply_role_profile(
        self,
        user: Usuario,
        data: UsuarioCreate | UsuarioUpdate | dict,
        *,
        allow_existing: bool = False,
    ) -> None:
        values = data if isinstance(data, dict) else data.model_dump(exclude_unset=True)
        if user.tipo == TipoUsuario.CLIENTE:
            if user.cliente is None:
                user.cliente = Cliente(
                    telefono=values.get("telefono"),
                    direccion=values.get("direccion"),
                )
            else:
                if "telefono" in values:
                    user.cliente.telefono = values["telefono"]
                if "direccion" in values:
                    user.cliente.direccion = values["direccion"]
        elif user.tipo == TipoUsuario.VETERINARIO:
            veterinarian = user.veterinario
            colegiatura = values.get("colegiatura")
            if veterinarian is None:
                if not colegiatura:
                    raise ValueError("La colegiatura es obligatoria para un veterinario")
                veterinarian = Veterinario(
                    colegiatura=colegiatura,
                    especialidad=values.get("especialidad"),
                )
                user.veterinario = veterinarian
            elif allow_existing:
                if colegiatura is not None:
                    veterinarian.colegiatura = colegiatura
                if "especialidad" in values:
                    veterinarian.especialidad = values["especialidad"]
        elif user.tipo == TipoUsuario.CAJERO and user.cajero is None:
            user.cajero = Cajero()
        elif user.tipo == TipoUsuario.ADMINISTRADOR and user.administrador is None:
            user.administrador = Administrador()
        if user.tipo != TipoUsuario.CLIENTE and "telefono" in values:
            user.telefono_personal = values["telefono"]
