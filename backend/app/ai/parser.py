from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date

# ----------------------------------------------------------------------------- montos
from dataclasses import dataclass
from datetime import date

# ----------------------------------------------------------------------------- montos

_NUMBER_RE = re.compile(r"\d[\d.,]*\d|\d")


def parse_amount(token: str) -> float | None:
    """Convierte '85.400', '85,400.00', '85.400,50', '$85400' en float. None si no es un monto."""
    token = token.strip().replace("$", "").replace(" ", "")
    if not token or not re.fullmatch(r"\d[\d.,]*", token):
        return None
    has_dot, has_comma = "." in token, "," in token
    if has_dot and has_comma:
        decimal_sep = "." if token.rfind(".") > token.rfind(",") else ","
        thousand_sep = "," if decimal_sep == "." else "."
        token = token.replace(thousand_sep, "").replace(decimal_sep, ".")
    elif has_dot or has_comma:
        sep = "." if has_dot else ","
        parts = token.split(sep)
        if len(parts) > 2:  # 1.234.567 -> miles
            token = "".join(parts)
        elif len(parts[1]) == 3:  # 85.400 -> miles (en COP casi nunca hay decimales de 3 dígitos)
            token = "".join(parts)
        else:  # 85,50 -> decimal
            token = parts[0] + "." + parts[1]
    try:
        return float(token)
    except ValueError:
        return None


# El OCR a veces separa los miles con un espacio: "85. 500, 0" debe leerse como "85.500,0"
_OCR_SPACE_SEP = re.compile(r"(?<=\d)([.,])\s+(?=\d)")

def _amounts_in(line: str) -> list[float]:
    """Montos plausibles de una línea. Descarta NIT, teléfonos y códigos (muchos dígitos sin separador)."""
    line = _OCR_SPACE_SEP.sub(r"\1", line)
def _amounts_in(line: str) -> list[float]:
    """Montos plausibles de una línea. Descarta NIT, teléfonos y códigos (muchos dígitos sin separador)."""
    line = _OCR_SPACE_SEP.sub(r"\1", line)
    values: list[float] = []
    for raw in _NUMBER_RE.findall(line):
        digits = re.sub(r"\D", "", raw)
        if len(digits) > 10:
            continue
        if raw.isdigit() and len(digits) > 7:  # p. ej. 3001234567
            continue
        value = parse_amount(raw)
        if value is not None and value > 0:
            values.append(value)
    return values


# palabra clave -> prioridad (mayor = más confiable)
_TOTAL_KEYWORDS: list[tuple[re.Pattern[str], int]] = [
    (re.compile(r"TOTAL\s*A\s*PAGAR|VALOR\s*A\s*PAGAR|NETO\s*A\s*PAGAR|GRAN\s*TOTAL"), 5),
    (re.compile(r"VALOR\s*TOTAL|TOTAL\s*FACTURA|TOTAL\s*VENTA|TOTAL\s*COMPRA"), 4),
    (re.compile(r"\bTOTAL\b"), 3),
    (re.compile(r"A\s*PAGAR|\bPAGO\b|\bVALOR\b"), 1),
]
_TOTAL_EXCLUDE = re.compile(
    r"SUB\s*-?\s*TOTAL|TOTAL\s*(IVA|ITEMS?|ART|DESC|IMPUESTO|UNID|PRODUCTOS?)|IMPOCONSUMO|"
    r"\bCAMBIO\b|EFECTIVO|\bRECIBIDO\b|\bBASE\b|PROPINA"
)


@dataclass
class Field:
    value: object | None
    confidence: float  # 0..1 (heurística, no del OCR)


def extract_total(lines: list[str]) -> Field:
    best: tuple[int, int, float] | None = None  # (prioridad, índice_línea, valor)
    for i, line in enumerate(lines):
        up = line.upper()
        if _TOTAL_EXCLUDE.search(up):
            continue
        priority = max((p for rx, p in _TOTAL_KEYWORDS if rx.search(up)), default=0)
        if not priority:
            continue
        amounts = _amounts_in(line)
        # El valor quedó en la línea siguiente. Solo vale si esa línea es SOLO un monto: así un encabezado
        # de columna ("CANT VALOR TOTAL") no toma el código o el valor del primer producto.
        if not amounts and i + 1 < len(lines) and not re.search(r"[A-ZÁÉÍÓÚÑ]", lines[i + 1].upper()):
            amounts = _amounts_in(lines[i + 1])
        if not amounts:
            continue
        candidate = (priority, i, amounts[-1])  # el monto más a la derecha
        # prioridad más alta gana; a igual prioridad, la línea más abajo (el total va al final)
        if best is None or (candidate[0], candidate[1]) > (best[0], best[1]):
            best = candidate
    if best:
        return Field(best[2], 0.95 if best[0] >= 4 else 0.85 if best[0] == 3 else 0.6)
    # Respaldo: el monto más grande del recibo (suele ser el total)
    everything = [a for line in lines if not _TOTAL_EXCLUDE.search(line.upper()) for a in _amounts_in(line)]
    # Respaldo: el monto más grande del recibo (suele ser el total)
    everything = [a for line in lines if not _TOTAL_EXCLUDE.search(line.upper()) for a in _amounts_in(line)]
    if everything:
        return Field(max(everything), 0.4)
    return Field(None, 0.0)


# ----------------------------------------------------------------------------- fecha

_MONTHS = {
    "ENE": 1, "FEB": 2, "MAR": 3, "ABR": 4, "MAY": 5, "JUN": 6,
    "JUL": 7, "AGO": 8, "SEP": 9, "SET": 9, "OCT": 10, "NOV": 11, "DIC": 12,
}
_DATE_YMD = re.compile(r"(?<!\d)(\d{4})\s*[-/.]\s*(\d{1,2})\s*[-/.]\s*(\d{1,2})(?!\d)")
_DATE_DMY = re.compile(r"(?<!\d)(\d{1,2})\s*[-/.]\s*(\d{1,2})\s*[-/.]\s*(\d{4}|\d{2})(?!\d)")
# "30 NOV 2026", "30 de noviembre de 2026", "17-sep-25" (guiones, puntos o espacios como separador)
_DATE_TEXT = re.compile(
    r"(?<!\d)(\d{1,2})[\s\-./]*(?:DE\s+)?(ENE|FEB|MAR|ABR|MAY|JUN|JUL|AGO|SEP|SET|OCT|NOV|DIC)[A-Z]*[\s\-./,]*(?:DE\s+|DEL\s+)?(\d{4}|\d{2})(?!\d)"
)


def _safe_date(y: int, m: int, d: int) -> date | None:
    if y < 100:
        y += 2000
    if not (2000 <= y <= date.today().year + 1):
        return None
    try:
        return date(y, m, d)
    except ValueError:
        return None


def _dates_in(line: str) -> list[date]:
    up = line.upper()
    found: list[date] = []
    for y, m, d in _DATE_YMD.findall(up):
        if (dt := _safe_date(int(y), int(m), int(d))):
            found.append(dt)
    for a, b, y in _DATE_DMY.findall(up):
        a, b, y = int(a), int(b), int(y)
        dt = _safe_date(y, b, a) or _safe_date(y, a, b)  # día/mes; si no es válido, mes/día
        if dt:
            found.append(dt)
    for d, mon, y in _DATE_TEXT.findall(up):
        if (dt := _safe_date(int(y), _MONTHS[mon], int(d))):
            found.append(dt)
    return found


def extract_date(lines: list[str]) -> Field:
    fallback: date | None = None
    for line in lines:
        found = _dates_in(line)
        if not found:
            continue
        if re.search(r"FECHA|F\.?\s*EMISI|EMISI[OÓ]N|\bFEC\b", line.upper()):
            return Field(found[0].isoformat(), 0.95)
        fallback = fallback or found[0]
    if fallback:
        return Field(fallback.isoformat(), 0.8)
    return Field(None, 0.0)


# ----------------------------------------------------------------------------- comercio

_MERCHANT_SKIP = re.compile(
    r"\bNIT\b|N\.I\.T|\bRUT\b|\bTEL\b|TEL[EÉ]F|\bCEL\b|WWW\.|HTTP|@|\.COM|"
    r"FACTURA|RECIBO|TIQUETE|TICKET|COMPROBANTE|REGIMEN|R[EÉ]GIMEN|RESOLUCI|AUTORIZ|"
    r"\bCALLE\b|\bCARRERA\b|\bCRA\b|\bCLL?\b|\bAV\b|AVENIDA|DIAGONAL|TRANSVERSAL|\bKM\b|"
    r"BIENVENID|GRACIAS|CAJERO|CLIENTE|\bFECHA\b|\bHORA\b|RESPONSABLE|IVA"
)}
_BUSINESS_SUFFIX = re.compile(r"\b(S\.?\s?A\.?\s?S\.?|LTDA\.?|S\.?\s?A\.?|E\.?\s?U\.?|Y\s+CIA|& CIA)\b")
_BUSINESS_SUFFIX = re.compile(r"\b(S\.?\s?A\.?\s?S\.?|LTDA\.?|S\.?\s?A\.?|E\.?\s?U\.?|Y\s+CIA|& CIA)\b")
_BUSINESS_SUFFIX = re.compile(
    r"\b(S\.?\s?A\.?\s?S\.?|LTDA\.?|S\.?\s?A\.?|E\.?\s?U\.?|Y\s+CIA|& CIA)\b"
)

def extract_merchant(lines: list[str], max_lines: int = 8) -> Field:
    best: tuple[float, str] | None = None
    for idx, line in enumerate(lines[:max_lines]):
        text = re.sub(r"\s+", " ", line).strip(" .,:;-_*#|$")
        text = re.sub(r"\s+", " ", line).strip(" .,:;-_*#|$")
        text = re.sub(r"\s+", " ", line).strip(" .,:;-_*#|")
        letters = sum(c.isalpha() for c in text)
        if len(text) < 3 or letters < 3:
            continue
        if _MERCHANT_SKIP.search(text.upper()) or _dates_in(text):
            continue
        if letters / len(text) < 0.6:  # demasiados dígitos/símbolos -> no es un nombre
            continue
        score = 10.0 - idx  # más arriba = mejor
        if text.isupper():
            score += 1.5
        if _BUSINESS_SUFFIX.search(text.upper()):
            score += 2.5
        if best is None or score > best[0]:
            best = (score, text.upper())
    if best:
        return Field(best[1], 0.85 if best[0] >= 9 else 0.65)
    return Field(None, 0.0)