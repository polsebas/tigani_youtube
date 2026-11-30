"""Normalización editorial determinista de placas quoted_only (offline)."""

from __future__ import annotations

import pytest

from tigani_broadcast.official_data_charts.normalize import (
    format_thousands_es_ar,
    normalize_display_value,
    normalize_indicator_label,
    normalize_quoted_display,
)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("30,000 palos", "USD 30.000 millones"),
        ("3300 palos", "USD 3.300 millones"),
        ("40,000 palos verdes", "USD 40.000 millones"),
    ],
)
def test_palos_a_millones_usd(raw: str, expected: str) -> None:
    assert normalize_display_value(raw) == expected
    # Trazabilidad: el original no se muta vía la API pública.
    assert "palos" in raw.casefold()


def test_riesgo_para_ahi_asr() -> None:
    assert normalize_indicator_label("riesgo para ahí") == "Riesgo país"
    assert normalize_indicator_label("riesgo para ahi") == "Riesgo país"
    assert normalize_indicator_label("riesgo parai") == "Riesgo país"


def test_900_y_pico_de_punto() -> None:
    assert normalize_display_value("900 y pico de punto") == "~900+ puntos básicos"
    assert normalize_display_value("900 y pico de puntos") == "~900+ puntos básicos"


def test_34_y5_porcentaje() -> None:
    assert normalize_display_value("34 y5%") == "34,5%"
    assert normalize_display_value("34 y 5%") == "34,5%"


def test_lista_cotizaciones_dolar() -> None:
    assert (
        normalize_display_value(
            "1700, 1800, 2100",
            indicator_label="dólar",
        )
        == "$1.700 – $1.800 (exterior: $2.100)"
    )


def test_superavit_asr_y_viento_de_cola() -> None:
    assert normalize_indicator_label("superait") == "Superávit"
    assert normalize_indicator_label("superabiá") == "Superávit"
    assert normalize_indicator_label("superhabit") == "Superávit"
    assert (
        normalize_indicator_label(
            "viento de cola",
            raw_value_text="3300 palos",
        )
        == "Superávit comercial (estimado)"
    )


def test_mangos_a_pesos() -> None:
    assert normalize_display_value("500 mangos") == "500 $"


def test_normalize_quoted_display_par_completo() -> None:
    label, value = normalize_quoted_display("riesgo para ahí", "900 y pico de punto")
    assert label == "Riesgo país"
    assert value == "~900+ puntos básicos"


def test_format_thousands_es_ar() -> None:
    assert format_thousands_es_ar(3300) == "3.300"
    assert format_thousands_es_ar(30_000) == "30.000"
    assert format_thousands_es_ar(-1200) == "-1.200"


def test_parse_loose_int_variantes() -> None:
    from tigani_broadcast.official_data_charts.normalize import parse_loose_int

    assert parse_loose_int("") is None
    assert parse_loose_int("1.234,56") == 1234
    assert parse_loose_int("1,234.56") == 1234
    assert parse_loose_int("12.5") == 12
    assert parse_loose_int("abc") is None


def test_rango_sin_contexto_dolar() -> None:
    assert (
        normalize_display_value("1700, 1800, 2100", indicator_label="precios")
        == "Rango $1.700 – $2.100"
    )


def test_etiquetas_vacias_y_sin_cambio() -> None:
    assert normalize_indicator_label("") == ""
    assert normalize_indicator_label("IPC nacional") == "IPC nacional"
    assert normalize_display_value("") == ""
    assert (
        normalize_indicator_label(
            "viento de cola",
            raw_value_text="sin escala",
        )
        == "viento de cola"
    )
