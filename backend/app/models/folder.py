import uuid

from sqlalchemy import Column, DateTime, ForeignKey, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database.db import Base


class Folder(Base):
    __tablename__ = "carpetas"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    nombre_original = Column(String(100), nullable=False)
    path = Column(String, nullable=False, index=True)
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

    carpeta = relationship("Folder", remote_side=[id], back_populates="carpetas")
    usuario = relationship("User", back_populates="carpetas", passive_deletes=True)
    archivos = relationship(
        "File", back_populates="carpeta", cascade="all, delete-orphan"
    )
    carpetas = relationship(
        "Folder", back_populates="carpeta", cascade="all, delete-orphan"
    )
    compartida_con = relationship(
        "CarpetaCompartida", back_populates="carpeta", passive_deletes=True
    )
    favoritos = relationship(
        "CarpetaFavorita", back_populates="carpeta", passive_deletes=True
    )
