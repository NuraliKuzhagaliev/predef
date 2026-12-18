from __future__ import annotations

from app.adapters.base import AdapterError, DatasetAdapter
from app.adapters.cicids2017 import Cicids2017Adapter
from app.adapters.unsw_nb15 import UnswNb15Adapter

_ADAPTERS: dict[str, DatasetAdapter] = {a.id: a for a in (UnswNb15Adapter(), Cicids2017Adapter())}


def list_adapters() -> list[DatasetAdapter]:
    return list(_ADAPTERS.values())


def get_adapter(dataset_id: str) -> DatasetAdapter:
    try:
        return _ADAPTERS[dataset_id]
    except KeyError:
        raise AdapterError(f"Unknown dataset format '{dataset_id}'. Supported: "
                           + ", ".join(_ADAPTERS)) from None
