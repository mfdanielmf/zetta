import uuid

from sqlalchemy import (
    UUID,
    BigInteger,
    Column,
    DateTime,
    ForeignKey,
    Index,
    String,
    func,
    text,
)
from sqlalchemy.orm import relationship

from app.database.db import Base


class File(Base):
    __tablename__ = "archivos"
    __table_args__ = (
        Index(
            "uq_archivos_usuario_carpeta_nombre_activo",
            "id_usuario",
            "id_carpeta",
            "nombre_original",
            unique=True,
            postgresql_where=text("fecha_eliminacion IS NULL"),
            postgresql_nulls_not_distinct=True,
        ),
        Index(
            "ix_archivos_usuario_tamano",
            "id_usuario",
            postgresql_include=["tamaño_bytes"],
        ),
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    nombre_original = Column(String(100), nullable=False)
    path = Column(String, nullable=False, index=True)
    tamaño_bytes = Column(BigInteger, nullable=False)
    fecha_creacion = Column(DateTime(timezone=True), default=func.now())
    fecha_eliminacion = Column(DateTime(timezone=True), nullable=True, index=True)

    id_usuario = Column(
        UUID(as_uuid=True), ForeignKey("usuarios.id"), nullable=False, index=True
    )
    id_carpeta = Column(
        UUID(as_uuid=True),
        ForeignKey("carpetas.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )

    usuario = relationship("User", back_populates="archivos", passive_deletes=True)
    carpeta = relationship("Folder", back_populates="archivos", passive_deletes=True)
    compartido_con = relationship(
        "ArchivoCompartido", back_populates="archivo", passive_deletes=True
    )
    favoritos = relationship(
        "ArchivoFavorito", back_populates="archivo", passive_deletes=True
    )
