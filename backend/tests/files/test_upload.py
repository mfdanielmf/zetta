import io
import uuid
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.config import config
from app.main import app
from app.middleware.auth_middleware import get_current_user
from app.models.exceptions import (
    NombreYaUsadoException,
    TamañoExcedidoException,
    TipoArchivoNoPermitidoException,
)
from app.models.file import File
from app.models.user import User
from app.schemas.file_schemas import FileResponse
from tests.util import override_get_current_user

client = TestClient(app)


def test_subir_archivo():
    app.dependency_overrides[get_current_user] = override_get_current_user

    id: uuid.UUID = uuid.uuid4()
    usuario_falso: User = User(id=id, nombre="testinggg")
    archivo_falso: File = File(
        id=id,
        nombre_original="test.txt",
        tamaño_bytes="20",
        path=f"uploads/{id}.txt",
        fecha_creacion="2026-01-21T01:44:31.825198",
        id_usuario=id,
        usuario=usuario_falso
    )

    with patch("app.routes.file_routes.file_services.guardar_archivos") as mock_guardar:
        mock_guardar.return_value = [archivo_falso]

        response = client.post("/api/files", files={
            "file_upload": ("test.txt", io.BytesIO(b"Test"), "text/plain")
        })

    archivo_response: FileResponse = FileResponse.model_validate(
        response.json())

    assert response.status_code == 200
    assert archivo_response.archivos[0].id == archivo_falso.id
    assert archivo_response.archivos[0].nombre_original == archivo_falso.nombre_original
    assert archivo_response.archivos[0].id_usuario == archivo_falso.id_usuario
    assert archivo_response.archivos[0].nombre_usuario == usuario_falso.nombre

    app.dependency_overrides.clear()


def test_subir_sin_archivo():
    app.dependency_overrides[get_current_user] = override_get_current_user

    response = client.post("/api/files")

    assert response.status_code == 422

    app.dependency_overrides.clear()


def test_subir_varios_archivos():
    app.dependency_overrides[get_current_user] = override_get_current_user

    id: uuid.UUID = uuid.uuid4()
    usuario_falso: User = User(id=id, nombre="testinggg")
    archivo_falso: File = File(
        id=id,
        nombre_original="test.txt",
        tamaño_bytes="20",
        path=f"uploads/{id}.txt",
        fecha_creacion="2026-01-21T01:44:31.825198",
        id_usuario=id,
        usuario=usuario_falso,
    )

    archivo_falso2: File = File(
        id=id,
        nombre_original="test2.txt",
        tamaño_bytes="100",
        path=f"uploads/{id}.txt",
        fecha_creacion="2026-01-22T01:44:31.825198",
        id_usuario=id,
        usuario=usuario_falso,
    )

    archivos_falsos = [archivo_falso, archivo_falso2]

    with patch("app.routes.file_routes.file_services.guardar_archivos") as mock_guardar:
        mock_guardar.return_value = archivos_falsos

        response = client.post("/api/files", files=[
            ("file_upload", ("test1.txt", io.BytesIO(b"Test1"), "text/plain")),
            ("file_upload", ("test2.txt", io.BytesIO(b"Test2"), "text/plain"))
        ])

    archivo_response: FileResponse = FileResponse.model_validate(
        response.json())

    assert response.status_code == 200
    for i, archivo in enumerate(archivos_falsos):
        assert archivo_response.archivos[i].id == archivo.id
        assert archivo_response.archivos[i].nombre_original == archivo.nombre_original
        assert archivo_response.archivos[i].id_usuario == archivo.id_usuario
        assert archivo_response.archivos[i].nombre_usuario == usuario_falso.nombre

    app.dependency_overrides.clear()


def test_subir_archivo_nombre_usado():
    app.dependency_overrides[get_current_user] = override_get_current_user

    with patch("app.routes.file_routes.file_services.guardar_archivos") as mock_guardar:
        mock_guardar.side_effect = NombreYaUsadoException(
            "Ya hay un archivo con ese nombre")

        response = client.post(
            "/api/files", files=[("file_upload", ("test.txt", io.BytesIO(b"Test"), "text/plain"))]
        )

    assert response.status_code == 409
    assert response.json()["detail"] == "Ya hay un archivo con ese nombre"

    app.dependency_overrides.clear()


def test_subir_archivo_tamaño_excedido():
    app.dependency_overrides[get_current_user] = override_get_current_user

    with patch("app.routes.file_routes.file_services.guardar_archivos") as mock_guardar:
        mock_guardar.side_effect = TamañoExcedidoException(
            "Has excedido el tamaño máximo de subida")

        response = client.post(
            "/api/files", files=[("file_upload", ("test.txt", io.BytesIO(b"Test"), "text/plain"))]
        )

    assert response.status_code == 413
    assert response.json()[
        "detail"] == "Has excedido el tamaño máximo de subida"

    app.dependency_overrides.clear()


def test_subir_archivo_tipo_no_permitido():
    app.dependency_overrides[get_current_user] = override_get_current_user

    with patch("app.routes.file_routes.file_services.guardar_archivos") as mock_guardar:
        mock_guardar.side_effect = TipoArchivoNoPermitidoException(
            "Extensión '.exe' no permitida")

        response = client.post(
            "/api/files", files=[("file_upload", ("malware.exe", io.BytesIO(b"MZ"), "application/x-msdownload"))]
        )

    assert response.status_code == 415
    assert response.json()["detail"] == "Extensión '.exe' no permitida"

    app.dependency_overrides.clear()


def test_subir_archivo_cuota_excedida():
    app.dependency_overrides[get_current_user] = override_get_current_user

    with (
        patch(
            "app.services.file_services.folder_repo.bloquear_arbol_usuario",
            autospec=True,
        ) as mock_lock,
        patch(
            "app.services.file_services.file_repo.get_file_by_name_in_folder",
            autospec=True,
            return_value=None,
        ),
        patch(
            "app.services.file_services.file_repo.get_espacio_usado_usuario",
            autospec=True,
            return_value=config.CUOTA_USUARIO_BYTES - 5,
        ),
        patch("app.services.file_services.st.guardar", autospec=True) as mock_save,
    ):
        response = client.post(
            "/api/files",
            files=[
                ("file_upload", ("uno.txt", io.BytesIO(b"123"), "text/plain")),
                ("file_upload", ("dos.txt", io.BytesIO(b"456"), "text/plain")),
            ],
        )

    assert response.status_code == 413
    assert response.json()["detail"] == "Has excedido tu cuota máxima de almacenamiento"
    mock_lock.assert_called_once()
    mock_save.assert_not_called()

    app.dependency_overrides.clear()
