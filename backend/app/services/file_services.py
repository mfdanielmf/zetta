import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import NamedTuple

from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.config import config
from app.core.logging_config import logger
from app.models import exceptions as ex
from app.models.file import File
from app.models.folder import Folder
from app.models.user import User
from app.repositories import file_repo, folder_repo, shared_file_repo
from app.services import folder_services
from app.services import storage as st
from app.utils.upload_validation import validar_archivo

UPLOAD_DIR = Path(config.UPLOAD_DIR)
UPLOAD_DIR.mkdir(exist_ok=True)


class DescargaArchivo(NamedTuple):
    url_descarga: str
    nombre_original: str
    es_s3: bool


def obtener_archivo_id(id: uuid.UUID, usuario: User, db: Session) -> File:
    """
    ArchivoNoEncontradoException
    """
    archivo: File | None = file_repo.get_file_by_id_and_user(
        id=id, usuario=usuario, db=db
    )

    if not archivo:
        raise ex.ArchivoNoEncontradoException(
            f"No se ha encontrado el archivo con id {id}"
        )

    return archivo


def obtener_archivo_papelera(id_archivo: uuid.UUID, usuario: User, db: Session) -> File:
    """
    ArchivoNoEncontradoException
    """
    archivo: File | None = file_repo.get_file_trash(
        id_archivo=id_archivo, id_usuario=usuario.id, db=db
    )

    if not archivo:
        raise ex.ArchivoNoEncontradoException(
            f"No se ha encontrado el archivo con id {id_archivo}"
        )

    return archivo


def obtener_archivos_papelera_raiz(usuario: User, db: Session) -> list[File]:
    return file_repo.get_all_files_trash_raiz(id_usuario=usuario.id, db=db)


def guardar_archivos(
    file_uploads: list[UploadFile], db: Session, usuario: User
) -> list[File]:
    """
    TamañoExcedidoException, CuotaExcedidaException, NombreYaUsadoException,
    TipoArchivoNoPermitidoException, NombreInvalidoException
    """
    archivos_preparados: list[tuple[UploadFile, int, str]] = []
    nombres_en_lote: set[str] = set()

    # Validar todo el lote antes de escribir en storage o en BD.
    for file_upload in file_uploads:
        tamano = validar_archivo(file_upload)
        nombre_original: str = file_upload.filename

        if nombre_original in nombres_en_lote:
            raise ex.NombreYaUsadoException(
                f"Ya hay un archivo con el nombre '{nombre_original}'. Cambia el nombre"
            )

        nombres_en_lote.add(nombre_original)
        archivos_preparados.append((file_upload, tamano, nombre_original))

    folder_repo.bloquear_arbol_usuario(usuario=usuario, db=db)

    for _, _, nombre_original in archivos_preparados:
        if file_repo.get_file_by_name_in_folder(
            nombre_original=nombre_original, usuario=usuario, db=db
        ):
            raise ex.NombreYaUsadoException(
                f"Ya hay un archivo con el nombre '{nombre_original}'. Cambia el nombre"
            )

    tamano_total_lote = 0
    for _, tamano, _ in archivos_preparados:
        tamano_total_lote += tamano

    espacio_usado = file_repo.get_espacio_usado_usuario(id_usuario=usuario.id, db=db)

    if espacio_usado + tamano_total_lote > config.CUOTA_USUARIO_BYTES:
        raise ex.CuotaExcedidaException(
            "Has excedido tu cuota máxima de almacenamiento"
        )

    archivos_creados: list[File] = []
    try:
        for file_upload, tamano, nombre_original in archivos_preparados:
            id_archivo = uuid.uuid4()

            ruta_guardado = st.guardar(
                file_upload=file_upload, id_archivo=id_archivo, usuario=usuario
            )

            archivo = File(
                id=id_archivo,
                nombre_original=nombre_original,
                path=str(ruta_guardado),
                id_usuario=usuario.id,
                tamaño_bytes=tamano,
            )

            archivos_creados.append(archivo)
            db.add(archivo)

        db.commit()
    except Exception:
        db.rollback()

        for archivo in archivos_creados:
            try:
                st.eliminar_archivo_storage(archivo=archivo)
            except ex.EliminarDiscoException:
                logger.exception(
                    "No se pudo limpiar el archivo huérfano '%s' en storage tras error en subida",
                    archivo.path,
                )
        raise

    for archivo in archivos_creados:
        db.refresh(archivo)

    return archivos_creados


def descargar_archivo(
    id_archivo: uuid.UUID, usuario: User, db: Session
) -> DescargaArchivo:
    """
    ArchivoNoEncontradoException
    """
    archivo: File = obtener_archivo_permisos(
        id_archivo=id_archivo, usuario=usuario, db=db
    )

    url_descarga, es_s3 = st.descargar_archivo_storage(
        path_archivo=archivo.path, nombre_original=archivo.nombre_original
    )

    return DescargaArchivo(
        url_descarga=url_descarga, nombre_original=archivo.nombre_original, es_s3=es_s3
    )


def obtener_archivos_usuario(usuario: User, db: Session) -> list[File]:
    return file_repo.get_files_raiz(id_usuario=usuario.id, db=db)


def obtener_archivos_carpeta(
    id_carpeta: uuid.UUID, db: Session, usuario: User
) -> list[File]:
    """
    CarpetaNoEncontradaException
    """
    carpeta: Folder = folder_services.obtener_carpeta_usuario_permisos(
        id_carpeta=id_carpeta, usuario=usuario, db=db
    )

    return carpeta.archivos


def añadir_archivo_papelera(id_archivo: uuid.UUID, usuario: User, db: Session) -> File:
    """
    ArchivoNoEncontradoException, ArchivoPapeleraException
    """
    if file_repo.get_file_trash(id_archivo=id_archivo, id_usuario=usuario.id, db=db):
        raise ex.ArchivoPapeleraException()

    archivo: File = obtener_archivo_id(id=id_archivo, db=db, usuario=usuario)
    archivo.fecha_eliminacion = datetime.now(UTC)

    return file_repo.update_file(archivo=archivo, db=db)


def restaurar_archivo_papelera(
    id_archivo: uuid.UUID, usuario: User, db: Session
) -> File:
    """
    ArchivoNoEncontradoException
    """
    archivo: File = obtener_archivo_papelera(
        id_archivo=id_archivo, db=db, usuario=usuario
    )
    archivo.fecha_eliminacion = None

    return file_repo.update_file(archivo=archivo, db=db)


def obtener_archivos_carpeta_papelera(
    id_carpeta: uuid.UUID, usuario: User, db: Session
) -> list[File]:
    """
    CarpetaNoEncontradaException
    """
    carpeta: Folder = folder_services.obtener_carpeta_papelera(
        id_carpeta=id_carpeta, usuario=usuario, db=db
    )

    return carpeta.archivos


def eliminar_archivo_permanente(id_archivo: uuid.UUID, usuario: User, db: Session):
    """
    ArchivoNoEncontradoException, EliminarDiscoException
    """
    archivo: File = obtener_archivo_papelera(
        id_archivo=id_archivo, usuario=usuario, db=db
    )

    st.eliminar_archivo_storage(archivo=archivo)

    file_repo.delete_file(archivo=archivo, db=db)


def obtener_archivo_permisos(id_archivo: uuid.UUID, usuario: User, db: Session) -> File:
    """
    ArchivoNoEncontradoException
    """
    archivo: File | None = file_repo.get_file_by_id(id_archivo=id_archivo, db=db)

    if archivo is None or archivo.fecha_eliminacion is not None:
        raise ex.ArchivoNoEncontradoException(
            f"No se ha encontrado el archivo con id {id_archivo}"
        )

    if archivo.id_usuario == usuario.id:
        return archivo

    if shared_file_repo.get_shared_file(
        id_archivo=id_archivo, id_receptor=usuario.id, db=db
    ):
        return archivo

    # Miramos si el archivo está dentro de una carpeta compartida
    try:
        if archivo.id_carpeta:
            folder_services.obtener_carpeta_usuario_permisos(
                id_carpeta=archivo.id_carpeta, usuario=usuario, db=db
            )

            # Si la carpeta no lanza excepción, tiene permisos
            return archivo
    except ex.CarpetaNoEncontradaException:
        raise ex.ArchivoNoEncontradoException(
            f"No se ha encontrado el archivo con id {id_archivo}"
        )

    raise ex.ArchivoNoEncontradoException(
        f"No se ha encontrado el archivo con id {id_archivo}"
    )


def obtener_archivos_usuario_paginados(
    usuario: User, db: Session, pagina: int, limite: int
) -> tuple[int, list[File]]:
    offset: int = (pagina - 1) * limite

    return file_repo.get_files_raiz_paginados(
        id_usuario=usuario.id, db=db, offset=offset, limit=limite
    )


def obtener_archivos_papelera_raiz_paginados(
    usuario: User, db: Session, pagina: int, limite: int
) -> tuple[int, list[File]]:
    offset: int = (pagina - 1) * limite

    return file_repo.get_all_files_trash_raiz_paginados(
        id_usuario=usuario.id, db=db, offset=offset, limit=limite
    )


def obtener_archivos_carpeta_papelera_paginados(
    id_carpeta: uuid.UUID, usuario: User, db: Session, pagina: int, limite: int
) -> tuple[int, list[File]]:
    """
    CarpetaNoEncontradaException
    """
    carpeta: Folder = folder_services.obtener_carpeta_papelera(
        id_carpeta=id_carpeta, usuario=usuario, db=db
    )

    offset: int = (pagina - 1) * limite

    return file_repo.get_all_files_in_folder_paginados(
        id_carpeta=carpeta.id, db=db, id_usuario=usuario.id, offset=offset, limit=limite
    )


def obtener_archivos_carpeta_paginados(
    id_carpeta: uuid.UUID, db: Session, usuario: User, pagina: int, limite: int
) -> tuple[int, list[File]]:
    """
    CarpetaNoEncontradaException
    """
    carpeta: Folder = folder_services.obtener_carpeta_usuario_permisos(
        id_carpeta=id_carpeta, usuario=usuario, db=db
    )

    offset: int = (pagina - 1) * limite

    return file_repo.get_all_files_in_folder_paginados(
        id_carpeta=carpeta.id, db=db, id_usuario=usuario.id, offset=offset, limit=limite
    )
