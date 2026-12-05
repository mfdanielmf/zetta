from contextlib import asynccontextmanager

from apscheduler.triggers.interval import IntervalTrigger
from fastapi import FastAPI

from app.config import config
from app.core.logging_config import logger
from app.core.scheduler import scheduler
from app.database.db import SessionLocal
from app.services.trash_services import eliminar_data_papelera


def limpiar_papelera():
    db = SessionLocal()

    try:
        logger.info("Limpiando papelera...")
        eliminar_data_papelera(db)
        logger.info("Papelera limpiada correctamente")
    except Exception as ex:
        db.rollback()
        logger.error(f"Error al limpiar papelera: {ex}")
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Inicializando ZETTA")
    logger.info(
        f"Entorno={config.ENVIRONMENT}, almacenamiento={config.STORAGE_BACKEND}"
    )

    limpiar_papelera()

    scheduler.add_job(
        limpiar_papelera,
        IntervalTrigger(hours=12),
        id="job_limpieza_papelera",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
    )

    scheduler.start()
    logger.info("Scheduler iniciado. Tareas programadas activas")

    yield

    logger.info("Deteniendo ZETTA")
    scheduler.shutdown()
    logger.info("Aplicación detenida correctamente")
