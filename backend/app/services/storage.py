import os
import shutil
import uuid
from pathlib import Path
from shutil import copyfileobj
from typing import BinaryIO, NamedTuple
from urllib.parse import quote

from botocore.exceptions import BotoCoreError, ClientError
from fastapi import UploadFile

from app.config import config
from app.models.exceptions import (
    ArchivoNoEncontradoException,
    EliminarDiscoException,
    MovimientoStorageException,
)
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


def ruta_raiz_usuario(usuario: User) -> str:
    if STORAGE == "s3":
        return f"s3://{BUCKET_NAME}/{usuario.id}"
    return str(UPLOAD_DIR / str(usuario.id))


# Para mover un elemento, copiamos al destino el elemento y luego eliminamos la copia del destino antiguo
def copiar_item_storage(origen: str, destino: str, es_carpeta: bool) -> None:
    try:
        if not _es_path_s3(destino):
            if es_carpeta:
                directorio = Path(destino)
            else:
                directorio = Path(destino).parent

            directorio.mkdir(parents=True, exist_ok=True)

        if es_carpeta:
            return

        if _es_path_s3(origen):
            bucket, key = _extraer_path_s3(path=origen)
            s3 = _obtener_cliente_s3()

            if _es_path_s3(destino):
                bucket_destino, key_destino = _extraer_path_s3(path=destino)

                s3.copy(
                    CopySource={"Bucket": bucket, "Key": key},
                    Bucket=bucket_destino,
                    Key=key_destino,
                )
            else:
                s3.download_file(Bucket=bucket, Key=key, Filename=destino)

        elif _es_path_s3(destino):
            bucket, key = _extraer_path_s3(path=destino)

            _obtener_cliente_s3().upload_file(Filename=origen, Bucket=bucket, Key=key)
        else:
            shutil.copy2(src=origen, dst=destino)

    except Exception:
        raise MovimientoStorageException(
            "Error al copiar el elemento en el almacenamiento"
        )


def limpiar_movimiento(path: str, es_carpeta: bool, mensaje_error: str) -> None:
    try:
        if es_carpeta:
            _eliminar_path_carpeta(path)
        else:
            _eliminar_path_archivo(path)

    except EliminarDiscoException:
        raise MovimientoStorageException(mensaje_error)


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

    if _es_path_s3(carpeta.path):
        bucket, ruta_carpeta = _extraer_path_s3(carpeta.path)
        ruta_archivo = f"{ruta_carpeta}/{id_archivo}.{extension}"

        _obtener_cliente_s3().upload_fileobj(
            Fileobj=archivo, Bucket=bucket, Key=ruta_archivo
        )

        return f"s3://{bucket}/{ruta_archivo}"

    else:
        ruta_archivo = Path(carpeta.path) / f"{id_archivo}.{extension}"
        ruta_archivo.parent.mkdir(parents=True, exist_ok=True)

        _guardar_archivo_sync(ruta_archivo, archivo)

        return str(ruta_archivo)


def eliminar_archivo_storage(archivo: File) -> None:
    """
    EliminarDiscoException
    """
    _eliminar_path_archivo(archivo.path)


def _eliminar_path_archivo(path: str) -> None:
    try:
        if _es_path_s3(path):
            bucket, key = _extraer_path_s3(path)

            _obtener_cliente_s3().delete_object(Bucket=bucket, Key=key)
        else:
            if os.path.exists(path):
                os.remove(path)

    except Exception:
        raise EliminarDiscoException("Error al eliminar el archivo del almacenamiento")


def _construir_content_disposition(nombre: str) -> str:
    nombre_limpio = (
        nombre.replace("\r", "")
        .replace("\n", "")
        .replace("/", "_")
        .replace("\\", "_")
    )
    nombre_ascii = (
        nombre_limpio.encode("ascii", "ignore").decode("ascii").replace('"', "_")
    )
    if not nombre_ascii:
        nombre_ascii = "download"
    nombre_codificado = quote(nombre_limpio, safe="")
    if nombre_ascii == nombre_limpio:
        return f'attachment; filename="{nombre_ascii}"'
    return (
        f'attachment; filename="{nombre_ascii}"; '
        f"filename*=UTF-8''{nombre_codificado}"
    )


def descargar_archivo_storage(
    path_archivo: str, nombre_original: str
) -> DescargaStorage:
    """
    ArchivoNoEncontradoException
    """
    # En modo s3 generamos url presigned para evitar enviar el archivo desde el back y que lo pida el front directamente
    if _es_path_s3(path_archivo):
        bucket, key = _extraer_path_s3(path_archivo)

        url_descarga = _obtener_cliente_s3().generate_presigned_url(
            "get_object",
            Params={
                "Bucket": bucket,
                "Key": key,
                "ResponseContentDisposition": _construir_content_disposition(
                    nombre_original
                ),
                "ResponseContentType": "application/octet-stream",
            },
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

    if path_carpeta_padre is not None:
        if _es_path_s3(path_carpeta_padre):
            return f"{path_carpeta_padre}/{id_carpeta}"

        ruta_padre = Path(path_carpeta_padre)
    else:
        if STORAGE == "s3":
            return f"s3://{BUCKET_NAME}/{usuario.id}/{id_carpeta}"

        ruta_padre = UPLOAD_DIR / str(usuario.id)

    folder_path = ruta_padre / str(id_carpeta)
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
    _eliminar_path_carpeta(carpeta.path)


def _eliminar_path_carpeta(path: str) -> None:
    if _es_path_s3(path):
        bucket, path_s3 = _extraer_path_s3(path)

        try:
            s3 = _obtener_cliente_s3()
            # Borramos los objetos del prefijo en lotes de hasta 1000 para evitar huérfanos.
            while True:
                response = s3.list_objects_v2(Bucket=bucket, Prefix=path_s3 + "/")

                items = []

                for item in response.get("Contents", []):
                    items.append({"Key": item["Key"]})

                if not items:
                    return

                resultado = s3.delete_objects(
                    Bucket=bucket, Delete={"Objects": items, "Quiet": True}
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
