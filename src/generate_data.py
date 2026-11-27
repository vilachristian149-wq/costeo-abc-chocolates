"""Genera los datos sintéticos del año: maestros, pedidos de clientes, órdenes de producción y gastos indirectos."""
import numpy as np
import pandas as pd

from config import (ACTIVITIES, CHANNEL_MIX, CUSTOMERS, DATA_RAW, OVERHEAD, PRIVATE_LABEL_CUSTOMER, PRODUCTS,
                    RESOURCE_DRIVERS, SEASONAL_SKUS, SEED, YEAR)

PRODUCT_COLS = ["sku", "producto", "familia", "precio_lista_usd_kg", "materiales_usd_kg", "horas_mod_kg",
                "horas_maquina_kg", "lote_kg", "cambios_por_orden", "analisis_por_orden", "presentaciones",
                "kg_anual"]
CHANNEL_SCALE = {"Industrial": 1.0, "Exportación": 0.7, "Supermercados": 1.0, "Tiendas especializadas": 0.35}
# Estacionalidad mensual leve: más ventas antes de Navidad y en Fiestas Patrias.
MONTH_WEIGHT = np.array([0.8, 0.8, 0.9, 0.9, 1.0, 1.0, 1.1, 1.0, 1.0, 1.1, 1.2, 1.3])


def masters():
    products = pd.DataFrame(PRODUCTS, columns=PRODUCT_COLS)
    customers = pd.DataFrame(CUSTOMERS, columns=["cliente", "descripcion", "canal", "pedidos_anio",
                                                 "entregas_por_pedido", "descuento"])
    return products, customers


def customer_volumes(products, customers, rng):
    """Reparte las ventas anuales de cada producto entre los clientes que lo compran."""
    size = {c.cliente: CHANNEL_SCALE[c.canal] * rng.lognormal(0, 0.35) for c in customers.itertuples()}
    rows = []
    for p in products.itertuples():
        buyers = []
        for c in customers.itertuples():
            weight = CHANNEL_MIX[c.canal].get(p.sku, 0)
            if p.sku == "MBSUP-90":
                weight = 1.0 if c.cliente == PRIVATE_LABEL_CUSTOMER else 0
            if weight:
                buyers.append((c.cliente, weight * size[c.cliente]))
        total = sum(w for _, w in buyers)
        rows += [(cl, p.sku, p.kg_anual * w / total) for cl, w in buyers]
    return pd.DataFrame(rows, columns=["cliente", "sku", "kg"])


def orders(customers, volumes, rng):
    """Arma los pedidos del año: fechas, líneas por producto y kg de cada línea."""
    header, lines = [], []
    order_id = 0
    for c in customers.itertuples():
        months = rng.choice(np.arange(1, 13), size=c.pedidos_anio, p=MONTH_WEIGHT / MONTH_WEIGHT.sum())
        months.sort()
        ids = []
        for m in months:
            order_id += 1
            day = int(rng.integers(1, 29))
            header.append((f"P{order_id:05d}", pd.Timestamp(YEAR, int(m), day), c.cliente,
                           c.entregas_por_pedido))
            ids.append((f"P{order_id:05d}", int(m)))
        for v in volumes[volumes["cliente"] == c.cliente].itertuples():
            allowed = [i for i, m in ids if m in SEASONAL_SKUS.get(v.sku, range(1, 13))]
            if not allowed:
                continue
            k = max(1, int(round(len(allowed) * 0.7)))
            chosen = rng.choice(allowed, size=min(k, len(allowed)), replace=False)
            shares = rng.dirichlet(np.full(len(chosen), 4.0))
            lines += [(oid, v.sku, v.kg * s) for oid, s in zip(chosen, shares)]
    head = pd.DataFrame(header, columns=["pedido", "fecha", "cliente", "entregas"])
    det = pd.DataFrame(lines, columns=["pedido", "sku", "kg"])
    det["kg"] = det["kg"].round(1)
    head = head[head["pedido"].isin(det["pedido"])].reset_index(drop=True)
    return head, det


def sales_lines(head, det, products, customers):
    d = det.merge(head[["pedido", "fecha", "cliente"]], on="pedido") \
           .merge(products[["sku", "precio_lista_usd_kg"]], on="sku") \
           .merge(customers[["cliente", "descuento"]], on="cliente")
    d["venta_bruta_usd"] = (d["kg"] * d["precio_lista_usd_kg"]).round(2)
    d["descuento_usd"] = (d["venta_bruta_usd"] * d["descuento"]).round(2)
    d["venta_neta_usd"] = d["venta_bruta_usd"] - d["descuento_usd"]
    cols = ["pedido", "fecha", "cliente", "sku", "kg", "venta_bruta_usd", "descuento_usd", "venta_neta_usd"]
    return d[cols].sort_values(["fecha", "pedido", "sku"]).reset_index(drop=True)


def production_orders(sales, products, rng):
    """Se produce lo que se vende cada mes, en lotes del tamaño estándar de cada producto."""
    monthly = sales.assign(mes=sales["fecha"].dt.month).groupby(["sku", "mes"], as_index=False)["kg"].sum()
    p = products.set_index("sku")
    rows = []
    n = 0
    for r in monthly.itertuples():
        info = p.loc[r.sku]
        count = int(np.ceil(r.kg / info.lote_kg))
        for kg in np.full(count, r.kg / count):
            n += 1
            noise = rng.normal(1, 0.03, size=2)
            rows.append((f"OP{n:05d}", YEAR, r.mes, r.sku, round(kg, 1),
                         round(kg * info.horas_mod_kg * noise[0], 2),
                         round(kg * info.horas_maquina_kg * noise[1], 2),
                         int(info.cambios_por_orden), int(info.analisis_por_orden)))
    return pd.DataFrame(rows, columns=["orden", "anio", "mes", "sku", "kg", "horas_mod", "horas_maquina",
                                       "cambios_formato", "analisis_calidad"])


def overhead_tables():
    gl = pd.DataFrame(OVERHEAD, columns=["cuenta", "descripcion", "tipo", "monto_usd"])
    survey = pd.DataFrame([(acc, act, pct) for acc, acts in RESOURCE_DRIVERS.items() for act, pct in acts.items()],
                          columns=["cuenta", "actividad", "porcentaje"])
    activities = pd.DataFrame(ACTIVITIES, columns=["actividad", "descripcion", "inductor", "nivel"])
    return gl, survey, activities


def main():
    rng = np.random.default_rng(SEED)
    products, customers = masters()
    volumes = customer_volumes(products, customers, rng)
    head, det = orders(customers, volumes, rng)
    sales = sales_lines(head, det, products, customers)
    prod = production_orders(sales, products, rng)
    gl, survey, activities = overhead_tables()

    DATA_RAW.mkdir(parents=True, exist_ok=True)
    products.drop(columns="kg_anual").to_csv(DATA_RAW / "productos.csv", index=False)
    customers.to_csv(DATA_RAW / "clientes.csv", index=False)
    head.to_csv(DATA_RAW / "pedidos.csv", index=False)
    sales.to_csv(DATA_RAW / "ventas.csv", index=False)
    prod.to_csv(DATA_RAW / "ordenes_produccion.csv", index=False)
    gl.to_csv(DATA_RAW / "gastos_indirectos.csv", index=False)
    survey.to_csv(DATA_RAW / "encuesta_actividades.csv", index=False)
    activities.to_csv(DATA_RAW / "actividades.csv", index=False)
    print(f"Datos en {DATA_RAW}: {len(head)} pedidos, {len(sales)} líneas de venta, {len(prod)} órdenes de producción")


if __name__ == "__main__":
    main()
