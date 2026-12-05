import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class FileBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    nombre_original: str
    fecha_creacion: datetime
    tamaño_bytes: int
    id_usuario: uuid.UUID
    id_carpeta: uuid.UUID | None = None
    nombre_usuario: str
    fecha_eliminacion: datetime | None = None


class FileResponse(BaseModel):
    msg: str
    archivos: list[FileBase]


class AddFileTrashResponse(BaseModel):
    msg: str
    archivo: FileBase


class RestoreFileResponse(AddFileTrashResponse):
    pass


class DeleteFilePermanentResponse(BaseModel):
    msg: str = "Archivo eliminado correctamente"


class PaginatedFileResponse(BaseModel):
    items: list[FileBase]
    total: int
    pagina: int
    limite: int


class DescargarArchivoResponse(BaseModel):
    url: str
    nombre_original: str
