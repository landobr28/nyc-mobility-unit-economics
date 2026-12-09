"""
Dashboard Analitico Interactivo Autocontenido (Bokeh + HTML Ejecutivo)
======================================================================
Genera `dashboard_ejecutivo_nyc.html` listo para presentar en vivo durante
la exposicion de 10 minutos sin necesidad de servidor ni conexion a internet.
"""

from pathlib import Path
import pandas as pd
import numpy as np

from bokeh.embed import components
from bokeh.layouts import column, row
from bokeh.models import (
    ColumnDataSource,
    Div,
    HoverTool,
    LinearAxis,
    Range1d,
    TabPanel,
    Tabs,
    FactorRange,
    ColorBar,
    LinearColorMapper,
    BasicTicker,
)
from bokeh.plotting import figure
from bokeh.resources import INLINE
from bokeh.transform import dodge, transform
from bokeh.palettes import RdBu11

PROYECTO_DIR = Path(__file__).resolve().parents[1]
TABLES_DIR = PROYECTO_DIR / "outputs" / "tables"
OUT_HTML = PROYECTO_DIR / "dashboard" / "dashboard_ejecutivo_nyc.html"
OUT_HTML.parent.mkdir(parents=True, exist_ok=True)


def make_tab1_mercado() -> TabPanel:
    daily = pd.read_csv(TABLES_DIR / "11_serie_diaria_servicios.csv")
    daily["fecha_dt"] = pd.to_datetime(daily["fecha"])
    daily["viajes_k"] = (daily["viajes"] / 1000.0).round(1)

    p1 = figure(
        title="Serie Diaria de Demanda e Ingresos por Servicio (Jul - Sep 2026)",
        x_axis_type="datetime",
        height=370,
        sizing_mode="stretch_width",
        tools="pan,wheel_zoom,box_zoom,reset,save",
    )
    palette = {"HVFHV": "#1E3A8A", "Yellow": "#D97706", "Green": "#15803D"}
    names = {"HVFHV": "Apps (Uber + Lyft)", "Yellow": "Yellow Taxi", "Green": "Green Taxi"}
    for srv in ["HVFHV", "Yellow", "Green"]:
        sub = daily[daily["service"] == srv].copy()
        src = ColumnDataSource(sub)
        r = p1.line("fecha_dt", "viajes_k", source=src, line_width=2.5, color=palette[srv], legend_label=names[srv])
        p1.add_tools(
            HoverTool(
                renderers=[r],
                tooltips=[
                    ("Servicio", names[srv]),
                    ("Fecha", "@fecha"),
                    ("Viajes (miles)", "@viajes_k{0,0.0}"),
                    ("Ingresos ($M)", "$@ingresos_musd{0.00}M"),
                    ("Ticket Prom.", "$@ticket_promedio{0.00}"),
                ],
                mode="vline",
            )
        )
    p1.yaxis.axis_label = "Viajes diarios (miles)"
    p1.legend.location = "top_left"
    p1.legend.click_policy = "hide"

    # Barras mensuales de ingresos ($M)
    mensual = pd.read_csv(TABLES_DIR / "04_evolucion_mensual.csv")
    mensual["mes_lbl"] = mensual["mes"].map({"2026-07-01": "Jul 2026", "2026-08-01": "Ago 2026", "2026-09-01": "Sep 2026"})
    piv = mensual.pivot(index="mes_lbl", columns="service", values="ingresos_musd").reindex(["Jul 2026", "Ago 2026", "Sep 2026"]).fillna(0)
    src_m = ColumnDataSource({
        "mes": ["Jul 2026", "Ago 2026", "Sep 2026"],
        "HVFHV": piv["HVFHV"].tolist(),
        "Yellow": piv["Yellow"].tolist(),
        "Green": piv["Green"].tolist(),
    })
    p2 = figure(
        x_range=["Jul 2026", "Ago 2026", "Sep 2026"],
        title="Ingresos Mensuales por Servicio (Millones USD)",
        height=330,
        sizing_mode="stretch_width",
        tools="reset,save",
    )
    b_hv = p2.vbar(x=dodge("mes", -0.22, range=p2.x_range), top="HVFHV", width=0.22, source=src_m, color="#1E3A8A", legend_label="Apps (HVFHV)")
    b_yl = p2.vbar(x=dodge("mes", 0.02, range=p2.x_range), top="Yellow", width=0.22, source=src_m, color="#D97706", legend_label="Yellow Taxi")
    b_gr = p2.vbar(x=dodge("mes", 0.26, range=p2.x_range), top="Green", width=0.22, source=src_m, color="#15803D", legend_label="Green Taxi")
    p2.add_tools(HoverTool(renderers=[b_hv], tooltips=[("Mes", "@mes"), ("Apps ($M)", "$@HVFHV{0.00}M")]))
    p2.add_tools(HoverTool(renderers=[b_yl], tooltips=[("Mes", "@mes"), ("Yellow ($M)", "$@Yellow{0.00}M")]))
    p2.add_tools(HoverTool(renderers=[b_gr], tooltips=[("Mes", "@mes"), ("Green ($M)", "$@Green{0.00}M")]))
    p2.yaxis.axis_label = "Ingresos (Millones USD)"
    p2.y_range.start = 0
    p2.legend.location = "top_right"

    return TabPanel(child=column(p1, p2, sizing_mode="stretch_width"), title="1. Panorama y Cuota de Mercado")


def make_tab2_uber_lyft() -> TabPanel:
    uvl = pd.read_csv(TABLES_DIR / "03_uber_vs_lyft.csv")
    src = ColumnDataSource(uvl)

    p1 = figure(
        x_range=uvl["plataforma"].tolist(),
        title="Margen Bruto Total de Plataforma ($M) vs Pago a Conductores ($M)",
        height=350,
        sizing_mode="stretch_width",
        tools="reset,save",
    )
    r1 = p1.vbar(x=dodge("plataforma", -0.18, range=p1.x_range), top="pago_conductor_musd", width=0.32, source=src, color="#0F766E", legend_label="Pago a Conductores ($M)")
    r2 = p1.vbar(x=dodge("plataforma", 0.18, range=p1.x_range), top="margen_bruto_plataforma_musd", width=0.32, source=src, color="#1E3A8A", legend_label="Margen Bruto Plataforma ($M)")
    p1.add_tools(
        HoverTool(
            renderers=[r1, r2],
            tooltips=[
                ("Plataforma", "@plataforma"),
                ("Viajes", "@viajes{0,0}"),
                ("Share en Apps", "@share_app_pct{0.00}%"),
                ("Gasto Total", "$@gasto_total_musd{0.00}M"),
                ("Pago Conductores", "$@pago_conductor_musd{0.00}M"),
                ("Margen Bruto", "$@margen_bruto_plataforma_musd{0.00}M"),
                ("Take Rate (% Fare)", "@take_rate_fare_pct{0.00}%"),
            ],
        )
    )
    p1.yaxis.axis_label = "Millones USD (Q3 2026)"
    p1.y_range.start = 0

    p2 = figure(
        x_range=uvl["plataforma"].tolist(),
        title="Take Rate (% sobre Fare) y Margen Bruto por Viaje ($)",
        height=350,
        sizing_mode="stretch_width",
        tools="reset,save",
    )
    r3 = p2.vbar(x=dodge("plataforma", -0.18, range=p2.x_range), top="take_rate_fare_pct", width=0.32, source=src, color="#DB2777", legend_label="Take Rate (% Fare)")
    r4 = p2.vbar(x=dodge("plataforma", 0.18, range=p2.x_range), top="margen_plataforma_por_viaje", width=0.32, source=src, color="#0F172A", legend_label="Margen por viaje (USD)")
    p2.add_tools(
        HoverTool(
            renderers=[r3, r4],
            tooltips=[
                ("Plataforma", "@plataforma"),
                ("Take Rate", "@take_rate_fare_pct{0.00}%"),
                ("Margen / viaje", "$@margen_plataforma_por_viaje{0.00}"),
                ("Pago Conductor / hora", "$@pago_conductor_usd_hora{0.00}/h"),
                ("Propina % Fare", "@propina_pct_fare{0.00}%"),
                ("% Shared Rides", "@pct_shared_match{0.00}%"),
            ],
        )
    )
    p2.yaxis.axis_label = "Porcentaje (%) o USD ($)"
    p2.y_range.start = 0

    return TabPanel(child=row(p1, p2, sizing_mode="stretch_width"), title="2. Unit Economics: Uber vs Lyft")


def make_tab3_pricing_distancia() -> TabPanel:
    dist = pd.read_csv(TABLES_DIR / "08_curva_distancia.csv")
    dist["rango"] = dist["rango_distancia"].str.replace(r"^\d+\.\s*", "", regex=True)
    order = ["<1 mi", "1-2 mi", "2-5 mi", "5-10 mi", "10-20 mi", "20+ mi"]

    p1 = figure(
        x_range=order,
        title="Curva de Precio por Milla segun Distancia ($/milla) — Punto de Cruce",
        height=350,
        sizing_mode="stretch_width",
        tools="reset,save",
    )
    for srv, col, lbl in [("Yellow", "#D97706", "Yellow Taxi"), ("HVFHV", "#1E3A8A", "Apps (Uber/Lyft)"), ("Green", "#15803D", "Green Taxi")]:
        sub = dist[dist["service"] == srv].set_index("rango").reindex(order).reset_index()
        src = ColumnDataSource(sub)
        ln = p1.line("rango", "usd_por_milla", source=src, line_width=2.6, color=col, legend_label=lbl)
        pt = p1.scatter("rango", "usd_por_milla", source=src, size=8, color=col)
        p1.add_tools(
            HoverTool(
                renderers=[pt, ln],
                tooltips=[
                    ("Servicio", lbl),
                    ("Distancia", "@rango"),
                    ("USD / milla", "$@usd_por_milla{0.00}"),
                    ("Ticket promedio", "$@ticket_promedio{0.00}"),
                    ("Viajes", "@viajes{0,0}"),
                ],
            )
        )
    p1.yaxis.axis_label = "USD por milla"
    p1.legend.location = "top_right"

    # Take rate por distancia + Aeropuertos
    hv = dist[dist["service"] == "HVFHV"].set_index("rango").reindex(order).reset_index()
    src_tr = ColumnDataSource(hv)
    p2 = figure(
        x_range=order,
        title="Take Rate de Apps (% Fare) por Rango de Distancia",
        height=350,
        sizing_mode="stretch_width",
        tools="reset,save",
    )
    br = p2.vbar(x="rango", top="take_rate_pct", width=0.55, source=src_tr, color="#1E3A8A")
    p2.add_tools(
        HoverTool(
            renderers=[br],
            tooltips=[
                ("Rango", "@rango"),
                ("Take Rate", "@take_rate_pct{0.00}%"),
                ("Pago conductor / milla", "$@driver_pay_por_milla{0.00}"),
                ("Ticket promedio", "$@ticket_promedio{0.00}"),
            ],
        )
    )
    p2.yaxis.axis_label = "Take Rate (%)"
    p2.y_range.start = 0

    aero = pd.read_csv(TABLES_DIR / "07_aeropuertos_economica.csv")
    segs = ["JFK Airport", "LaGuardia Airport", "No Aeropuerto (Urbano)"]
    a_piv = aero[aero["segmento"].isin(segs) & aero["service"].isin(["HVFHV", "Yellow"])].pivot(index="segmento", columns="service", values="ticket_promedio").reindex(segs)
    src_a = ColumnDataSource({
        "seg": ["JFK Airport", "LaGuardia Airport", "Urbano"],
        "HVFHV": a_piv["HVFHV"].tolist(),
        "Yellow": a_piv["Yellow"].tolist(),
    })
    p3 = figure(
        x_range=["JFK Airport", "LaGuardia Airport", "Urbano"],
        title="Brecha de Ticket Promedio: Aeropuertos vs Urbano (USD)",
        height=330,
        sizing_mode="stretch_width",
        tools="reset,save",
    )
    ba1 = p3.vbar(x=dodge("seg", -0.18, range=p3.x_range), top="HVFHV", width=0.32, source=src_a, color="#1E3A8A", legend_label="Apps (Uber/Lyft)")
    ba2 = p3.vbar(x=dodge("seg", 0.18, range=p3.x_range), top="Yellow", width=0.32, source=src_a, color="#D97706", legend_label="Yellow Taxi")
    p3.add_tools(HoverTool(renderers=[ba1], tooltips=[("Segmento", "@seg"), ("Ticket Apps", "$@HVFHV{0.00}")]))
    p3.add_tools(HoverTool(renderers=[ba2], tooltips=[("Segmento", "@seg"), ("Ticket Yellow", "$@Yellow{0.00}")]))
    p3.yaxis.axis_label = "Ticket promedio (USD)"
    p3.y_range.start = 0

    return TabPanel(child=column(row(p1, p2, sizing_mode="stretch_width"), p3, sizing_mode="stretch_width"), title="3. Pricing, Distancia y Aeropuertos")


def make_tab4_horario_geografia() -> TabPanel:
    hr = pd.read_csv(TABLES_DIR / "05_dinamica_horaria.csv")
    tot_h = hr.groupby("hour")["viajes"].sum().reset_index()
    hv_h = hr[hr["service"] == "HVFHV"].sort_values("hour").copy()
    merged = hv_h.merge(tot_h, on="hour", suffixes=("_hv", "_tot"))
    merged["viajes_tot_m"] = (merged["viajes_tot"] / 1e6).round(2)
    src_h = ColumnDataSource(merged)

    p1 = figure(
        title="Paradoja Horaria: Demanda Total vs Pago por Hora al Conductor ($/h)",
        height=350,
        sizing_mode="stretch_width",
        tools="pan,reset,save",
    )
    p1.extra_y_ranges = {"pay": Range1d(start=55, end=82)}
    p1.add_layout(LinearAxis(y_range_name="pay", axis_label="Pago conductor ($/hora ocupada)"), "right")
    b = p1.vbar(x="hour", top="viajes_tot_m", width=0.7, source=src_h, color="#93C5FD", legend_label="Volumen total (M viajes)")
    ln = p1.line("hour", "driver_pay_usd_hora", y_range_name="pay", source=src_h, line_width=2.8, color="#B91C1C", legend_label="Pago conductor ($/h)")
    pt = p1.scatter("hour", "driver_pay_usd_hora", y_range_name="pay", source=src_h, size=7, color="#B91C1C")
    p1.add_tools(
        HoverTool(
            renderers=[pt, b],
            tooltips=[
                ("Hora", "@hour:00"),
                ("Viajes totales", "@viajes_tot{0,0}"),
                ("Pago conductor", "$@driver_pay_usd_hora{0.00}/h"),
                ("Take Rate Apps", "@take_rate_pct{0.00}%"),
                ("Velocidad", "@velocidad_mph{0.0} mph"),
            ],
        )
    )
    p1.xaxis.axis_label = "Hora del dia"
    p1.yaxis[0].axis_label = "Millones de viajes (Q3)"
    p1.legend.location = "top_left"

    topz = pd.read_csv(TABLES_DIR / "10_top_zonas_ingresos.csv").head(12).sort_values("ingresos_musd", ascending=True)
    src_z = ColumnDataSource(topz)
    p2 = figure(
        y_range=topz["zona"].tolist(),
        title="Top 12 Zonas Generadoras de Ingresos (Millones USD)",
        height=360,
        sizing_mode="stretch_width",
        tools="reset,save",
    )
    bz = p2.hbar(y="zona", right="ingresos_musd", height=0.65, source=src_z, color="#1E3A8A")
    p2.add_tools(
        HoverTool(
            renderers=[bz],
            tooltips=[
                ("Zona", "@zona"),
                ("Borough", "@borough"),
                ("Ingresos", "$@ingresos_musd{0.00}M"),
                ("Viajes", "@viajes{0,0}"),
                ("Ticket Prom.", "$@ticket_promedio{0.00}"),
                ("USD / milla", "$@usd_por_milla{0.00}"),
            ],
        )
    )
    p2.xaxis.axis_label = "Ingresos Q3 2026 (Millones USD)"

    return TabPanel(child=column(p1, p2, sizing_mode="stretch_width"), title="4. Dinamica Horaria y Top Zonas")


def make_tab5_calidad_correlaciones() -> TabPanel:
    prop = pd.read_csv(TABLES_DIR / "09_propinas_comparables.csv")
    keep = ["Yellow (Tarjeta)", "Green (Tarjeta)", "HVFHV (App)", "Yellow (Efectivo)"]
    p_sub = prop[prop["segmento_pago"].isin(keep)].copy()
    src_p = ColumnDataSource(p_sub)

    p1 = figure(
        x_range=p_sub["segmento_pago"].tolist(),
        title="Comparacion Justa de Propinas: Taxi con Tarjeta vs Apps (% Viajes con Propina)",
        height=350,
        sizing_mode="stretch_width",
        tools="reset,save",
    )
    bp = p1.vbar(x="segmento_pago", top="pct_con_propina", width=0.5, source=src_p, color="#0F766E")
    p1.add_tools(
        HoverTool(
            renderers=[bp],
            tooltips=[
                ("Segmento", "@segmento_pago"),
                ("% con propina", "@pct_con_propina{0.0}%"),
                ("Propina % Fare", "@propina_pct_fare{0.0}%"),
                ("Propina promedio", "$@propina_promedio{0.00}"),
                ("Viajes", "@viajes{0,0}"),
            ],
        )
    )
    p1.yaxis.axis_label = "% de viajes que dejan propina"
    p1.y_range.start = 0
    p1.y_range.end = 105

    # Heatmap interactivo de correlaciones
    corr = pd.read_csv(TABLES_DIR / "12_correlaciones_hvfhv.csv", index_col=0)
    labels_es = {
        "miles": "Millas",
        "minutes": "Minutos",
        "fare": "Tarifa",
        "tips": "Propina",
        "total": "Total",
        "driver_pay": "Pago Cond.",
        "speed_mph": "Velocidad",
        "usd_per_mile": "USD/Milla",
        "tip_pct": "Propina %",
        "take_rate": "Take Rate",
    }
    corr = corr.rename(index=labels_es, columns=labels_es)
    vars_list = list(corr.columns)
    rows = []
    for y_var in vars_list:
        for x_var in vars_list:
            rows.append({"x": x_var, "y": y_var, "r": float(corr.loc[y_var, x_var])})
    df_hm = pd.DataFrame(rows)
    src_hm = ColumnDataSource(df_hm)
    mapper = LinearColorMapper(palette=list(reversed(RdBu11)), low=-1, high=1)

    p2 = figure(
        x_range=vars_list,
        y_range=list(reversed(vars_list)),
        title="Matriz de Correlacion Operativa y Financiera (HVFHV, n=150k)",
        height=380,
        sizing_mode="stretch_width",
        tools="hover,save",
        tooltips=[("Var X", "@x"), ("Var Y", "@y"), ("Correlacion r", "@r{0.000}")],
    )
    p2.rect(x="x", y="y", width=1, height=1, source=src_hm, fill_color=transform("r", mapper), line_color="white")
    color_bar = ColorBar(color_mapper=mapper, ticker=BasicTicker(desired_num_ticks=7), label_standoff=6)
    p2.add_layout(color_bar, "right")

    return TabPanel(child=row(p1, p2, sizing_mode="stretch_width"), title="5. Propinas y Correlaciones")


def make_tab6_pca_tfinal() -> TabPanel:
    """Pestana metodologica: PCA, varianza explicada y ficha de la T final."""
    var = pd.read_csv(TABLES_DIR / "13_pca_varianza.csv")
    cargas = pd.read_csv(TABLES_DIR / "14_pca_cargas.csv").set_index("variable")
    meta = pd.read_json(TABLES_DIR / "13_pca_resumen.json", typ="series")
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

    # Panel A: varianza explicada y acumulada
    src_var = ColumnDataSource(var)
    p1 = figure(
        x_range=var["componente"].tolist(),
        title="Varianza explicada por componente (umbral 85%)",
        height=390,
        sizing_mode="stretch_width",
        tools="hover,save",
        tooltips=[("Componente", "@componente"), ("Varianza", "@var_explicada_pct{0.0}%"), ("Acumulada", "@var_acumulada_pct{0.0}%")],
    )
    p1.vbar(x="componente", top="var_explicada_pct", width=0.65, source=src_var, color="#93C5FD", line_color="#1E3A8A")
    p1.extra_y_ranges = {"acum": Range1d(start=0, end=105)}
    p1.add_layout(LinearAxis(y_range_name="acum", axis_label="Varianza acumulada (%)"), "right")
    p1.line(x="componente", y="var_acumulada_pct", source=src_var, y_range_name="acum", color="#B91C1C", line_width=2.5)
    p1.scatter(x="componente", y="var_acumulada_pct", source=src_var, y_range_name="acum", color="#B91C1C", size=7)
    p1.yaxis.axis_label = "Varianza explicada (%)"
    p1.y_range.start = 0
    p1.y_range.end = max(var["var_explicada_pct"]) * 1.25

    # Panel B: cargas de variables en los componentes retenidos
    load = cargas.loc[:, pcs].rename(index=labels)
    vars_list = list(load.index)
    rows = []
    for y_var in vars_list:
        for pc in pcs:
            rows.append({"x": pc, "y": y_var, "carga": float(load.loc[y_var, pc])})
    df_hm = pd.DataFrame(rows)
    src_hm = ColumnDataSource(df_hm)
    mapper = LinearColorMapper(palette=list(reversed(RdBu11)), low=-1, high=1)
    p2 = figure(
        x_range=pcs,
        y_range=list(reversed(vars_list)),
        title=f"Cargas en los {k} componentes retenidos",
        height=390,
        sizing_mode="stretch_width",
        tools="hover,save",
        tooltips=[("Componente", "@x"), ("Variable", "@y"), ("Carga", "@carga{0.00}")],
    )
    p2.rect(x="x", y="y", width=1, height=1, source=src_hm, fill_color=transform("carga", mapper), line_color="white")
    color_bar = ColorBar(color_mapper=mapper, ticker=BasicTicker(desired_num_ticks=7), label_standoff=6)
    p2.add_layout(color_bar, "right")

    resumen = pd.read_csv(TABLES_DIR / "16_resumen_t_final.csv").set_index("metrica")["valor"]
    tfinal_html = f"""
    <div style="background:#F8FAFC;border-left:5px solid #0F766E;padding:12px 16px;margin-top:8px;border-radius:6px;">
      <b style="color:#0F766E;">T final lista para modelar</b> &nbsp;|&nbsp;
      {resumen.get('filas_totales','')} viajes &nbsp;|&nbsp; {resumen.get('columnas','')} columnas &nbsp;|&nbsp;
      {resumen.get('servicios','')} servicios &nbsp;|&nbsp; {resumen.get('fecha_min','')} a {resumen.get('fecha_max','')}
      <br/>
      <span style="font-size:12.5px;color:#334155;">
        Targets: <code>total</code> (regresión) y <code>target_tip</code> (clasificación).
        Para propinas usar <code>target_tip_observable = 1</code> y excluir <code>tips</code>/<code>total</code>.
        PCA: {k} componentes retienen {meta['varianza_acumulada_retenida_pct']:.1f}% de la varianza.
      </span>
    </div>
    """
    return TabPanel(
        child=column(row(p1, p2, sizing_mode="stretch_width"), Div(text=tfinal_html, sizing_mode="stretch_width"), sizing_mode="stretch_width"),
        title="6. PCA y T Final",
    )


def main() -> None:
    tabs = Tabs(
        tabs=[
            make_tab1_mercado(),
            make_tab2_uber_lyft(),
            make_tab3_pricing_distancia(),
            make_tab4_horario_geografia(),
            make_tab5_calidad_correlaciones(),
            make_tab6_pca_tfinal(),
        ]
    )
    script, div = components(tabs)
    resources = INLINE.render()

    html = f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="utf-8" />
  <title>Dashboard Ejecutivo — Unit Economics y Pricing NYC TLC (Q3 2026)</title>
  {resources}
  <style>
    body {{
      font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
      margin: 0;
      background: #F1F5F9;
      color: #0F172A;
    }}
    .header {{
      background: linear-gradient(135deg, #0F172A 0%, #1E3A8A 100%);
      color: white;
      padding: 22px 32px;
      box-shadow: 0 2px 10px rgba(0,0,0,0.15);
    }}
    .header h1 {{
      margin: 0 0 6px 0;
      font-size: 22px;
      letter-spacing: -0.3px;
    }}
    .header p {{
      margin: 0;
      font-size: 13.5px;
      color: #CBD5E1;
    }}
    .container {{
      max-width: 1360px;
      margin: 20px auto;
      padding: 0 20px 30px 20px;
    }}
    .kpi-grid {{
      display: grid;
      grid-template-columns: repeat(5, 1fr);
      gap: 14px;
      margin-bottom: 18px;
    }}
    .kpi-card {{
      background: white;
      border-radius: 10px;
      padding: 14px 16px;
      box-shadow: 0 1px 4px rgba(15, 23, 42, 0.08);
      border-top: 4px solid #1E3A8A;
    }}
    .kpi-card.accent {{ border-top-color: #0F766E; }}
    .kpi-card.pink {{ border-top-color: #DB2777; }}
    .kpi-card.gold {{ border-top-color: #D97706; }}
    .kpi-label {{
      font-size: 11.5px;
      text-transform: uppercase;
      letter-spacing: 0.5px;
      color: #64748B;
      font-weight: 600;
    }}
    .kpi-value {{
      font-size: 24px;
      font-weight: 700;
      margin: 4px 0;
      color: #0F172A;
    }}
    .kpi-sub {{
      font-size: 12px;
      color: #475569;
    }}
    .panel {{
      background: white;
      border-radius: 10px;
      padding: 18px;
      box-shadow: 0 1px 6px rgba(15, 23, 42, 0.08);
    }}
    .footer-note {{
      margin-top: 14px;
      font-size: 12px;
      color: #64748B;
      text-align: center;
    }}
  </style>
</head>
<body>
  <div class="header">
    <h1>Estrategia Competitiva, Unit Economics y Pricing — Movilidad Urbana NYC (Q3 2026)</h1>
    <p>Análisis de 72,641,491 viajes limpios (99.14% retenido de 73.27M crudos) | Yellow Taxi, Green Taxi y Apps HVFHV (Uber &amp; Lyft) | Fuente: NYC TLC | 6 pestañas: EDA, PCA y T final</p>
  </div>
  <div class="container">
    <div class="kpi-grid">
      <div class="kpi-card">
        <div class="kpi-label">Gasto Total Mercado Q3</div>
        <div class="kpi-value">$2,473.9M</div>
        <div class="kpi-sub">72.64M viajes | 87.2% en Apps</div>
      </div>
      <div class="kpi-card pink">
        <div class="kpi-label">Take Rate Apps (Fare)</div>
        <div class="kpi-value">22.60%</div>
        <div class="kpi-sub">Lyft 24.26% vs Uber 22.01%</div>
      </div>
      <div class="kpi-card accent">
        <div class="kpi-label">Pago Hora Ocupada</div>
        <div class="kpi-value">$65.04/h</div>
        <div class="kpi-sub">Pico 4 AM: $77.22/h | Valle 16h: $60.87/h</div>
      </div>
      <div class="kpi-card gold">
        <div class="kpi-label">Prima JFK (App vs Taxi)</div>
        <div class="kpi-value">+30.8%</div>
        <div class="kpi-sub">$103.46 Apps vs $79.07 Yellow</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Brecha de Propinas</div>
        <div class="kpi-value">91.3% vs 19.2%</div>
        <div class="kpi-sub">Yellow Tarjeta (22.2%) vs Apps (4.6%)</div>
      </div>
    </div>
    <div class="panel">
      {div}
    </div>
    <div class="footer-note">
      Proyecto Módulo 1 — Diplomado en Ciencia de Datos | Motor: DuckDB + Python + Bokeh (100% autocontenido)
    </div>
  </div>
  {script}
</body>
</html>
"""
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"Dashboard interactivo generado en: {OUT_HTML}")


if __name__ == "__main__":
    main()
