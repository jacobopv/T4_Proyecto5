import datetime as dt

from app.schemas.receipt import ReceiptCreate
from app.services.store import ReceiptStore


def _receipt(merchant="TIENDA", total=1000.0):
    return ReceiptCreate(
        merchant=merchant, date=dt.date(2026, 11, 30), total_amount=total
    )


def test_add_assigns_incremental_ids():
    s = ReceiptStore()
    assert s.add(_receipt()).id == 1
    assert s.add(_receipt()).id == 2


def test_get_all_newest_first():
    s = ReceiptStore()
    s.add(_receipt("PRIMERO"))
    s.add(_receipt("SEGUNDO"))
    assert [r.merchant for r in s.get_all()] == ["SEGUNDO", "PRIMERO"]


def test_total_sums_and_rounds():
    s = ReceiptStore()
    s.add(_receipt(total=0.1))
    s.add(_receipt(total=0.2))
    assert s.total() == 0.3


def test_empty_store():
    s = ReceiptStore()
    assert s.get_all() == [] and s.total() == 0.0


def test_clear_resets_ids():
    s = ReceiptStore()
    s.add(_receipt())
    s.clear()
    assert s.get_all() == []
    assert s.add(_receipt()).id == 1


def test_created_at_is_timezone_aware():
    assert ReceiptStore().add(_receipt()).created_at.tzinfo is not None