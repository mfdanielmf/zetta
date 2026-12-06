from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy.orm import Session

from app.config import config
from app.models.folder import Folder
from app.repositories import multiple_repo, trash_repo
from app.services import storage


def _get_limite_papelera() -> datetime:
    return datetime.now(UTC) - timedelta(days=config.DIAS_PAPELERA)


def _tiene_padre_caducado(
    carpeta_padre: Folder | None, ids_caducados: list[UUID]
) -> bool:
    while carpeta_padre is not None:
        if carpeta_padre.id in ids_caducados:
            return True

        carpeta_padre = carpeta_padre.carpeta

    return False


def eliminar_data_papelera(db: Session) -> None:
    """
    EliminarDiscoException
    """
    limite_papelera = _get_limite_papelera()

    carpetas = trash_repo.get_folders_trash_delete(
        db=db, limite_papelera=limite_papelera
    )
    archivos = trash_repo.get_files_trash_delete(db=db, limite_papelera=limite_papelera)

    ids_caducados: list[UUID] = []

    for carpeta in carpetas:
        ids_caducados.append(carpeta.id)

    # El borrado de una carpeta abarca su árbol tanto en storage como en la base de datos.

    carpetas_eliminar = []

    for carpeta in carpetas:
        if not _tiene_padre_caducado(
            carpeta_padre=carpeta.carpeta, ids_caducados=ids_caducados
        ):
            carpetas_eliminar.append(carpeta)

    archivos_eliminar = []

    for archivo in archivos:
        if not _tiene_padre_caducado(
            carpeta_padre=archivo.carpeta, ids_caducados=ids_caducados
        ):
            archivos_eliminar.append(archivo)

    # Eliminamos de disco / s3
    for carpeta in carpetas_eliminar:
        storage.eliminar_carpeta_storage(carpeta=carpeta)

    for archivo in archivos_eliminar:
        storage.eliminar_archivo_storage(archivo=archivo)

    # Eliminamos de la base de datos cuando estén borrados
    for carpeta in carpetas_eliminar:
        multiple_repo.delete_folder(carpeta=carpeta, db=db)

    for archivo in archivos_eliminar:
        multiple_repo.delete_file(archivo=archivo, db=db)

    db.commit()
