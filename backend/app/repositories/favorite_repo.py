from uuid import UUID

from sqlalchemy import func
from sqlalchemy.orm import Query, Session, joinedload

from app.models.archivo_favorito import ArchivoFavorito
from app.models.carpeta_favorita import CarpetaFavorita
from app.models.file import File
from app.models.folder import Folder


def get_favorite_folders(
    id_usuario: UUID, db: Session, busqueda: str | None = None
) -> Query[CarpetaFavorita]:
    query = (
        db.query(CarpetaFavorita)
        .options(
            joinedload(CarpetaFavorita.usuario),
            joinedload(CarpetaFavorita.carpeta).joinedload(Folder.usuario),
        )
        .join(Folder)
        .filter(
            CarpetaFavorita.id_usuario == id_usuario, Folder.fecha_eliminacion == None
        )
    )

    if busqueda:
        query = query.filter(
            Folder.nombre_original.icontains(busqueda, autoescape=True)
        )

    return query.order_by(
        func.lower(Folder.nombre_original).asc(),
        CarpetaFavorita.fecha_favorito.desc(),
    )


def get_favorite_files(
    id_usuario: UUID, db: Session, busqueda: str | None = None
) -> Query[ArchivoFavorito]:
    query = (
        db.query(ArchivoFavorito)
        .options(
            joinedload(ArchivoFavorito.usuario),
            joinedload(ArchivoFavorito.archivo).joinedload(File.usuario),
        )
        .join(File)
        .filter(
            ArchivoFavorito.id_usuario == id_usuario, File.fecha_eliminacion == None
        )
    )

    if busqueda:
        query = query.filter(File.nombre_original.icontains(busqueda, autoescape=True))

    return query.order_by(
        func.lower(File.nombre_original).asc(),
        ArchivoFavorito.fecha_favorito.desc(),
    )


def get_favorite_folder_user_by_folder_id(
    id_carpeta: UUID, id_usuario: UUID, db: Session
) -> CarpetaFavorita | None:
    return (
        db.query(CarpetaFavorita)
        .filter_by(id_carpeta=id_carpeta, id_usuario=id_usuario)
        .first()
    )


def get_favorite_file_user_by_file_id(
    id_archivo: UUID, id_usuario: UUID, db: Session
) -> ArchivoFavorito | None:
    return (
        db.query(ArchivoFavorito)
        .filter_by(id_archivo=id_archivo, id_usuario=id_usuario)
        .first()
    )


def delete_favorite_file_no_commit(favorito: ArchivoFavorito, db: Session):
    db.delete(favorito)


def delete_favorite_folder_no_commit(favorito: CarpetaFavorita, db: Session):
    db.delete(favorito)


def add_favorite_file_no_commit(
    favorito: ArchivoFavorito, db: Session
) -> ArchivoFavorito:
    db.add(favorito)
    db.flush()
    db.refresh(favorito)

    return favorito


def add_favorite_folder_no_commit(
    favorito: ArchivoFavorito, db: Session
) -> ArchivoFavorito:
    db.add(favorito)
    db.flush()
    db.refresh(favorito)

    return favorito
