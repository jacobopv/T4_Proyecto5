
import datetime as dt


def format_cop(value: float | int | None) -> str:
    # 85400 -> '$ 85.400'; 85400.5 -> '$ 85.400,50'. None -> '—'.
    if value is None:
        return "—"
    value = float(value)
    if abs(value - round(value)) < 0.005:
        text = f"{round(value):,}".replace(",", ".")
    else:
        text = f"{value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"$ {text}"


def format_date(value: str | None) -> str:
    #'2026-11-30' -> '30/11/2026'. Si no es una fecha ISO válida, devuelve el texto tal cual.
    if not value:
        return "—"
    try:
        return dt.date.fromisoformat(value).strftime("%d/%m/%Y")
    except ValueError:
        return value
