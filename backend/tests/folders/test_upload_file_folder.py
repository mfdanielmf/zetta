import io
import uuid
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.config import config
from app.main import app
from app.middleware.auth_middleware import get_current_user
from app.models.exceptions import (
    CarpetaNoEncontradaException,
    NombreYaUsadoException,
    TamañoExcedidoException,
    TipoArchivoNoPermitidoException,
)
from app.models.file import File
from app.models.folder import Folder
from app.models.user import User
from app.schemas.folder_schemas import UploadFileFolderResponse
from tests.util import override_get_current_user

client = TestClient(app=app)


def test_subir_archivo_carpeta():
    usuario: User = override_get_current_user()
    app.dependency_overrides[get_current_user] = lambda: usuario

    id_carpeta: uuid.UUID = uuid.uuid4()
    id_archivo: uuid.UUID = uuid.uuid4()

    archivo_falso: File = File(
        id=id_archivo,
        nombre_original="testing.txt",
        path="uploads/testing.txt",
        tamaño_bytes=10,
        fecha_creacion="2026-02-15T10:00:00",
        id_usuario=usuario.id,
        id_carpeta=id_carpeta,
        usuario=usuario
    )

    with patch("app.routes.folder_routes.folder_services.guardar_archivos_carpeta") as mock_guardar:
        mock_guardar.return_value = [archivo_falso]

        response = client.post(f"/api/folders/{id_carpeta}/files", files={
            "file_upload": ("testing.txt", io.BytesIO(b"Test"), "text/plain")
        })

    json_response: UploadFileFolderResponse = UploadFileFolderResponse.model_validate(
        response.json())

    assert response.status_code == 200
    assert json_response.msg == "Archivos subidos correctamente"
    assert json_response.archivos[0].id == id_archivo
    assert json_response.archivos[0].id_usuario == usuario.id
    assert json_response.archivos[0].nombre_original == "testing.txt"
    assert json_response.archivos[0].id_carpeta == id_carpeta

    app.dependency_overrides.clear()


def test_subir_archivo_carpeta_no_existente():
    app.dependency_overrides[get_current_user] = override_get_current_user
    id_carpeta: uuid.UUID = uuid.uuid4()

    with patch("app.routes.folder_routes.folder_services.guardar_archivos_carpeta") as mock_guardar:
        mock_guardar.side_effect = CarpetaNoEncontradaException(
            f"No se ha encontrado la carpeta con id {id_carpeta}")

        response = client.post(f"/api/folders/{id_carpeta}/files", files={
            "file_upload": ("testing.txt", io.BytesIO(b"Test"), "text/plain")
        })

    assert response.status_code == 404
    assert response.json()[
        "detail"] == f"No se ha encontrado la carpeta con id {id_carpeta}"

    app.dependency_overrides.clear()


def test_subir_sin_archivo_carpeta():
    app.dependency_overrides[get_current_user] = override_get_current_user

    id_carpeta: uuid.UUID = uuid.uuid4()

    response = client.post(f"/api/folders/{id_carpeta}/files")

    assert response.status_code == 422

    app.dependency_overrides.clear()


def test_subir_archivo_carpeta_tamaño_excedido():
    app.dependency_overrides[get_current_user] = override_get_current_user
    id_carpeta: uuid.UUID = uuid.uuid4()

    with patch("app.routes.folder_routes.folder_services.guardar_archivos_carpeta") as mock_guardar:
        mock_guardar.side_effect = TamañoExcedidoException(
            "Has superado el tamaño límite")

        response = client.post(f"/api/folders/{id_carpeta}/files", files={
            "file_upload": ("testing.txt", io.BytesIO(b"Test"), "text/plain")
        })

    assert response.status_code == 413
    assert response.json()["detail"] == "Has superado el tamaño límite"

    app.dependency_overrides.clear()


def test_subir_archivo_nombre_usado():
    app.dependency_overrides[get_current_user] = override_get_current_user
    id_carpeta: uuid.UUID = uuid.uuid4()

    with patch("app.routes.folder_routes.folder_services.guardar_archivos_carpeta") as mock_guardar:
        mock_guardar.side_effect = NombreYaUsadoException(
            "Ya hay un archivo con el nombre 'testing.txt' en la carpeta")

        response = client.post(f"/api/folders/{id_carpeta}/files", files={
            "file_upload": ("testing.txt", io.BytesIO(b"Test"), "text/plain")
        })

    assert response.status_code == 409
    assert response.json()[
        "detail"] == "Ya hay un archivo con el nombre 'testing.txt' en la carpeta"

    app.dependency_overrides.clear()


def test_subir_sin_archivo():
    app.dependency_overrides[get_current_user] = override_get_current_user

    response = client.post("/api/files")

    assert response.status_code == 422

    app.dependency_overrides.clear()


def test_subir_varios_archivos_carpeta():
    usuario: User = override_get_current_user()
    app.dependency_overrides[get_current_user] = lambda: usuario

    id_carpeta: uuid.UUID = uuid.uuid4()
    id_archivo: uuid.UUID = uuid.uuid4()
    id_archivo2: uuid.UUID = uuid.uuid4()

    archivo_falso: File = File(
        id=id_archivo,
        nombre_original="testing.txt",
        path="uploads/testing.txt",
        tamaño_bytes=10,
        fecha_creacion="2026-02-15T10:00:00",
        id_usuario=usuario.id,
        id_carpeta=id_carpeta,
        usuario=usuario
    )

    archivo_falso2: File = File(
        id=id_archivo2,
        nombre_original="test2.txt",
        tamaño_bytes="100",
        path="uploads/test2.txt",
        fecha_creacion="2026-01-22T01:44:31.825198",
        id_usuario=usuario.id,
        id_carpeta=id_carpeta,
        usuario=usuario
    )

    archivos_falsos = [archivo_falso, archivo_falso2]

    with patch("app.routes.folder_routes.folder_services.guardar_archivos_carpeta") as mock_guardar:
        mock_guardar.return_value = archivos_falsos

        response = client.post(f"/api/folders/{id_carpeta}/files", files=[
            ("file_upload", ("testing.txt", io.BytesIO(b"Test1"), "text/plain")),
            ("file_upload", ("test2.txt", io.BytesIO(b"Test2"), "text/plain"))
        ])

    archivo_response: UploadFileFolderResponse = UploadFileFolderResponse.model_validate(
        response.json())

    assert response.status_code == 200
    for i, archivo in enumerate(archivos_falsos):
        assert archivo_response.archivos[i].id == archivo.id
        assert archivo_response.archivos[i].nombre_original == archivo.nombre_original
        assert archivo_response.archivos[i].id_usuario == archivo.id_usuario
        assert archivo_response.archivos[i].nombre_usuario == usuario.nombre
        assert archivo_response.archivos[i].id_carpeta == archivo.id_carpeta

    app.dependency_overrides.clear()


def test_subir_archivo_carpeta_tipo_no_permitido():
    app.dependency_overrides[get_current_user] = override_get_current_user
    id_carpeta: uuid.UUID = uuid.uuid4()

    with patch("app.routes.folder_routes.folder_services.guardar_archivos_carpeta") as mock_guardar:
        mock_guardar.side_effect = TipoArchivoNoPermitidoException(
            "Extensión '.exe' no permitida")

        response = client.post(f"/api/folders/{id_carpeta}/files", files={
            "file_upload": ("malware.exe", io.BytesIO(b"MZ"), "application/x-msdownload")
        })

    assert response.status_code == 415
    assert response.json()["detail"] == "Extensión '.exe' no permitida"

    app.dependency_overrides.clear()


def test_subir_archivo_carpeta_cuota_excedida():
    usuario: User = override_get_current_user()
    app.dependency_overrides[get_current_user] = lambda: usuario

    id_carpeta: uuid.UUID = uuid.uuid4()
    carpeta = Folder(
        id=id_carpeta,
        nombre_original="docs",
        path=f"uploads/{usuario.id}/{id_carpeta}",
        id_usuario=usuario.id,
    )

    with (
        patch(
            "app.services.folder_services.folder_repo.bloquear_arbol_usuario",
            autospec=True,
        ) as mock_lock,
        patch(
            "app.services.folder_services.folder_repo.get_folder_id_user",
            autospec=True,
            return_value=carpeta,
        ),
        patch(
            "app.services.folder_services.file_repo.get_file_by_name_in_folder",
            autospec=True,
            return_value=None,
        ),
        patch(
            "app.services.folder_services.file_repo.get_espacio_usado_usuario",
            autospec=True,
            return_value=config.CUOTA_USUARIO_BYTES - 5,
        ),
        patch(
            "app.services.folder_services.st.guardar_en_carpeta",
            autospec=True,
        ) as mock_save,
    ):
        response = client.post(
            f"/api/folders/{id_carpeta}/files",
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
