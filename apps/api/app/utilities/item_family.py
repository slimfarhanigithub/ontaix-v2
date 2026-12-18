"""The family of an item type: Data, Meaning, Work or Use."""

from __future__ import annotations

from typing import Literal

from app.models.storage.base import ItemType

ItemFamily = Literal["data", "meaning", "work", "use"]

_FAMILIES: dict[ItemType, ItemFamily] = {
    ItemType.DATA_SOURCE: "data",
    ItemType.DATAFLOW: "data",
    ItemType.DATASET: "data",
    ItemType.KNOWLEDGE: "meaning",
    ItemType.ONTOLOGY: "meaning",
    ItemType.PROCESS: "work",
    ItemType.AGENT: "work",
    ItemType.ACTION: "work",
    ItemType.APP: "use",
}


def family_of(item_type: ItemType) -> ItemFamily:
    """The family the type belongs to; every type has exactly one."""
    return _FAMILIES[item_type]
