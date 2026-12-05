from os import SEEK_END

from fastapi import UploadFile

from app.config import config
from app.models.exceptions import (
    TamañoExcedidoException,
    TipoArchivoNoPermitidoException,
)


def validar_archivo(file_upload: UploadFile) -> int:
    """
    TipoArchivoNoPermitido
    """
    nombre: str = file_upload.filename or ""

    extension: str = nombre.rsplit(".", 1)[-1].lower().strip() if "." in nombre else ""

    if not extension:
        raise TipoArchivoNoPermitidoException("El archivo no tiene extensión")

    if extension not in config.ALLOWED_EXTENSIONS:
        raise TipoArchivoNoPermitidoException(f"Extensión '.{extension}' no permitida")

    try:
        tamano = file_upload.file.seek(0, SEEK_END)

        file_upload.file.seek(0)
    except Exception:
        raise TamañoExcedidoException("No se pudo verificar el tamaño del archivo")

    if tamano > config.TAMANO_LIMITE:
        raise TamañoExcedidoException("Has excedido el tamaño máximo de subida")

    return tamano
