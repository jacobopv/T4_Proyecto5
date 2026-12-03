from app.ai.ocr_engine import OcrLine, group_into_rows

def _line(text, x, y):
    return OcrLine(text=text, confidence=0.9, box=[[x, y], [x + 80, y], [x + 80, y + 20], [x, y + 20]])

def test_group_into_rows_joins_same_row_and_orders():
    lines = [_line("85.400", 300, 102), _line("SUBTOTAL", 10, 60), _line("TOTAL", 10, 100)]
    assert group_into_rows(lines) == ["SUBTOTAL", "TOTAL 85.400"]

def test_group_into_rows_empty():
    assert group_into_rows([]) == []

