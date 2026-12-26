import uuid

from sqlalchemy import func, or_
from sqlalchemy.orm import Query, Session, joinedload

from app.models.archivo_compartido import ArchivoCompartido
from app.models.archivo_favorito import ArchivoFavorito
from app.models.carpeta_compartida import CarpetaCompartida
from app.models.file import File
from app.models.folder import Folder
from app.models.user import User


def insert_file_db(archivo: File, db: Session) -> File:
    db.add(archivo)
    db.commit()
    db.refresh(archivo)

    return archivo


def update_file(archivo: File, db: Session) -> File:
    db.commit()
    db.refresh(archivo)

    return archivo


def get_file_by_id(id_archivo: uuid.UUID, db: Session) -> File | None:
    return db.query(File).filter_by(id=id_archivo).first()


def get_file_by_id_and_user(id: uuid.UUID, usuario: User, db: Session) -> File | None:
    return (
        db.query(File)
        .filter(
            File.id == id, File.id_usuario == usuario.id, File.fecha_eliminacion == None
        )
        .first()
    )


def get_files_user(usuario: User, db: Session) -> list[File]:
    return db.query(File).filter_by(id_usuario=usuario.id).all()


def get_file_original_name(
    nombre_original: str, usuario: User, db: Session
) -> File | None:
    return (
        db.query(File)
        .filter_by(nombre_original=nombre_original, id_usuario=usuario.id)
        .first()
    )


def get_file_by_name_in_folder(
    nombre_original: str,
    usuario: User,
    db: Session,
    id_carpeta: uuid.UUID | None = None,
) -> File | None:
    return (
        db.query(File)
        .filter_by(
            nombre_original=nombre_original,
            id_carpeta=id_carpeta,
            id_usuario=usuario.id,
        )
        .first()
    )


def get_all_files_in_folder(
    id_carpeta: uuid.UUID, db: Session, usuario: User
) -> list[File]:
    return db.query(File).filter_by(id_carpeta=id_carpeta, id_usuario=usuario.id).all()


def get_file_trash(
    id_archivo: uuid.UUID, id_usuario: uuid.UUID, db: Session
) -> File | None:
    return (
        db.query(File)
        .filter(
            File.id == id_archivo,
            File.id_usuario == id_usuario,
            File.fecha_eliminacion != None,
        )
        .first()
    )


def get_all_files_trash_raiz(id_usuario: uuid.UUID, db: Session) -> list[File]:
    # Obtener archivos que están eliminados y están en la raíz o los que están eliminados pero su carpeta no lo está
    return (
        db.query(File)
        .outerjoin(Folder, File.id_carpeta == Folder.id)
        .filter(
            File.id_usuario == id_usuario,
            File.fecha_eliminacion != None,
            or_(File.id_carpeta == None, Folder.fecha_eliminacion == None),
        )
        .order_by(File.fecha_eliminacion.desc())
        .all()
    )


def get_files_raiz(id_usuario: uuid.UUID, db: Session) -> list[File]:
    return (
        db.query(File)
        .filter(
            File.id_usuario == id_usuario,
            File.id_carpeta == None,
            File.fecha_eliminacion == None,
        )
        .all()
    )


def delete_file(archivo: File, db: Session):
    db.delete(archivo)
    db.commit()


def get_files_raiz_paginados(
    id_usuario: uuid.UUID, db: Session, offset: int, limit: int
) -> tuple[int, list[File]]:
    query = db.query(File).filter(
        File.id_usuario == id_usuario,
        File.id_carpeta == None,
        File.fecha_eliminacion == None,
    )

    total: int = query.count()

    archivos: list[File] = (
        query.order_by(File.fecha_creacion.desc()).offset(offset).limit(limit).all()
    )

    return total, archivos


def get_all_files_trash_raiz_paginados(
    id_usuario: uuid.UUID, db: Session, offset: int, limit: int
) -> tuple[int, list[File]]:
    # Obtener  archivos que están eliminados y están en la raíz o los que están eliminados pero su carpeta no lo está
    query = (
        db.query(File)
        .outerjoin(Folder, File.id_carpeta == Folder.id)
        .filter(
            File.id_usuario == id_usuario,
            File.fecha_eliminacion != None,
            or_(File.id_carpeta == None, Folder.fecha_eliminacion == None),
        )
    )

    total: int = query.count()

    archivos: list[File] = (
        query.order_by(File.fecha_eliminacion.desc()).offset(offset).limit(limit).all()
    )

    return total, archivos


def get_all_files_in_folder_paginados(
    id_carpeta: uuid.UUID, db: Session, id_usuario: uuid.UUID, offset: int, limit: int
) -> tuple[int, list[File]]:
    query = (
        db.query(File)
        .outerjoin(ArchivoCompartido, ArchivoCompartido.id_archivo == File.id)
        .filter(
            File.id_carpeta == id_carpeta,
            or_(
                File.id_usuario == id_usuario,
                ArchivoCompartido.id_receptor == id_usuario,
                File.id_carpeta.in_(
                    db.query(CarpetaCompartida.id_carpeta).filter(
                        CarpetaCompartida.id_receptor == id_usuario
                    )
                ),
            ),
        )
    )

    total: int = query.count()

    archivos: list[File] = (
        query.order_by(File.fecha_creacion.desc()).offset(offset).limit(limit).all()
    )

    return total, archivos


def get_files_raiz_sorted(
    id_usuario: uuid.UUID, db: Session, busqueda: str | None = None
) -> Query:
    # Obtener archivos que no están eliminados pero su carpeta sí
    exists_favorito = (
        db.query(ArchivoFavorito.id)
        .filter(
            ArchivoFavorito.id_archivo == File.id,
            ArchivoFavorito.id_usuario == id_usuario,
        )
        .exists()
    )

    query = (
        db.query(File, exists_favorito.label("favorito"))
        .options(joinedload(File.usuario))
        .outerjoin(Folder)
        .filter(
            File.id_usuario == id_usuario,
            File.fecha_eliminacion == None,
            or_(File.id_carpeta == None, Folder.fecha_eliminacion != None),
        )
    )

    if busqueda:
        query = query.filter(File.nombre_original.icontains(busqueda, autoescape=True))

    return query.order_by(
        func.lower(File.nombre_original).asc(), File.fecha_creacion.desc()
    )


# O propietario o usuario con permisos (acordarme de cambiarlo en algún momento en el resto de queries antiguas)
def get_all_files_in_folder_sorted(
    id_carpeta: uuid.UUID, db: Session, id_usuario: uuid.UUID, busqueda: str | None
) -> Query:
    exists_favorito = (
        db.query(ArchivoFavorito.id)
        .filter(
            ArchivoFavorito.id_archivo == File.id,
            ArchivoFavorito.id_usuario == id_usuario,
        )
        .exists()
    )

    query = (
        db.query(File, exists_favorito.label("favorito"))
        .options(joinedload(File.usuario))
        .filter(File.id_carpeta == id_carpeta, File.fecha_eliminacion == None)
    )

    if busqueda:
        query = query.filter(File.nombre_original.icontains(busqueda, autoescape=True))

    return query.order_by(
        func.lower(File.nombre_original).asc(), File.fecha_creacion.desc()
    )


def get_all_files_trash_raiz_sorted(
    id_usuario: uuid.UUID, db: Session, busqueda: str | None = None
) -> Query:
    # Obtener  archivos que están eliminados y están en la raíz o los que están eliminados pero su carpeta no lo está
    query = (
        db.query(File)
        .options(joinedload(File.usuario))
        .outerjoin(Folder, File.id_carpeta == Folder.id)
        .filter(
            File.id_usuario == id_usuario,
            File.fecha_eliminacion != None,
            or_(File.id_carpeta == None, Folder.fecha_eliminacion == None),
        )
    )

    if busqueda:
        query = query.filter(File.nombre_original.icontains(busqueda, autoescape=True))

    return query.order_by(
        func.lower(File.nombre_original).asc(), File.fecha_eliminacion.desc()
    )


def get_all_files_in_folder_trash_sorted(
    id_carpeta: uuid.UUID, db: Session, id_usuario: uuid.UUID, busqueda: str | None
) -> Query:
    query = (
        db.query(File)
        .options(joinedload(File.usuario))
        .filter(
            File.id_carpeta == id_carpeta,
            File.fecha_eliminacion != None,
            or_(
                File.id_usuario == id_usuario,
                File.id.in_(
                    db.query(ArchivoCompartido.id_archivo).filter(
                        ArchivoCompartido.id_receptor == id_usuario
                    )
                ),
                File.id_carpeta.in_(
                    db.query(CarpetaCompartida.id_carpeta).filter(
                        CarpetaCompartida.id_receptor == id_usuario
                    )
                ),
            ),
        )
    )

    if busqueda:
        query = query.filter(File.nombre_original.icontains(busqueda, autoescape=True))

    return query.order_by(
        func.lower(File.nombre_original).asc(), File.fecha_creacion.desc()
    )


def get_espacio_usado_usuario(id_usuario: uuid.UUID, db: Session) -> int:
    resultado = (
        db.query(func.sum(File.tamaño_bytes))
        .filter(File.id_usuario == id_usuario)
        .first()
    )
    if resultado and resultado[0]:
        return int(resultado[0])

    return 0
