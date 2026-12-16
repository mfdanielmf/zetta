import uuid
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app
from app.middleware.auth_middleware import get_current_user
from app.models.exceptions import (
    ArchivoNoEncontradoException,
    CarpetaNoEncontradaException,
    MovimientoInvalidoException,
    MovimientoStorageException,
    NombreYaUsadoException,
)
from app.models.user import User
from tests.util import override_get_current_user

client = TestClient(app=app)


def test_mover_archivo_success():
    usuario: User = override_get_current_user()
    app.dependency_overrides[get_current_user] = lambda: usuario

    id_item: uuid.UUID = uuid.uuid4()
    id_carpeta_destino: uuid.UUID = uuid.uuid4()

    with patch("app.routes.item_routes.item_services.mover_item"):
        response = client.put(
            f"/api/v2/items/{id_item}/reordenar",
            json={
                "id_carpeta_destino": str(id_carpeta_destino),
                "tipo": "archivo",
            },
        )

    assert response.status_code == 204

    app.dependency_overrides.clear()


def test_mover_carpeta_success():
    usuario: User = override_get_current_user()
    app.dependency_overrides[get_current_user] = lambda: usuario

    id_item: uuid.UUID = uuid.uuid4()
    id_carpeta_destino: uuid.UUID = uuid.uuid4()

    with patch("app.routes.item_routes.item_services.mover_item"):
        response = client.put(
            f"/api/v2/items/{id_item}/reordenar",
            json={
                "id_carpeta_destino": str(id_carpeta_destino),
                "tipo": "carpeta",
            },
        )

    assert response.status_code == 204

    app.dependency_overrides.clear()


def test_mover_item_sin_login():
    id_item: uuid.UUID = uuid.uuid4()
    id_carpeta_destino: uuid.UUID = uuid.uuid4()

    response = client.put(
        f"/api/v2/items/{id_item}/reordenar",
        json={
            "id_carpeta_destino": str(id_carpeta_destino),
            "tipo": "archivo",
        },
    )

    assert response.status_code == 401
    assert response.json() == {"detail": "No se proporcionó token"}


def test_mover_item_archivo_no_encontrado():
    app.dependency_overrides[get_current_user] = override_get_current_user

    id_item: uuid.UUID = uuid.uuid4()
    id_carpeta_destino: uuid.UUID = uuid.uuid4()
    mensaje: str = f"No se ha encontrado el elemento con id {id_item}"

    with patch("app.routes.item_routes.item_services.mover_item") as mock_mover:
        mock_mover.side_effect = ArchivoNoEncontradoException(mensaje)

        response = client.put(
            f"/api/v2/items/{id_item}/reordenar",
            json={
                "id_carpeta_destino": str(id_carpeta_destino),
                "tipo": "archivo",
            },
        )

    assert response.status_code == 404
    assert response.json() == {"detail": mensaje}

    app.dependency_overrides.clear()


def test_mover_item_carpeta_no_encontrada():
    app.dependency_overrides[get_current_user] = override_get_current_user

    id_item: uuid.UUID = uuid.uuid4()
    id_carpeta_destino: uuid.UUID = uuid.uuid4()
    mensaje: str = "No se ha encontrado la carpeta con id destino"

    with patch("app.routes.item_routes.item_services.mover_item") as mock_mover:
        mock_mover.side_effect = CarpetaNoEncontradaException(mensaje)

        response = client.put(
            f"/api/v2/items/{id_item}/reordenar",
            json={
                "id_carpeta_destino": str(id_carpeta_destino),
                "tipo": "archivo",
            },
        )

    assert response.status_code == 404
    assert response.json() == {"detail": mensaje}

    app.dependency_overrides.clear()


def test_mover_item_movimiento_invalido():
    app.dependency_overrides[get_current_user] = override_get_current_user

    id_item: uuid.UUID = uuid.uuid4()
    id_carpeta_destino: uuid.UUID = uuid.uuid4()
    mensaje: str = (
        "No puedes mover una carpeta dentro de sí misma o de una subcarpeta"
    )

    with patch("app.routes.item_routes.item_services.mover_item") as mock_mover:
        mock_mover.side_effect = MovimientoInvalidoException(mensaje)

        response = client.put(
            f"/api/v2/items/{id_item}/reordenar",
            json={
                "id_carpeta_destino": str(id_carpeta_destino),
                "tipo": "carpeta",
            },
        )

    assert response.status_code == 409
    assert response.json() == {"detail": mensaje}

    app.dependency_overrides.clear()


def test_mover_item_nombre_ya_usado():
    app.dependency_overrides[get_current_user] = override_get_current_user

    id_item: uuid.UUID = uuid.uuid4()
    id_carpeta_destino: uuid.UUID = uuid.uuid4()
    mensaje: str = (
        "Ya existe un elemento con el nombre 'testing.txt' en la carpeta destino"
    )

    with patch("app.routes.item_routes.item_services.mover_item") as mock_mover:
        mock_mover.side_effect = NombreYaUsadoException(mensaje)

        response = client.put(
            f"/api/v2/items/{id_item}/reordenar",
            json={
                "id_carpeta_destino": str(id_carpeta_destino),
                "tipo": "archivo",
            },
        )

    assert response.status_code == 409
    assert response.json() == {"detail": mensaje}

    app.dependency_overrides.clear()


def test_mover_item_error_storage():
    app.dependency_overrides[get_current_user] = override_get_current_user

    id_item: uuid.UUID = uuid.uuid4()
    id_carpeta_destino: uuid.UUID = uuid.uuid4()
    mensaje: str = "Error al mover el elemento en el almacenamiento"

    with patch("app.routes.item_routes.item_services.mover_item") as mock_mover:
        mock_mover.side_effect = MovimientoStorageException(mensaje)

        response = client.put(
            f"/api/v2/items/{id_item}/reordenar",
            json={
                "id_carpeta_destino": str(id_carpeta_destino),
                "tipo": "archivo",
            },
        )

    assert response.status_code == 500
    assert response.json() == {"detail": mensaje}

    app.dependency_overrides.clear()


def test_mover_item_tipo_invalido():
    usuario: User = override_get_current_user()
    app.dependency_overrides[get_current_user] = lambda: usuario

    id_item: uuid.UUID = uuid.uuid4()
    id_carpeta_destino: uuid.UUID = uuid.uuid4()

    with patch("app.routes.item_routes.item_services.mover_item"):
        response = client.put(
            f"/api/v2/items/{id_item}/reordenar",
            json={
                "id_carpeta_destino": str(id_carpeta_destino),
                "tipo": "invalido",
            },
        )

    assert response.status_code == 422

    app.dependency_overrides.clear()
