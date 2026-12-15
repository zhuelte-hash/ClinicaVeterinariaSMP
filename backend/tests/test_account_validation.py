"""Regresiones de normalización y límite UTF-8, sin base operativa."""
import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from app.models.user import TipoUsuario, Usuario
from app.schemas.auth import ClientRegisterRequest, OwnProfileUpdate, PasswordChangeRequest, ResetPasswordRequest
from app.schemas.user import UsuarioCreate, UsuarioUpdate, VeterinarianClientCreate, VeterinarianClientUpdate
from app.services.user_service import UserService, pwd_context
from test_admin_clinical_flows import clinic
from test_priority_stories import operations


ACCOUNT_INPUTS = [
    (UsuarioCreate, {"nombre": "Ana Torres", "correo": "ana@example.com", "tipo": "cliente", "contrasena": "Inicial123"}),
    (UsuarioUpdate, {"nombre": "Ana Torres", "correo": "ana@example.com"}),
    (ClientRegisterRequest, {"nombre": "Ana Torres", "correo": "ana@example.com", "password": "Inicial123"}),
    (VeterinarianClientCreate, {"nombre": "Ana Torres", "correo": "ana@example.com", "telefono": "999888777"}),
    (VeterinarianClientUpdate, {"nombre": "Ana Torres", "correo": "ana@example.com", "telefono": "999888777"}),
]


@pytest.mark.parametrize("schema,payload", ACCOUNT_INPUTS)
@pytest.mark.parametrize("name", ["  ", "\t\n", " A "])
def test_account_inputs_reject_names_too_short_after_normalization(schema, payload, name):
    with pytest.raises(ValidationError):
        schema.model_validate({**payload, "nombre": name})


@pytest.mark.parametrize("schema,payload", ACCOUNT_INPUTS)
def test_account_inputs_normalize_and_validate_email(schema, payload):
    account = schema.model_validate({**payload, "nombre": "  Ana   Torres ", "correo": " ANA@EXAMPLE.COM "})
    assert account.nombre == "Ana Torres" and account.correo == "ana@example.com"
    with pytest.raises(ValidationError):
        schema.model_validate({**payload, "correo": "a@b"})


@pytest.mark.parametrize("schema,payload", ACCOUNT_INPUTS)
@pytest.mark.parametrize("phone", ["123", "abc999888777", "０９９９８８８７７７", "0" * 9, "9" * 16])
def test_account_inputs_reject_invalid_phones(schema, payload, phone):
    with pytest.raises(ValidationError):
        schema.model_validate({**payload, "telefono": phone})


@pytest.mark.parametrize("schema,payload", ACCOUNT_INPUTS)
def test_account_inputs_accept_formatted_phone(schema, payload):
    assert schema.model_validate({**payload, "telefono": "+51 (999) 888-777"}).telefono == "51999888777"


@pytest.mark.parametrize("schema,payload,field", [
    (UsuarioCreate, ACCOUNT_INPUTS[0][1], "contrasena"),
    (UsuarioUpdate, {}, "contrasena"),
    (ClientRegisterRequest, ACCOUNT_INPUTS[2][1], "password"),
    (VeterinarianClientCreate, ACCOUNT_INPUTS[3][1], "contrasena"),
    (VeterinarianClientUpdate, ACCOUNT_INPUTS[4][1], "contrasena"),
    (PasswordChangeRequest, {"current_password": "Anterior123"}, "new_password"),
    (ResetPasswordRequest, {"token": "t" * 40}, "password"),
])
def test_password_inputs_enforce_bytes_without_trimming(schema, payload, field):
    accepted = "á" * 36  # 72 bytes, no 72 caracteres.
    assert getattr(schema.model_validate({**payload, field: accepted}), field) == accepted
    with pytest.raises(ValidationError, match="72 bytes"):
        schema.model_validate({**payload, field: accepted + "x"})
    spaced = " Clave123 "
    assert getattr(schema.model_validate({**payload, field: spaced}), field) == spaced


def test_bcrypt_preserves_legacy_hashes_and_rejects_truncated_inputs():
    service = UserService(None)
    legacy = pwd_context.hash("Anterior123")
    assert service.verify_password("Anterior123", legacy)
    assert not service.verify_password("Incorrecta123", legacy)
    at_limit = "a" * 70 + "á"
    hashed = service._hash_password(at_limit)
    assert service.verify_password(at_limit, hashed)
    assert not service.verify_password(at_limit + "x", hashed)
    with pytest.raises(HTTPException) as error:
        service._hash_password(at_limit + "x")
    assert error.value.status_code == 422


def test_veterinarian_license_cannot_be_only_whitespace():
    with pytest.raises(ValidationError):
        UsuarioCreate(nombre="Dra. Ana", correo="vet@example.com", tipo=TipoUsuario.VETERINARIO,
                      contrasena="Inicial123", colegiatura="   ")
    with pytest.raises(ValidationError):
        UsuarioUpdate(colegiatura="   ")


def test_own_profile_uses_common_name_and_optional_phone():
    assert OwnProfileUpdate(nombre="Ana Torres", telefono="   ").telefono is None
    with pytest.raises(ValidationError):
        OwnProfileUpdate(nombre=" A ")
    with pytest.raises(ValidationError):
        OwnProfileUpdate(nombre="Ana Torres", telefono="incorrecto")


def test_http_admin_rejects_invalid_account_without_persisting(operations):
    http, db, headers, *_ = operations
    payload = {**ACCOUNT_INPUTS[0][1], "correo": "new-account@example.com"}
    for invalid in ({"nombre": "  "}, {"correo": "a@b"}, {"contrasena": "á" * 37}, {"telefono": "123"}):
        response = http.post("/usuarios", headers=headers[4], json={**payload, **invalid})
        assert response.status_code == 422, response.text
    assert UserService(db).get_by_email(payload["correo"]) is None
    previous_name = db.get(Usuario, 2).nombre
    assert http.patch("/usuarios/2", headers=headers[4], json={"nombre": "  "}).status_code == 422
    assert db.get(Usuario, 2).nombre == previous_name


def test_http_password_change_and_login_keep_existing_hashes(operations):
    http, db, headers, *_ = operations
    user = db.get(Usuario, 1)
    user.contrasena = UserService(db)._hash_password("Anterior123")
    db.commit()
    previous_hash = user.contrasena
    response = http.patch("/auth/me/password", headers=headers[1], json={"current_password": "Anterior123", "new_password": "á" * 37})
    assert response.status_code == 422 and user.contrasena == previous_hash
    assert http.post("/auth/login", json={"identifier": user.correo, "password": "Anterior123"}).status_code == 200
    response = http.patch("/auth/me/password", headers=headers[1], json={"current_password": "Anterior123", "new_password": "á" * 36})
    assert response.status_code == 204
    assert http.get("/auth/me", headers=headers[1]).status_code == 401
    assert http.post("/auth/login", json={"identifier": user.correo, "password": "á" * 36}).status_code == 200
    assert http.post("/auth/login", json={"identifier": user.correo, "password": "á" * 36 + "x"}).status_code == 401
