import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture(scope="session")
def generated():
    """The seed-42 synthetic dataset, generated in memory."""
    from cfox_engine.data_gen import generate

    return generate(seed=42)
