import uuid

from sqlalchemy import UUID, Column, DateTime, ForeignKey, UniqueConstraint, func
from sqlalchemy.orm import relationship

from app.database.db import Base


class ArchivoFavorito(Base):
    __tablename__ = "archivos_favoritos"
    __table_args__ = (
        UniqueConstraint(
            "id_usuario",
            "id_archivo",
            name="uq_archivos_favoritos_usuario_archivo",
        ),
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    fecha_favorito = Column(DateTime(timezone=True), default=func.now())

    id_usuario = Column(
        UUID(as_uuid=True),
        ForeignKey("usuarios.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    id_archivo = Column(
        UUID(as_uuid=True),
        ForeignKey("archivos.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    archivo = relationship("File", back_populates="favoritos", passive_deletes=True)
    usuario = relationship(
        "User", back_populates="archivos_favoritos", passive_deletes=True
    )
