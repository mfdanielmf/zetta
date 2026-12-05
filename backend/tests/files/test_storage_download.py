from io import BytesIO
from unittest.mock import patch

from app.services import storage


def test_descargas_s3_usan_el_bucket_guardado(tmp_path):
    key = "usuario/carpeta/archivo.pdf"
    path = f"s3://bucket-anterior/{key}"
    destino = tmp_path / "archivo.pdf"

    with (
        patch.object(storage, "BUCKET_NAME", "bucket-actual"),
        patch.object(storage, "s3") as s3,
    ):
        s3.get_object.return_value = {"Body": BytesIO(b"contenido")}

        descarga = storage.descargar_archivo_storage(path)
        assert descarga == storage.DescargaStorage(
            s3.generate_presigned_url.return_value, es_s3=True
        )
        s3.generate_presigned_url.assert_called_once_with(
            "get_object",
            Params={"Bucket": "bucket-anterior", "Key": key},
            ExpiresIn=120,
        )

        assert storage.descargar_item_s3(path, destino) == destino
        s3.get_object.assert_called_once_with(Bucket="bucket-anterior", Key=key)
        assert destino.read_bytes() == b"contenido"
