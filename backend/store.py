"""In-memory dataset store for the API.

# TODO: planned — PostgreSQL storage (see report Table 3.3). Until then, datasets
# live only in this process and are lost when the server restarts.
"""

from __future__ import annotations

import threading
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone

import pandas as pd

MAX_DATASETS = 20


@dataclass
class Dataset:
    id: str
    name: str
    source: str
    ledger: pd.DataFrame
    company: dict
    warnings: list[str]
    ground_truth: pd.DataFrame | None = None
    employees: pd.DataFrame | None = None
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat(timespec="seconds"))
    cache: dict = field(default_factory=dict)  # memoised engine results, e.g. anomaly flags
    lock: threading.Lock = field(default_factory=threading.Lock, repr=False)  # guards slow cached computations

    def info(self) -> dict:
        dates = self.ledger["date"]
        return {
            "dataset_id": self.id, "name": self.name, "source": self.source, "rows": int(len(self.ledger)),
            "date_from": dates.min().strftime("%Y-%m-%d"), "date_to": dates.max().strftime("%Y-%m-%d"),
            "opening_cash_balance": float(self.company.get("opening_cash_balance", 0.0)),
            "warnings": self.warnings, "has_ground_truth": self.ground_truth is not None,
            "has_employees": self.employees is not None, "created_at": self.created_at,
        }


class DatasetStore:
    def __init__(self) -> None:
        self._items: dict[str, Dataset] = {}
        self._lock = threading.Lock()

    def add(self, **kwargs) -> Dataset:
        ds = Dataset(id=uuid.uuid4().hex[:12], **kwargs)
        with self._lock:
            if len(self._items) >= MAX_DATASETS:  # drop the oldest
                self._items.pop(next(iter(self._items)))
            self._items[ds.id] = ds
        return ds

    def get(self, dataset_id: str) -> Dataset | None:
        with self._lock:
            return self._items.get(dataset_id)

    def all(self) -> list[Dataset]:
        with self._lock:
            return list(self._items.values())
