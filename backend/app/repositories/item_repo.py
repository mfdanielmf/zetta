from uuid import UUID

from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.models.file import File
from app.models.folder import Folder
from app.models.user import User


def get_item_activo(
    modelo: File | Folder, id_item: UUID, usuario: User, db: Session
) -> File | Folder | None:
    return (
        db.query(modelo)
        .filter_by(id=id_item, id_usuario=usuario.id, fecha_eliminacion=None)
        .first()
    )


def existe_nombre_en_carpeta(
    modelo: File | Folder,
    nombre: str,
    id_carpeta_destino: UUID | None,
    usuario: User,
    db: Session,
) -> bool:
    data = (
        db.query(modelo)
        .filter_by(
            nombre_original=nombre, id_carpeta=id_carpeta_destino, id_usuario=usuario.id
        )
        .first()
    )

    if data:
        return True

    return False


def hay_padre_en_papelera(
    ruta_origen: str, ruta_destino: str, usuario: User, db: Session
) -> bool:
    data = (
        db.query(Folder)
        .filter(
            Folder.id_usuario == usuario.id,
            Folder.fecha_eliminacion.is_not(None),
            or_(
                func.starts_with(ruta_origen, Folder.path + "/"),
                func.starts_with(ruta_destino, Folder.path + "/"),
            ),
        )
        .first()
    )

    if data:
        return True

    return False


def get_descendientes(carpeta: Folder, db: Session) -> list[File | Folder]:
    descendientes: list[File | Folder] = []

    for modelo in (Folder, File):
        data = (
            db.query(modelo)
            .filter(
                modelo.id_usuario == carpeta.id_usuario,
                modelo.path.startswith(f"{carpeta.path}/", autoescape=True),
            )
            .all()
        )

        descendientes.extend(data)

    return descendientes


def guardar_movimiento(
    item: File | Folder, id_carpeta_destino: UUID | None, db: Session
) -> None:
    item.id_carpeta = id_carpeta_destino
    db.commit()


def item_ocupa_ruta(
    modelo: File | Folder, id_item: UUID, ruta: str, db: Session
) -> bool:
    item = db.get(entity=modelo, ident=id_item)

    if item is not None and item.path == ruta:
        return True

    return False
