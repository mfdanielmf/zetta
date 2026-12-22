import uuid
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.config import config
from app.main import app
from app.middleware.auth_middleware import get_current_user
from app.models.exceptions import IdYaUsadaException, NombreYaUsadoException
from app.models.folder import Folder
from tests.util import override_get_current_user

client = TestClient(app=app)


def test_crear_carpeta_success():
    usuario = override_get_current_user()
    app.dependency_overrides[get_current_user] = lambda: usuario

    id_test: uuid.UUID = uuid.uuid4()
    nombre_carpeta: str = "test"

    carpeta_falsa: Folder = Folder(
        id=id_test,
        nombre_original=nombre_carpeta,
        path=f"{config.UPLOAD_DIR}/{usuario.id}/{id_test}",
        fecha_creacion="2026-01-21T01:44:31.825198",
        id_usuario=usuario.id,
        usuario=usuario
    )

    with patch("app.routes.folder_routes.folder_services.crear_carpeta") as mock_crear:
        mock_crear.return_value = carpeta_falsa

        response = client.post(
            "/api/folders", json={"nombre_carpeta": nombre_carpeta})

    resp_json = response.json()
    assert response.status_code == 200
    assert resp_json["msg"] == "Carpeta creada correctamente"
    assert resp_json["carpeta"]["id"] == str(id_test)
    assert resp_json["carpeta"]["nombre_original"] == nombre_carpeta
    assert resp_json["carpeta"]["fecha_creacion"] == "2026-01-21T01:44:31.825198"
    assert resp_json["carpeta"]["id_usuario"] == str(usuario.id)
    assert resp_json["carpeta"]["nombre_usuario"] == usuario.nombre

    app.dependency_overrides.clear()


def test_carpeta_nombre_usado():
    usuario = override_get_current_user()
    app.dependency_overrides[get_current_user] = lambda: usuario

    nombre_carpeta: str = "test"

    with patch("app.routes.folder_routes.folder_services.crear_carpeta") as mock_crear:
        mock_crear.side_effect = NombreYaUsadoException(
            f"Ya has creado una carpeta con el nombre {nombre_carpeta}")

        response = client.post(
            "/api/folders", json={"nombre_carpeta": nombre_carpeta})

    assert response.status_code == 409
    assert response.json()[
        "detail"] == f"Ya has creado una carpeta con el nombre {nombre_carpeta}"

    app.dependency_overrides.clear()


def test_crear_carpeta_nombre_vacio():
    usuario = override_get_current_user()
    app.dependency_overrides[get_current_user] = lambda: usuario

    response = client.post("/api/folders", json={"nombre_carpeta": ""})

    assert response.status_code == 422

    app.dependency_overrides.clear()


def test_crear_carpeta_nombre_solo_espacios():
    usuario = override_get_current_user()
    app.dependency_overrides[get_current_user] = lambda: usuario

    response = client.post("/api/folders", json={"nombre_carpeta": "   "})

    assert response.status_code == 422

    app.dependency_overrides.clear()


def test_crear_carpeta_nombre_demasiado_largo():
    usuario = override_get_current_user()
    app.dependency_overrides[get_current_user] = lambda: usuario

    response = client.post("/api/folders", json={"nombre_carpeta": "a" * 120})

    assert response.status_code == 422

    app.dependency_overrides.clear()


def test_crear_carpeta_nombre_con_barra():
    usuario = override_get_current_user()
    app.dependency_overrides[get_current_user] = lambda: usuario

    response = client.post("/api/folders", json={"nombre_carpeta": "carpeta/sub"})

    assert response.status_code == 422

    app.dependency_overrides.clear()


def test_crear_carpeta_nombre_con_barra_invertida():
    usuario = override_get_current_user()
    app.dependency_overrides[get_current_user] = lambda: usuario

    response = client.post("/api/folders", json={"nombre_carpeta": "carpeta\\sub"})

    assert response.status_code == 422

    app.dependency_overrides.clear()


def test_crear_carpeta_nombre_con_byte_nulo():
    usuario = override_get_current_user()
    app.dependency_overrides[get_current_user] = lambda: usuario

    response = client.post("/api/folders", json={"nombre_carpeta": "carpeta\x00nombre"})

    assert response.status_code == 422

    app.dependency_overrides.clear()


def test_crear_carpeta_nombre_punto():
    usuario = override_get_current_user()
    app.dependency_overrides[get_current_user] = lambda: usuario

    response = client.post("/api/folders", json={"nombre_carpeta": "."})

    assert response.status_code == 422

    app.dependency_overrides.clear()


def test_crear_carpeta_nombre_doble_punto():
    usuario = override_get_current_user()
    app.dependency_overrides[get_current_user] = lambda: usuario

    response = client.post("/api/folders", json={"nombre_carpeta": ".."})

    assert response.status_code == 422

    app.dependency_overrides.clear()


def test_crear_carpeta_nombre_maximo_permitido():
    usuario = override_get_current_user()
    app.dependency_overrides[get_current_user] = lambda: usuario

    id_test: uuid.UUID = uuid.uuid4()
    nombre_carpeta: str = "a" * 100

    carpeta_falsa: Folder = Folder(
        id=id_test,
        nombre_original=nombre_carpeta,
        path=f"{config.UPLOAD_DIR}/{usuario.id}/{id_test}",
        fecha_creacion="2026-01-21T01:44:31.825198",
        id_usuario=usuario.id,
        usuario=usuario,
    )

    with patch("app.routes.folder_routes.folder_services.crear_carpeta") as mock_crear:
        mock_crear.return_value = carpeta_falsa

        response = client.post(
            "/api/folders", json={"nombre_carpeta": nombre_carpeta}
        )

    assert response.status_code == 200
    assert response.json()["carpeta"]["nombre_original"] == nombre_carpeta

    app.dependency_overrides.clear()
