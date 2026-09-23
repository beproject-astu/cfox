"""Evidence objects attached to every number the engine produces."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Iterable

MAX_SOURCE_IDS = 50


@dataclass
class Evidence:
    metric: str  # e.g. "runway_months"
    value: float | None
    formula: str  # human-readable, e.g. "cash_balance / net_monthly_burn"
    inputs: dict
    assumptions: list[str]
    source_transaction_ids: list[str]  # sample capped at MAX_SOURCE_IDS; see source_count
    notes: str = ""
    source_count: int = 0  # total number of source transactions behind the value
    label: str = ""  # optional display label, e.g. "Not burning cash (cash-flow positive)"

    def to_dict(self) -> dict:
        return asdict(self)


def cap_ids(ids: Iterable) -> tuple[list[str], int]:
    """Return (first MAX_SOURCE_IDS ids as strings, total count)."""
    ids = [str(i) for i in ids]
    return ids[:MAX_SOURCE_IDS], len(ids)


def make_evidence(
    metric: str,
    value: float | None,
    formula: str,
    inputs: dict,
    assumptions: list[str] | None = None,
    source_ids: Iterable = (),
    notes: str = "",
    label: str = "",
) -> Evidence:
    sample, count = cap_ids(source_ids)
    return Evidence(
        metric=metric,
        value=None if value is None else float(value),
        formula=formula,
        inputs=dict(inputs),
        assumptions=list(assumptions or []),
        source_transaction_ids=sample,
        notes=notes,
        source_count=count,
        label=label,
    )
