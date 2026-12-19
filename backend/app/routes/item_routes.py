from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy.orm import Session

from app.core.limiter import DEFAULT_RATE_LIMIT, limiter
from app.database.db import get_db
from app.middleware.auth_middleware import get_current_user
from app.middleware.filters_middleware import get_filters
from app.middleware.pagination_middleware import get_pagination
from app.models import exceptions as ex
from app.models.archivo_compartido import ArchivoCompartido
from app.models.archivo_favorito import ArchivoFavorito
from app.models.file import File
from app.models.folder import Folder
from app.models.user import User
from app.schemas import favorite_schemas, file_schemas, folder_schemas, item_schemas
from app.services import favorite_services, item_services

item_router = APIRouter()


@item_router.get("", response_model=item_schemas.PaginatedItemResponse)
@limiter.limit(DEFAULT_RATE_LIMIT)
def get_items(
    request: Request,
    usuario: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    paginacion: tuple[int, int] = Depends(get_pagination),
    busqueda: str | None = Depends(get_filters),
):
    pagina, limite = paginacion

    total, items = item_services.obtener_items_raiz_paginados(
        usuario=usuario, db=db, pagina=pagina, limite=limite, busqueda=busqueda
    )

    items_serializados: list[item_schemas.FolderItem | item_schemas.FileItem] = []

    for item in items:
        entidad, favorito = item

        if isinstance(entidad, File):
            items_serializados.append(
                item_schemas.FileItem(
                    id=entidad.id,
                    nombre_original=entidad.nombre_original,
                    tamaño_bytes=entidad.tamaño_bytes,
                    fecha_creacion=entidad.fecha_creacion,
                    id_usuario=entidad.id_usuario,
                    nombre_usuario=entidad.usuario.nombre,
                    id_carpeta=entidad.id_carpeta,
                    fecha_eliminacion=entidad.fecha_eliminacion,
                    favorito=favorito,
                )
            )
        else:
            items_serializados.append(
                item_schemas.FolderItem(
                    id=entidad.id,
                    nombre_original=entidad.nombre_original,
                    fecha_creacion=entidad.fecha_creacion,
                    id_usuario=entidad.id_usuario,
                    nombre_usuario=entidad.usuario.nombre,
                    id_carpeta=entidad.id_carpeta,
                    fecha_eliminacion=entidad.fecha_eliminacion,
                    favorito=favorito,
                )
            )

    return {
        "items": items_serializados,
        "total": total,
        "pagina": pagina,
        "limite": limite,
    }


@item_router.put("/{id_item}/reordenar", status_code=204)
@limiter.limit(DEFAULT_RATE_LIMIT)
def reordenar_item(
    request: Request,
    id_item: UUID,
    datos: item_schemas.ReordenarItemRequest,
    usuario: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        item_services.mover_item(
            id_item=id_item,
            id_carpeta_destino=datos.id_carpeta_destino,
            tipo=datos.tipo,
            usuario=usuario,
            db=db,
        )
    except (ex.ArchivoNoEncontradoException, ex.CarpetaNoEncontradaException) as e1:
        raise HTTPException(404, detail=str(e1))
    except (ex.MovimientoInvalidoException, ex.NombreYaUsadoException) as e2:
        raise HTTPException(409, detail=str(e2))
    except ex.MovimientoStorageException as e3:
        raise HTTPException(500, detail=str(e3)) from e3

    return Response(status_code=204)


@item_router.get(
    "/{id_carpeta}/items", response_model=item_schemas.PaginatedItemResponse
)
@limiter.limit(DEFAULT_RATE_LIMIT)
def get_items_folder(
    request: Request,
    id_carpeta: UUID,
    usuario: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    paginacion: tuple[int, int] = Depends(get_pagination),
    busqueda: str | None = Depends(get_filters),
):
    pagina, limite = paginacion

    try:
        total, items = item_services.obtener_items_carpeta_paginados(
            id_carpeta=id_carpeta,
            usuario=usuario,
            db=db,
            pagina=pagina,
            limite=limite,
            busqueda=busqueda,
        )

        items_serializados: list[file_schemas.FileBase | file_schemas.File] = []

        for item in items:
            entidad, favorito = item

            if isinstance(entidad, File):
                items_serializados.append(
                    item_schemas.FileItem(
                        id=entidad.id,
                        nombre_original=entidad.nombre_original,
                        tamaño_bytes=entidad.tamaño_bytes,
                        fecha_creacion=entidad.fecha_creacion,
                        id_usuario=entidad.id_usuario,
                        nombre_usuario=entidad.usuario.nombre,
                        id_carpeta=entidad.id_carpeta,
                        fecha_eliminacion=entidad.fecha_eliminacion,
                        favorito=favorito,
                    )
                )
            else:
                items_serializados.append(
                    item_schemas.FolderItem(
                        id=entidad.id,
                        nombre_original=entidad.nombre_original,
                        fecha_creacion=entidad.fecha_creacion,
                        id_usuario=entidad.id_usuario,
                        nombre_usuario=entidad.usuario.nombre,
                        id_carpeta=entidad.id_carpeta,
                        fecha_eliminacion=entidad.fecha_eliminacion,
                        favorito=favorito,
                    )
                )

        return {
            "items": items_serializados,
            "total": total,
            "pagina": pagina,
            "limite": limite,
        }

    except ex.CarpetaNoEncontradaException as e1:
        raise HTTPException(404, detail=str(e1))


@item_router.get("/trash", response_model=item_schemas.PaginatedItemResponse)
@limiter.limit(DEFAULT_RATE_LIMIT)
def get_items_trash(
    request: Request,
    usuario: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    paginacion: tuple[int, int] = Depends(get_pagination),
    busqueda: str | None = Depends(get_filters),
):
    pagina, limite = paginacion

    total, items = item_services.obtener_items_papelera_paginados(
        usuario=usuario, db=db, pagina=pagina, limite=limite, busqueda=busqueda
    )

    items_serializados: list[file_schemas.FileBase | file_schemas.File] = []

    for item in items:
        if isinstance(item, File):
            items_serializados.append(
                item_schemas.FileItem(
                    id=item.id,
                    nombre_original=item.nombre_original,
                    tamaño_bytes=item.tamaño_bytes,
                    fecha_creacion=item.fecha_creacion,
                    id_usuario=item.id_usuario,
                    nombre_usuario=item.usuario.nombre,
                    id_carpeta=item.id_carpeta,
                    fecha_eliminacion=item.fecha_eliminacion,
                )
            )
        else:
            items_serializados.append(
                item_schemas.FolderItem(
                    id=item.id,
                    nombre_original=item.nombre_original,
                    fecha_creacion=item.fecha_creacion,
                    id_usuario=item.id_usuario,
                    nombre_usuario=item.usuario.nombre,
                    id_carpeta=item.id_carpeta,
                    fecha_eliminacion=item.fecha_eliminacion,
                )
            )

    return {
        "items": items_serializados,
        "total": total,
        "pagina": pagina,
        "limite": limite,
    }


@item_router.get(
    "/trash/{id_carpeta}/items", response_model=item_schemas.PaginatedItemResponse
)
@limiter.limit(DEFAULT_RATE_LIMIT)
def get_items_folder_in_trash(
    request: Request,
    id_carpeta: UUID,
    usuario: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    paginacion: tuple[int, int] = Depends(get_pagination),
    busqueda: str | None = Depends(get_filters),
):
    pagina, limite = paginacion

    try:
        total, items = item_services.obtener_items_carpeta_papelera_paginados(
            id_carpeta=id_carpeta,
            usuario=usuario,
            db=db,
            pagina=pagina,
            limite=limite,
            busqueda=busqueda,
        )

        items_serializados: list[file_schemas.FileBase | file_schemas.File] = []

        for item in items:
            if isinstance(item, File):
                items_serializados.append(
                    item_schemas.FileItem(
                        id=item.id,
                        nombre_original=item.nombre_original,
                        tamaño_bytes=item.tamaño_bytes,
                        fecha_creacion=item.fecha_creacion,
                        id_usuario=item.id_usuario,
                        nombre_usuario=item.usuario.nombre,
                        id_carpeta=item.id_carpeta,
                        fecha_eliminacion=item.fecha_eliminacion,
                    )
                )
            else:
                items_serializados.append(
                    item_schemas.FolderItem(
                        id=item.id,
                        nombre_original=item.nombre_original,
                        fecha_creacion=item.fecha_creacion,
                        id_usuario=item.id_usuario,
                        nombre_usuario=item.usuario.nombre,
                        id_carpeta=item.id_carpeta,
                        fecha_eliminacion=item.fecha_eliminacion,
                    )
                )

        return {
            "items": items_serializados,
            "total": total,
            "pagina": pagina,
            "limite": limite,
        }

    except ex.CarpetaNoEncontradaException:
        raise HTTPException(
            404,
            detail=f"No se ha encontrado la carpeta con id {id_carpeta} en la papelera",
        )


@item_router.get(
    "/shared/sent", response_model=item_schemas.PaginatedSharedItemResponse
)
@limiter.limit(DEFAULT_RATE_LIMIT)
def get_sent_items(
    request: Request,
    usuario: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    paginacion: tuple[int, int] = Depends(get_pagination),
    busqueda: str | None = Depends(get_filters),
):
    pagina, limite = paginacion

    total, items = item_services.obtener_items_compartidos_paginados(
        usuario=usuario, db=db, pagina=pagina, limite=limite, busqueda=busqueda
    )

    items_serializados: list[file_schemas.FileBase | file_schemas.File] = []

    for item in items:
        entidad, favorito = item

        if isinstance(entidad, ArchivoCompartido):
            archivo: File = entidad.archivo

            items_serializados.append(
                item_schemas.SharedFileItem(
                    id=entidad.id,
                    fecha_compartido=entidad.fecha_compartido,
                    propietario=entidad.propietario,
                    receptor=entidad.receptor,
                    archivo=file_schemas.FileBase(
                        id=entidad.archivo.id,
                        nombre_original=archivo.nombre_original,
                        tamaño_bytes=archivo.tamaño_bytes,
                        fecha_creacion=archivo.fecha_creacion,
                        id_usuario=archivo.id_usuario,
                        nombre_usuario=archivo.usuario.nombre,
                        id_carpeta=archivo.id_carpeta,
                        fecha_eliminacion=archivo.fecha_eliminacion,
                    ),
                    favorito=favorito,
                )
            )
        else:
            carpeta: Folder = entidad.carpeta

            items_serializados.append(
                item_schemas.SharedFolderItem(
                    id=entidad.id,
                    fecha_compartido=entidad.fecha_compartido,
                    propietario=entidad.propietario,
                    receptor=entidad.receptor,
                    carpeta=folder_schemas.FolderBase(
                        id=carpeta.id,
                        nombre_original=carpeta.nombre_original,
                        fecha_creacion=carpeta.fecha_creacion,
                        id_usuario=carpeta.id_usuario,
                        nombre_usuario=carpeta.usuario.nombre,
                        id_carpeta=carpeta.id_carpeta,
                        fecha_eliminacion=carpeta.fecha_eliminacion,
                    ),
                    favorito=favorito,
                )
            )

    return {
        "items": items_serializados,
        "total": total,
        "pagina": pagina,
        "limite": limite,
    }


@item_router.get(
    "/shared/received", response_model=item_schemas.PaginatedSharedItemResponse
)
@limiter.limit(DEFAULT_RATE_LIMIT)
def get_received_items(
    request: Request,
    usuario: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    paginacion: tuple[int, int] = Depends(get_pagination),
    busqueda: str | None = Depends(get_filters),
):
    pagina, limite = paginacion

    total, items = item_services.obtener_items_recibidos_paginados(
        usuario=usuario, db=db, pagina=pagina, limite=limite, busqueda=busqueda
    )

    items_serializados: list[file_schemas.FileBase | file_schemas.File] = []

    for item in items:
        entidad, favorito = item

        if isinstance(entidad, ArchivoCompartido):
            archivo: File = entidad.archivo

            items_serializados.append(
                item_schemas.SharedFileItem(
                    id=entidad.id,
                    fecha_compartido=entidad.fecha_compartido,
                    propietario=entidad.propietario,
                    receptor=entidad.receptor,
                    archivo=file_schemas.FileBase(
                        id=archivo.id,
                        nombre_original=archivo.nombre_original,
                        tamaño_bytes=archivo.tamaño_bytes,
                        fecha_creacion=archivo.fecha_creacion,
                        id_usuario=archivo.id_usuario,
                        nombre_usuario=archivo.usuario.nombre,
                        id_carpeta=archivo.id_carpeta,
                        fecha_eliminacion=archivo.fecha_eliminacion,
                    ),
                    favorito=favorito,
                )
            )
        else:
            carpeta: Folder = entidad.carpeta

            items_serializados.append(
                item_schemas.SharedFolderItem(
                    id=entidad.id,
                    fecha_compartido=entidad.fecha_compartido,
                    propietario=entidad.propietario,
                    receptor=entidad.receptor,
                    carpeta=folder_schemas.FolderBase(
                        id=carpeta.id,
                        nombre_original=carpeta.nombre_original,
                        fecha_creacion=carpeta.fecha_creacion,
                        id_usuario=carpeta.id_usuario,
                        nombre_usuario=carpeta.usuario.nombre,
                        id_carpeta=carpeta.id_carpeta,
                        fecha_eliminacion=carpeta.fecha_eliminacion,
                    ),
                    favorito=favorito,
                )
            )

    return {
        "items": items_serializados,
        "total": total,
        "pagina": pagina,
        "limite": limite,
    }


@item_router.get("/favorite", response_model=item_schemas.PaginatedFavoriteItemReponse)
@limiter.limit(DEFAULT_RATE_LIMIT)
def get_favorite_items(
    request: Request,
    usuario: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    paginacion: tuple[int, int] = Depends(get_pagination),
    busqueda: str | None = Depends(get_filters),
):
    pagina, limite = paginacion

    total, items = favorite_services.obtener_items_favoritos(
        db=db, usuario=usuario, pagina=pagina, limite=limite, busqueda=busqueda
    )

    items_serializados: list[file_schemas.FileBase | file_schemas.File] = []

    for item in items:
        if isinstance(item, ArchivoFavorito):
            archivo: File = item.archivo

            items_serializados.append(
                favorite_schemas.FavoriteFileBase(
                    id=item.id,
                    fecha_favorito=item.fecha_favorito,
                    usuario=item.usuario,
                    archivo=file_schemas.FileBase(
                        id=archivo.id,
                        nombre_original=archivo.nombre_original,
                        tamaño_bytes=archivo.tamaño_bytes,
                        fecha_creacion=archivo.fecha_creacion,
                        id_usuario=archivo.id_usuario,
                        nombre_usuario=archivo.usuario.nombre,
                        id_carpeta=archivo.id_carpeta,
                        fecha_eliminacion=archivo.fecha_eliminacion,
                    ),
                )
            )
        else:
            carpeta: Folder = item.carpeta

            items_serializados.append(
                favorite_schemas.FavoriteFolderBase(
                    id=item.id,
                    fecha_favorito=item.fecha_favorito,
                    usuario=item.usuario,
                    carpeta=folder_schemas.FolderBase(
                        id=carpeta.id,
                        nombre_original=carpeta.nombre_original,
                        fecha_creacion=carpeta.fecha_creacion,
                        id_usuario=carpeta.id_usuario,
                        nombre_usuario=carpeta.usuario.nombre,
                        id_carpeta=carpeta.id_carpeta,
                        fecha_eliminacion=carpeta.fecha_eliminacion,
                    ),
                )
            )

    return {
        "items": items_serializados,
        "total": total,
        "pagina": pagina,
        "limite": limite,
    }
