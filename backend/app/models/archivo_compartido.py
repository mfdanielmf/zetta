import uuid

from sqlalchemy import UUID, Column, DateTime, ForeignKey, UniqueConstraint, func
from sqlalchemy.orm import relationship

from app.database.db import Base


class ArchivoCompartido(Base):
    __tablename__ = "archivos_compartidos"
    __table_args__ = (
        UniqueConstraint(
            "id_archivo",
            "id_receptor",
            name="uq_archivos_compartidos_archivo_receptor",
        ),
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    fecha_compartido = Column(DateTime(timezone=True), default=func.now())

    id_propietario = Column(
        UUID(as_uuid=True), ForeignKey("usuarios.id"), nullable=False, index=True
    )
    id_receptor = Column(
        UUID(as_uuid=True), ForeignKey("usuarios.id"), nullable=False, index=True
    )
    id_archivo = Column(
        UUID(as_uuid=True),
        ForeignKey("archivos.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    propietario = relationship(
        "User",
        back_populates="archivos_compartidos",
        foreign_keys=[id_propietario],
        passive_deletes=True,
    )
    receptor = relationship(
        "User",
        back_populates="archivos_recibidos",
        foreign_keys=[id_receptor],
        passive_deletes=True,
    )
    archivo = relationship(
        "File", back_populates="compartido_con", passive_deletes=True
    )
