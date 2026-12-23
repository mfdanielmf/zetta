import os
from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

# "dev" / "prod" en el env para detectar que config usar
ENVIRONMENT = os.getenv("ENVIRONMENT", "dev").lower()

BASE_DIR = Path(__file__).parent.parent

if ENVIRONMENT == "prod":
    ENV_FILE = BASE_DIR / ".env.prod"
else:
    ENV_FILE = BASE_DIR / ".env.dev"

if not ENV_FILE.exists():
    ENV_FILE = BASE_DIR / ".env"


class Config(BaseSettings):
    ENVIRONMENT: str = "dev"

    # DB
    POSTGRES_USER: str
    POSTGRES_PASSWORD: str
    POSTGRES_DB: str
    POSTGRES_HOST: str
    POSTGRES_PORT: int = 5432

    # BACK
    PORT: int = 8080

    # JWT
    JWT_SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(60)

    # ALMACENAMIENTO
    STORAGE_BACKEND: Literal["local", "s3"] = "local"
    UPLOAD_DIR: str = "/tmp/uploads"

    # AWS S3
    S3_BUCKET_NAME: str | None = None
    S3_ENDPOINT_URL: str | None = None
    AWS_ACCESS_KEY_ID: str | None = None
    AWS_SECRET_ACCESS_KEY: str | None = None
    AWS_REGION: str = "auto"

    # SUBIDAS
    TAMANO_LIMITE: int = 1000 * 1024 * 1024  # 1GB
    CUOTA_USUARIO_BYTES: int = 5 * 1024 * 1024 * 1024  # 5GB
    ZIP_TAMANO_LIMITE: int = 1 * 1024 * 1024 * 1024  # 1GB
    ALLOWED_EXTENSIONS: list[str] = Field(
        default=[
            # Imágenes
            "jpg",
            "jpeg",
            "png",
            "gif",
            "webp",
            "svg",
            "ico",
            # Documentos
            "pdf",
            "doc",
            "docx",
            "xls",
            "xlsx",
            "ppt",
            "pptx",
            "txt",
            "md",
            "csv",
            "rtf",
            "odt",
            "ods",
            "odp",
            # Comprimidos
            "zip",
            "rar",
            "7z",
            "tar",
            "gz",
            # Multimedia
            "mp3",
            "wav",
            "ogg",
            "mp4",
            "webm",
            "mov",
            "avi",
            # Código y datos
            "py",
            "js",
            "html",
            "htm",
            "css",
            "json",
            "xml",
            "yaml",
            "yml",
            "sql",
            "log",
            # Genéricos
            "bin",
        ]
    )

    # PAPELERA
    DIAS_PAPELERA: int = 30

    # POOL
    DB_POOL_SIZE: int = 20
    DB_MAX_OVERFLOW: int = 10
    DB_POOL_RECYCLE: int = 3600  # 1 H

    # CORS
    ALLOWED_ORIGINS: list[str] = Field(default=["http://localhost:5173"])

    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE), env_file_encoding="utf-8", case_sensitive=False
    )


config = Config()
