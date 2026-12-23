import os
import tempfile
import uuid
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from itertools import batched
from pathlib import Path

from fastapi import UploadFile
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.config import config
from app.core.logging_config import logger
from app.models import exceptions as ex
from app.models.file import File
from app.models.folder import Folder
from app.models.user import User
from app.repositories import file_repo, folder_repo, shared_folder_repo
from app.services import storage as st
from app.utils.path_security import (
    obtener_nombre_unico_zip,
    sanear_nombre_archivo_zip,
)
from app.utils.upload_validation import validar_archivo

UPLOAD_DIR = Path(config.UPLOAD_DIR)
UPLOAD_DIR.mkdir(exist_ok=True)


def crear_carpeta(nombre: str, usuario: User, db: Session) -> Folder:
    """
    NombreYaUsadoException
    """
    if (
        folder_repo.get_folder_nombre_raiz(
            nombre_carpeta=nombre, id_usuario=usuario.id, db=db
        )
        is not None
    ):
        raise ex.NombreYaUsadoException(
            f"Ya has creado una carpeta con el nombre {nombre}"
        )

    id_carpeta: uuid.UUID = uuid.uuid4()

    ruta_carpeta = st.crear(id_carpeta=id_carpeta, usuario=usuario)

    carpeta: Folder = Folder(
        id=id_carpeta,
        nombre_original=nombre,
        path=str(ruta_carpeta),
        id_usuario=usuario.id,
    )
    carpeta_db: Folder = folder_repo.add_folder(carpeta=carpeta, db=db)

    return carpeta_db


def obtener_carpetas_usuario(usuario: User, db: Session) -> list[Folder]:
    return folder_repo.get_folders_user(id_usuario=usuario.id, db=db)


def obtener_carpetas_usuario_raiz(usuario: User, db: Session) -> list[Folder]:
    return folder_repo.get_folders_user_raiz(id_usuario=usuario.id, db=db)


def obtener_carpetas_dentro_carpeta(
    id_carpeta_padre: uuid.UUID, usuario: User, db: Session
) -> list[Folder]:
    """
    CarpetaNoEncontradaException
    """
    carpeta: Folder = obtener_carpeta_usuario_permisos(
        id_carpeta=id_carpeta_padre, usuario=usuario, db=db
    )

    return carpeta.carpetas


def obtener_carpeta_usuario_id(
    id_carpeta: uuid.UUID, usuario: User, db: Session
) -> Folder:
    """
    CarpetaNoEncontradaException
    """
    carpeta: Folder = folder_repo.get_folder_id_user(
        id=id_carpeta, db=db, usuario=usuario
    )

    if not carpeta:
        raise ex.CarpetaNoEncontradaException(
            f"No se ha encontrado la carpeta con id {id_carpeta}"
        )

    return carpeta


def obtener_carpeta_papelera(
    id_carpeta: uuid.UUID, usuario: User, db: Session
) -> Folder:
    """
    CarpetaNoEncontradaException
    """
    carpeta: Folder = folder_repo.get_folder_trash(
        id_carpeta=id_carpeta, id_usuario=usuario.id, db=db
    )

    if not carpeta:
        raise ex.CarpetaNoEncontradaException(
            f"No se ha encontrado la carpeta con ID {id_carpeta} en la papelera"
        )

    return carpeta


def obtener_carpetas_papelera_raiz(usuario: User, db: Session) -> list[Folder]:
    return folder_repo.get_all_folders_trash_raiz(id_usuario=usuario.id, db=db)


def guardar_archivos_carpeta(
    id_carpeta: uuid.UUID, file_uploads: list[UploadFile], db: Session, usuario: User
) -> list[File]:
    """
    TamañoExcedidoException, CuotaExcedidaException, CarpetaNoEncontradaException,
    NombreYaUsadoException, TipoArchivoNoPermitidoException, NombreInvalidoException
    """
    archivos_preparados: list[tuple[UploadFile, int, str]] = []
    nombres_en_lote: set[str] = set()

    # Validar todo el lote antes de adquirir el bloqueo o escribir en storage/BD.
    for file_upload in file_uploads:
        tamano = validar_archivo(file_upload)
        nombre_original: str = file_upload.filename

        if nombre_original in nombres_en_lote:
            raise ex.NombreYaUsadoException(
                f"Ya existe un archivo con el nombre '{nombre_original}' en el lote"
            )

        nombres_en_lote.add(nombre_original)
        archivos_preparados.append((file_upload, tamano, nombre_original))

    folder_repo.bloquear_arbol_usuario(usuario=usuario, db=db)

    carpeta: Folder = obtener_carpeta_usuario_id(
        id_carpeta=id_carpeta, usuario=usuario, db=db
    )

    for _, _, nombre_original in archivos_preparados:
        if file_repo.get_file_by_name_in_folder(
            nombre_original=nombre_original,
            id_carpeta=carpeta.id,
            usuario=usuario,
            db=db,
        ):
            raise ex.NombreYaUsadoException(
                f"Ya existe un archivo con el nombre '{nombre_original}' en la carpeta '{carpeta.nombre_original}'"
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
            id_file: uuid.UUID = uuid.uuid4()

            file_path = st.guardar_en_carpeta(
                file_upload=file_upload, id_archivo=id_file, carpeta=carpeta
            )

            archivo: File = File(
                id=id_file,
                nombre_original=nombre_original,
                path=str(file_path),
                id_usuario=usuario.id,
                tamaño_bytes=tamano,
                id_carpeta=id_carpeta,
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


def crear_carpeta_anidada(
    id_carpeta_padre: uuid.UUID, nombre: str, usuario: User, db: Session
) -> Folder:
    """
    CarpetaNoEncontradaException, NombreYaUsadoException
    """
    folder_repo.bloquear_arbol_usuario(usuario=usuario, db=db)
    carpeta_padre: Folder | None = folder_repo.get_folder_id_user(
        id=id_carpeta_padre, usuario=usuario, db=db
    )

    if not carpeta_padre:
        raise ex.CarpetaNoEncontradaException(
            f"No se ha encontrado la carpeta con ID {id_carpeta_padre}"
        )

    if folder_repo.get_folder_name_anidada(
        id_carpeta_padre=id_carpeta_padre, nombre_carpeta=nombre, usuario=usuario, db=db
    ):
        raise ex.NombreYaUsadoException(
            f"Ya has creado una carpeta con el nombre {nombre}"
        )

    id_carpeta_nueva: uuid.UUID = uuid.uuid4()

    folder_path = st.crear(
        id_carpeta=id_carpeta_nueva,
        usuario=usuario,
        path_carpeta_padre=carpeta_padre.path,
    )

    carpeta: Folder = Folder(
        id=id_carpeta_nueva,
        nombre_original=nombre,
        path=str(folder_path),
        id_usuario=usuario.id,
        id_carpeta=id_carpeta_padre,
    )
    carpeta_db: Folder = folder_repo.add_folder(carpeta=carpeta, db=db)

    return carpeta_db


def añadir_carpeta_papelera(
    id_carpeta: uuid.UUID, usuario: User, db: Session
) -> Folder:
    """
    CarpetaPapeleraException, CarpetaNoEncontradaException
    """
    folder_repo.bloquear_arbol_usuario(usuario=usuario, db=db)
    if folder_repo.get_folder_trash(
        id_carpeta=id_carpeta, id_usuario=usuario.id, db=db
    ):
        raise ex.CarpetaPapeleraException()

    carpeta: Folder = obtener_carpeta_usuario_id(
        id_carpeta=id_carpeta, usuario=usuario, db=db
    )

    fecha_actual = datetime.now(UTC)
    path_padre: str = carpeta.path

    carpeta.fecha_eliminacion = fecha_actual

    # Actualizar todas las carpetas con el path del padre
    db.query(Folder).filter(
        Folder.id_usuario == usuario.id,
        or_(
            Folder.path == path_padre,
            Folder.path.startswith(f"{path_padre}/", autoescape=True),
        ),
    ).update({Folder.fecha_eliminacion: fecha_actual}, synchronize_session=False)

    # Actualizar todos los archivos con el path del padre
    db.query(File).filter(
        File.id_usuario == usuario.id,
        File.path.startswith(f"{path_padre}/", autoescape=True),
    ).update({File.fecha_eliminacion: fecha_actual}, synchronize_session=False)

    return folder_repo.update_folder(carpeta=carpeta, db=db)


def restaurar_carpeta_papelera(id_carpeta: uuid.UUID, usuario: User, db: Session):
    """
    CarpetaNoEncontradaException
    """
    folder_repo.bloquear_arbol_usuario(usuario=usuario, db=db)
    carpeta: Folder = obtener_carpeta_papelera(
        id_carpeta=id_carpeta, usuario=usuario, db=db
    )

    carpeta.fecha_eliminacion = None
    path_padre: str = carpeta.path

    # Actualizar todas las carpetas con el path del padre
    db.query(Folder).filter(
        Folder.id_usuario == usuario.id,
        or_(
            Folder.path == path_padre,
            Folder.path.startswith(f"{path_padre}/", autoescape=True),
        ),
    ).update({Folder.fecha_eliminacion: None}, synchronize_session=False)

    # Actualizar todos los archivos con el path del padre
    db.query(File).filter(
        File.id_usuario == usuario.id,
        File.path.startswith(f"{path_padre}/", autoescape=True),
    ).update({File.fecha_eliminacion: None}, synchronize_session=False)

    return folder_repo.update_folder(carpeta=carpeta, db=db)


def obtener_carpetas_carpeta_papelera(
    id_carpeta: uuid.UUID, usuario: User, db: Session
) -> list[Folder]:
    """
    CarpetaNoEncontradaException
    """
    carpeta: Folder = obtener_carpeta_papelera(
        id_carpeta=id_carpeta, usuario=usuario, db=db
    )

    return folder_repo.get_folders_inside_folder(
        id_carpeta=carpeta.id, id_usuario=usuario.id, db=db
    )


def eliminar_carpeta_permanente(id_carpeta: uuid.UUID, usuario: User, db: Session):
    """
    CarpetaNoEncontradaException, EliminarDiscoException
    """
    folder_repo.bloquear_arbol_usuario(usuario=usuario, db=db)
    carpeta: Folder = obtener_carpeta_papelera(
        id_carpeta=id_carpeta, usuario=usuario, db=db
    )

    st.eliminar_carpeta_storage(carpeta=carpeta)

    folder_repo.delete_folder(carpeta=carpeta, db=db)


def obtener_carpeta_usuario_permisos(
    id_carpeta: uuid.UUID, usuario: User, db: Session
) -> Folder:
    """
    CarpetaNoEncontradaException
    """
    carpeta: Folder | None = folder_repo.get_folder_id(id_carpeta=id_carpeta, db=db)

    if carpeta is None or carpeta.fecha_eliminacion is not None:
        raise ex.CarpetaNoEncontradaException(
            f"No se ha encontrado la carpeta con id {id_carpeta}"
        )

    # Devolvemos la carpeta si el usuario es el propietario o la carpeta está compartida con él
    if carpeta.id_usuario == usuario.id:
        return carpeta

    carpeta_actual: Folder | None = carpeta

    while carpeta_actual is not None and carpeta_actual.fecha_eliminacion is None:
        if shared_folder_repo.get_shared_folder(
            id_carpeta=carpeta_actual.id, id_receptor=usuario.id, db=db
        ):
            return carpeta

        # Raíz
        if not carpeta_actual.id_carpeta:
            break

        carpeta_actual = folder_repo.get_folder_id(
            id_carpeta=carpeta_actual.id_carpeta, db=db
        )

    raise ex.CarpetaNoEncontradaException(
        f"No se ha encontrado la carpeta con id {id_carpeta}"
    )


def descargar_carpeta(
    id_carpeta: uuid.UUID, usuario: User, db: Session
) -> tuple[str, Folder]:
    """
    CarpetaNoEncontradaException, TamañoZipExcedidoException
    """
    carpeta: Folder = obtener_carpeta_usuario_permisos(
        id_carpeta=id_carpeta, usuario=usuario, db=db
    )

    tamano_total = folder_repo.get_tamano_total_carpeta(carpeta=carpeta, db=db)
    if tamano_total > config.ZIP_TAMANO_LIMITE:
        raise ex.TamañoZipExcedidoException(
            "El tamaño total de la carpeta supera el límite permitido para generar el ZIP"
        )

    fd, zip_path = tempfile.mkstemp(suffix=".zip")
    os.close(fd)

    try:
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zipf:
            añadir_carpeta_a_zip(zipf=zipf, carpeta=carpeta, path_base="")
    except Exception:
        # Eliminar zip si ocurre cualquier error
        if os.path.exists(zip_path):
            os.remove(zip_path)

        raise

    return zip_path, carpeta


def añadir_carpeta_a_zip(
    zipf: zipfile.ZipFile,
    carpeta: Folder,
    path_base: str,
    nombres_usados: set[str] | None = None,
) -> None:
    if nombres_usados is None:
        nombres_usados = set()

    nombre_seguro = sanear_nombre_archivo_zip(carpeta.nombre_original)
    path_actual: str = obtener_nombre_unico_zip(
        nombre=nombre_seguro,
        path_base=path_base,
        nombres_usados=nombres_usados,
        es_carpeta=True,
    )

    # Crear carpeta aunque esté vacía
    zipf.writestr(path_actual, "")

    # (path, arcname)
    archivos_s3: list[tuple[str, str]] = []

    # Añadimos los archivos que tenga la carpeta al zip
    for archivo in carpeta.archivos:
        if archivo.fecha_eliminacion is None:
            nombre_archivo_seguro = sanear_nombre_archivo_zip(archivo.nombre_original)

            arcname = obtener_nombre_unico_zip(
                nombre=nombre_archivo_seguro,
                path_base=path_actual,
                nombres_usados=nombres_usados,
            )

            if archivo.path.startswith("s3://"):
                archivos_s3.append((archivo.path, arcname))

            elif os.path.exists(archivo.path):
                zipf.write(archivo.path, arcname=arcname)

    añadir_archivos_s3_zip(zipf, archivos_s3)

    # Añadimos las carpetas anidadas
    for carpeta_anidada in carpeta.carpetas:
        if carpeta_anidada.fecha_eliminacion is None:
            añadir_carpeta_a_zip(
                zipf=zipf,
                carpeta=carpeta_anidada,
                path_base=path_actual,
                nombres_usados=nombres_usados,
            )


def añadir_archivos_s3_zip(
    zipf: zipfile.ZipFile, archivos: list[tuple[str, str]]
) -> None:
    if not archivos:
        return

    with (
        tempfile.TemporaryDirectory() as tmpdir,
        ThreadPoolExecutor(max_workers=4) as executor,
    ):
        # Procesamos en lotes de 4 en 4, porque en s3 no se puede descargar
        # todo el contenido de una carpeta en 1 petición
        for lote in batched(archivos, 4):
            tareas = []

            for path, arcname in lote:
                destino = Path(tmpdir) / uuid.uuid4().hex

                tarea = executor.submit(st.descargar_item_s3, path, destino)
                tareas.append((tarea, arcname))

            for tarea, arcname in tareas:
                temporal = tarea.result()

                zipf.write(temporal, arcname=arcname)
                temporal.unlink()


def obtener_carpetas_usuario_raiz_paginadas(
    usuario: User, db: Session, pagina: int, limite: int
) -> tuple[int, list[Folder]]:
    offset: int = (pagina - 1) * limite

    return folder_repo.get_folders_user_raiz_paginadas(
        id_usuario=usuario.id, db=db, offset=offset, limit=limite
    )


def obtener_carpetas_papelera_raiz_paginadas(
    usuario: User, db: Session, pagina: int, limite: int
) -> tuple[int, list[Folder]]:
    offset: int = (pagina - 1) * limite

    return folder_repo.get_all_folders_trash_raiz_paginadas(
        id_usuario=usuario.id, db=db, offset=offset, limit=limite
    )


def obtener_carpetas_carpeta_papelera_paginadas(
    id_carpeta: uuid.UUID, usuario: User, db: Session, pagina: int, limite: int
) -> tuple[int, list[Folder]]:
    """
    CarpetaNoEncontradaException
    """
    carpeta: Folder = obtener_carpeta_papelera(
        id_carpeta=id_carpeta, usuario=usuario, db=db
    )

    offset: int = (pagina - 1) * limite

    return folder_repo.get_folders_inside_folder_paginadas(
        id_carpeta=carpeta.id, id_usuario=usuario.id, db=db, offset=offset, limit=limite
    )


def obtener_carpetas_dentro_carpeta_paginadas(
    id_carpeta_padre: uuid.UUID, usuario: User, db: Session, pagina: int, limite: int
) -> tuple[int, list[Folder]]:
    """
    CarpetaNoEncontradaException
    """
    carpeta: Folder = obtener_carpeta_usuario_permisos(
        id_carpeta=id_carpeta_padre, usuario=usuario, db=db
    )

    offset: int = (pagina - 1) * limite

    return folder_repo.get_folders_inside_folder_paginadas(
        id_carpeta=carpeta.id, id_usuario=usuario.id, db=db, offset=offset, limit=limite
    )
