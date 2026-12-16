from typing import Literal
from uuid import UUID

from sqlalchemy.orm import Session

from app.models import exceptions as ex
from app.models.archivo_compartido import ArchivoCompartido
from app.models.carpeta_compartida import CarpetaCompartida
from app.models.file import File
from app.models.folder import Folder
from app.models.user import User
from app.repositories import (
    file_repo,
    folder_repo,
    item_repo,
    shared_file_repo,
    shared_folder_repo,
)
from app.services import folder_services, storage


def mover_item(
    id_item: UUID,
    id_carpeta_destino: UUID | None,
    tipo: Literal["archivo", "carpeta"],
    usuario: User,
    db: Session,
) -> None:
    folder_repo.bloquear_arbol_usuario(usuario=usuario, db=db)

    if tipo == "carpeta":
        es_carpeta = True
        modelo = Folder
    else:
        es_carpeta = False
        modelo = File

    item = item_repo.get_item_activo(
        modelo=modelo, id_item=id_item, usuario=usuario, db=db
    )

    if item is None:
        raise ex.ArchivoNoEncontradoException(
            f"No se ha encontrado el elemento con id {id_item}"
        )

    if id_carpeta_destino is None:
        ruta_carpeta_destino = storage.ruta_raiz_usuario(usuario=usuario)
    else:
        destino = folder_services.obtener_carpeta_usuario_id(
            id_carpeta=id_carpeta_destino, usuario=usuario, db=db
        )
        ruta_carpeta_destino = destino.path

    ruta_original = item.path
    prefijo = f"{ruta_original}/"

    if es_carpeta and (
        id_carpeta_destino == item.id or ruta_carpeta_destino.startswith(prefijo)
    ):
        raise ex.MovimientoInvalidoException(
            "No puedes mover una carpeta dentro de sí misma o de una subcarpeta"
        )

    if item_repo.hay_padre_en_papelera(
        ruta_origen=ruta_original,
        ruta_destino=ruta_carpeta_destino,
        usuario=usuario,
        db=db,
    ):
        raise ex.CarpetaNoEncontradaException(
            "El origen o el destino está dentro de una carpeta en la papelera"
        )

    if item.id_carpeta == id_carpeta_destino:
        return

    if item_repo.existe_nombre_en_carpeta(
        modelo=modelo,
        nombre=item.nombre_original,
        id_carpeta_destino=id_carpeta_destino,
        usuario=usuario,
        db=db,
    ):
        raise ex.NombreYaUsadoException(
            f"Ya existe un elemento con el nombre '{item.nombre_original}' en la carpeta destino"
        )

    ruta_destino = f"{ruta_carpeta_destino}/{ruta_original.rsplit('/', 1)[-1]}"

    elementos: list[File | Folder] = [item]

    if isinstance(item, Folder):
        elementos.extend(item_repo.get_descendientes(carpeta=item, db=db))

    try:
        for elemento in elementos:
            nueva_ruta = ruta_destino + elemento.path.removeprefix(ruta_original)

            storage.copiar_item_storage(
                origen=elemento.path,
                destino=nueva_ruta,
                es_carpeta=isinstance(elemento, Folder),
            )

            elemento.path = nueva_ruta
    except ex.MovimientoStorageException:
        storage.limpiar_movimiento(
            path=ruta_destino,
            es_carpeta=es_carpeta,
            mensaje_error="El movimiento falló y no se pudo limpiar el destino",
        )

        raise

    item_repo.guardar_movimiento(
        item=item, id_carpeta_destino=id_carpeta_destino, db=db
    )

    # Otro movimiento podría volver a ocupar el origen al liberar el bloqueo del commit.
    folder_repo.bloquear_arbol_usuario(usuario=usuario, db=db)
    if not item_repo.item_ocupa_ruta(
        modelo=modelo, id_item=id_item, ruta=ruta_original, db=db
    ):
        storage.limpiar_movimiento(
            path=ruta_original,
            es_carpeta=es_carpeta,
            mensaje_error="El elemento se movió, pero no se pudo limpiar el origen",
        )


def obtener_items_raiz_paginados(
    usuario: User, db: Session, pagina: int, limite: int, busqueda: str | None
) -> tuple[int, list[tuple[Folder, bool] | tuple[File, bool]]]:
    offset: int = (pagina - 1) * limite

    carpetas: list[tuple[Folder, bool]] = folder_repo.get_folders_user_raiz_sorted(
        id_usuario=usuario.id, db=db, busqueda=busqueda
    )
    archivos: list[tuple[File, bool]] = file_repo.get_files_raiz_sorted(
        id_usuario=usuario.id, db=db, busqueda=busqueda
    )

    items: list[tuple[Folder, bool] | tuple[File, bool]] = carpetas + archivos

    total: int = len(items)

    items_paginados = items[offset : offset + limite]

    return total, items_paginados


def obtener_items_carpeta_paginados(
    id_carpeta: UUID,
    usuario: User,
    db: Session,
    pagina: int,
    limite: int,
    busqueda: str | None,
) -> tuple[int, list[tuple[Folder, bool] | tuple[File, bool]]]:
    """
    CarpetaNoEncontradaException
    """
    offset: int = (pagina - 1) * limite

    folder_services.obtener_carpeta_usuario_permisos(
        id_carpeta=id_carpeta, usuario=usuario, db=db
    )

    carpetas: list[tuple[Folder, bool]] = folder_repo.get_folders_inside_folder_sorted(
        id_carpeta=id_carpeta, id_usuario=usuario.id, db=db, busqueda=busqueda
    )
    archivos: list[tuple[File, bool]] = file_repo.get_all_files_in_folder_sorted(
        id_carpeta=id_carpeta, id_usuario=usuario.id, db=db, busqueda=busqueda
    )

    items: list[tuple[Folder, bool] | tuple[File, bool]] = carpetas + archivos

    total: int = len(items)

    items_paginados = items[offset : offset + limite]

    return total, items_paginados


def obtener_items_papelera_paginados(
    usuario: User, db: Session, pagina: int, limite: int, busqueda: str | None
) -> tuple[int, list[Folder | File]]:
    offset: int = (pagina - 1) * limite

    carpetas: list[Folder] = folder_repo.get_all_folders_trash_raiz_sorted(
        id_usuario=usuario.id, db=db, busqueda=busqueda
    )
    archivos: list[File] = file_repo.get_all_files_trash_raiz_sorted(
        id_usuario=usuario.id, db=db, busqueda=busqueda
    )

    items: list[Folder | File] = carpetas + archivos

    total: int = len(items)

    items_paginados = items[offset : offset + limite]

    return total, items_paginados


def obtener_items_carpeta_papelera_paginados(
    id_carpeta: UUID,
    usuario: User,
    db: Session,
    pagina: int,
    limite: int,
    busqueda: str | None,
) -> tuple[int, list[Folder | File]]:
    """
    CarpetaNoEncontradaException
    """
    offset: int = (pagina - 1) * limite

    folder_services.obtener_carpeta_papelera(
        id_carpeta=id_carpeta, usuario=usuario, db=db
    )

    carpetas: list[Folder] = folder_repo.get_folders_inside_folder_trash_sorted(
        id_carpeta=id_carpeta, id_usuario=usuario.id, db=db, busqueda=busqueda
    )
    archivos: list[File] = file_repo.get_all_files_in_folder_trash_sorted(
        id_carpeta=id_carpeta, id_usuario=usuario.id, db=db, busqueda=busqueda
    )

    items: list[Folder | File] = carpetas + archivos

    total: int = len(items)

    items_paginados = items[offset : offset + limite]

    return total, items_paginados


def obtener_items_compartidos_paginados(
    usuario: User, db: Session, pagina: int, limite: int, busqueda: str | None
) -> tuple[int, list[tuple[CarpetaCompartida, bool] | tuple[ArchivoCompartido, bool]]]:
    offset: int = (pagina - 1) * limite

    carpetas: list[tuple[CarpetaCompartida, bool]] = (
        shared_folder_repo.get_all_shared_folders_raiz_sorted(
            id_usuario=usuario.id, db=db, busqueda=busqueda
        )
    )
    archivos: list[tuple[ArchivoCompartido, bool]] = (
        shared_file_repo.get_all_shared_files_raiz_sorted(
            id_usuario=usuario.id, db=db, busqueda=busqueda
        )
    )

    items: list[tuple[CarpetaCompartida, bool] | tuple[ArchivoCompartido, bool]] = (
        carpetas + archivos
    )

    total: int = len(items)

    items_paginados = items[offset : offset + limite]

    return total, items_paginados


def obtener_items_recibidos_paginados(
    usuario: User, db: Session, pagina: int, limite: int, busqueda: str | None
) -> tuple[int, list[tuple[CarpetaCompartida, bool] | tuple[ArchivoCompartido, bool]]]:
    offset: int = (pagina - 1) * limite

    carpetas: list[tuple[CarpetaCompartida, bool]] = (
        shared_folder_repo.get_all_received_folders_raiz_sorted(
            id_usuario=usuario.id, db=db, busqueda=busqueda
        )
    )
    archivos: list[tuple[ArchivoCompartido, bool]] = (
        shared_file_repo.get_all_received_files_raiz_sorted(
            id_usuario=usuario.id, db=db, busqueda=busqueda
        )
    )

    items: list[tuple[CarpetaCompartida, bool] | tuple[ArchivoCompartido, bool]] = (
        carpetas + archivos
    )

    total: int = len(items)

    items_paginados = items[offset : offset + limite]

    return total, items_paginados
