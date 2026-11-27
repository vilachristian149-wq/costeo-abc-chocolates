"""Pruebas de las reglas que el costeo nunca debe romper."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import costing  # noqa: E402
from config import DATA_OUT, DATA_RAW, RESOURCE_DRIVERS  # noqa: E402


def read(folder, name):
    path = folder / f"{name}.csv"
    if not path.exists():
        pytest.skip("Corre primero src/run_all.py")
    return pd.read_csv(path)


def test_cada_cuenta_se_reparte_al_100_por_ciento():
    for account, shares in RESOURCE_DRIVERS.items():
        assert sum(shares.values()) == pytest.approx(1.0), account


def test_todo_el_gasto_llega_a_las_actividades():
    gl = read(DATA_RAW, "gastos_indirectos")
    rates = read(DATA_OUT, "tasas_actividad")
    assert rates["costo_usd"].sum() == pytest.approx(gl["monto_usd"].sum())


def test_los_dos_metodos_reparten_el_mismo_gasto_de_fabrica():
    p = read(DATA_OUT, "costo_producto")
    assert p["costo_tradicional_usd"].sum() == pytest.approx(p["costo_abc_usd"].sum(), rel=1e-9)


def test_la_utilidad_total_no_depende_del_metodo():
    c = read(DATA_OUT, "rentabilidad_clientes")
    assert c["utilidad_trad_usd"].sum() == pytest.approx(c["utilidad_abc_usd"].sum(), rel=1e-5)


def test_se_produce_lo_que_se_vende():
    sales = read(DATA_RAW, "ventas").groupby("sku")["kg"].sum()
    prod = read(DATA_RAW, "ordenes_produccion").groupby("sku")["kg"].sum()
    assert np.allclose(sales.sort_index(), prod.sort_index(), rtol=1e-4)


def test_curva_de_ballena_termina_en_100_por_ciento():
    c = read(DATA_OUT, "rentabilidad_clientes")
    assert c["utilidad_acumulada_pct"].iloc[-1] == pytest.approx(1.0)
    assert c["utilidad_abc_usd"].is_monotonic_decreasing


def test_tasa_y_asignacion_en_un_caso_simple():
    # Una cuenta de 1.000 USD, 60 % a cambios de formato y 40 % a calidad.
    gl = pd.DataFrame({"cuenta": ["X"], "monto_usd": [1000.0]})
    survey = pd.DataFrame({"cuenta": ["X", "X"], "actividad": ["CAM", "CAL"], "porcentaje": [0.6, 0.4]})
    costs = costing.activity_costs(gl, survey).set_index("actividad")["costo_usd"]
    assert costs["CAM"] == pytest.approx(600)
    # A: 1 cambio, B: 3 cambios -> tasa 150 por cambio; B absorbe 450.
    volumes = pd.DataFrame({"tipo": ["Producto"] * 2, "objeto": ["A", "B"], "actividad": ["CAM", "CAM"],
                            "cantidad": [1, 3]})
    acts = pd.DataFrame({"actividad": ["CAM"], "descripcion": ["Cambio"], "inductor": ["Cambios"],
                         "nivel": ["Lote"]})
    rates = costing.activity_rates(costs.reset_index(), volumes, acts)
    assert rates.loc[0, "tasa_usd"] == pytest.approx(150)
