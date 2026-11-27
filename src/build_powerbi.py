"""Exporta un modelo en estrella listo para Power BI."""
import pandas as pd

from config import DATA_OUT, DATA_RAW, LABOR_RATE, POWERBI_DIR


def main():
    out = POWERBI_DIR / "datos"
    out.mkdir(parents=True, exist_ok=True)
    products = pd.read_csv(DATA_RAW / "productos.csv")
    customers = pd.read_csv(DATA_RAW / "clientes.csv")
    sales = pd.read_csv(DATA_RAW / "ventas.csv", parse_dates=["fecha"])
    orders = pd.read_csv(DATA_RAW / "pedidos.csv", parse_dates=["fecha"])
    pc = pd.read_csv(DATA_OUT / "costo_producto.csv")
    rates = pd.read_csv(DATA_OUT / "tasas_actividad.csv")
    volumes = pd.read_csv(DATA_OUT / "inductores.csv")
    matrix = pd.read_csv(DATA_OUT / "costo_cuenta_actividad.csv")
    scen = pd.read_csv(DATA_OUT / "escenarios.csv")
    trad = pd.read_csv(DATA_OUT / "metodo_tradicional.csv").iloc[0]

    dim_product = products[["sku", "producto", "familia", "precio_lista_usd_kg", "lote_kg", "presentaciones"]].merge(
        pc[["sku", "costo_tradicional_usd_kg", "costo_abc_usd_kg"]], on="sku")
    dim_customer = customers[["cliente", "descripcion", "canal", "entregas_por_pedido", "descuento"]].copy()
    dim_customer["etiqueta"] = dim_customer["cliente"] + " · " + dim_customer["descripcion"]
    dim_activity = rates[["actividad", "descripcion", "inductor", "nivel", "costo_usd", "volumen", "tasa_usd"]]

    # Ventas con el costo de producto de cada método y el gasto de venta del método actual
    fact_sales = sales.merge(pc[["sku", "costo_tradicional_usd_kg", "costo_abc_usd_kg"]], on="sku")
    fact_sales["costo_producto_trad_usd"] = fact_sales["kg"] * fact_sales["costo_tradicional_usd_kg"]
    fact_sales["costo_producto_abc_usd"] = fact_sales["kg"] * fact_sales["costo_abc_usd_kg"]
    fact_sales["gasto_venta_trad_usd"] = fact_sales["venta_neta_usd"] * trad["gasto_venta_pct"]
    fact_sales["mes"] = fact_sales["fecha"].dt.to_period("M").dt.to_timestamp()
    fact_sales = fact_sales.drop(columns=["costo_tradicional_usd_kg", "costo_abc_usd_kg"])

    # Costo de cada actividad asignado a productos y clientes
    fact_activity = volumes.merge(rates[["actividad", "tasa_usd"]], on="actividad")
    fact_activity["costo_usd"] = fact_activity["cantidad"] * fact_activity["tasa_usd"]
    fact_activity["sku"] = fact_activity["objeto"].where(fact_activity["tipo"] == "Producto")
    fact_activity["cliente"] = fact_activity["objeto"].where(fact_activity["tipo"] == "Cliente")

    # Costo de fabricación directo y CIF por método, por producto (para comparar métodos)
    fact_cost = pc[["sku", "kg", "venta_neta_usd", "materiales_usd", "mod_usd", "cif_tradicional_usd",
                    "cif_abc_usd"]].copy()

    fact_orders = orders.assign(mes=orders["fecha"].dt.to_period("M").dt.to_timestamp())
    months = pd.DataFrame({"mes": pd.date_range(sales["fecha"].min().to_period("M").to_timestamp(),
                                                periods=12, freq="MS")})
    months["mes_nombre"] = months["mes"].dt.strftime("%b").str.capitalize()
    months["mes_num"] = months["mes"].dt.month

    for name, df in {"dim_producto": dim_product, "dim_cliente": dim_customer, "dim_actividad": dim_activity,
                     "dim_mes": months, "fact_ventas": fact_sales, "fact_actividad": fact_activity,
                     "fact_costo_producto": fact_cost, "fact_pedidos": fact_orders,
                     "fact_cuenta_actividad": matrix[["cuenta", "descripcion", "tipo", "actividad", "costo_usd"]],
                     "escenarios": scen}.items():
        df.to_csv(out / f"{name}.csv", index=False)
    print(f"Modelo de Power BI en {out} (tarifa MOD USD {LABOR_RATE}/h)")


if __name__ == "__main__":
    main()
