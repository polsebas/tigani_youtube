"""Normalización editorial determinista para placas `quoted_only` (solo display)."""

from __future__ import annotations

import re
import unicodedata

_WHITESPACE = re.compile(r"\s+")
_NON_ALNUM = re.compile(r"[^a-z0-9\s]+")

# ASR frecuentes en indicator_label (clave normalizada → etiqueta de pantalla).
_ASR_LABEL_FIXES: dict[str, str] = {
    "riesgo para ahi": "Riesgo país",
    "riesgo paraahi": "Riesgo país",
    "riesgo parai": "Riesgo país",
    "riesgo pais": "Riesgo país",
    "superait": "Superávit",
    "superabia": "Superávit",
    "superhabit": "Superávit",
    "superavit": "Superávit",
}

_PALOS = re.compile(
    r"(?i)(?P<num>\d{1,3}(?:[.,]\d{3})*|\d+)"
    r"\s*palos(?:\s+verdes)?"
)
_MANGO = re.compile(r"(?i)\b(?:mango|mangos)\b")
_Y_DECIMAL_PCT = re.compile(r"(?i)(?P<ent>\d+)\s*y\s*(?P<dec>\d+)\s*%")
_Y_PICO_PUNTOS = re.compile(r"(?i)(?P<num>\d{1,3}(?:[.,]\d{3})*|\d+)\s+y\s+pico\s+de\s+punto(?:s)?")
_QUOTE_LIST = re.compile(r"(?P<a>\d{3,5})\s*,\s*(?P<b>\d{3,5})\s*,\s*(?P<c>\d{3,5})")
_MILLONES_HINT = re.compile(r"(?i)\b(?:millones|palos|usd|d[oó]lares?)\b")
_DOLAR_HINT = re.compile(r"(?i)d[oó]lar|blue|mep|ccl|oficial|cotizaci")


def normalize_key(text: str) -> str:
    """Minúsculas sin acentos ni puntuación, espacios colapsados."""
    decomposed = unicodedata.normalize("NFKD", text)
    without_marks = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    folded = without_marks.casefold()
    cleaned = _NON_ALNUM.sub(" ", folded)
    return _WHITESPACE.sub(" ", cleaned).strip()


def format_thousands_es_ar(n: int) -> str:
    """Entero con separador de miles es-AR (punto)."""
    sign = "-" if n < 0 else ""
    digits = f"{abs(n)}"
    parts: list[str] = []
    while digits:
        parts.append(digits[-3:])
        digits = digits[:-3]
    return sign + ".".join(reversed(parts))


def parse_loose_int(raw: str) -> int | None:
    """Parsea enteros con separadores `.`/`,` ambiguos (miles es-AR o US)."""
    cleaned = raw.strip().replace(" ", "")
    if not cleaned:
        return None
    if "," in cleaned and "." in cleaned:
        # Último separador = decimal; el resto = miles → nos quedamos con entero.
        if cleaned.rfind(",") > cleaned.rfind("."):
            cleaned = cleaned.replace(".", "").split(",", 1)[0]
        else:
            cleaned = cleaned.replace(",", "").split(".", 1)[0]
    elif "," in cleaned:
        # "30,000" (US) o "30,5" (AR decimal): si 3 dígitos tras coma → miles.
        left, right = cleaned.split(",", 1)
        cleaned = left + right if len(right) == 3 and right.isdigit() else left
    elif "." in cleaned:
        left, right = cleaned.split(".", 1)
        cleaned = left + right if len(right) == 3 and right.isdigit() else left
    if not cleaned.lstrip("-").isdigit():
        return None
    return int(cleaned)


def normalize_indicator_label(label: str, *, raw_value_text: str = "") -> str:
    """
    Corrige ASR/jerga en la etiqueta de pantalla sin mutar el original.
    `raw_value_text` aporta contexto (p. ej. «viento de cola» + palos/millones).
    """
    stripped = label.strip()
    if not stripped:
        return stripped

    key = normalize_key(stripped)
    if key in _ASR_LABEL_FIXES:
        return _ASR_LABEL_FIXES[key]

    if key == "viento de cola" and _MILLONES_HINT.search(raw_value_text):
        return "Superávit comercial (estimado)"

    # Prefijos ASR parciales: «riesgo para ahi del embajador» → Riesgo país
    if key.startswith("riesgo para") or key.startswith("riesgo parai"):
        return "Riesgo país"
    if key in {"superait", "superabia", "superhabit"} or key.startswith("superait"):
        return "Superávit"

    return stripped


def normalize_display_value(raw_value_text: str, *, indicator_label: str = "") -> str:
    """Formatea el valor citado para broadcast; no altera `raw_value_text` original."""
    text = raw_value_text.strip()
    if not text:
        return text

    text = _normalize_palos(text)
    text = _normalize_y_pico(text)
    text = _normalize_y_decimal_pct(text)
    text = _normalize_mangos(text)
    text = _normalize_quote_list(text, indicator_label=indicator_label)
    return text


def normalize_quoted_display(
    indicator_label: str,
    raw_value_text: str,
) -> tuple[str, str]:
    """Par (etiqueta, valor) listo para placa `quoted_only`."""
    display_label = normalize_indicator_label(
        indicator_label,
        raw_value_text=raw_value_text,
    )
    display_value = normalize_display_value(
        raw_value_text,
        indicator_label=indicator_label,
    )
    return display_label, display_value


def _normalize_palos(text: str) -> str:
    def _repl(match: re.Match[str]) -> str:
        n = parse_loose_int(match.group("num"))
        if n is None:
            return match.group(0)
        return f"USD {format_thousands_es_ar(n)} millones"

    return _PALOS.sub(_repl, text)


def _normalize_mangos(text: str) -> str:
    return _MANGO.sub("$", text)


def _normalize_y_decimal_pct(text: str) -> str:
    def _repl(match: re.Match[str]) -> str:
        return f"{match.group('ent')},{match.group('dec')}%"

    return _Y_DECIMAL_PCT.sub(_repl, text)


def _normalize_y_pico(text: str) -> str:
    def _repl(match: re.Match[str]) -> str:
        n = parse_loose_int(match.group("num"))
        if n is None:
            return match.group(0)
        return f"~{format_thousands_es_ar(n)}+ puntos básicos"

    return _Y_PICO_PUNTOS.sub(_repl, text)


def _normalize_quote_list(text: str, *, indicator_label: str) -> str:
    match = _QUOTE_LIST.fullmatch(text.strip())
    if match is None:
        return text
    if not _DOLAR_HINT.search(indicator_label) and not _DOLAR_HINT.search(text):
        # Sin contexto de dólar: rango genérico.
        a = parse_loose_int(match.group("a"))
        b = parse_loose_int(match.group("b"))
        c = parse_loose_int(match.group("c"))
        if a is None or b is None or c is None:
            return text
        lo, hi = min(a, b, c), max(a, b, c)
        return f"Rango ${format_thousands_es_ar(lo)} – ${format_thousands_es_ar(hi)}"

    a = parse_loose_int(match.group("a"))
    b = parse_loose_int(match.group("b"))
    c = parse_loose_int(match.group("c"))
    if a is None or b is None or c is None:
        return text
    # Convención editorial: dos primeras = rango local; tercera = exterior/paralelo.
    return (
        f"${format_thousands_es_ar(a)} – ${format_thousands_es_ar(b)} "
        f"(exterior: ${format_thousands_es_ar(c)})"
    )
