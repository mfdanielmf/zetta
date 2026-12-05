import os
import shutil
import uuid
from pathlib import Path
from shutil import copyfileobj
from typing import BinaryIO, NamedTuple

from botocore.exceptions import BotoCoreError, ClientError
from fastapi import UploadFile

from app.config import config
from app.models.exceptions import ArchivoNoEncontradoException, EliminarDiscoException
from app.models.file import File
from app.models.folder import Folder
from app.models.user import User

BUCKET_NAME = config.S3_BUCKET_NAME
STORAGE = config.STORAGE_BACKEND
UPLOAD_DIR = Path(config.UPLOAD_DIR)
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


class DescargaStorage(NamedTuple):
    url_descarga: str
    es_s3: bool


class PathS3(NamedTuple):
    bucket_name: str
    key: str


def _obtener_cliente_s3():
    from app.core.s3 import s3

    return s3


def _extraer_path_s3(path: str) -> PathS3:
    bucket, key = path.removeprefix("s3://").split("/", 1)

    return PathS3(bucket_name=bucket, key=key)


def _es_path_s3(path: str) -> bool:
    return path.startswith("s3://")


# ARCHIVOS
def _guardar_archivo_sync(file_path: Path, archivo: BinaryIO) -> None:
    # Guardar por chunks
    f = None
    try:
        with file_path.open("wb") as f:
            while True:
                chunk = archivo.read(1024 * 1024)

                if not chunk:
                    break

                f.write(chunk)
    except Exception:
        if f is not None:
            file_path.unlink(missing_ok=True)
        raise


def guardar(file_upload: UploadFile, id_archivo: uuid.UUID, usuario: User) -> str:
    nombre_original = file_upload.filename
    extension = nombre_original.split(".").pop()  # png, jpg, txt...
    archivo = file_upload.file

    if STORAGE == "s3":
        ruta_guardado = f"{usuario.id}/{id_archivo}.{extension}"

        _obtener_cliente_s3().upload_fileobj(
            Fileobj=archivo, Bucket=BUCKET_NAME, Key=ruta_guardado
        )

        return f"s3://{BUCKET_NAME}/{ruta_guardado}"
    else:
        ruta_usuario = UPLOAD_DIR / str(usuario.id)
        ruta_usuario.mkdir(parents=True, exist_ok=True)

        file_path = ruta_usuario / f"{id_archivo}.{extension}"

        _guardar_archivo_sync(file_path, archivo)

        return str(file_path)


def guardar_en_carpeta(
    file_upload: UploadFile, id_archivo: uuid.UUID, carpeta: Folder
) -> str:
    nombre_original = file_upload.filename
    extension = nombre_original.split(".").pop()
    archivo = file_upload.file

    if STORAGE == "s3":
        _, ruta_carpeta = _extraer_path_s3(carpeta.path)
        ruta_archivo = f"{ruta_carpeta}/{id_archivo}.{extension}"

        _obtener_cliente_s3().upload_fileobj(
            Fileobj=archivo, Bucket=BUCKET_NAME, Key=ruta_archivo
        )

        return f"s3://{BUCKET_NAME}/{ruta_archivo}"

    else:
        ruta_archivo = Path(carpeta.path) / f"{id_archivo}.{extension}"
        ruta_archivo.parent.mkdir(parents=True, exist_ok=True)

        _guardar_archivo_sync(ruta_archivo, archivo)

        return str(ruta_archivo)


def eliminar_archivo_storage(archivo: File) -> None:
    """
    EliminarDiscoException
    """
    path: str = archivo.path

    try:
        if _es_path_s3(path):
            _, key = _extraer_path_s3(path)

            _obtener_cliente_s3().delete_object(Bucket=BUCKET_NAME, Key=key)
        else:
            if os.path.exists(path):
                os.remove(path)

    except Exception:
        raise EliminarDiscoException("Error al eliminar el archivo del almacenamiento")


def descargar_archivo_storage(path_archivo: str) -> DescargaStorage:
    """
    ArchivoNoEncontradoException
    """
    # En modo s3 generamos url presigned para evitar enviar el archivo desde el back y que lo pida el front directamente
    if _es_path_s3(path_archivo):
        bucket, key = _extraer_path_s3(path_archivo)

        url_descarga = _obtener_cliente_s3().generate_presigned_url(
            "get_object",
            Params={"Bucket": bucket, "Key": key},
            ExpiresIn=120,  # 2 min
        )

        return DescargaStorage(url_descarga=url_descarga, es_s3=True)
    else:
        if not os.path.exists(path_archivo):
            raise ArchivoNoEncontradoException()

        return DescargaStorage(url_descarga=path_archivo, es_s3=False)


# CARPETAS
def crear(
    id_carpeta: uuid.UUID, usuario: User, path_carpeta_padre: str | None = None
) -> str:
    """
    Tanto carpeta anidada como carpeta en la raíz
    """

    if STORAGE == "s3":
        # Antes de llegar a esta función obtenemos la carpeta padre si existe, por lo que tenemos acceso al path siempre
        if path_carpeta_padre:
            ruta_carpeta = f"{path_carpeta_padre}/{id_carpeta}"

            # La carpeta padre ya tiene s3:// así que la devolvemos tal cual
            return str(ruta_carpeta)

        ruta_carpeta = f"{usuario.id}/{id_carpeta}"

        return f"s3://{BUCKET_NAME}/{ruta_carpeta}"
    else:
        if path_carpeta_padre:
            folder_path = Path(path_carpeta_padre) / str(id_carpeta)
        else:
            ruta_usuario = UPLOAD_DIR / str(usuario.id)
            ruta_usuario.mkdir(parents=True, exist_ok=True)

            folder_path = ruta_usuario / str(id_carpeta)

        folder_path.mkdir(parents=True, exist_ok=True)

        return str(folder_path)


def descargar_item_s3(path_item: str, destino: Path) -> Path:
    """
    Copia archivo de s3 a un archivo temporal del back para añadirlo a zip
    """
    bucket, key = _extraer_path_s3(path_item)
    response = _obtener_cliente_s3().get_object(Bucket=bucket, Key=key)

    archivo = response["Body"]

    try:
        with destino.open("wb") as destinowb:
            copyfileobj(archivo, destinowb, length=1024 * 1024)
    finally:
        archivo.close()

    return destino


def eliminar_carpeta_storage(carpeta: Folder):
    """
    EliminarDiscoException
    """
    path: str = carpeta.path

    if _es_path_s3(path):
        _, path_s3 = _extraer_path_s3(path)

        try:
            s3 = _obtener_cliente_s3()
            # Borramos los objetos del prefijo en lotes de hasta 1000 para evitar huérfanos.
            while True:
                response = s3.list_objects_v2(Bucket=BUCKET_NAME, Prefix=path_s3 + "/")

                items = []

                for item in response.get("Contents", []):
                    items.append({"Key": item["Key"]})

                if not items:
                    return

                resultado = s3.delete_objects(
                    Bucket=BUCKET_NAME, Delete={"Objects": items, "Quiet": True}
                )

                if resultado.get("Errors"):
                    raise EliminarDiscoException(
                        "Error al eliminar la carpeta del almacenamiento"
                    )
        except (BotoCoreError, ClientError) as e1:
            raise EliminarDiscoException(str(e1))

    else:
        try:
            if os.path.exists(path):
                shutil.rmtree(path=path)
        except Exception:
            raise EliminarDiscoException(
                "Error al eliminar la carpeta del almacenamiento"
            )
