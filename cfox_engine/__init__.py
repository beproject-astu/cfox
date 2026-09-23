"""CFOX engine: deterministic financial computation for the Review 1 prototype.

Pure Python. No UI code and no LLM calls live here. The Streamlit prototype
(and later the FastAPI backend) import these functions unchanged.
"""

from cfox_engine.evidence import Evidence
from cfox_engine.formatting import format_inr

__all__ = ["Evidence", "format_inr"]
