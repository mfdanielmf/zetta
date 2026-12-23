from sqlalchemy.orm import Session

from app.models.archivo_favorito import ArchivoFavorito
from app.models.carpeta_favorita import CarpetaFavorita
from app.models.user import User
from app.repositories import favorite_repo
from app.utils.pagination import paginar_consultas


def obtener_items_favoritos(
    db: Session, usuario: User, pagina: int, limite: int, busqueda: str | None
) -> tuple[int, list[CarpetaFavorita | ArchivoFavorito]]:
    offset: int = (pagina - 1) * limite

    primera_query = favorite_repo.get_favorite_folders(
        id_usuario=usuario.id, db=db, busqueda=busqueda
    )
    segunda_query = favorite_repo.get_favorite_files(
        id_usuario=usuario.id, db=db, busqueda=busqueda
    )

    return paginar_consultas(
        primera=primera_query,
        segunda=segunda_query,
        offset=offset,
        limite=limite,
    )
