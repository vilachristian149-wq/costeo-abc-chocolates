"""Supuestos del caso. Todo el proyecto lee de aquí, para que cambiar un supuesto sea cambiar una línea."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_RAW = ROOT / "data" / "raw"
DATA_OUT = ROOT / "data" / "processed"
DB_PATH = ROOT / "data" / "costeo.db"
CHARTS = ROOT / "outputs" / "charts"
EXCEL_DIR = ROOT / "excel"
POWERBI_DIR = ROOT / "powerbi"

SEED = 7
YEAR = 2025
LABOR_RATE = 6.0          # USD por hora de mano de obra directa, con cargas sociales

# Productos. Precio de lista y materiales en USD/kg; horas de mano de obra directa (MOD) y horas máquina por kg;
# lote estándar de producción en kg; cambios de formato por orden; análisis de calidad por orden;
# presentaciones activas (formatos, artes y registros que hay que mantener); ventas anuales en kg.
PRODUCTS = [
    # sku,        producto,                               familia,     precio, mat,  mod,   hm,    lote, camb, anal, pres, kg_anual
    ("COB70-GR",  "Cobertura 70 % a granel",              "Granel",      7.8,  4.6, 0.020, 0.015, 6000, 1, 2, 1, 520_000),
    ("COBLE-GR",  "Cobertura de leche a granel",          "Granel",      7.0,  4.2, 0.020, 0.015, 6000, 1, 2, 1, 380_000),
    ("POLVO-25",  "Cacao en polvo, saco de 25 kg",        "Granel",      6.2,  3.9, 0.015, 0.012, 8000, 1, 2, 1, 300_000),
    ("TAB70-80",  "Tableta 70 %, 80 g",                   "Tabletas",   21.0,  6.5, 0.120, 0.080, 1500, 1, 3, 2,  90_000),
    ("TABLE-80",  "Tableta de leche, 80 g",               "Tabletas",   18.5,  5.8, 0.120, 0.080, 1500, 1, 3, 2,  70_000),
    ("TABAG-80",  "Tableta con aguaymanto, 80 g",         "Tabletas",   24.0,  8.0, 0.150, 0.090,  400, 1, 4, 3,  18_000),
    ("MBSUP-90",  "Tableta marca blanca de supermercado", "Tabletas",   14.5,  5.6, 0.110, 0.080,  500, 2, 3, 6,  60_000),
    ("NIBS-150",  "Nibs cubiertos, 150 g",                "Snacks",     26.0,  9.0, 0.180, 0.100,  400, 1, 3, 2,  12_000),
    ("BOMB-12",   "Bombones surtidos, caja de 12",        "Bombones",   48.0, 12.0, 0.350, 0.150,  120, 2, 5, 8,   6_000),
    ("NAVID-CJ",  "Caja navideña surtida",                "Bombones",   40.0, 14.0, 0.300, 0.120,  150, 2, 5, 4,   4_000),
]

# Clientes: canal, pedidos al año, entregas por pedido (locales que atiende cada pedido), descuento sobre lista
# y la participación de cada producto en sus compras (kg).
CHANNELS = ["Industrial", "Exportación", "Supermercados", "Tiendas especializadas"]
CUSTOMERS = [
    # código,  descripción,                         canal,                    pedidos, entregas, desc
    ("IND-01", "Fabricante de helados",             "Industrial",               24, 1, 0.06),
    ("IND-02", "Panificadora industrial",           "Industrial",               36, 1, 0.05),
    ("IND-03", "Fabricante de galletas",            "Industrial",               24, 1, 0.07),
    ("IND-04", "Pastelería industrial",             "Industrial",               48, 1, 0.03),
    ("EXP-01", "Distribuidor en Chile",             "Exportación",              10, 1, 0.05),
    ("EXP-02", "Importador en Estados Unidos",      "Exportación",               8, 1, 0.05),
    ("SUP-01", "Cadena de supermercados A",         "Supermercados",           150, 6, 0.14),
    ("SUP-02", "Cadena de supermercados B",         "Supermercados",           110, 3, 0.14),
    ("SUP-03", "Cadena de tiendas de conveniencia", "Supermercados",           160, 6, 0.12),
    ("ESP-01", "Cafetería de especialidad",         "Tiendas especializadas",   60, 1, 0.03),
    ("ESP-02", "Tienda gourmet Miraflores",         "Tiendas especializadas",   52, 1, 0.02),
    ("ESP-03", "Tienda de regalos corporativos",    "Tiendas especializadas",   40, 1, 0.05),
    ("ESP-04", "Hotel cinco estrellas",             "Tiendas especializadas",   70, 1, 0.00),
    ("ESP-05", "Tienda de productos orgánicos",     "Tiendas especializadas",   48, 1, 0.04),
    ("ESP-06", "Cadena de cafeterías",              "Tiendas especializadas",   90, 3, 0.06),
    ("ESP-07", "Tienda en línea",                   "Tiendas especializadas",  180, 1, 0.05),
]

# Qué compra cada canal (peso relativo en kg dentro del canal) y cómo se reparte entre sus clientes.
CHANNEL_MIX = {
    "Industrial":             {"COB70-GR": 0.45, "COBLE-GR": 0.35, "POLVO-25": 0.20},
    "Exportación":            {"COB70-GR": 0.45, "POLVO-25": 0.45, "TAB70-80": 0.10},
    "Supermercados":          {"TAB70-80": 0.35, "TABLE-80": 0.35, "MBSUP-90": 0.20, "TABAG-80": 0.04,
                               "BOMB-12": 0.03, "NAVID-CJ": 0.03},
    "Tiendas especializadas": {"TAB70-80": 0.25, "TABLE-80": 0.15, "TABAG-80": 0.20, "NIBS-150": 0.20,
                               "BOMB-12": 0.12, "NAVID-CJ": 0.08},
}
# Solo SUP-01 compra la marca blanca.
PRIVATE_LABEL_CUSTOMER = "SUP-01"
SEASONAL_SKUS = {"NAVID-CJ": [10, 11, 12]}        # solo se vende entre octubre y diciembre

# Gastos indirectos del año (USD) por cuenta contable y si son de fábrica o de venta.
OVERHEAD = [
    # cuenta, descripción,                                   tipo,     monto
    ("6211", "Sueldos de supervisión y planeamiento",        "Fábrica", 420_000),
    ("6212", "Sueldos de control de calidad",                "Fábrica", 260_000),
    ("6213", "Mano de obra indirecta de planta",             "Fábrica", 380_000),
    ("6361", "Energía eléctrica y gas",                      "Fábrica", 340_000),
    ("6343", "Mantenimiento y repuestos",                    "Fábrica", 300_000),
    ("6814", "Depreciación de maquinaria",                   "Fábrica", 420_000),
    ("6563", "Insumos de limpieza y sanitización",           "Fábrica",  90_000),
    ("6352", "Alquiler y servicios del local",               "Fábrica", 200_000),
    ("6321", "Diseño, artes y registros sanitarios",         "Fábrica", 120_000),
    ("6214", "Sueldos del área comercial",                   "Venta",   300_000),
    ("6311", "Fletes y despacho local",                      "Venta",   330_000),
]

# Actividades, su inductor y su nivel en la jerarquía de costos.
ACTIVITIES = [
    # código, actividad,                               inductor,                    nivel
    ("MAQ", "Operar las máquinas",                     "Horas máquina",             "Unidad"),
    ("CAM", "Cambiar formato y limpiar la línea",      "Cambios de formato",        "Lote"),
    ("PLA", "Planear y emitir órdenes de producción",  "Órdenes de producción",     "Lote"),
    ("CAL", "Controlar la calidad",                    "Análisis de laboratorio",   "Lote"),
    ("PRE", "Mantener presentaciones y registros",     "Presentaciones activas",    "Producto"),
    ("PED", "Atender pedidos de clientes",             "Pedidos",                   "Cliente"),
    ("DES", "Despachar a clientes",                    "Entregas",                  "Cliente"),
    ("INS", "Sostener la planta",                      "Horas máquina",             "Instalación"),
]

# Encuesta de tiempos y consumo: qué parte de cada cuenta consume cada actividad (cada fila suma 1).
RESOURCE_DRIVERS = {
    "6211": {"PLA": 0.45, "CAM": 0.15, "CAL": 0.05, "PRE": 0.10, "INS": 0.25},
    "6212": {"CAL": 0.85, "PRE": 0.15},
    "6213": {"CAM": 0.55, "MAQ": 0.25, "PLA": 0.05, "INS": 0.15},
    "6361": {"MAQ": 0.80, "CAM": 0.10, "INS": 0.10},
    "6343": {"MAQ": 0.60, "CAM": 0.30, "INS": 0.10},
    "6814": {"MAQ": 0.90, "INS": 0.10},
    "6563": {"CAM": 0.70, "CAL": 0.10, "INS": 0.20},
    "6352": {"INS": 1.00},
    "6321": {"PRE": 1.00},
    "6214": {"PED": 1.00},
    "6311": {"DES": 1.00},
}

# Escenarios de mejora: qué se cambia y por qué.
SCENARIOS = {
    "Lote mínimo": "Duplicar el lote de bombones, caja navideña, marca blanca y aguaymanto",
    "Pedido mínimo": "Pedido mínimo en tiendas especializadas y supermercados: 30 % menos pedidos y entregas",
    "Precio marca blanca": "Subir 12 % el precio de la marca blanca",
}
