import uuid
from pathlib import Path
from typing import BinaryIO

from fastapi import UploadFile

from app.config import config
from app.core.s3 import s3
from app.models.folder import Folder
from app.models.user import User

BUCKET_NAME = config.S3_BUCKET_NAME
STORAGE = config.STORAGE_BACKEND
UPLOAD_DIR = Path(config.UPLOAD_DIR)
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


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

        s3.upload_fileobj(Fileobj=archivo, Bucket=BUCKET_NAME, Key=ruta_guardado)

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
        # Del path de la carpeta tenemos que quitar el prefix de s3 y el nombre del bucket
        ruta_carpeta = carpeta.path.removeprefix("s3://").split("/", 1)[1]
        ruta_archivo = f"{ruta_carpeta}/{id_archivo}.{extension}"

        print(ruta_carpeta, ruta_archivo)

        s3.upload_fileobj(Fileobj=archivo, Bucket=BUCKET_NAME, Key=ruta_archivo)

        return f"s3://{BUCKET_NAME}/{ruta_archivo}"

    else:
        ruta_archivo = Path(carpeta.path) / f"{id_archivo}.{extension}"
        ruta_archivo.parent.mkdir(parents=True, exist_ok=True)

        _guardar_archivo_sync(ruta_archivo, archivo)

        return str(ruta_archivo)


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
