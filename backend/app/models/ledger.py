from sqlalchemy import DateTime, Float, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class AssetLedger(Base):
    __tablename__ = "asset_ledger"

    asset_uuid: Mapped[str] = mapped_column(String(64), primary_key=True)
    modality: Mapped[str] = mapped_column(String(16), nullable=False)
    hcs_score: Mapped[float] = mapped_column(Float, nullable=False)
    tof_level: Mapped[str] = mapped_column(String(16), nullable=False)
    certificate_json: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[str] = mapped_column(DateTime(timezone=True), server_default=func.now())
