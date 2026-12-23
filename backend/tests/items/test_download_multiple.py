import uuid
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.config import config
from app.main import app
from app.middleware.auth_middleware import get_current_user
from app.models.file import File
from app.models.folder import Folder
from app.models.user import User
from tests.util import override_get_current_user

client = TestClient(app=app)


def test_descargar_multiples_items_zip_excedido():
    receptor: User = override_get_current_user()
    app.dependency_overrides[get_current_user] = lambda: receptor

    id_propietario: uuid.UUID = uuid.uuid4()
    id_archivo: uuid.UUID = uuid.uuid4()
    id_carpeta: uuid.UUID = uuid.uuid4()

    archivo = File(
        id=id_archivo,
        nombre_original="grande.bin",
        path=f"uploads/{id_propietario}/{id_archivo}.bin",
        tamaño_bytes=config.ZIP_TAMANO_LIMITE,
        id_usuario=id_propietario,
    )
    carpeta = Folder(
        id=id_carpeta,
        nombre_original="compartida",
        path=f"uploads/{id_propietario}/{id_carpeta}",
        id_usuario=id_propietario,
    )

    with (
        patch(
            "app.services.multiple_services.file_services.obtener_archivo_permisos",
            autospec=True,
            return_value=archivo,
        ),
        patch(
            "app.services.multiple_services.folder_services.obtener_carpeta_usuario_permisos",
            autospec=True,
            return_value=carpeta,
        ),
        patch(
            "app.services.multiple_services.folder_repo.get_tamano_total_carpeta",
            autospec=True,
            return_value=1,
        ) as mock_tamano,
        patch(
            "app.services.multiple_services.tempfile.mkstemp", autospec=True
        ) as mock_mkstemp,
        patch(
            "app.services.folder_services.st.descargar_item_s3", autospec=True
        ) as mock_s3,
    ):
        response = client.post(
            "/api/v2/multiple/items",
            json=[
                {"id": str(id_archivo), "tipo": "archivo"},
                {"id": str(id_carpeta), "tipo": "carpeta"},
            ],
        )

    assert response.status_code == 413
    assert (
        response.json()["detail"]
        == "El tamaño total de los elementos seleccionados supera el límite permitido para generar el ZIP"
    )
    mock_tamano.assert_called_once()
    assert mock_tamano.call_args.kwargs["carpeta"] == carpeta
    mock_mkstemp.assert_not_called()
    mock_s3.assert_not_called()

    app.dependency_overrides.clear()
