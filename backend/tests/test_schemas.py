# Validación de los modelos Pydantic (Integrante 1).

import datetime as dt

from pydantic import ValidationError
import pytest

from app.schemas.receipt import ExtractionResponse, ReceiptCreate, SummaryResponse


def _valid(**overrides):
    data = {"merchant": "FERRETERIA CENTRAL", "date": "2026-11-30", "total_amount": 85400}
    data.update(overrides)
    return data


def test_valid_receipt():
    r = ReceiptCreate(**_valid())
    assert r.merchant == "FERRETERIA CENTRAL"
    assert r.date == dt.date(2026, 11, 30)
    assert r.total_amount == 85400.0


def test_merchant_is_stripped():
    assert ReceiptCreate(**_valid(merchant="  Don Pepe  ")).merchant == "Don Pepe"


@pytest.mark.parametrize("merchant", ["", "   "])
def test_empty_merchant_rejected(merchant):
    with pytest.raises(ValidationError):
        ReceiptCreate(**_valid(merchant=merchant))


@pytest.mark.parametrize("total", [0, -5, 2_000_000_000])
def test_invalid_total_rejected(total):
    with pytest.raises(ValidationError):
        ReceiptCreate(**_valid(total_amount=total))


@pytest.mark.parametrize("bad_date", ["30/11/2026", "ayer", "2026-13-45", "2099-01-01"])
def test_invalid_date_rejected(bad_date):
    with pytest.raises(ValidationError):
        ReceiptCreate(**_valid(date=bad_date))


def test_extraction_response_allows_missing_fields():
    r = ExtractionResponse(
        merchant=None,
        date=None,
        total_amount=None,
        raw_text_lines=0,
        confidence=0.1,
    )
    assert r.model_dump()["merchant"] is None


def test_extraction_response_confidence_range():
    with pytest.raises(ValidationError):
        ExtractionResponse(raw_text_lines=3, confidence=1.5)


def test_extraction_response_serializes_date_as_iso():
    r = ExtractionResponse(date="2026-11-30", raw_text_lines=1, confidence=0.5)
    assert r.model_dump(mode="json")["date"] == "2026-11-30"


def test_all_models_have_swagger_examples():
    for model in (ExtractionResponse, ReceiptCreate, SummaryResponse):
        assert model.model_json_schema().get("examples"), model.__name__