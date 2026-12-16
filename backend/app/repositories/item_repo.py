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
    destino: Folder,
    usuario: User,
    db: Session,
) -> bool:
    data = (
        db.query(modelo)
        .filter_by(nombre_original=nombre, id_carpeta=destino.id, id_usuario=usuario.id)
        .first()
    )

    if data:
        return True

    return False


def hay_padre_en_papelera(
    origen: File | Folder, destino: Folder, usuario: User, db: Session
) -> bool:
    data = (
        db.query(Folder)
        .filter(
            Folder.id_usuario == usuario.id,
            Folder.fecha_eliminacion.is_not(None),
            or_(
                func.starts_with(origen.path, Folder.path + "/"),
                func.starts_with(destino.path, Folder.path + "/"),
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


def guardar_movimiento(item: File | Folder, destino: Folder, db: Session) -> None:
    item.id_carpeta = destino.id
    db.commit()


def item_ocupa_ruta(
    modelo: File | Folder, id_item: UUID, ruta: str, db: Session
) -> bool:
    item = db.get(entity=modelo, ident=id_item)

    if item is not None and item.path == ruta:
        return True

    return False
