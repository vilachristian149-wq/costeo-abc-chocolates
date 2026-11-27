"""Costeo tradicional y costeo basado en actividades (ABC) del mismo año, con el mismo gasto total."""
import numpy as np
import pandas as pd

from config import LABOR_RATE

PRODUCT_ACTIVITIES = ["MAQ", "CAM", "PLA", "CAL", "PRE", "INS"]
CUSTOMER_ACTIVITIES = ["PED", "DES"]


def activity_costs(gl: pd.DataFrame, survey: pd.DataFrame) -> pd.DataFrame:
    """Primera etapa: cada cuenta contable se reparte entre actividades según la encuesta."""
    d = survey.merge(gl[["cuenta", "monto_usd"]], on="cuenta")
    d["costo_usd"] = d["monto_usd"] * d["porcentaje"]
    return d.groupby("actividad", as_index=False)["costo_usd"].sum()


def driver_volumes(products: pd.DataFrame, prod: pd.DataFrame, orders: pd.DataFrame) -> pd.DataFrame:
    """Cantidad de cada inductor que consume cada producto o cliente."""
    by_sku = prod.groupby("sku").agg(MAQ=("horas_maquina", "sum"), CAM=("cambios_formato", "sum"),
                                     PLA=("orden", "count"), CAL=("analisis_calidad", "sum"))
    by_sku["INS"] = by_sku["MAQ"]
    by_sku["PRE"] = products.set_index("sku")["presentaciones"]
    prod_long = by_sku.reset_index().melt(id_vars="sku", var_name="actividad", value_name="cantidad") \
                      .rename(columns={"sku": "objeto"}).assign(tipo="Producto")
    by_cust = orders.groupby("cliente").agg(PED=("pedido", "count"), DES=("entregas", "sum"))
    cust_long = by_cust.reset_index().melt(id_vars="cliente", var_name="actividad", value_name="cantidad") \
                       .rename(columns={"cliente": "objeto"}).assign(tipo="Cliente")
    return pd.concat([prod_long, cust_long], ignore_index=True)[["tipo", "objeto", "actividad", "cantidad"]]


def activity_rates(costs: pd.DataFrame, volumes: pd.DataFrame, activities: pd.DataFrame) -> pd.DataFrame:
    """Segunda etapa: tasa de cada actividad = costo de la actividad / volumen total de su inductor."""
    total = volumes.groupby("actividad", as_index=False)["cantidad"].sum().rename(columns={"cantidad": "volumen"})
    d = activities.merge(costs, on="actividad").merge(total, on="actividad")
    d["tasa_usd"] = d["costo_usd"] / d["volumen"]
    return d


def traditional_rates(gl: pd.DataFrame, prod: pd.DataFrame, sales: pd.DataFrame) -> dict:
    """Método actual: gastos de fábrica por hora de MOD y gastos de venta como % de la venta neta."""
    factory = gl.loc[gl["tipo"] == "Fábrica", "monto_usd"].sum()
    selling = gl.loc[gl["tipo"] == "Venta", "monto_usd"].sum()
    return {"tasa_cif_hora_mod": factory / prod["horas_mod"].sum(),
            "gasto_venta_pct": selling / sales["venta_neta_usd"].sum(),
            "cif_fabrica_usd": factory, "gasto_venta_usd": selling}


def product_costs(products, prod, sales, rates, volumes, trad) -> pd.DataFrame:
    """Costo de fabricación y margen bruto por producto con los dos métodos."""
    p = products.set_index("sku")
    agg = prod.groupby("sku").agg(kg=("kg", "sum"), horas_mod=("horas_mod", "sum"),
                                  ordenes=("orden", "count"))
    agg["producto"] = p["producto"]
    agg["familia"] = p["familia"]
    agg["venta_neta_usd"] = sales.groupby("sku")["venta_neta_usd"].sum()
    agg["materiales_usd"] = agg["kg"] * p["materiales_usd_kg"]
    agg["mod_usd"] = agg["horas_mod"] * LABOR_RATE
    agg["cif_tradicional_usd"] = agg["horas_mod"] * trad["tasa_cif_hora_mod"]

    v = volumes[volumes["tipo"] == "Producto"].merge(rates[["actividad", "tasa_usd"]], on="actividad")
    v["costo_usd"] = v["cantidad"] * v["tasa_usd"]
    abc = v.pivot_table(index="objeto", columns="actividad", values="costo_usd", aggfunc="sum")
    for act in PRODUCT_ACTIVITIES:
        agg[f"abc_{act}"] = abc[act]
    agg["cif_abc_usd"] = abc[PRODUCT_ACTIVITIES].sum(axis=1)

    for m in ("tradicional", "abc"):
        agg[f"costo_{m}_usd"] = agg["materiales_usd"] + agg["mod_usd"] + agg[f"cif_{m}_usd"]
        agg[f"costo_{m}_usd_kg"] = agg[f"costo_{m}_usd"] / agg["kg"]
        agg[f"margen_{m}_usd"] = agg["venta_neta_usd"] - agg[f"costo_{m}_usd"]
        agg[f"margen_{m}_pct"] = agg[f"margen_{m}_usd"] / agg["venta_neta_usd"]
    agg["precio_neto_usd_kg"] = agg["venta_neta_usd"] / agg["kg"]
    agg["diferencia_costo_pct"] = agg["costo_abc_usd_kg"] / agg["costo_tradicional_usd_kg"] - 1
    return agg.reset_index().sort_values("venta_neta_usd", ascending=False).reset_index(drop=True)


def customer_profit(sales, customers, orders, prod_costs, rates, volumes, trad) -> pd.DataFrame:
    """Utilidad por cliente: margen de lo que compra menos el costo de atenderlo."""
    unit = prod_costs.set_index("sku")[["costo_tradicional_usd_kg", "costo_abc_usd_kg"]]
    s = sales.merge(unit, left_on="sku", right_index=True)
    s["costo_trad"] = s["kg"] * s["costo_tradicional_usd_kg"]
    s["costo_abc"] = s["kg"] * s["costo_abc_usd_kg"]
    c = s.groupby("cliente").agg(kg=("kg", "sum"), venta_bruta_usd=("venta_bruta_usd", "sum"),
                                 descuento_usd=("descuento_usd", "sum"), venta_neta_usd=("venta_neta_usd", "sum"),
                                 costo_producto_trad_usd=("costo_trad", "sum"),
                                 costo_producto_abc_usd=("costo_abc", "sum"))
    c = customers.set_index("cliente")[["descripcion", "canal"]].join(c)
    o = orders.groupby("cliente").agg(pedidos=("pedido", "count"), entregas=("entregas", "sum"))
    c = c.join(o)
    r = rates.set_index("actividad")["tasa_usd"]
    c["costo_pedidos_usd"] = c["pedidos"] * r["PED"]
    c["costo_entregas_usd"] = c["entregas"] * r["DES"]
    c["costo_servir_abc_usd"] = c["costo_pedidos_usd"] + c["costo_entregas_usd"]
    c["costo_servir_trad_usd"] = c["venta_neta_usd"] * trad["gasto_venta_pct"]
    c["utilidad_trad_usd"] = c["venta_neta_usd"] - c["costo_producto_trad_usd"] - c["costo_servir_trad_usd"]
    c["utilidad_abc_usd"] = c["venta_neta_usd"] - c["costo_producto_abc_usd"] - c["costo_servir_abc_usd"]
    c["margen_trad_pct"] = c["utilidad_trad_usd"] / c["venta_neta_usd"]
    c["margen_abc_pct"] = c["utilidad_abc_usd"] / c["venta_neta_usd"]
    c["kg_por_pedido"] = c["kg"] / c["pedidos"]
    c = c.reset_index().sort_values("utilidad_abc_usd", ascending=False).reset_index(drop=True)
    # Curva de ballena: utilidad acumulada desde el cliente más rentable.
    c["utilidad_acumulada_usd"] = c["utilidad_abc_usd"].cumsum()
    c["utilidad_acumulada_pct"] = c["utilidad_acumulada_usd"] / c["utilidad_abc_usd"].sum()
    c["ranking"] = np.arange(1, len(c) + 1)
    return c


def scenarios(products, prod, orders, customers, sales, rates, scenario_text) -> pd.DataFrame:
    """Capacidad que se libera con cada mejora, valorizada a la tasa de cada actividad.

    El ahorro solo se vuelve caja si la empresa ajusta esa capacidad (turnos, personal, fletes)
    o la usa para vender más; por eso se reporta como costo liberado.
    """
    r = rates.set_index("actividad")["tasa_usd"]
    rows = []

    small_batch = ["BOMB-12", "NAVID-CJ", "MBSUP-90", "TABAG-80"]
    po = prod[prod["sku"].isin(small_batch)]
    # Duplicar el lote reduce a la mitad las órdenes, los cambios y los análisis.
    saved = 0.5 * (len(po) * r["PLA"] + po["cambios_formato"].sum() * r["CAM"]
                   + po["analisis_calidad"].sum() * r["CAL"])
    rows.append(("Lote mínimo", scenario_text["Lote mínimo"], saved))

    small_cust = customers.loc[customers["canal"].isin(["Supermercados", "Tiendas especializadas"]), "cliente"]
    oc = orders[orders["cliente"].isin(small_cust)]
    saved = 0.3 * (len(oc) * r["PED"] + oc["entregas"].sum() * r["DES"])
    rows.append(("Pedido mínimo", scenario_text["Pedido mínimo"], saved))

    pl = sales.loc[sales["sku"] == "MBSUP-90", "venta_neta_usd"].sum()
    rows.append(("Precio marca blanca", scenario_text["Precio marca blanca"], 0.12 * pl))
    return pd.DataFrame(rows, columns=["escenario", "descripcion", "impacto_usd"])
