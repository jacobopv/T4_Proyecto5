import pytest

from app.ai import parser


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("85.400", 85400.0),
        ("85,400", 85400.0),
        ("85.400,50", 85400.5),
        ("85,400.50", 85400.5),
        ("$ 85.400", 85400.0),
        ("1.234.567", 1234567.0),
        ("12,50", 12.5),
        ("85400", 85400.0),
        ("abc", None),
    ],
)
def test_parse_amount(raw, expected):
    assert parser.parse_amount(raw) == expected


RECIBO = [
    "FERRETERIA CENTRAL S.A.S",
    "NIT 900.123.456-7",
    "CRA 45 # 12-30 TEL 3001234567",
    "FACTURA DE VENTA No 004521",
    "FECHA: 30/11/2026 14:32",
    "TORNILLO 1/2 X 10   12.000",
    "MARTILLO               45.000",
    "SUBTOTAL              71.765",
    "IVA 19%               13.635",
    "TOTAL A PAGAR  $ 85.400",
    "EFECTIVO             100.000",
    "CAMBIO                14.600",
]


def test_total_ignores_subtotal_and_change():
    f = parser.extract_total(RECIBO)
    assert f.value == 85400.0 and f.confidence >= 0.9


def test_total_value_on_next_line():
    assert parser.extract_total(["TOTAL", "$ 23.900", "GRACIAS"]).value == 23900.0


def test_total_fallback_is_max_amount():
    f = parser.extract_total(["PAN  2.500", "LECHE 4.200"])
    assert f.value == 4200.0 and f.confidence < 0.5


def test_total_ignores_phone_numbers():
    assert parser.extract_total(["TEL 3001234567", "TOTAL 15.000"]).value == 15000.0


@pytest.mark.parametrize(
    "line,iso",
    [
        ("FECHA: 30/11/2026", "2026-11-30"),
        ("2026-11-30 14:32:10", "2026-11-30"),
        ("30-11-26", "2026-11-30"),
        ("30 NOV 2026", "2026-11-30"),
        ("30 de noviembre de 2026", "2026-11-30"),
        ("11/30/2026", "2026-11-30"),  # mes/día si día/mes es inválido
    ],
)
def test_extract_date(line, iso):
    assert parser.extract_date(["algo", line]).value == iso


def test_date_not_found():
    assert parser.extract_date(["TOTAL 1.000"]).value is None


def test_merchant_skips_nit_and_address():
    assert parser.extract_merchant(RECIBO).value == "FERRETERIA CENTRAL S.A.S"


def test_merchant_skips_leading_noise():
    lines = ["*** 123 ***", "FACTURA DE VENTA", "DROGUERIA LA ECONOMIA", "NIT 800.1-2"]
    assert parser.extract_merchant(lines).value == "DROGUERIA LA ECONOMIA"


# --- Caso real (factura leída con EasyOCR): el OCR separa los miles con espacios ---
def test_total_with_ocr_spaces_in_thousands():
    lines = ["SUBTOTAL 82. 285,", "[VA 3. 214, 3", "TOTAL A PAGAR 85. 500, 0"]
    assert parser.extract_total(lines).value == 85500.0


def test_merchant_strips_trailing_symbols():
    assert parser.extract_merchant(["Manyi MASGOTAS SA $", "NIT: 901683777-5"]).value == "MANYI MASGOTAS SA"

def test_total_ignores_column_header_before_first_item():
    lines = ["COD DESCRIPCION UND CANT VALOR TOTAL", "Item 1: 31753 AGUILA LIGHT MICHELADA UND",
             "SUBTOTAL: $ 125.000", "PROPINA $ 12.500", "TOTAL: $ 137.500"]
    assert parser.extract_total(lines).value == 137500.0


def test_total_value_alone_on_next_line_still_works():
    assert parser.extract_total(["TOTAL A PAGAR", "$ 85.400"]).value == 85400.0


@pytest.mark.parametrize("line,expected", [
    ("FECHA FACTURA 17-sep-25", "2025-09-17"),
    ("FECHA FACTURA 17-sep -25", "2025-09-17"),
    ("Fecha: 2019/06/19 10:01", "2019-06-19"),
])
def test_extract_date_abbreviated_month_with_dashes(line, expected):
    assert parser.extract_date([line]).value == expected
    assert parser.extract_merchant(lines).value == "DROGUERIA LA ECONOMIA"
