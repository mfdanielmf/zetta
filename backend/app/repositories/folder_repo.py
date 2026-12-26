import uuid

from sqlalchemy import func, or_
from sqlalchemy.orm import Query, Session, aliased, joinedload

from app.models.carpeta_compartida import CarpetaCompartida
from app.models.carpeta_favorita import CarpetaFavorita
from app.models.file import File
from app.models.folder import Folder
from app.models.user import User


def bloquear_arbol_usuario(usuario: User, db: Session) -> None:
    # Si el usuario pasa 2 peticiones por aquí a la vez, esperamos a que acabe la primera antes de nada
    # para evitar pisarnos los cambios
    db.query(User.id).filter(User.id == usuario.id).with_for_update(
        key_share=True
    ).one()


def add_folder(carpeta: Folder, db: Session) -> Folder:
    db.add(carpeta)
    db.commit()
    db.refresh(carpeta)

    return carpeta


def update_folder(carpeta: Folder, db: Session) -> Folder:
    db.commit()
    db.refresh(carpeta)

    return carpeta


def get_folder_id_user(id: uuid.UUID, usuario: User, db: Session) -> Folder | None:
    return (
        db.query(Folder)
        .filter(
            Folder.id == id,
            Folder.id_usuario == usuario.id,
            Folder.fecha_eliminacion == None,
        )
        .first()
    )


def get_folder_original_name(
    nombre_original: str, usuario: User, db: Session
) -> Folder | None:
    return (
        db.query(Folder)
        .filter_by(nombre_original=nombre_original, id_usuario=usuario.id)
        .first()
    )


def get_folders_user(id_usuario: uuid.UUID, db: Session) -> list[Folder]:
    return db.query(Folder).filter_by(id_usuario=id_usuario).all()


def get_folder_name_anidada(
    id_carpeta_padre: uuid.UUID, nombre_carpeta: str, usuario: User, db: Session
) -> Folder | None:
    return (
        db.query(Folder)
        .filter_by(
            id_usuario=usuario.id,
            nombre_original=nombre_carpeta,
            id_carpeta=id_carpeta_padre,
        )
        .first()
    )


def get_folder_id(id_carpeta: uuid.UUID, db: Session) -> Folder | None:
    return db.query(Folder).filter_by(id=id_carpeta).first()


def get_folders_user_raiz(id_usuario: uuid.UUID, db: Session) -> list[Folder]:
    return (
        db.query(Folder)
        .filter(
            Folder.id_usuario == id_usuario,
            Folder.id_carpeta == None,
            Folder.fecha_eliminacion == None,
        )
        .all()
    )


def get_folder_nombre_raiz(
    nombre_carpeta: str, id_usuario: uuid.UUID, db: Session
) -> Folder | None:
    return (
        db.query(Folder)
        .filter_by(
            nombre_original=nombre_carpeta, id_usuario=id_usuario, id_carpeta=None
        )
        .first()
    )


def get_folders_inside_folder(
    id_carpeta: uuid.UUID, id_usuario: uuid.UUID, db: Session
) -> list[Folder]:
    return (
        db.query(Folder).filter_by(id_carpeta=id_carpeta, id_usuario=id_usuario).all()
    )


def get_folder_trash(
    id_carpeta: uuid.UUID, id_usuario: uuid.UUID, db: Session
) -> Folder | None:
    return (
        db.query(Folder)
        .filter(
            Folder.id == id_carpeta,
            Folder.id_usuario == id_usuario,
            Folder.fecha_eliminacion != None,
        )
        .first()
    )


def get_all_folders_trash_raiz(id_usuario: uuid.UUID, db: Session) -> list[Folder]:
    # Obtener carpetas que están eliminadas y están en la raíz o las que están eliminadas pero su carpeta no lo está
    CarpetaPadre = aliased(Folder)

    query = (
        db.query(Folder)
        .outerjoin(CarpetaPadre, Folder.id_carpeta == CarpetaPadre.id)
        .filter(
            Folder.id_usuario == id_usuario,
            Folder.fecha_eliminacion != None,
            or_(Folder.id_carpeta == None, CarpetaPadre.fecha_eliminacion == None),
        )
    )

    return query.order_by(Folder.fecha_eliminacion.desc()).all()


def delete_folder(carpeta: Folder, db: Session):
    db.delete(carpeta)
    db.commit()


def get_folders_user_raiz_paginadas(
    id_usuario: uuid.UUID, db: Session, offset: int, limit: int
) -> tuple[int, list[Folder]]:
    query = db.query(Folder).filter(
        Folder.id_usuario == id_usuario,
        Folder.id_carpeta == None,
        Folder.fecha_eliminacion == None,
    )

    total: int = query.count()

    carpetas: list[Folder] = (
        query.order_by(Folder.fecha_creacion.desc()).offset(offset).limit(limit).all()
    )

    return total, carpetas


def get_all_folders_trash_raiz_paginadas(
    id_usuario: uuid.UUID, db: Session, offset: int, limit: int
) -> tuple[int, list[Folder]]:
    # Obtener carpetas que están eliminadas y están en la raíz o las que están eliminadas pero su carpeta no lo está
    CarpetaPadre = aliased(Folder)

    query = (
        db.query(Folder)
        .outerjoin(CarpetaPadre, Folder.id_carpeta == CarpetaPadre.id)
        .filter(
            Folder.id_usuario == id_usuario,
            Folder.fecha_eliminacion != None,
            or_(Folder.id_carpeta == None, CarpetaPadre.fecha_eliminacion == None),
        )
    )

    total: int = query.count()

    carpetas: list[Folder] = (
        query.order_by(Folder.fecha_eliminacion.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )

    return total, carpetas


def get_folders_inside_folder_paginadas(
    id_carpeta: uuid.UUID, id_usuario: uuid.UUID, db: Session, offset: int, limit: int
) -> tuple[int, list[Folder]]:
    query = (
        db.query(Folder)
        .outerjoin(CarpetaCompartida, CarpetaCompartida.id_carpeta == Folder.id)
        .filter(
            Folder.id_carpeta == id_carpeta,
            or_(
                Folder.id_usuario == id_usuario,
                CarpetaCompartida.id_receptor == id_usuario,
                Folder.id_carpeta.in_(
                    db.query(CarpetaCompartida.id_carpeta).filter(
                        CarpetaCompartida.id_receptor == id_usuario
                    )
                ),
            ),
        )
    )

    total: int = query.count()

    carpetas: list[Folder] = (
        query.order_by(Folder.fecha_creacion.desc()).offset(offset).limit(limit).all()
    )

    return total, carpetas


def get_folders_user_raiz_sorted(
    id_usuario: uuid.UUID, db: Session, busqueda: str | None = None
) -> Query:
    # Mostrar en la raíz carpetas que han sido restauradas (la carpeta no tiene fecha de eliminación, pero su padre sí)
    CarpetaPadre = aliased(Folder)

    exists_favorito = (
        db.query(CarpetaFavorita.id)
        .filter(
            CarpetaFavorita.id_carpeta == Folder.id,
            CarpetaFavorita.id_usuario == id_usuario,
        )
        .exists()
    )

    query = (
        db.query(Folder, exists_favorito.label("favorito"))
        .options(joinedload(Folder.usuario))
        .outerjoin(CarpetaPadre)
        .filter(
            Folder.id_usuario == id_usuario,
            Folder.fecha_eliminacion == None,
            or_(Folder.id_carpeta == None, CarpetaPadre.fecha_eliminacion != None),
        )
    )

    if busqueda:
        query = query.filter(
            Folder.nombre_original.icontains(busqueda, autoescape=True)
        )

    return query.order_by(
        func.lower(Folder.nombre_original).asc(), Folder.fecha_creacion.desc()
    )


# O propietario o usuario con permisos (acordarme de cambiarlo en algún momento en el resto de queries antiguas)
def get_folders_inside_folder_sorted(
    id_carpeta: uuid.UUID,
    id_usuario: uuid.UUID,
    db: Session,
    busqueda: str | None = None,
) -> Query:
    exists_favorito = (
        db.query(CarpetaFavorita.id)
        .filter(
            CarpetaFavorita.id_carpeta == Folder.id,
            CarpetaFavorita.id_usuario == id_usuario,
        )
        .exists()
    )

    query = (
        db.query(Folder, exists_favorito.label("favorito"))
        .options(joinedload(Folder.usuario))
        .filter(Folder.id_carpeta == id_carpeta, Folder.fecha_eliminacion == None)
    )

    if busqueda:
        query = query.filter(
            Folder.nombre_original.icontains(busqueda, autoescape=True)
        )

    return query.order_by(
        func.lower(Folder.nombre_original).asc(), Folder.fecha_creacion.desc()
    )


def get_all_folders_trash_raiz_sorted(
    id_usuario: uuid.UUID, db: Session, busqueda: str | None = None
) -> Query:
    # Obtener carpetas que están eliminadas y están en la raíz o las que están eliminadas pero su carpeta no lo está
    CarpetaPadre = aliased(Folder)

    query = (
        db.query(Folder)
        .options(joinedload(Folder.usuario))
        .outerjoin(CarpetaPadre, Folder.id_carpeta == CarpetaPadre.id)
        .filter(
            Folder.id_usuario == id_usuario,
            Folder.fecha_eliminacion != None,
            or_(Folder.id_carpeta == None, CarpetaPadre.fecha_eliminacion == None),
        )
    )

    if busqueda:
        query = query.filter(
            Folder.nombre_original.icontains(busqueda, autoescape=True)
        )

    return query.order_by(
        func.lower(Folder.nombre_original).asc(), Folder.fecha_eliminacion.desc()
    )


def get_folders_inside_folder_trash_sorted(
    id_carpeta: uuid.UUID,
    id_usuario: uuid.UUID,
    db: Session,
    busqueda: str | None = None,
) -> Query:
    query = (
        db.query(Folder)
        .options(joinedload(Folder.usuario))
        .filter(
            Folder.id_carpeta == id_carpeta,
            Folder.fecha_eliminacion != None,
            or_(
                Folder.id_usuario == id_usuario,
                Folder.id.in_(
                    db.query(CarpetaCompartida.id_carpeta).filter(
                        CarpetaCompartida.id_receptor == id_usuario
                    )
                ),
                Folder.id_carpeta.in_(
                    db.query(CarpetaCompartida.id_carpeta).filter(
                        CarpetaCompartida.id_receptor == id_usuario
                    )
                ),
            ),
        )
    )

    if busqueda:
        query = query.filter(
            Folder.nombre_original.icontains(busqueda, autoescape=True)
        )

    return query.order_by(
        func.lower(Folder.nombre_original).asc(), Folder.fecha_creacion.desc()
    )


def get_tamano_total_carpeta(carpeta: Folder, db: Session) -> int:
    resultado = (
        db.query(func.sum(File.tamaño_bytes))
        .filter(
            File.id_usuario == carpeta.id_usuario,
            File.fecha_eliminacion == None,
            File.path.startswith(f"{carpeta.path}/", autoescape=True),
        )
        .first()
    )

    if resultado and resultado[0]:
        return int(resultado[0])

    return 0
