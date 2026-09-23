import io

import pandas as pd
import pytest

from cfox_engine.ingest import LedgerValidationError, clean_name, load_ledger, parse_date

HEADER = ("transaction_id,date,account,transaction_type,amount,vendor,customer,department,"
          "category,payment_method,invoice_id,gst_amount,description\n")


def _load(body: str):
    return load_ledger(io.StringIO(HEADER + body))


def test_parses_both_date_formats():
    assert parse_date("2026-03-05") == pd.Timestamp(2026, 3, 5)
    assert parse_date("05-03-2026") == pd.Timestamp(2026, 3, 5)  # DD-MM-YYYY
    assert parse_date("05/03/2026") == pd.Timestamp(2026, 3, 5)
    assert pd.isna(parse_date("March 5"))
    assert pd.isna(parse_date("31-02-2026"))


def test_clean_name_keeps_acronyms():
    assert clean_name("  shree   BALAJI traders ") == "Shree BALAJI Traders"
    assert clean_name("MSEDCL") == "MSEDCL"
    assert clean_name("patil industrial estates") == "Patil Industrial Estates"
    assert clean_name(None) == ""


def test_clean_ledger_happy_path():
    df, warnings = _load(
        "T1,2026-01-05,Sales Account,credit,1000,,  sai krupa foods ,Sales,Sales,NEFT,INV1,180,\n"
        "T2,06-01-2026,Rent,DEBIT,500,patil estates,,Admin,Rent,NEFT,,90,rent\n"
    )
    assert warnings == []
    assert list(df["transaction_id"]) == ["T1", "T2"]
    assert df.loc[1, "date"] == pd.Timestamp(2026, 1, 6)
    assert df.loc[1, "transaction_type"] == "debit"
    assert df.loc[0, "customer"] == "Sai Krupa Foods"
    assert df.loc[1, "vendor"] == "Patil Estates"
    assert df["amount"].dtype == float


def test_drops_exact_duplicates_and_reports():
    row = "T1,2026-01-05,Rent,debit,500,Patil,,Admin,Rent,NEFT,,90,rent\n"
    df, warnings = _load(row + row + row)
    assert len(df) == 1
    assert any("Dropped 2 exact duplicate" in w for w in warnings)


def test_flags_negative_and_missing_values():
    df, warnings = _load(
        "T1,2026-01-05,Rent,debit,-500,Patil,,Admin,Rent,NEFT,,90,rent\n"
        "T2,,Rent,debit,500,Patil,,Admin,Rent,NEFT,,90,no date\n"
        "T3,2026-01-07,Rent,debit,abc,Patil,,Admin,Rent,NEFT,,,bad amount\n"
        "T4,2026-01-08,Rent,debit,700,,,Admin,Rent,Cash,,,no vendor\n"
    )
    assert list(df["transaction_id"]) == ["T1", "T4"]
    text = " | ".join(warnings)
    assert "negative amount" in text and "T1" in text
    assert "non-numeric amount" in text
    assert "Dropped 2 row(s) with a missing or invalid" in text
    assert "gst_amount" in text
    assert "1 debit row(s) have no vendor" in text
    assert df.loc[df.transaction_id == "T4", "gst_amount"].item() == 0.0


def test_missing_columns_raise():
    with pytest.raises(LedgerValidationError, match="gst_amount"):
        load_ledger(pd.DataFrame({"transaction_id": ["T1"], "date": ["2026-01-01"]}).assign(
            account="", transaction_type="debit", amount=1, vendor="", customer="",
            department="", category="", payment_method="", invoice_id="", description=""))


def test_generated_ledger_loads_cleanly(generated):
    df, warnings = load_ledger(generated["ledger"])
    assert warnings == []
    assert len(df) == len(generated["ledger"])
