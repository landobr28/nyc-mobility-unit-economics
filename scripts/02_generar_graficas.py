"""
Generacion de 8 graficas ejecutivas de alta resolucion (300 DPI)
para el reporte en Word del Proyecto Modulo 1 - Movilidad NYC (Q3 2026).
Incluye la matriz de correlacion y el analisis de componentes principales.
"""

from pathlib import Path
import json
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns

PROYECTO_DIR = Path(__file__).resolve().parents[1]
TABLES_DIR = PROYECTO_DIR / "outputs" / "tables"
CHARTS_DIR = PROYECTO_DIR / "outputs" / "charts"
CHARTS_DIR.mkdir(parents=True, exist_ok=True)

sns.set_theme(style="whitegrid", font_scale=1.0)
plt.rcParams["font.sans-serif"] = "DejaVu Sans"
plt.rcParams["axes.edgecolor"] = "#CBD5E1"
plt.rcParams["axes.linewidth"] = 0.8

COLORS = {
    "HVFHV": "#1E3A8A",
    "Yellow": "#D97706",
    "Green": "#15803D",
    "Uber": "#0F172A",
    "Lyft": "#DB2777",
}


def chart_01_mercado_y_duopolio() -> None:
    res = pd.read_csv(TABLES_DIR / "02_resumen_unit_economics.csv")
    uvl = pd.read_csv(TABLES_DIR / "03_uber_vs_lyft.csv")

    fig, axes = plt.subplots(1, 2, figsize=(13, 5.2), dpi=300)

    # Panel A: Cuota de viajes vs ingresos por servicio
    services = res["service"].tolist()
    x = np.arange(len(services))
    w = 0.36
    b1 = axes[0].bar(x - w / 2, res["pct_viajes"], w, label="% Viajes (72.64M)", color="#1E3A8A")
    b2 = axes[0].bar(x + w / 2, res["pct_ingresos"], w, label="% Ingresos ($2,473.9M)", color="#0EA5E9")
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(["Apps (Uber/Lyft)", "Yellow Taxi", "Green Taxi"], fontweight="bold")
    axes[0].set_ylabel("Participacion de Mercado (%)")
    axes[0].set_ylim(0, 102)
    axes[0].set_title("A. Concentracion del Mercado NYC (Q3 2026)", fontweight="bold", pad=10)
    axes[0].legend(frameon=True)
    for bar in list(b1) + list(b2):
        h = bar.get_height()
        axes[0].text(bar.get_x() + bar.get_width() / 2, h + 1.5, f"{h:.1f}%", ha="center", va="bottom", fontsize=9, fontweight="bold")

    # Panel B: Uber vs Lyft Unit Economics
    metrics = ["Take Rate\n(% sobre Fare)", "Margen Plataforma\n(USD / viaje)", "Pago Conductor\n(USD / 10h x10)"]
    uber_row = uvl[uvl["plataforma"] == "Uber"].iloc[0]
    lyft_row = uvl[uvl["plataforma"] == "Lyft"].iloc[0]

    # Mostrar dos sub-metricas claras: Take rate y Margen por viaje + Pago por hora en texto
    cats = ["Take Rate (% Fare)", "Propina (% Fare)", "Margen Bruto ($/viaje)"]
    u_vals = [uber_row["take_rate_fare_pct"], uber_row["propina_pct_fare"], uber_row["margen_plataforma_por_viaje"]]
    l_vals = [lyft_row["take_rate_fare_pct"], lyft_row["propina_pct_fare"], lyft_row["margen_plataforma_por_viaje"]]

    x2 = np.arange(len(cats))
    b3 = axes[1].bar(x2 - w / 2, u_vals, w, label="Uber (72.8% viajes app | $65.4/h)", color=COLORS["Uber"])
    b4 = axes[1].bar(x2 + w / 2, l_vals, w, label="Lyft (27.2% viajes app | $64.0/h)", color=COLORS["Lyft"])
    axes[1].set_xticks(x2)
    axes[1].set_xticklabels(cats, fontweight="bold")
    axes[1].set_ylabel("Valor (% o USD)")
    axes[1].set_ylim(0, 30)
    axes[1].set_title("B. Unit Economics: Uber vs Lyft", fontweight="bold", pad=10)
    axes[1].legend(frameon=True, fontsize=8.5)
    for idx, bar in enumerate(b3):
        h = bar.get_height()
        unit = "$" if idx == 2 else "%"
        txt = f"${h:.2f}" if unit == "$" else f"{h:.2f}%"
        axes[1].text(bar.get_x() + bar.get_width() / 2, h + 0.6, txt, ha="center", va="bottom", fontsize=9, fontweight="bold")
    for idx, bar in enumerate(b4):
        h = bar.get_height()
        unit = "$" if idx == 2 else "%"
        txt = f"${h:.2f}" if unit == "$" else f"{h:.2f}%"
        axes[1].text(bar.get_x() + bar.get_width() / 2, h + 0.6, txt, ha="center", va="bottom", fontsize=9, fontweight="bold")

    fig.suptitle("Panorama Competitivo y Unit Economics de Movilidad en NYC (Jul-Sep 2026)", fontsize=13, fontweight="bold", y=1.02)
    plt.tight_layout()
    fig.savefig(CHARTS_DIR / "01_participacion_y_unit_economics.png", bbox_inches="tight")
    plt.close(fig)


def chart_02_curva_distancia() -> None:
    df = pd.read_csv(TABLES_DIR / "08_curva_distancia.csv")
    df["rango_clean"] = df["rango_distancia"].str.replace(r"^\d+\.\s*", "", regex=True)
    order = ["<1 mi", "1-2 mi", "2-5 mi", "5-10 mi", "10-20 mi", "20+ mi"]

    fig, axes = plt.subplots(1, 2, figsize=(13, 5.2), dpi=300)

    for srv, label in [("Yellow", "Yellow Taxi"), ("HVFHV", "Apps (Uber/Lyft)"), ("Green", "Green Taxi")]:
        sub = df[df["service"] == srv].set_index("rango_clean").reindex(order)
        axes[0].plot(order, sub["usd_por_milla"], marker="o", linewidth=2.4, label=label, color=COLORS[srv])
        if srv in ("Yellow", "HVFHV"):
            for i, val in enumerate(sub["usd_por_milla"]):
                offset = 1.1 if srv == "Yellow" else -1.5
                if i == 1 and srv == "HVFHV":
                    offset = -1.7
                elif i == 3:
                    offset = 1.0 if srv == "Yellow" else -1.5
                elif i >= 4:
                    offset = -1.5 if srv == "Yellow" else 1.1
                axes[0].text(i, val + offset, f"${val:.2f}", ha="center", fontsize=8.5, fontweight="bold", color=COLORS[srv], parse_math=False)

    axes[0].set_title("A. Costo por Milla segun Distancia ($/milla)", fontweight="bold", pad=10)
    axes[0].set_ylabel("USD por milla cobrada al pasajero")
    axes[0].set_xlabel("Rango de distancia del viaje")
    axes[0].legend(frameon=True)

    hv = df[df["service"] == "HVFHV"].set_index("rango_clean").reindex(order)
    bars = axes[1].bar(order, hv["take_rate_pct"], color="#1E3A8A", alpha=0.88)
    axes[1].set_title("B. Take Rate de Apps (% Margen sobre Fare) por Distancia", fontweight="bold", pad=10)
    axes[1].set_ylabel("Take Rate (%)")
    axes[1].set_xlabel("Rango de distancia del viaje")
    axes[1].set_ylim(0, 42)
    for bar in bars:
        h = bar.get_height()
        axes[1].text(bar.get_x() + bar.get_width() / 2, h + 0.8, f"{h:.1f}%", ha="center", va="bottom", fontsize=9, fontweight="bold")

    fig.suptitle("Elasticidad de Pricing y Margen de Plataforma por Longitud de Viaje", fontsize=13, fontweight="bold", y=1.02)
    plt.tight_layout()
    fig.savefig(CHARTS_DIR / "02_curva_distancia_y_take_rate.png", bbox_inches="tight")
    plt.close(fig)


def chart_03_dinamica_horaria() -> None:
    df = pd.read_csv(TABLES_DIR / "05_dinamica_horaria.csv")
    tot_h = df.groupby("hour")["viajes"].sum().reset_index()
    hv = df[df["service"] == "HVFHV"].sort_values("hour")

    fig, axes = plt.subplots(1, 2, figsize=(13, 5.2), dpi=300)

    # Panel A: Demanda por hora vs Pago por hora ocupada al conductor
    ax1 = axes[0]
    ax1.bar(tot_h["hour"], tot_h["viajes"] / 1e6, color="#93C5FD", label="Volumen total (Millones viajes)")
    ax1.set_xlabel("Hora del dia (0 - 23h)")
    ax1.set_ylabel("Viajes totales Q3 (Millones)", color="#1D4ED8")
    ax1.set_xticks(range(0, 24, 2))
    ax2 = ax1.twinx()
    ax2.plot(hv["hour"], hv["driver_pay_usd_hora"], color="#B91C1C", marker="o", linewidth=2.3, label="Pago conductor HVFHV ($/h)")
    ax2.set_ylabel("Pago al conductor ($/hora ocupada)", color="#B91C1C")
    ax2.set_ylim(55, 82)
    ax1.set_title("A. Paradoja Horaria: Demanda vs Pago por Hora", fontweight="bold", pad=10)
    # Anotar 4am y 16pm
    p4 = hv[hv["hour"] == 4]["driver_pay_usd_hora"].iloc[0]
    p16 = hv[hv["hour"] == 16]["driver_pay_usd_hora"].iloc[0]
    ax2.annotate(f"4 AM: ${p4:.2f}/h", xy=(4, p4), xytext=(5.5, p4 + 1.8), arrowprops=dict(arrowstyle="->", color="#B91C1C"), fontsize=8.5, fontweight="bold", color="#B91C1C")
    ax2.annotate(f"16 PM: ${p16:.2f}/h", xy=(16, p16), xytext=(12, p16 - 3.5), arrowprops=dict(arrowstyle="->", color="#B91C1C"), fontsize=8.5, fontweight="bold", color="#B91C1C")

    # Panel B: Velocidad promedio por hora y Take Rate
    ax3 = axes[1]
    ax3.plot(hv["hour"], hv["velocidad_mph"], color="#0F766E", marker="s", linewidth=2.2, label="Velocidad Apps (mph)")
    yel = df[df["service"] == "Yellow"].sort_values("hour")
    ax3.plot(yel["hour"], yel["velocidad_mph"], color=COLORS["Yellow"], marker="^", linewidth=2.0, label="Velocidad Yellow (mph)")
    ax3.set_xlabel("Hora del dia (0 - 23h)")
    ax3.set_ylabel("Velocidad promedio (mph)")
    ax3.set_xticks(range(0, 24, 2))
    ax3.set_title("B. Congestion Vial y Take Rate de Plataforma", fontweight="bold", pad=10)
    ax4 = ax3.twinx()
    ax4.plot(hv["hour"], hv["take_rate_pct"], color="#6D28D9", linestyle="--", linewidth=2.0, label="Take Rate Apps (%)")
    ax4.set_ylabel("Take Rate Apps (%)", color="#6D28D9")
    ax4.set_ylim(18, 28)
    lines1, labels1 = ax3.get_legend_handles_labels()
    lines2, labels2 = ax4.get_legend_handles_labels()
    ax3.legend(lines1 + lines2, labels1 + labels2, loc="upper right", fontsize=8)

    fig.suptitle("Eficiencia Operativa por Hora: Congestion, Velocidad y Rentabilidad", fontsize=13, fontweight="bold", y=1.02)
    plt.tight_layout()
    fig.savefig(CHARTS_DIR / "03_dinamica_horaria_rentabilidad.png", bbox_inches="tight")
    plt.close(fig)


def chart_04_geografia() -> None:
    boro = pd.read_csv(TABLES_DIR / "06_geografia_boroughs.csv")
    topz = pd.read_csv(TABLES_DIR / "10_top_zonas_ingresos.csv").head(10)

    fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.4), dpi=300)

    main_boros = ["Manhattan", "Brooklyn", "Queens", "Bronx", "Staten Island"]
    b_sub = boro[boro["borough"].isin(main_boros) & boro["service"].isin(["HVFHV", "Yellow"])]
    piv = b_sub.pivot(index="borough", columns="service", values="pct_dentro_servicio").reindex(main_boros).fillna(0)

    y = np.arange(len(main_boros))
    h = 0.36
    axes[0].barh(y - h / 2, piv["HVFHV"], h, label="Apps (Uber/Lyft)", color=COLORS["HVFHV"])
    axes[0].barh(y + h / 2, piv["Yellow"], h, label="Yellow Taxi", color=COLORS["Yellow"])
    axes[0].set_yticks(y)
    axes[0].set_yticklabels(main_boros, fontweight="bold")
    axes[0].invert_yaxis()
    axes[0].set_xlabel("% de viajes dentro de cada servicio")
    axes[0].set_xlim(0, 102)
    axes[0].set_title("A. Distribucion Geografica por Borough de Origen", fontweight="bold", pad=10)
    axes[0].legend(frameon=True)
    for i, b_name in enumerate(main_boros):
        axes[0].text(piv.loc[b_name, "HVFHV"] + 1, i - h / 2, f"{piv.loc[b_name, 'HVFHV']:.1f}%", va="center", fontsize=8.5, fontweight="bold")
        axes[0].text(piv.loc[b_name, "Yellow"] + 1, i + h / 2, f"{piv.loc[b_name, 'Yellow']:.1f}%", va="center", fontsize=8.5, fontweight="bold")

    # Panel B: Top 10 Zonas por Ingresos ($M)
    topz_sorted = topz.sort_values("ingresos_musd", ascending=True)
    bar_colors = ["#B91C1C" if "Airport" in z else "#1E3A8A" for z in topz_sorted["zona"]]
    bars = axes[1].barh(topz_sorted["zona"], topz_sorted["ingresos_musd"], color=bar_colors)
    axes[1].set_xlabel("Ingresos totales Q3 2026 (Millones USD)")
    axes[1].set_xlim(0, 210)
    axes[1].set_title("B. Top 10 Zonas de Origen por Ingresos ($M USD)", fontweight="bold", pad=10)
    for bar, (_, row) in zip(bars, topz_sorted.iterrows()):
        w_val = bar.get_width()
        axes[1].text(w_val + 2.5, bar.get_y() + bar.get_height() / 2, f"${w_val:.1f}M | tkt ${row['ticket_promedio']:.0f}", va="center", fontsize=8, fontweight="bold", parse_math=False)

    fig.suptitle("Geografia del Valor: Centralizacion del Taxi vs Dominio Periferico y Aeropuertos", fontsize=13, fontweight="bold", y=1.02)
    plt.tight_layout()
    fig.savefig(CHARTS_DIR / "04_geografia_boroughs_y_top_zonas.png", bbox_inches="tight")
    plt.close(fig)


def chart_05_aeropuertos_y_propinas() -> None:
    aero = pd.read_csv(TABLES_DIR / "07_aeropuertos_economica.csv")
    prop = pd.read_csv(TABLES_DIR / "09_propinas_comparables.csv")

    fig, axes = plt.subplots(1, 2, figsize=(13, 5.2), dpi=300)

    segs = ["JFK Airport", "LaGuardia Airport", "No Aeropuerto (Urbano)"]
    a_sub = aero[aero["segmento"].isin(segs) & aero["service"].isin(["HVFHV", "Yellow"])]
    piv = a_sub.pivot(index="segmento", columns="service", values="ticket_promedio").reindex(segs)

    x = np.arange(len(segs))
    w = 0.36
    b1 = axes[0].bar(x - w / 2, piv["HVFHV"], w, label="Apps (Uber/Lyft)", color=COLORS["HVFHV"])
    b2 = axes[0].bar(x + w / 2, piv["Yellow"], w, label="Yellow Taxi", color=COLORS["Yellow"])
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(["JFK Airport", "LaGuardia Airport", "Urbano"], fontweight="bold")
    axes[0].set_ylabel("Ticket Promedio Total (USD)")
    axes[0].set_ylim(0, 120)
    axes[0].set_title("A. Brecha de Tarifa en Aeropuertos vs Urbano", fontweight="bold", pad=10)
    axes[0].legend(frameon=True)
    for bar in list(b1) + list(b2):
        h = bar.get_height()
        axes[0].text(bar.get_x() + bar.get_width() / 2, h + 1.8, f"${h:.2f}", ha="center", va="bottom", fontsize=9, fontweight="bold")

    # Panel B: Propinas comparables (Tarjeta vs App)
    keep = ["Yellow (Tarjeta)", "Green (Tarjeta)", "HVFHV (App)"]
    p_sub = prop[prop["segmento_pago"].isin(keep)].set_index("segmento_pago").reindex(keep)
    x2 = np.arange(len(keep))
    b3 = axes[1].bar(x2 - w / 2, p_sub["pct_con_propina"], w, label="% Viajes que dejan propina", color="#0F766E")
    b4 = axes[1].bar(x2 + w / 2, p_sub["propina_pct_fare"], w, label="Propina como % del Fare", color="#6366F1")
    axes[1].set_xticks(x2)
    axes[1].set_xticklabels(["Yellow\n(Tarjeta)", "Green\n(Tarjeta)", "Apps\n(Uber/Lyft)"], fontweight="bold")
    axes[1].set_ylabel("Porcentaje (%)")
    axes[1].set_ylim(0, 108)
    axes[1].set_title("B. Brecha de Propinas: Taxi con Tarjeta vs Apps", fontweight="bold", pad=10)
    axes[1].legend(frameon=True)
    for bar in list(b3) + list(b4):
        h = bar.get_height()
        axes[1].text(bar.get_x() + bar.get_width() / 2, h + 1.5, f"{h:.1f}%", ha="center", va="bottom", fontsize=9, fontweight="bold")

    fig.suptitle("Palancas de Ingreso: Poder de Pricing en Aeropuertos y Comportamiento de Propinas", fontsize=13, fontweight="bold", y=1.02)
    plt.tight_layout()
    fig.savefig(CHARTS_DIR / "05_aeropuertos_y_propinas.png", bbox_inches="tight")
    plt.close(fig)


def chart_06_correlaciones() -> None:
    corr = pd.read_csv(TABLES_DIR / "12_correlaciones_hvfhv.csv", index_col=0)
    labels_es = {
        "miles": "Millas",
        "minutes": "Minutos",
        "fare": "Tarifa Base",
        "tips": "Propina",
        "total": "Total Cobrado",
        "driver_pay": "Pago Conductor",
        "speed_mph": "Velocidad (mph)",
        "usd_per_mile": "USD / Milla",
        "tip_pct": "Propina % Fare",
        "take_rate": "Take Rate",
    }
    corr = corr.rename(index=labels_es, columns=labels_es)
    mask = np.triu(np.ones_like(corr, dtype=bool), k=1)

    fig, ax = plt.subplots(figsize=(9.8, 8.0), dpi=300)
    sns.heatmap(
        corr,
        mask=mask,
        annot=True,
        fmt=".2f",
        cmap="RdBu_r",
        vmin=-1,
        vmax=1,
        center=0,
        square=True,
        linewidths=0.6,
        cbar_kws={"shrink": 0.8, "label": "Correlacion de Pearson (r)"},
        ax=ax,
    )
    ax.set_title("Matriz de Correlacion Operativa y Financiera (Muestra n=150,000 viajes HVFHV)", fontweight="bold", pad=12)
    plt.tight_layout()
    fig.savefig(CHARTS_DIR / "06_matriz_correlacion_hvfhv.png", bbox_inches="tight")
    plt.close(fig)


def chart_07_pca_varianza_y_cargas() -> None:
    var = pd.read_csv(TABLES_DIR / "13_pca_varianza.csv")
    cargas = pd.read_csv(TABLES_DIR / "14_pca_cargas.csv").set_index("variable")
    meta = json.loads((TABLES_DIR / "13_pca_resumen.json").read_text(encoding="utf-8"))
    k = int(meta["componentes_retenidos"])
    pcs = [f"PC{i}" for i in range(1, k + 1)]

    labels = {
        "miles": "Millas",
        "minutes": "Minutos",
        "speed_mph": "Velocidad",
        "fare": "Tarifa base",
        "driver_pay": "Pago conductor",
        "total": "Total cobrado",
        "usd_per_mile": "USD/milla",
        "tip_pct": "Propina %",
        "take_rate": "Take rate",
    }
    load = cargas.loc[:, pcs].rename(index=labels)
    load = load.loc[labels.values()]

    fig, axes = plt.subplots(2, 1, figsize=(9.8, 10.4), dpi=300, gridspec_kw={"height_ratios": [1, 1.12]})

    # Panel A: varianza explicada y acumulada
    x = np.arange(len(var))
    axes[0].bar(x, var["var_explicada_pct"], color="#93C5FD", edgecolor="#1E3A8A", linewidth=0.8, label="Varianza por componente")
    ax2 = axes[0].twinx()
    ax2.plot(x, var["var_acumulada_pct"], color="#B91C1C", marker="o", linewidth=2.2, label="Varianza acumulada")
    ax2.axhline(85, color="#0F766E", linestyle="--", linewidth=1.4, label="Umbral 85%")
    ax2.axvline(k - 1, color="#0F766E", linestyle=":", linewidth=1.4)
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(var["componente"], fontweight="bold")
    axes[0].set_ylabel("Varianza explicada (%)")
    ax2.set_ylabel("Varianza acumulada (%)")
    ax2.set_ylim(0, 105)
    axes[0].set_ylim(0, max(var["var_explicada_pct"]) * 1.22)
    axes[0].set_title("A. Varianza explicada por componente", fontweight="bold", pad=10)
    for i, row in var.iterrows():
        if i < k:
            axes[0].text(i, row["var_explicada_pct"] + 0.6, f"{row['var_explicada_pct']:.1f}%", ha="center", fontsize=8.5, fontweight="bold")
    ax2.annotate(
        f"k = {k} componentes\n{meta['varianza_acumulada_retenida_pct']:.1f}% acumulado",
        xy=(k - 1, meta["varianza_acumulada_retenida_pct"]),
        xytext=(k - 0.2, 62),
        fontsize=9,
        color="#0F766E",
        fontweight="bold",
        arrowprops=dict(arrowstyle="->", color="#0F766E"),
    )
    handles1, labels1 = axes[0].get_legend_handles_labels()
    handles2, labels2 = ax2.get_legend_handles_labels()
    axes[0].legend(handles1 + handles2, labels1 + labels2, loc="center right", fontsize=8.5)

    # Panel B: cargas de las variables en los componentes retenidos
    sns.heatmap(
        load,
        annot=True,
        fmt=".2f",
        cmap="RdBu_r",
        vmin=-1,
        vmax=1,
        center=0,
        linewidths=0.6,
        cbar_kws={"shrink": 0.85, "label": "Carga (correlacion variable-componente)"},
        ax=axes[1],
    )
    axes[1].set_title(f"B. Cargas de las variables en los {k} componentes retenidos", fontweight="bold", pad=10)
    axes[1].set_xlabel("Componente principal")
    axes[1].set_ylabel("")

    fig.suptitle(
        "Reduccion de dimensionalidad: PCA sobre variables operativas y financieras (HVFHV, n="
        f"{meta['n_muestra']:,})",
        fontsize=13,
        fontweight="bold",
        y=0.995,
    )
    plt.tight_layout()
    fig.savefig(CHARTS_DIR / "07_pca_varianza_y_cargas.png", bbox_inches="tight")
    plt.close(fig)


def chart_08_pca_biplot() -> None:
    scores = pd.read_csv(TABLES_DIR / "15_pca_scores.csv")
    cargas = pd.read_csv(TABLES_DIR / "14_pca_cargas.csv").set_index("variable")
    meta = json.loads((TABLES_DIR / "13_pca_resumen.json").read_text(encoding="utf-8"))
    k = int(meta["componentes_retenidos"])

    labels = {
        "miles": "Millas",
        "minutes": "Minutos",
        "speed_mph": "Velocidad",
        "fare": "Tarifa",
        "driver_pay": "Pago cond.",
        "total": "Total",
        "usd_per_mile": "USD/milla",
        "tip_pct": "Propina %",
        "take_rate": "Take rate",
    }

    fig, ax = plt.subplots(figsize=(9.6, 7.2), dpi=300)
    vmax = float(np.percentile(scores["total"], 99))
    scatter = ax.scatter(
        scores["PC1"],
        scores["PC2"],
        c=scores["total"],
        cmap="viridis",
        s=9,
        alpha=0.45,
        vmin=0,
        vmax=vmax,
        linewidths=0,
    )
    cbar = fig.colorbar(scatter, ax=ax, shrink=0.82)
    cbar.set_label("Total cobrado (USD, p99 recortado)")

    # Recorte visual p1-p99: los outliers de PC1 comprimen la nube y las flechas.
    xlo, xhi = np.percentile(scores["PC1"], [1, 99])
    ylo, yhi = np.percentile(scores["PC2"], [1, 99])
    xpad = (xhi - xlo) * 0.12
    ypad = (yhi - ylo) * 0.12
    ax.set_xlim(xlo - xpad, xhi + xpad)
    ax.set_ylim(ylo - ypad, yhi + ypad)

    offsets = {
        "total": (0.15, 0.35),
        "fare": (0.18, -0.45),
        "driver_pay": (-0.55, 0.28),
        "minutes": (0.18, -0.45),
        "miles": (0.28, 0.05),
        "speed_mph": (0.18, -0.38),
        "usd_per_mile": (0.20, 0.30),
        "take_rate": (-0.50, 0.34),
        "tip_pct": (0.12, 0.28),
    }
    scale = 2.4
    for var, row in cargas.iterrows():
        dx, dy = row["PC1"] * scale, row["PC2"] * scale
        ax.arrow(0, 0, dx, dy, color="#B91C1C", width=0.010, head_width=0.075, length_includes_head=True, alpha=0.9)
        ox, oy = offsets.get(var, (0.12, 0.12))
        ax.text(dx + ox, dy + oy, labels.get(var, var), color="#7F1D1D", fontsize=8.8, fontweight="bold", ha="center")

    ax.axhline(0, color="#94A3B8", linewidth=0.8)
    ax.axvline(0, color="#94A3B8", linewidth=0.8)
    ax.set_xlabel(f"PC1 ({meta['varianza_pc1_pct']:.1f}% varianza) — escala/intensidad del viaje")
    ax.set_ylabel(f"PC2 ({meta['varianza_pc2_pct']:.1f}% varianza) — monetizacion por milla")
    ax.set_title(
        "Biplot PCA: estructura latente de los viajes HVFHV (5,000 viajes; ejes recortados p1-p99)",
        fontweight="bold",
        pad=12,
    )
    ax.grid(alpha=0.2)
    plt.tight_layout()
    fig.savefig(CHARTS_DIR / "08_pca_biplot.png", bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    print("Generando 8 graficas ejecutivas en PNG...")
    chart_01_mercado_y_duopolio()
    chart_02_curva_distancia()
    chart_03_dinamica_horaria()
    chart_04_geografia()
    chart_05_aeropuertos_y_propinas()
    chart_06_correlaciones()
    chart_07_pca_varianza_y_cargas()
    chart_08_pca_biplot()
    print(f"Graficas generadas correctamente en: {CHARTS_DIR}")


if __name__ == "__main__":
    main()
