import os
import tempfile
import zipfile
from datetime import UTC, datetime

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.config import config
from app.models import exceptions as ex
from app.models.archivo_compartido import ArchivoCompartido
from app.models.archivo_favorito import ArchivoFavorito
from app.models.carpeta_compartida import CarpetaCompartida
from app.models.carpeta_favorita import CarpetaFavorita
from app.models.file import File
from app.models.folder import Folder
from app.models.user import User
from app.repositories import (
    favorite_repo,
    file_repo,
    folder_repo,
    multiple_repo,
    shared_file_repo,
    shared_folder_repo,
)
from app.schemas import multiple_schemas
from app.services import (
    file_services,
    folder_services,
    shared_file_services,
    shared_folder_services,
    storage,
    user_services,
)
from app.utils.path_security import (
    obtener_nombre_unico_zip,
    sanear_nombre_archivo_zip,
)


def añadir_multiples_items_papelera(
    items: list[multiple_schemas.ItemMultipleRequest], usuario: User, db: Session
):
    errores = []

    fecha_actual = datetime.now(UTC)

    for item in items:
        nombre_item = "desconocido"

        try:
            if item.tipo == "archivo":
                if file_repo.get_file_trash(
                    id_archivo=item.id, id_usuario=usuario.id, db=db
                ):
                    raise ex.ArchivoPapeleraException(
                        "El archivo ya está en la papelera"
                    )

                archivo: File = file_services.obtener_archivo_id(
                    id=item.id, usuario=usuario, db=db
                )

                nombre_item = archivo.nombre_original or "desconocido"

                archivo.fecha_eliminacion = fecha_actual

                file_repo.update_file(archivo=archivo, db=db)

            else:
                folder_repo.bloquear_arbol_usuario(usuario=usuario, db=db)
                if folder_repo.get_folder_trash(
                    id_carpeta=item.id, id_usuario=usuario.id, db=db
                ):
                    raise ex.CarpetaPapeleraException(
                        "La carpeta ya está en la papelera"
                    )

                carpeta: Folder = folder_services.obtener_carpeta_usuario_id(
                    id_carpeta=item.id, usuario=usuario, db=db
                )

                nombre_item = carpeta.nombre_original or "desconocida"

                path_padre = carpeta.path

                carpeta.fecha_eliminacion = fecha_actual

                db.query(Folder).filter(
                    Folder.id_usuario == usuario.id,
                    or_(
                        Folder.path == path_padre,
                        Folder.path.startswith(f"{path_padre}/", autoescape=True),
                    ),
                ).update(
                    {Folder.fecha_eliminacion: fecha_actual}, synchronize_session=False
                )

                db.query(File).filter(
                    File.id_usuario == usuario.id,
                    File.path.startswith(f"{path_padre}/", autoescape=True),
                ).update(
                    {File.fecha_eliminacion: fecha_actual}, synchronize_session=False
                )

        except Exception as e1:
            errores.append(
                {"id_item": str(item.id), "nombre_item": nombre_item, "error": str(e1)}
            )

    db.commit()

    return errores


def eliminar_multiples_items_permanente(
    items: list[multiple_schemas.ItemMultipleRequest], usuario: User, db: Session
):
    errores = []

    for item in items:
        nombre_item = "desconocido"

        try:
            if item.tipo == "archivo":
                archivo: File = file_services.obtener_archivo_papelera(
                    id_archivo=item.id, usuario=usuario, db=db
                )

                nombre_item = archivo.nombre_original or "desconocido"

                storage.eliminar_archivo_storage(archivo=archivo)
                multiple_repo.delete_file(archivo=archivo, db=db)

            else:
                folder_repo.bloquear_arbol_usuario(usuario=usuario, db=db)
                carpeta: Folder = folder_services.obtener_carpeta_papelera(
                    id_carpeta=item.id, usuario=usuario, db=db
                )

                nombre_item = carpeta.nombre_original or "desconocida"

                storage.eliminar_carpeta_storage(carpeta=carpeta)
                multiple_repo.delete_folder(carpeta=carpeta, db=db)

        except Exception as e1:
            errores.append(
                {"id_item": str(item.id), "nombre_item": nombre_item, "error": str(e1)}
            )

    db.commit()

    return errores


def restaurar_multiples_items_papelera(
    items: list[multiple_schemas.ItemMultipleRequest], usuario: User, db: Session
):
    errores = []

    for item in items:
        nombre_item = "desconocido"

        try:
            if item.tipo == "archivo":
                archivo: File = file_services.obtener_archivo_papelera(
                    id_archivo=item.id, db=db, usuario=usuario
                )

                nombre_item = archivo.nombre_original or "desconocido"

                archivo.fecha_eliminacion = None

                file_repo.update_file(archivo=archivo, db=db)

            else:
                folder_repo.bloquear_arbol_usuario(usuario=usuario, db=db)
                carpeta: Folder = folder_services.obtener_carpeta_papelera(
                    id_carpeta=item.id, usuario=usuario, db=db
                )

                nombre_item = carpeta.nombre_original or "desconocida"

                path_padre: str = carpeta.path

                carpeta.fecha_eliminacion = None

                db.query(Folder).filter(
                    Folder.id_usuario == usuario.id,
                    or_(
                        Folder.path == path_padre,
                        Folder.path.startswith(f"{path_padre}/", autoescape=True),
                    ),
                ).update({Folder.fecha_eliminacion: None}, synchronize_session=False)

                db.query(File).filter(
                    File.id_usuario == usuario.id,
                    File.path.startswith(f"{path_padre}/", autoescape=True),
                ).update({File.fecha_eliminacion: None}, synchronize_session=False)

        except Exception as e1:
            errores.append(
                {"id_item": str(item.id), "nombre_item": nombre_item, "error": str(e1)}
            )

    db.commit()

    return errores


def compartir_multiples_items(
    req: multiple_schemas.ShareMultipleItemsRequest, usuario: User, db: Session
):
    """
    UsuarioNoEncontradoException, PropietarioException
    """
    errores = []

    if req.correo_usuario.lower() == usuario.correo.lower():
        raise ex.PropietarioException("Ya eres el propietario de los elementos")

    receptor: User = user_services.obtener_usuario_correo(
        correo=req.correo_usuario, db=db
    )

    for item in req.items:
        nombre_item = "desconocido"

        try:
            if item.tipo == "archivo":
                archivo: File = file_services.obtener_archivo_id(
                    id=item.id, usuario=usuario, db=db
                )

                nombre_item = archivo.nombre_original or "desconocido"

                if shared_file_repo.get_shared_file(
                    id_archivo=item.id, id_receptor=receptor.id, db=db
                ):
                    raise ex.YaCompartidoException(
                        f"Ya has compartido el archivo con {receptor.nombre}"
                    )

                archivo_compartido = ArchivoCompartido(
                    receptor=receptor, propietario=usuario, archivo=archivo
                )

                shared_file_repo.add_shared_file_db(
                    archivo_compartido=archivo_compartido, db=db
                )

            else:
                carpeta: Folder = folder_services.obtener_carpeta_usuario_id(
                    id_carpeta=item.id, usuario=usuario, db=db
                )

                nombre_item = carpeta.nombre_original or "desconocida"

                if shared_folder_repo.get_shared_folder(
                    id_carpeta=item.id, id_receptor=receptor.id, db=db
                ):
                    raise ex.YaCompartidoException(
                        f"Ya has compartido la carpeta con {receptor.nombre}"
                    )

                carpeta_compartida = CarpetaCompartida(
                    propietario=usuario, receptor=receptor, carpeta=carpeta
                )

                shared_folder_repo.add_shared_folder_db(
                    carpeta_compartida=carpeta_compartida, db=db
                )

        except Exception as e1:
            errores.append(
                {"id_item": str(item.id), "nombre_item": nombre_item, "error": str(e1)}
            )

    return errores


def descargar_multiples_items(
    items: list[multiple_schemas.ItemMultipleRequest], usuario: User, db: Session
) -> str:
    """
    ArchivoNoEncontradoException, CarpetaNoEncontradaException, TamañoZipExcedidoException
    """
    elementos_validados: list[tuple[str, File | Folder]] = []
    total_bytes = 0

    for item in items:
        if item.tipo == "archivo":
            archivo: File = file_services.obtener_archivo_permisos(
                id_archivo=item.id, usuario=usuario, db=db
            )

            if archivo.tamaño_bytes:
                total_bytes += archivo.tamaño_bytes

            elementos_validados.append(("archivo", archivo))
        else:
            carpeta: Folder = folder_services.obtener_carpeta_usuario_permisos(
                id_carpeta=item.id, usuario=usuario, db=db
            )

            total_bytes += folder_repo.get_tamano_total_carpeta(carpeta=carpeta, db=db)

            elementos_validados.append(("carpeta", carpeta))

    if total_bytes > config.ZIP_TAMANO_LIMITE:
        raise ex.TamañoZipExcedidoException(
            "El tamaño total de los elementos seleccionados supera el límite permitido para generar el ZIP"
        )

    fd, zip_path = tempfile.mkstemp(suffix=".zip")
    os.close(fd)

    try:
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zipf:
            archivos_s3: list[tuple[str, str]] = []
            nombres_usados: set[str] = set()

            for tipo, elemento in elementos_validados:
                if tipo == "archivo":
                    archivo = elemento
                    nombre_seguro = sanear_nombre_archivo_zip(archivo.nombre_original)

                    if archivo.path.startswith("s3://"):
                        arcname = obtener_nombre_unico_zip(
                            nombre=nombre_seguro,
                            path_base="",
                            nombres_usados=nombres_usados,
                        )
                        archivos_s3.append((archivo.path, arcname))
                    elif os.path.exists(archivo.path):
                        arcname = obtener_nombre_unico_zip(
                            nombre=nombre_seguro,
                            path_base="",
                            nombres_usados=nombres_usados,
                        )
                        zipf.write(archivo.path, arcname=arcname)

                else:
                    carpeta = elemento
                    folder_services.añadir_carpeta_a_zip(
                        zipf=zipf,
                        carpeta=carpeta,
                        path_base="",
                        nombres_usados=nombres_usados,
                    )

            folder_services.añadir_archivos_s3_zip(zipf, archivos_s3)

    except Exception:
        if os.path.exists(zip_path):
            os.remove(zip_path)

        raise

    return zip_path


def cancelar_multiples_compartidos(
    req: list[multiple_schemas.ItemMultipleRequest], usuario: User, db: Session
):
    """
    UsuarioNoEncontradoException
    """
    errores = []

    for item in req:
        nombre_item = "desconocido"

        try:
            if not item.id_compartido:
                raise Exception("Falta id_compartido")

            if item.tipo == "archivo":
                archivo_compartido: ArchivoCompartido = (
                    shared_file_services.obtener_archivo_compartido_no_receptor(
                        id_compartido=item.id_compartido,
                        id_propietario=usuario.id,
                        db=db,
                    )
                )

                if not archivo_compartido:
                    raise ex.ArchivoNoEncontradoException(
                        "No se ha encontrado el archivo compartido"
                    )

                nombre_item = (
                    archivo_compartido.archivo.nombre_original or "desconocido"
                )

                db.delete(archivo_compartido)

            else:
                carpeta_compartida: CarpetaCompartida = (
                    shared_folder_services.obtener_carpeta_compartida_no_receptor(
                        id_compartido=item.id_compartido,
                        id_propietario=usuario.id,
                        db=db,
                    )
                )

                if not carpeta_compartida:
                    raise ex.CarpetaNoEncontradaException(
                        "No se ha encontrado la carpeta compartida"
                    )

                nombre_item = (
                    carpeta_compartida.carpeta.nombre_original or "desconocido"
                )

                db.delete(carpeta_compartida)

        except Exception as e1:
            errores.append(
                {
                    "id_item": str(item.id_compartido),
                    "nombre_item": nombre_item,
                    "error": str(e1),
                }
            )

    db.commit()

    return errores


def toggle_multiples_favoritos(
    req: list[multiple_schemas.ItemMultipleRequest], usuario: User, db: Session
):
    errores = []

    for item in req:
        nombre_item = "desconocido"

        try:
            if item.tipo == "archivo":
                archivo: File = file_services.obtener_archivo_permisos(
                    id_archivo=item.id, usuario=usuario, db=db
                )

                favorito: ArchivoFavorito | None = (
                    favorite_repo.get_favorite_file_user_by_file_id(
                        id_archivo=archivo.id, id_usuario=usuario.id, db=db
                    )
                )

                if favorito:
                    favorite_repo.delete_favorite_file_no_commit(
                        favorito=favorito, db=db
                    )
                else:
                    favorito_insertar = ArchivoFavorito(
                        id_usuario=usuario.id, id_archivo=archivo.id
                    )

                    favorite_repo.add_favorite_file_no_commit(
                        favorito=favorito_insertar, db=db
                    )

                nombre_item = archivo.nombre_original or "desconocido"

            else:
                carpeta: Folder = folder_services.obtener_carpeta_usuario_permisos(
                    id_carpeta=item.id, usuario=usuario, db=db
                )

                favorito: CarpetaFavorita | None = (
                    favorite_repo.get_favorite_folder_user_by_folder_id(
                        id_carpeta=carpeta.id, id_usuario=usuario.id, db=db
                    )
                )

                if favorito:
                    favorite_repo.delete_favorite_folder_no_commit(
                        favorito=favorito, db=db
                    )
                else:
                    favorito_insertar = CarpetaFavorita(
                        id_usuario=usuario.id, id_carpeta=carpeta.id
                    )

                    favorite_repo.add_favorite_folder_no_commit(
                        favorito=favorito_insertar, db=db
                    )

                nombre_item = carpeta.nombre_original or "desconocido"

        except Exception as e1:
            errores.append(
                {"id_item": str(item.id), "nombre_item": nombre_item, "error": str(e1)}
            )

    db.commit()

    return errores
