"""Storage mapping for the `ontology` table (the v1 company, whose name the code keeps).

The name and the description of an ontology are those of its item: `name` and `sub` are read
from the `item` row that shares the ontology's id, and are written through the item.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Integer,
    UniqueConstraint,
    Uuid,
    select,
    text,
)
from sqlalchemy.orm import Mapped, column_property, mapped_column

from app.models.storage.base import Base
from app.models.storage.item import Item


class Company(Base):
    __tablename__ = "ontology"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id"),
        ForeignKeyConstraint(
            ["tenant_id", "id", "item_type"],
            ["item.tenant_id", "item.id", "item.type"],
            ondelete="RESTRICT",
            name="ontology_is_item",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)
    tenant_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("tenant.id", ondelete="CASCADE"))
    item_type: Mapped[str] = mapped_column(server_default=text("'ontology'"))
    key: Mapped[str]
    name: Mapped[str] = column_property(
        select(Item.name).where(Item.id == id).correlate_except(Item).scalar_subquery(),
        expire_on_flush=False,
    )
    sub: Mapped[str] = column_property(
        select(Item.description).where(Item.id == id).correlate_except(Item).scalar_subquery(),
        expire_on_flush=False,
    )
    position: Mapped[int] = mapped_column(Integer)
    is_home: Mapped[bool] = mapped_column(Boolean, server_default=text("false"))
    learning: Mapped[bool] = mapped_column(Boolean, server_default=text("true"))
    # The model language (`en`, `fr`, `de`): speech, extraction, expansion, drafts and export.
    language: Mapped[str] = mapped_column(server_default=text("'en'"))
    dying_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()")
    )
