import os
import uuid
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app
from app.middleware.auth_middleware import get_current_user
from app.models.exceptions import ArchivoNoEncontradoException
from app.models.file import File
from app.services import storage as st
from app.services.file_services import DescargaArchivo
from tests.util import override_get_current_user

client = TestClient(app=app)


def test_descargar_archivo_id_formato_incorrecto():
    app.dependency_overrides[get_current_user] = override_get_current_user

    response = client.get("/api/files/idmuyreal")

    assert response.status_code == 422

    app.dependency_overrides.clear()


def test_descargar_archivo_id_inexistente():
    usuario = override_get_current_user()
    app.dependency_overrides[get_current_user] = lambda: usuario

    with patch("app.routes.file_routes.file_services.obtener_archivo_permisos") as mock_obtener:
        mock_obtener.side_effect = ArchivoNoEncontradoException()

        id_random: uuid.UUID = uuid.uuid4()

        response = client.get(f"/api/files/{id_random}")

    assert response.status_code == 404
    assert response.json() == {
        "detail": f"No se ha encontrado el archivo con id {id_random}"
    }

    app.dependency_overrides.clear()


# Integración
def test_descargar_archivo_existente():
    usuario = override_get_current_user()
    app.dependency_overrides[get_current_user] = lambda: usuario

    RUTA = Path("uploads")
    RUTA.mkdir(exist_ok=True)
    os.makedirs("uploads", exist_ok=True)

    # Crear el archivo falso porque uso FileResponse que devuelve el archivo existente (después del test se borra)
    with open("uploads/testing.txt", "w") as f:
        f.write("Testingggg")

    archivo_falso = File(
        id=uuid.uuid4(),
        nombre_original="testing.txt",
        path="uploads/testing.txt",
        tamaño_bytes=10,
        fecha_creacion="2026-02-15T10:00:00",
        id_usuario=usuario.id,
        usuario=usuario
    )

    with patch("app.routes.file_routes.file_services.obtener_archivo_permisos") as mock_obtener:
        mock_obtener.return_value = archivo_falso

        id_random: uuid.UUID = uuid.uuid4()

        response = client.get(f"/api/files/{id_random}")

    assert response.status_code == 200

    app.dependency_overrides.clear()
    os.remove("uploads/testing.txt")


def test_descargar_archivo_s3_devuelve_json():
    app.dependency_overrides[get_current_user] = override_get_current_user

    id_archivo = uuid.uuid4()
    url = "https://bucket.example.com/archivo.txt?X-Amz-Signature=firma"
    nombre_original = "informe.txt"

    with patch("app.routes.file_routes.file_services.descargar_archivo") as mock_descargar:
        mock_descargar.return_value = DescargaArchivo(
            url_descarga=url, nombre_original=nombre_original, es_s3=True
        )

        response = client.get(f"/api/files/{id_archivo}")

    assert response.status_code == 200
    assert response.json() == {"url": url, "nombre_original": nombre_original}
    
    app.dependency_overrides.clear()


def test_descargar_archivo_s3_fuerza_attachment_y_octet_stream():
    with patch("app.services.storage._obtener_cliente_s3") as mock_get_s3:
        mock_s3 = mock_get_s3.return_value
        mock_s3.generate_presigned_url.return_value = "https://bucket.example.com/signed"

        resultado = st.descargar_archivo_storage(
            path_archivo="s3://mi-bucket/usuario/archivo.svg",
            nombre_original="logo.svg",
        )

    assert resultado == st.DescargaStorage(
        url_descarga="https://bucket.example.com/signed", es_s3=True
    )
    mock_s3.generate_presigned_url.assert_called_once_with(
        "get_object",
        Params={
            "Bucket": "mi-bucket",
            "Key": "usuario/archivo.svg",
            "ResponseContentDisposition": 'attachment; filename="logo.svg"',
            "ResponseContentType": "application/octet-stream",
        },
        ExpiresIn=120,
    )


def test_descargar_archivo_s3_sanitiza_nombre_content_disposition():
    with patch("app.services.storage._obtener_cliente_s3") as mock_get_s3:
        mock_s3 = mock_get_s3.return_value
        mock_s3.generate_presigned_url.return_value = "https://bucket.example.com/signed"

        st.descargar_archivo_storage(
            path_archivo="s3://mi-bucket/usuario/archivo.html",
            nombre_original='evil"name\r\nX-Test: 1.html',
        )

    params = mock_s3.generate_presigned_url.call_args.kwargs["Params"]
    assert params["ResponseContentDisposition"] == (
        'attachment; filename="evil_nameX-Test: 1.html"; '
        "filename*=UTF-8''evil%22nameX-Test%3A%201.html"
    )
    assert params["ResponseContentType"] == "application/octet-stream"


def test_descargar_archivo_s3_nombre_utf8_content_disposition():
    with patch("app.services.storage._obtener_cliente_s3") as mock_get_s3:
        mock_s3 = mock_get_s3.return_value
        mock_s3.generate_presigned_url.return_value = "https://bucket.example.com/signed"

        st.descargar_archivo_storage(
            path_archivo="s3://mi-bucket/usuario/archivo.html",
            nombre_original="diseño.html",
        )

    params = mock_s3.generate_presigned_url.call_args.kwargs["Params"]
    assert params["ResponseContentDisposition"] == (
        'attachment; filename="diseo.html"; filename*=UTF-8\'\'dise%C3%B1o.html'
    )
    assert params["ResponseContentType"] == "application/octet-stream"
