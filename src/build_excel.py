"""Arma el modelo de costeo ABC en Excel con fórmulas vivas: cambiar un gasto, un porcentaje de la encuesta
o un inductor recalcula tasas, costos por producto, utilidad por cliente y escenarios."""
import pandas as pd
from openpyxl import Workbook
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as L

from config import DATA_OUT, DATA_RAW, EXCEL_DIR, LABOR_RATE

BLUE = "1F5F8B"
INPUT_FILL = PatternFill("solid", fgColor="FFF4E0")     # celdas que el usuario puede cambiar
TOTAL_FILL = PatternFill("solid", fgColor="EEF2F6")
HEADER_FILL = PatternFill("solid", fgColor=BLUE)
THIN = Side(style="thin", color="D0D5DB")
BORDER = Border(top=THIN, bottom=THIN, left=THIN, right=THIN)
RED_FONT = Font(color="B5473A", bold=True)
ACTS = ["MAQ", "CAM", "PLA", "CAL", "PRE", "INS", "PED", "DES"]
PRODUCT_ACTS = ACTS[:6]


def title(ws, text, note):
    ws["A1"] = text
    ws["A1"].font = Font(bold=True, size=14, color=BLUE)
    ws["A2"] = note
    ws["A2"].font = Font(italic=True, color="5F6773")


def header(ws, row, labels, start=1):
    for col, label in enumerate(labels, start=start):
        c = ws.cell(row=row, column=col, value=label)
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = HEADER_FILL
        c.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")
        c.border = BORDER
    ws.row_dimensions[row].height = 34


def put(ws, row, col, value, fmt=None, fill=None, bold=False):
    c = ws.cell(row=row, column=col, value=value)
    c.border = BORDER
    if fmt:
        c.number_format = fmt
    if fill:
        c.fill = fill
    if bold:
        c.font = Font(bold=True)
    return c


def widths(ws, values):
    for i, w in enumerate(values, start=1):
        ws.column_dimensions[L(i)].width = w


def sheet_assumptions(wb):
    ws = wb.active
    ws.title = "Supuestos"
    title(ws, "Costeo ABC de una planta de chocolates · 2025",
          "Caso sintético. Las celdas en crema se pueden cambiar; el resto del libro se recalcula.")
    rows = [("Tarifa de mano de obra directa (USD por hora)", LABOR_RATE, "0.00", True),
            ("Método actual: gastos de fábrica por hora de MOD (USD)",
             "=SUMIF('Gastos y actividades'!C5:C15,\"Fábrica\",'Gastos y actividades'!D5:D15)"
             "/SUM('Costo producto'!F5:F14)", "0.00", False),
            ("Método actual: gastos de venta como % de la venta neta",
             "=SUMIF('Gastos y actividades'!C5:C15,\"Venta\",'Gastos y actividades'!D5:D15)"
             "/SUM('Costo producto'!D5:D14)", "0.0%", False)]
    for i, (label, value, fmt, editable) in enumerate(rows, start=4):
        ws.cell(row=i, column=1, value=label)
        put(ws, i, 2, value, fmt, INPUT_FILL if editable else None)
    ws["A9"] = "Cómo leer el libro"
    ws["A9"].font = Font(bold=True)
    notes = ["1. Gastos y actividades: cada cuenta se reparte entre actividades según la encuesta de tiempos.",
             "2. Inductores: cuánto consume cada producto y cliente de cada actividad; la tasa es costo / volumen.",
             "3. Costo producto: costo de fabricación y margen bruto con el método actual y con ABC.",
             "4. Compras y Clientes: margen de lo que compra cada cliente menos el costo de atenderlo.",
             "5. Escenarios: capacidad que liberan tres medidas, valorizada a la tasa de cada actividad."]
    for i, n in enumerate(notes, start=10):
        ws.cell(row=i, column=1, value=n)
    widths(ws, [62, 14])
    return {"labor": "Supuestos!$B$4", "trad": "Supuestos!$B$5", "selling": "Supuestos!$B$6"}


def sheet_overhead(wb, gl, survey, acts):
    ws = wb.create_sheet("Gastos y actividades")
    title(ws, "Etapa 1: de las cuentas contables a las actividades",
          "Monto anual de cada cuenta y % que consume cada actividad (encuesta de tiempos). Cada fila debe sumar 100 %.")
    names = acts.set_index("actividad")["descripcion"]
    header(ws, 4, ["Cuenta", "Descripción", "Tipo", "Monto USD"] + [f"{a}\n{names[a]}" for a in ACTS] + ["Suma"])
    pct = survey.pivot_table(index="cuenta", columns="actividad", values="porcentaje", aggfunc="sum").fillna(0)
    for i, g in enumerate(gl.itertuples(), start=5):
        put(ws, i, 1, g.cuenta)
        put(ws, i, 2, g.descripcion)
        put(ws, i, 3, g.tipo)
        put(ws, i, 4, g.monto_usd, "#,##0", INPUT_FILL)
        for j, a in enumerate(ACTS, start=5):
            put(ws, i, j, float(pct.loc[g.cuenta].get(a, 0)), "0%", INPUT_FILL)
        put(ws, i, 13, f"=SUM(E{i}:L{i})", "0%")
    last = 4 + len(gl)
    ws.conditional_formatting.add(f"M5:M{last}", CellIsRule(operator="notEqual", formula=["1"], font=RED_FONT))
    put(ws, last + 1, 2, "Total", bold=True, fill=TOTAL_FILL)
    put(ws, last + 1, 4, f"=SUM(D5:D{last})", "#,##0", TOTAL_FILL, True)
    put(ws, last + 2, 2, "Costo de la actividad (USD)", bold=True, fill=TOTAL_FILL)
    for j in range(5, 13):
        col = L(j)
        put(ws, last + 2, j, f"=SUMPRODUCT($D$5:$D${last},{col}5:{col}{last})", "#,##0", TOTAL_FILL, True)
    put(ws, last + 2, 13, f"=SUM(E{last + 2}:L{last + 2})", "#,##0", TOTAL_FILL, True)
    ws.freeze_panes = "E5"
    widths(ws, [8, 38, 9, 12] + [13] * 8 + [8])
    return last + 2          # fila con el costo por actividad


def sheet_drivers(wb, volumes, products, customers, acts, cost_row):
    ws = wb.create_sheet("Inductores")
    title(ws, "Etapa 2: inductores y tasas por actividad",
          "Volumen de cada inductor que consume cada producto o cliente (de las órdenes de producción y los pedidos).")
    inductor = acts.set_index("actividad")["inductor"]
    header(ws, 4, ["Producto o cliente", "Tipo"] + [f"{a}\n{inductor[a]}" for a in ACTS])
    piv = volumes.pivot_table(index="objeto", columns="actividad", values="cantidad", aggfunc="sum").fillna(0)
    objects = [(s, "Producto") for s in products["sku"]] + [(c, "Cliente") for c in customers["cliente"]]
    rows = {}
    for i, (obj, kind) in enumerate(objects, start=5):
        rows[obj] = i
        put(ws, i, 1, obj)
        put(ws, i, 2, kind)
        for j, a in enumerate(ACTS, start=3):
            v = float(piv.loc[obj].get(a, 0))
            put(ws, i, j, round(v, 2) if v else 0, "#,##0", INPUT_FILL)
    last = 4 + len(objects)
    t, c, r = last + 2, last + 3, last + 4
    for row, label in [(t, "Volumen total del inductor"), (c, "Costo de la actividad (USD)"),
                       (r, "Tasa (USD por unidad de inductor)")]:
        put(ws, row, 1, label, bold=True, fill=TOTAL_FILL)
        put(ws, row, 2, None, fill=TOTAL_FILL)
    for j in range(3, 11):
        col, src = L(j), L(j + 2)
        put(ws, t, j, f"=SUM({col}5:{col}{last})", "#,##0", TOTAL_FILL, True)
        put(ws, c, j, f"='Gastos y actividades'!{src}{cost_row}", "#,##0", TOTAL_FILL, True)
        put(ws, r, j, f"={col}{c}/{col}{t}", "#,##0.00", TOTAL_FILL, True)
    ws.freeze_panes = "C5"
    widths(ws, [26, 10] + [14] * 8)
    return rows, r


def sheet_products(wb, products, prod, sales, rows, rate_row, refs):
    ws = wb.create_sheet("Costo producto")
    title(ws, "Costo de fabricación y margen bruto por producto",
          "Método actual: gastos de fábrica por hora de MOD. ABC: cada producto paga las actividades que consume.")
    header(ws, 4, ["SKU", "Producto", "Kg producidos", "Venta neta USD", "Materiales USD/kg", "Horas MOD",
                   "Materiales USD", "MOD USD", "CIF método actual USD", "CIF ABC USD", "Costo método actual USD",
                   "Costo ABC USD", "Costo actual USD/kg", "Costo ABC USD/kg", "Margen método actual",
                   "Margen ABC", "Diferencia de costo ABC vs actual"])
    agg = prod.groupby("sku").agg(kg=("kg", "sum"), horas_mod=("horas_mod", "sum"))
    net = sales.groupby("sku")["venta_neta_usd"].sum()
    out_rows = {}
    for i, p in enumerate(products.itertuples(), start=5):
        out_rows[p.sku] = i
        dr = rows[p.sku]
        put(ws, i, 1, p.sku)
        put(ws, i, 2, p.producto)
        put(ws, i, 3, round(agg.loc[p.sku, "kg"], 1), "#,##0", INPUT_FILL)
        put(ws, i, 4, round(net[p.sku], 2), "#,##0", INPUT_FILL)
        put(ws, i, 5, p.materiales_usd_kg, "0.00", INPUT_FILL)
        put(ws, i, 6, round(agg.loc[p.sku, "horas_mod"], 2), "#,##0", INPUT_FILL)
        put(ws, i, 7, f"=C{i}*E{i}", "#,##0")
        put(ws, i, 8, f"=F{i}*{refs['labor']}", "#,##0")
        put(ws, i, 9, f"=F{i}*{refs['trad']}", "#,##0")
        put(ws, i, 10, f"=SUMPRODUCT(Inductores!C{dr}:H{dr},Inductores!$C${rate_row}:$H${rate_row})", "#,##0")
        put(ws, i, 11, f"=G{i}+H{i}+I{i}", "#,##0")
        put(ws, i, 12, f"=G{i}+H{i}+J{i}", "#,##0")
        put(ws, i, 13, f"=K{i}/C{i}", "0.00")
        put(ws, i, 14, f"=L{i}/C{i}", "0.00")
        put(ws, i, 15, f"=1-K{i}/D{i}", "0.0%")
        put(ws, i, 16, f"=1-L{i}/D{i}", "0.0%")
        put(ws, i, 17, f"=N{i}/M{i}-1", "+0%;-0%")
    last = 4 + len(products)
    tot = last + 1
    put(ws, tot, 2, "Total", bold=True, fill=TOTAL_FILL)
    for j in [3, 4, 6, 7, 8, 9, 10, 11, 12]:
        put(ws, tot, j, f"=SUM({L(j)}5:{L(j)}{last})", "#,##0", TOTAL_FILL, True)
    put(ws, tot, 15, f"=1-K{tot}/D{tot}", "0.0%", TOTAL_FILL, True)
    put(ws, tot, 16, f"=1-L{tot}/D{tot}", "0.0%", TOTAL_FILL, True)
    ws.conditional_formatting.add(f"O5:P{last}", CellIsRule(operator="lessThan", formula=["0"], font=RED_FONT))
    ws.freeze_panes = "C5"
    widths(ws, [11, 34, 11, 13, 11, 10, 12, 10, 13, 12, 14, 12, 11, 11, 11, 10, 13])
    return out_rows


def sheet_purchases(wb, products, customers, sales, prow):
    ws = wb.create_sheet("Compras")
    title(ws, "Kg comprados por cada cliente y producto",
          "Las filas 3 y 4 traen el costo por kg de la hoja Costo producto.")
    skus = list(products["sku"])
    put(ws, 3, 1, "Costo ABC USD/kg", bold=True, fill=TOTAL_FILL)
    put(ws, 4, 1, "Costo método actual USD/kg", bold=True, fill=TOTAL_FILL)
    for j, s in enumerate(skus, start=2):
        put(ws, 3, j, f"='Costo producto'!N{prow[s]}", "0.00", TOTAL_FILL)
        put(ws, 4, j, f"='Costo producto'!M{prow[s]}", "0.00", TOTAL_FILL)
    header(ws, 5, ["Cliente"] + skus)
    kg = sales.pivot_table(index="cliente", columns="sku", values="kg", aggfunc="sum").fillna(0)
    rows = {}
    for i, c in enumerate(customers["cliente"], start=6):
        rows[c] = i
        put(ws, i, 1, c)
        for j, s in enumerate(skus, start=2):
            put(ws, i, j, round(float(kg.loc[c].get(s, 0)), 1), "#,##0", INPUT_FILL)
    ws.freeze_panes = "B6"
    widths(ws, [28] + [11] * len(skus))
    return rows


def sheet_customers(wb, customers, sales, drows, rate_row, crow, refs):
    ws = wb.create_sheet("Clientes")
    title(ws, "Utilidad por cliente",
          "ABC: margen de lo que compra menos pedidos y entregas a su tasa. Método actual: gasto de venta como % de la venta.")
    header(ws, 4, ["Cliente", "Descripción", "Canal", "Venta neta USD", "Costo producto ABC USD", "Pedidos",
                   "Entregas", "Costo de servir ABC USD", "Utilidad ABC USD", "Margen ABC",
                   "Costo producto método actual USD", "Gasto de venta método actual USD",
                   "Utilidad método actual USD", "Margen método actual"])
    net = sales.groupby("cliente")["venta_neta_usd"].sum()
    ped_col, des_col = L(2 + ACTS.index("PED") + 1), L(2 + ACTS.index("DES") + 1)
    last_sku_col = L(1 + 10)
    for i, c in enumerate(customers.itertuples(), start=5):
        dr, pr = drows[c.cliente], crow[c.cliente]
        put(ws, i, 1, c.cliente)
        put(ws, i, 2, c.descripcion)
        put(ws, i, 3, c.canal)
        put(ws, i, 4, round(net[c.cliente], 2), "#,##0", INPUT_FILL)
        put(ws, i, 5, f"=SUMPRODUCT(Compras!B{pr}:{last_sku_col}{pr},Compras!$B$3:${last_sku_col}$3)", "#,##0")
        put(ws, i, 6, f"=Inductores!{ped_col}{dr}", "#,##0")
        put(ws, i, 7, f"=Inductores!{des_col}{dr}", "#,##0")
        put(ws, i, 8, f"=F{i}*Inductores!${ped_col}${rate_row}+G{i}*Inductores!${des_col}${rate_row}", "#,##0")
        put(ws, i, 9, f"=D{i}-E{i}-H{i}", "#,##0")
        put(ws, i, 10, f"=I{i}/D{i}", "0.0%")
        put(ws, i, 11, f"=SUMPRODUCT(Compras!B{pr}:{last_sku_col}{pr},Compras!$B$4:${last_sku_col}$4)", "#,##0")
        put(ws, i, 12, f"=D{i}*{refs['selling']}", "#,##0")
        put(ws, i, 13, f"=D{i}-K{i}-L{i}", "#,##0")
        put(ws, i, 14, f"=M{i}/D{i}", "0.0%")
    last = 4 + len(customers)
    tot = last + 1
    put(ws, tot, 2, "Total", bold=True, fill=TOTAL_FILL)
    for j in [4, 5, 6, 7, 8, 9, 11, 12, 13]:
        put(ws, tot, j, f"=SUM({L(j)}5:{L(j)}{last})", "#,##0", TOTAL_FILL, True)
    put(ws, tot, 10, f"=I{tot}/D{tot}", "0.0%", TOTAL_FILL, True)
    put(ws, tot, 14, f"=M{tot}/D{tot}", "0.0%", TOTAL_FILL, True)
    ws.conditional_formatting.add(f"I5:J{last}", CellIsRule(operator="lessThan", formula=["0"], font=RED_FONT))
    ws.freeze_panes = "D5"
    widths(ws, [9, 32, 20, 13, 13, 9, 9, 13, 13, 10, 14, 14, 14, 11])
    return tot


def sheet_scenarios(wb, drows, rate_row, prow, cust_total_row):
    ws = wb.create_sheet("Escenarios")
    title(ws, "Escenarios de mejora",
          "Costo liberado: solo se vuelve ahorro si se ajusta esa capacidad (turnos, personal, fletes) o se usa para vender más.")
    put(ws, 4, 1, "Supuesto", bold=True, fill=TOTAL_FILL)
    put(ws, 4, 2, "Valor", bold=True, fill=TOTAL_FILL)
    inputs = [("Lote mínimo: factor sobre el lote actual", 2, "0.0"),
              ("Pedido mínimo: reducción de pedidos y entregas", 0.30, "0%"),
              ("Alza de precio de la marca blanca", 0.12, "0%")]
    for i, (label, v, f) in enumerate(inputs, start=5):
        put(ws, i, 1, label)
        put(ws, i, 2, v, f, INPUT_FILL)
    col = {a: L(3 + ACTS.index(a)) for a in ACTS}
    rate = {a: f"Inductores!${col[a]}${rate_row}" for a in ACTS}

    header(ws, 9, ["Lote mínimo: producto", "Órdenes", "Cambios de formato", "Análisis", "Costo liberado USD"])
    for i, s in enumerate(["BOMB-12", "NAVID-CJ", "MBSUP-90", "TABAG-80"], start=10):
        r = drows[s]
        put(ws, i, 1, s)
        put(ws, i, 2, f"=Inductores!{col['PLA']}{r}", "#,##0")
        put(ws, i, 3, f"=Inductores!{col['CAM']}{r}", "#,##0")
        put(ws, i, 4, f"=Inductores!{col['CAL']}{r}", "#,##0")
        put(ws, i, 5, f"=(1-1/$B$5)*(B{i}*{rate['PLA']}+C{i}*{rate['CAM']}+D{i}*{rate['CAL']})", "#,##0")

    header(ws, 16, ["Pedido mínimo: canal", "Pedidos", "Entregas", "", "Costo liberado USD"])
    for i, ch in enumerate(["Supermercados", "Tiendas especializadas"], start=17):
        put(ws, i, 1, ch)
        put(ws, i, 2, f"=SUMIF(Clientes!$C$5:$C$20,A{i},Clientes!$F$5:$F$20)", "#,##0")
        put(ws, i, 3, f"=SUMIF(Clientes!$C$5:$C$20,A{i},Clientes!$G$5:$G$20)", "#,##0")
        put(ws, i, 5, f"=$B$6*(B{i}*{rate['PED']}+C{i}*{rate['DES']})", "#,##0")

    header(ws, 21, ["Resumen", "", "", "", "USD"])
    summary = [("Utilidad 2025 con costeo ABC", f"=Clientes!I{cust_total_row}"),
               ("+ Lote mínimo", "=SUM(E10:E13)"),
               ("+ Pedido mínimo", "=SUM(E17:E18)"),
               ("+ Precio de la marca blanca", f"=$B$7*'Costo producto'!D{prow['MBSUP-90']}"),
               ("Utilidad potencial", "=SUM(E22:E25)"),
               ("Variación", "=E26/E22-1")]
    for i, (label, f) in enumerate(summary, start=22):
        put(ws, i, 1, label, bold=label.startswith("Utilidad"))
        put(ws, i, 5, f, "+0%;-0%" if label == "Variación" else "#,##0", bold=label.startswith("Utilidad"))
    widths(ws, [48, 12, 12, 12, 16])


def main():
    products = pd.read_csv(DATA_RAW / "productos.csv")
    customers = pd.read_csv(DATA_RAW / "clientes.csv")
    sales = pd.read_csv(DATA_RAW / "ventas.csv")
    prod = pd.read_csv(DATA_RAW / "ordenes_produccion.csv")
    gl = pd.read_csv(DATA_RAW / "gastos_indirectos.csv", dtype={"cuenta": str})
    survey = pd.read_csv(DATA_RAW / "encuesta_actividades.csv", dtype={"cuenta": str})
    acts = pd.read_csv(DATA_RAW / "actividades.csv")
    volumes = pd.read_csv(DATA_OUT / "inductores.csv")

    wb = Workbook()
    refs = sheet_assumptions(wb)
    cost_row = sheet_overhead(wb, gl, survey, acts)
    drows, rate_row = sheet_drivers(wb, volumes, products, customers, acts, cost_row)
    prow = sheet_products(wb, products, prod, sales, drows, rate_row, refs)
    crow = sheet_purchases(wb, products, customers, sales, prow)
    tot = sheet_customers(wb, customers, sales, drows, rate_row, crow, refs)
    sheet_scenarios(wb, drows, rate_row, prow, tot)
    wb.calculation.fullCalcOnLoad = True
    EXCEL_DIR.mkdir(parents=True, exist_ok=True)
    path = EXCEL_DIR / "modelo_costeo_abc.xlsx"
    wb.save(path)
    print(f"Modelo en {path}")


if __name__ == "__main__":
    main()
