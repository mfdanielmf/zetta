import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.file_schemas import FileBase
from app.utils.path_security import MAX_LONGITUD_NOMBRE, validar_nombre


class FolderRequest(BaseModel):
    nombre_carpeta: str = Field(min_length=1, max_length=MAX_LONGITUD_NOMBRE)

    @field_validator("nombre_carpeta", mode="after")
    @classmethod
    def validar_nombre_carpeta(cls, v: str) -> str:
        return validar_nombre(v)


class FolderBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    nombre_original: str
    fecha_creacion: datetime
    id_usuario: uuid.UUID
    nombre_usuario: str
    id_carpeta: uuid.UUID | None = None
    fecha_eliminacion: datetime | None = None


class FolderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    msg: str
    carpeta: FolderBase


class UploadFileFolderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    msg: str
    archivos: list[FileBase]


class AddFolderTrashResponse(FolderResponse):
    pass


class RestoreFolderResponse(FolderResponse):
    pass


class DeleteFolderPermanentResponse(BaseModel):
    msg: str = "Carpeta eliminada correctamente"


class PaginatedFolderResponse(BaseModel):
    items: list[FolderBase]
    total: int
    pagina: int
    limite: int
