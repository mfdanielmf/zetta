import uuid

from sqlalchemy import UUID, Column, DateTime, ForeignKey, UniqueConstraint, func
from sqlalchemy.orm import relationship

from app.database.db import Base


class CarpetaFavorita(Base):
    __tablename__ = "carpetas_favoritas"
    __table_args__ = (
        UniqueConstraint(
            "id_usuario",
            "id_carpeta",
            name="uq_carpetas_favoritas_usuario_carpeta",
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
    id_carpeta = Column(
        UUID(as_uuid=True),
        ForeignKey("carpetas.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    carpeta = relationship("Folder", back_populates="favoritos", passive_deletes=True)
    usuario = relationship("User", back_populates="carpetas_favoritas")
