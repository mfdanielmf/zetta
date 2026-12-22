import io
import uuid

import pytest
from fastapi import UploadFile
from fastapi.testclient import TestClient

from app.main import app
from app.middleware.auth_middleware import get_current_user
from app.models.exceptions import NombreInvalidoException
from app.utils.upload_validation import validar_archivo
from tests.util import override_get_current_user

client = TestClient(app)


def test_subir_archivo_extension_exe_rechazada():
    app.dependency_overrides[get_current_user] = override_get_current_user

    response = client.post(
        "/api/files",
        files={
            "file_upload": (
                "malware.exe",
                io.BytesIO(b"MZ"),
                "application/x-msdownload",
            )
        },
    )

    assert response.status_code == 415
    assert response.json()["detail"] == "Extensión '.exe' no permitida"

    app.dependency_overrides.clear()


def test_subir_archivo_extension_sh_rechazada():
    app.dependency_overrides[get_current_user] = override_get_current_user

    response = client.post(
        "/api/files",
        files={"file_upload": ("script.sh", io.BytesIO(b"#!/bin/sh"), "text/x-sh")},
    )

    assert response.status_code == 415
    assert response.json()["detail"] == "Extensión '.sh' no permitida"

    app.dependency_overrides.clear()


def test_subir_archivo_sin_extension_rechazada():
    app.dependency_overrides[get_current_user] = override_get_current_user

    response = client.post(
        "/api/files",
        files={
            "file_upload": ("sin_extension", io.BytesIO(b"contenido"), "text/plain")
        },
    )

    assert response.status_code == 415
    assert response.json()["detail"] == "El archivo no tiene extensión"

    app.dependency_overrides.clear()


def test_subir_archivo_carpeta_extension_exe_rechazada():
    app.dependency_overrides[get_current_user] = override_get_current_user
    id_carpeta: uuid.UUID = uuid.uuid4()

    response = client.post(
        f"/api/folders/{id_carpeta}/files",
        files={
            "file_upload": (
                "malware.exe",
                io.BytesIO(b"MZ"),
                "application/x-msdownload",
            )
        },
    )

    assert response.status_code == 415
    assert response.json()["detail"] == "Extensión '.exe' no permitida"

    app.dependency_overrides.clear()


def test_subir_archivo_carpeta_sin_extension_rechazada():
    app.dependency_overrides[get_current_user] = override_get_current_user
    id_carpeta: uuid.UUID = uuid.uuid4()

    response = client.post(
        f"/api/folders/{id_carpeta}/files",
        files={
            "file_upload": ("sin_extension", io.BytesIO(b"contenido"), "text/plain")
        },
    )

    assert response.status_code == 415
    assert response.json()["detail"] == "El archivo no tiene extensión"

    app.dependency_overrides.clear()


def test_validar_archivo_nombre_vacio():
    archivo = UploadFile(file=io.BytesIO(b"contenido"), filename="")

    with pytest.raises(NombreInvalidoException):
        validar_archivo(archivo)


def test_validar_archivo_nombre_solo_espacios():
    archivo = UploadFile(file=io.BytesIO(b"contenido"), filename="   ")

    with pytest.raises(NombreInvalidoException):
        validar_archivo(archivo)


def test_validar_archivo_nombre_demasiado_largo():
    archivo = UploadFile(file=io.BytesIO(b"contenido"), filename="a" * 97 + ".txt")

    with pytest.raises(NombreInvalidoException):
        validar_archivo(archivo)


def test_validar_archivo_nombre_con_barra():
    archivo = UploadFile(file=io.BytesIO(b"contenido"), filename="ruta/archivo.txt")

    with pytest.raises(NombreInvalidoException):
        validar_archivo(archivo)


def test_validar_archivo_nombre_con_barra_invertida():
    archivo = UploadFile(file=io.BytesIO(b"contenido"), filename="ruta\\archivo.txt")

    with pytest.raises(NombreInvalidoException):
        validar_archivo(archivo)


def test_validar_archivo_nombre_con_byte_nulo():
    archivo = UploadFile(file=io.BytesIO(b"contenido"), filename="archivo\x00.txt")

    with pytest.raises(NombreInvalidoException):
        validar_archivo(archivo)


def test_validar_archivo_nombre_punto():
    archivo = UploadFile(file=io.BytesIO(b"contenido"), filename=".")

    with pytest.raises(NombreInvalidoException):
        validar_archivo(archivo)


def test_validar_archivo_nombre_doble_punto():
    archivo = UploadFile(file=io.BytesIO(b"contenido"), filename="..")

    with pytest.raises(NombreInvalidoException):
        validar_archivo(archivo)


def test_subir_archivo_nombre_demasiado_largo_rechazado():
    app.dependency_overrides[get_current_user] = override_get_current_user
    nombre_largo = "a" * 97 + ".txt"

    response = client.post(
        "/api/files",
        files={"file_upload": (nombre_largo, io.BytesIO(b"contenido"), "text/plain")},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "El nombre no puede superar los 100 caracteres"

    app.dependency_overrides.clear()


def test_subir_archivo_carpeta_nombre_demasiado_largo_rechazado():
    app.dependency_overrides[get_current_user] = override_get_current_user
    id_carpeta: uuid.UUID = uuid.uuid4()
    nombre_largo = "a" * 97 + ".txt"

    response = client.post(
        f"/api/folders/{id_carpeta}/files",
        files={"file_upload": (nombre_largo, io.BytesIO(b"contenido"), "text/plain")},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "El nombre no puede superar los 100 caracteres"

    app.dependency_overrides.clear()
