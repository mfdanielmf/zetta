import uuid
from pathlib import Path

from fastapi import UploadFile

from app.config import config
from app.core.s3 import s3
from app.models.user import User

BUCKET_NAME = config.S3_BUCKET_NAME
STORAGE = config.STORAGE_BACKEND
UPLOAD_DIR = Path(config.UPLOAD_DIR)
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


# ARCHIVOS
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

        # Guardar por chunks
        try:
            with file_path.open("wb") as f:
                while True:
                    chunk = archivo.read(1024 * 1024)

                    if not chunk:
                        break

                    f.write(chunk)
        except Exception:
            file_path.unlink(missing_ok=True)
            raise

        return str(file_path)


# CARPETAS
def crear(id_carpeta: uuid.UUID, usuario: User) -> str:
    if STORAGE == "s3":
        ruta_carpeta = f"{usuario.id}/{id_carpeta}"

        return f"s3://{BUCKET_NAME}/{ruta_carpeta}"
    else:
        ruta_usuario = UPLOAD_DIR / str(usuario.id)
        ruta_usuario.mkdir(parents=True, exist_ok=True)

        folder_path = ruta_usuario / str(id_carpeta)
        folder_path.mkdir(parents=True, exist_ok=True)

        return str(folder_path)
