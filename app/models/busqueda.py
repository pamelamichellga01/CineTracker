from sqlalchemy import Column, DateTime, Integer, String, Text, UniqueConstraint
from sqlalchemy.sql import func

from ..database import Base


class BusquedaCache(Base):
    __tablename__ = "busquedas_cache"
    __table_args__ = (
        UniqueConstraint("termino", "pagina", name="uq_busqueda_termino_pagina"),
    )

    id = Column(Integer, primary_key=True, index=True)
    termino = Column(String, nullable=False, index=True)
    pagina = Column(Integer, nullable=False, index=True)
    resultados = Column(Text, nullable=False)
    total_paginas = Column(Integer, nullable=False)
    total_resultados = Column(Integer, nullable=False)
    creada_en = Column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)
