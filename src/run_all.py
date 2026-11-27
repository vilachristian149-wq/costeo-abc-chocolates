"""Corre el caso completo: datos -> SQL -> costeo tradicional y ABC -> rentabilidad -> escenarios -> salidas."""
import numpy as np
import pandas as pd

import build_excel
import build_powerbi
import charts
import costing
import database
import generate_data
from config import DATA_OUT, DATA_RAW, LABOR_RATE, SCENARIOS


def load_raw():
    names = ["productos", "clientes", "pedidos", "ventas", "ordenes_produccion", "gastos_indirectos",
             "encuesta_actividades", "actividades"]
    raw = {n: pd.read_csv(DATA_RAW / f"{n}.csv") for n in names}
    for n in ("pedidos", "ventas"):
        raw[n]["fecha"] = pd.to_datetime(raw[n]["fecha"])
    return raw


def main() -> None:
    generate_data.main()
    raw = load_raw()

    # SQL: tasas, costo por producto y utilidad por cliente
    for name, df in raw.items():
        database.load_table(df, name)
    database.load_table(pd.DataFrame({"nombre": ["tarifa_mod_usd_hora"], "valor": [LABOR_RATE]}), "parametros")
    rates_sql = database.run_query("01_tasas_actividad.sql")
    database.load_table(rates_sql, "tasas_actividad")
    products_sql = database.run_query("02_costo_producto.sql")
    database.load_table(products_sql, "costo_producto")
    customers_sql = database.run_query("03_rentabilidad_clientes.sql")

    # Python: el mismo cálculo, con el detalle por actividad
    costs = costing.activity_costs(raw["gastos_indirectos"], raw["encuesta_actividades"])
    volumes = costing.driver_volumes(raw["productos"], raw["ordenes_produccion"], raw["pedidos"])
    rates = costing.activity_rates(costs, volumes, raw["actividades"])
    trad = costing.traditional_rates(raw["gastos_indirectos"], raw["ordenes_produccion"], raw["ventas"])
    products = costing.product_costs(raw["productos"], raw["ordenes_produccion"], raw["ventas"], rates, volumes, trad)
    customers = costing.customer_profit(raw["ventas"], raw["clientes"], raw["pedidos"], products, rates, volumes,
                                        trad)
    scen = costing.scenarios(raw["productos"], raw["ordenes_produccion"], raw["pedidos"], raw["clientes"],
                             raw["ventas"], rates, SCENARIOS)

    # Los dos cálculos deben coincidir
    check_p = products.set_index("sku")["costo_abc_usd_kg"].sort_index()
    assert np.allclose(check_p, products_sql.set_index("sku")["costo_abc_usd_kg"].sort_index())
    check_c = customers.set_index("cliente")["utilidad_abc_usd"].sort_index()
    assert np.allclose(check_c, customers_sql.set_index("cliente")["utilidad_usd"].sort_index())
    print("SQL y pandas coinciden en el costo por producto y la utilidad por cliente.")

    matrix = raw["encuesta_actividades"].merge(raw["gastos_indirectos"], on="cuenta")
    matrix["costo_usd"] = matrix["monto_usd"] * matrix["porcentaje"]

    DATA_OUT.mkdir(parents=True, exist_ok=True)
    outputs = {"tasas_actividad": rates, "costo_cuenta_actividad": matrix, "inductores": volumes,
               "costo_producto": products, "rentabilidad_clientes": customers, "escenarios": scen,
               "metodo_tradicional": pd.DataFrame([trad])}
    for name, df in outputs.items():
        df.to_csv(DATA_OUT / f"{name}.csv", index=False)

    pd.set_option("display.width", 200)
    print("\nTasas por actividad\n", rates[["actividad", "inductor", "costo_usd", "volumen", "tasa_usd"]]
          .round(2).to_string(index=False))
    print("\nMargen bruto por producto\n", products[["sku", "margen_tradicional_pct", "margen_abc_pct",
                                                    "diferencia_costo_pct"]].round(3).to_string(index=False))
    print("\nUtilidad por cliente\n", customers[["cliente", "canal", "utilidad_trad_usd", "utilidad_abc_usd",
                                                 "utilidad_acumulada_pct"]].round(2).to_string(index=False))
    print("\nEscenarios\n", scen[["escenario", "impacto_usd"]].round(0).to_string(index=False))

    charts.main()
    build_excel.main()
    build_powerbi.main()


if __name__ == "__main__":
    main()
