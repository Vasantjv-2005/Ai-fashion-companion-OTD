from sqlalchemy import Column, Integer, String, Float, DateTime
from sqlalchemy.sql import func

from database import Base


class ClothingItem(Base):
    __tablename__ = "clothing_items"

    id = Column(Integer, primary_key=True, index=True)

    category = Column(String, nullable=False)
    color = Column(String, nullable=False)
    secondary_color = Column(String, default="Unknown")

    # Retained for compatibility with existing records.
    fabric = Column(String, default="Unknown")
    pattern = Column(String, default="Unknown")
    occasion = Column(String, default="Unknown")
    sleeve = Column(String, default="Unknown")
    neckline = Column(String, default="Unknown")

    confidence = Column(Float, nullable=True)
    image_path = Column(String, nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )
