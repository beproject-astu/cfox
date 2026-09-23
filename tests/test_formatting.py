from cfox_engine.evidence import MAX_SOURCE_IDS, make_evidence
from cfox_engine.formatting import format_inr, format_lakh, format_pct


def test_indian_grouping():
    assert format_inr(0) == "₹0"
    assert format_inr(999) == "₹999"
    assert format_inr(1000) == "₹1,000"
    assert format_inr(100000) == "₹1,00,000"
    assert format_inr(1234567) == "₹12,34,567"
    assert format_inr(123456789) == "₹12,34,56,789"
    assert format_inr(-4500000) == "-₹45,00,000"
    assert format_inr(1234.5, decimals=2) == "₹1,234.50"
    assert format_inr(None) == "—"


def test_short_forms():
    assert format_lakh(3120000) == "₹31.2 L"
    assert format_lakh(10500000) == "₹1.05 Cr"
    assert format_pct(0.1234) == "12.3%"


def test_evidence_caps_source_ids():
    ev = make_evidence("x", 1, "a", {}, source_ids=range(120))
    assert len(ev.source_transaction_ids) == MAX_SOURCE_IDS
    assert ev.source_count == 120
    assert ev.to_dict()["metric"] == "x"
