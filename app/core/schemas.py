from pydantic import BaseModel, Field
from datetime import datetime


class GameResult(BaseModel):
    """Her bir oyun turunun sonucunu temsil eden veri modeli."""

    timestamp: str = Field(default_factory=lambda: datetime.now().strftime("%H:%M:%S"))
    hot_item: str = "Unknown"
    winner_item: str
    is_match: bool

    # Pydantic'in veriyi valide etmesini sağlar
    class Config:
        frozen = True  # Verinin sonradan değiştirilmesini engeller (Immutable)
