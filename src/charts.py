"""Gráficos del caso para el README."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from config import CHARTS, DATA_OUT

TRAD = "#8c96a3"     # método actual: gris neutro
ABC = "#1f5f8b"      # costeo ABC
ACCENT = "#d98c2b"
LOSS = "#b5473a"
INK, MUTED = "#2b2f36", "#5f6773"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False,
    "axes.spines.right": False, "axes.titleweight": "bold", "axes.titlesize": 12,
    "axes.titlelocation": "left", "figure.dpi": 150, "axes.edgecolor": "#c9ced6",
    "xtick.color": MUTED, "ytick.color": MUTED,
})


def save(fig, name):
    CHARTS.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(CHARTS / name, bbox_inches="tight")
    plt.close(fig)


def margin_by_product(p):
    d = p.sort_values("margen_abc_pct")
    fig, ax = plt.subplots(figsize=(8.5, 4.6))
    y = range(len(d))
    for i, r in enumerate(d.itertuples()):
        ax.plot([r.margen_tradicional_pct * 100, r.margen_abc_pct * 100], [i, i], color="#d5d9df", lw=2, zorder=1)
    ax.scatter(d["margen_tradicional_pct"] * 100, y, color=TRAD, s=60, zorder=2, label="Costeo tradicional")
    ax.scatter(d["margen_abc_pct"] * 100, y, color=ABC, s=60, zorder=3, label="Costeo ABC")
    for i, r in enumerate(d.itertuples()):
        ax.annotate(f"{r.margen_abc_pct:.0%}", (r.margen_abc_pct * 100, i), textcoords="offset points",
                    xytext=(-8 if r.margen_abc_pct < r.margen_tradicional_pct else 8, -3),
                    ha="right" if r.margen_abc_pct < r.margen_tradicional_pct else "left", fontsize=8, color=INK)
    ax.axvline(0, color=LOSS, lw=1, ls="--")
    ax.set_yticks(list(y), [f"{r.producto}" for r in d.itertuples()], fontsize=9)
    ax.set_xlabel("Margen bruto sobre la venta neta (%)")
    ax.set_title("El método actual esconde qué productos pierden dinero")
    ax.set_xlim(-22, 46)
    ax.legend(frameon=False, loc="upper left")
    ax.grid(axis="x", color="#eceef1", lw=0.8)
    save(fig, "01_margen_producto.png")


def whale_curve(c):
    fig, ax = plt.subplots(figsize=(8.5, 4.2))
    x = range(1, len(c) + 1)
    colors = [ABC if u >= 0 else LOSS for u in c["utilidad_abc_usd"]]
    ax.bar(x, c["utilidad_abc_usd"] / 1000, color=colors, width=0.7)
    ax.set_ylabel("Utilidad ABC por cliente (miles USD)")
    ax.set_xticks(list(x), c["cliente"], rotation=60, fontsize=8)
    ax.axhline(0, color="#c9ced6", lw=1)
    top = c[c["utilidad_acumulada_pct"] <= c["utilidad_acumulada_pct"].max()].iloc[6]
    ax.annotate(f"Los 7 primeros clientes generan\nel {top.utilidad_acumulada_pct:.0%} de la utilidad",
                (7, top.utilidad_abc_usd / 1000), xytext=(8.5, c['utilidad_abc_usd'].max() / 1000 * 0.75),
                fontsize=9, color=INK, arrowprops={"arrowstyle": "-", "color": MUTED})
    worst = c.iloc[-1]
    ax.annotate(f"{worst.cliente} · {worst.descripcion}\nUSD {worst.utilidad_abc_usd/1000:,.0f}K",
                (len(c), worst.utilidad_abc_usd / 1000), xytext=(10.5, c['utilidad_abc_usd'].max() / 1000 * 0.35),
                fontsize=9, color=LOSS, arrowprops={"arrowstyle": "-", "color": LOSS})
    ax.set_title("Utilidad por cliente con costeo ABC")
    save(fig, "02_utilidad_clientes.png")


UNITS = {"MAQ": "hora máquina", "INS": "hora máquina", "CAM": "cambio de formato", "PLA": "orden",
         "CAL": "análisis", "PRE": "presentación", "PED": "pedido", "DES": "entrega"}


def activity_rates(r):
    d = r.sort_values("costo_usd")
    fig, ax = plt.subplots(figsize=(8.5, 4.2))
    ax.barh(d["descripcion"], d["costo_usd"] / 1000, color=ABC, height=0.6)
    for i, row in enumerate(d.itertuples()):
        unit = UNITS[row.actividad]
        ax.text(row.costo_usd / 1000 + 8, i, f"USD {row.costo_usd/1000:,.0f}K · USD {row.tasa_usd:,.0f} por {unit}",
                va="center", fontsize=8, color=INK)
    ax.set_xlim(0, d["costo_usd"].max() / 1000 * 1.6)
    ax.set_xlabel("Costo anual (miles USD)")
    ax.set_title("Costo de cada actividad y su tasa por unidad de inductor")
    save(fig, "03_actividades.png")


def scenario_waterfall(s, profit):
    fig, ax = plt.subplots(figsize=(8.5, 4))
    labels = ["Utilidad 2025"] + list(s["escenario"]) + ["Utilidad potencial"]
    base = profit / 1000
    ax.bar(0, base, color=TRAD, width=0.6)
    ax.text(0, base + 30, f"{base:,.0f}", ha="center", fontsize=9, color=INK)
    run = base
    for i, r in enumerate(s.itertuples(), start=1):
        v = r.impacto_usd / 1000
        ax.bar(i, v, bottom=run, color=ACCENT, width=0.6)
        ax.text(i, run + v + 30, f"+{v:,.0f}", ha="center", fontsize=9, color=INK)
        run += v
    ax.bar(len(labels) - 1, run, color=ABC, width=0.6)
    ax.text(len(labels) - 1, run + 30, f"{run:,.0f}", ha="center", fontsize=9, color=INK, weight="bold")
    ax.set_xticks(range(len(labels)), labels, fontsize=9)
    ax.set_ylim(0, run * 1.12)
    ax.set_ylabel("Miles de USD")
    ax.set_title(f"Tres medidas suben la utilidad en {run / base - 1:.0%}")
    save(fig, "04_escenarios.png")


def main():
    p = pd.read_csv(DATA_OUT / "costo_producto.csv")
    c = pd.read_csv(DATA_OUT / "rentabilidad_clientes.csv")
    r = pd.read_csv(DATA_OUT / "tasas_actividad.csv")
    s = pd.read_csv(DATA_OUT / "escenarios.csv")
    margin_by_product(p)
    whale_curve(c)
    activity_rates(r)
    scenario_waterfall(s, c["utilidad_abc_usd"].sum())
    print(f"Gráficos en {CHARTS}")


if __name__ == "__main__":
    main()
