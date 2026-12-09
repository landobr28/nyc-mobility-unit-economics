"""
Auditoria, limpieza, EDA, PCA y T final - Movilidad NYC (Q3 2026)
================================================================
Lee la base DuckDB construida por `00_preparar_datos.py` y genera:

- Bitacora cuantitativa de limpieza (auditoria del 100% de los crudos).
- 12 tablas analiticas de unit economics, pricing y geografia.
- Matriz de correlacion y analisis de componentes principales (PCA).
- Metadatos, diccionario y calidad de la T final lista para modelar.

Uso:
    python scripts/01_auditoria_y_kpis.py
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler


PROYECTO_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = Path(os.environ.get("TLC_DATA_DIR", PROYECTO_DIR / "data"))
RAW_DIR = DATA_DIR / "raw"
DB_PATH = DATA_DIR / "tlc.duckdb"
OUT_TABLES = PROYECTO_DIR / "outputs" / "tables"
DOCS_DIR = PROYECTO_DIR / "docs"
OUT_TABLES.mkdir(parents=True, exist_ok=True)
DOCS_DIR.mkdir(parents=True, exist_ok=True)

YEAR = int(os.environ.get("TLC_YEAR", "2026"))
RANDOM_STATE = 42
PCA_FEATURES = [
    "miles",
    "minutes",
    "speed_mph",
    "fare",
    "driver_pay",
    "total",
    "usd_per_mile",
    "tip_pct",
    "take_rate",
]

FEATURE_LABELS = {
    "miles": "Millas",
    "minutes": "Minutos",
    "speed_mph": "Velocidad (mph)",
    "fare": "Tarifa base",
    "driver_pay": "Pago al conductor",
    "total": "Total cobrado",
    "usd_per_mile": "USD por milla",
    "tip_pct": "Propina % fare",
    "take_rate": "Take rate",
}

T_FINAL_DOCS = [
    ("service", "Contexto", "Servicio: Yellow, Green o HVFHV (Uber/Lyft).", "Esquema unificado", "Segmentacion", "Ninguno"),
    ("license", "Contexto", "VendorID en taxis; licencia HV0003 (Uber) o HV0005 (Lyft) en HVFHV.", "TLC", "Segmentacion", "Ninguno"),
    ("pickup", "Tiempo", "Fecha y hora de recogida.", "TLC", "Contexto temporal", "Ninguno"),
    ("dropoff", "Tiempo", "Fecha y hora de fin del viaje.", "TLC", "Contexto temporal", "Ninguno"),
    ("month", "Tiempo", "Mes de recogida (DATE truncado).", "Derivada", "Contexto temporal", "Ninguno"),
    ("trip_date", "Tiempo", "Fecha de recogida.", "Derivada", "Contexto temporal", "Ninguno"),
    ("hour", "Tiempo", "Hora de recogida (0-23).", "Derivada", "Feature", "Ninguno"),
    ("dow", "Tiempo", "Dia ISO de la semana (1=lunes, 7=domingo).", "Derivada", "Feature", "Ninguno"),
    ("pu", "Geografia", "LocationID TLC de origen (1-265).", "TLC", "Feature / join", "Ninguno"),
    ("do_", "Geografia", "LocationID TLC de destino (1-265).", "TLC", "Feature / join", "Ninguno"),
    ("miles", "Operacion", "Distancia del viaje en millas (filtrada 0-100).", "TLC", "Feature", "Ninguno"),
    ("minutes", "Operacion", "Duracion en minutos (filtrada 1-240).", "Derivada", "Feature", "Ninguno"),
    ("fare", "Finanzas", "Tarifa base cobrada al pasajero.", "TLC", "Feature / target auxiliar", "Alta para predecir total"),
    ("tips", "Finanzas", "Propina reportada; en efectivo suele no registrarse.", "TLC", "Target auxiliar", "Alta para target_tip"),
    ("tolls", "Finanzas", "Peajes pagados.", "TLC", "Feature", "Alta para predecir total"),
    ("tax", "Finanzas", "Impuestos: MTA + improvement surcharge (taxis) o sales tax (HVFHV).", "TLC", "Feature", "Alta para predecir total"),
    ("cong", "Finanzas", "Recargo por congestion.", "TLC", "Feature", "Alta para predecir total"),
    ("airport", "Finanzas", "Cargo por aeropuerto.", "TLC", "Feature", "Alta para predecir total"),
    ("cbd", "Finanzas", "CBD Congestion Fee.", "TLC", "Feature", "Alta para predecir total"),
    ("bcf", "Finanzas", "Black Car Fund (solo HVFHV).", "TLC", "Feature", "Alta para predecir total"),
    ("total", "Finanzas", "Gasto total del pasajero (target de regresion).", "TLC / reconstruido", "Target", "Es el target: no usar como feature"),
    ("driver_pay", "Finanzas", "Pago al conductor; solo disponible en HVFHV.", "TLC", "Target auxiliar", "Alta para predecir total"),
    ("payment", "Calidad", "Codigo de pago TLC en taxis; 'app' en HVFHV.", "TLC", "Feature / filtro", "Medio para target_tip"),
    ("pax", "Operacion", "Pasajeros reportados; null en HVFHV.", "TLC", "Feature", "Ninguno"),
    ("shared_match", "Operacion", "Y/N si el viaje fue compartido; null en taxis.", "TLC", "Feature", "Ninguno"),
    ("borough_pu", "Geografia", "Borough de origen (join con taxi_zone_lookup).", "Join TLC", "Feature", "Ninguno"),
    ("zone_pu", "Geografia", "Zona de origen (join con taxi_zone_lookup).", "Join TLC", "Feature", "Ninguno"),
    ("borough_do", "Geografia", "Borough de destino (join con taxi_zone_lookup).", "Join TLC", "Feature", "Ninguno"),
    ("zone_do", "Geografia", "Zona de destino (join con taxi_zone_lookup).", "Join TLC", "Feature", "Ninguno"),
    ("is_airport_pu", "Geografia", "1 si el origen es JFK, LaGuardia o Newark.", "Derivada", "Feature", "Ninguno"),
    ("speed_mph", "Operacion", "Velocidad promedio = millas / (minutos/60).", "Derivada", "Feature", "Ninguno"),
    ("usd_per_mile", "Finanzas", "Gasto total por milla = total / millas.", "Derivada", "Feature", "Alta para predecir total"),
    ("tip_pct", "Finanzas", "Propina como proporcion del fare = tips / fare.", "Derivada", "Feature / target auxiliar", "Alta para target_tip"),
    ("take_rate", "Finanzas", "Margen de plataforma = (fare - driver_pay) / fare; solo HVFHV.", "Derivada", "Feature / target auxiliar", "Alta para predecir total"),
    ("target_tip", "Target", "1 si tips > 0; 0 si no. En efectivo el 0 no es concluyente.", "Derivada", "Target clasificacion", "Es el target: no usar tips/total"),
    ("target_tip_observable", "Calidad", "1 si la propina es observable (tarjeta o app); 0 en efectivo taxi.", "Derivada", "Filtro", "No es target: usar para filtrar"),
]


def connect_readonly() -> duckdb.DuckDBPyConnection:
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"No existe {DB_PATH}. Ejecuta primero: python scripts/00_preparar_datos.py"
        )
    con = duckdb.connect(str(DB_PATH), read_only=True)
    con.execute("PRAGMA threads=8")
    return con


def run_audit_raw(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    """Audita el 100% de los Parquet crudos y cuantifica cada regla de limpieza."""
    y_glob = (RAW_DIR / f"yellow_tripdata_{YEAR}-*.parquet").as_posix()
    g_glob = (RAW_DIR / f"green_tripdata_{YEAR}-*.parquet").as_posix()
    h_glob = (RAW_DIR / f"fhvhv_tripdata_{YEAR}-*.parquet").as_posix()

    sql = f"""
    WITH raw_unified AS (
        SELECT 'Yellow' AS service,
               tpep_pickup_datetime AS pickup,
               tpep_dropoff_datetime AS dropoff,
               trip_distance AS miles,
               fare_amount AS fare,
               total_amount AS total
        FROM read_parquet('{y_glob}')
        UNION ALL
        SELECT 'Green' AS service,
               lpep_pickup_datetime AS pickup,
               lpep_dropoff_datetime AS dropoff,
               trip_distance AS miles,
               fare_amount AS fare,
               total_amount AS total
        FROM read_parquet('{g_glob}')
        UNION ALL
        SELECT 'HVFHV' AS service,
               pickup_datetime AS pickup,
               dropoff_datetime AS dropoff,
               trip_miles AS miles,
               base_passenger_fare AS fare,
               base_passenger_fare + COALESCE(tolls, 0) + COALESCE(sales_tax, 0)
                 + COALESCE(congestion_surcharge, 0) + COALESCE(airport_fee, 0)
                 + COALESCE(tips, 0) + COALESCE(cbd_congestion_fee, 0) + COALESCE(bcf, 0) AS total
        FROM read_parquet('{h_glob}')
    ),
    flagged AS (
        SELECT service,
               (pickup >= TIMESTAMP '{YEAR}-07-01' AND pickup < TIMESTAMP '{YEAR}-10-01') AS ok_fecha,
               (dropoff > pickup) AS ok_cronologia,
               (miles > 0 AND miles <= 100) AS ok_millas,
               (date_diff('second', pickup, dropoff) / 60.0 BETWEEN 1 AND 240) AS ok_duracion,
               (fare BETWEEN 0 AND 1000 AND total BETWEEN 0 AND 1000) AS ok_montos
        FROM raw_unified
    )
    SELECT service,
           COUNT(*) AS registros_crudos,
           SUM(CASE WHEN NOT ok_fecha THEN 1 ELSE 0 END) AS desc_fecha_fuera_q3,
           SUM(CASE WHEN ok_fecha AND NOT ok_cronologia THEN 1 ELSE 0 END) AS desc_dropoff_invalido,
           SUM(CASE WHEN ok_fecha AND ok_cronologia AND NOT ok_millas THEN 1 ELSE 0 END) AS desc_distancia_anomala,
           SUM(CASE WHEN ok_fecha AND ok_cronologia AND ok_millas AND NOT ok_duracion THEN 1 ELSE 0 END) AS desc_duracion_anomala,
           SUM(CASE WHEN ok_fecha AND ok_cronologia AND ok_millas AND ok_duracion AND NOT ok_montos THEN 1 ELSE 0 END) AS desc_montos_anomalos,
           SUM(CASE WHEN ok_fecha AND ok_cronologia AND ok_millas AND ok_duracion AND ok_montos THEN 1 ELSE 0 END) AS registros_limpios
    FROM flagged
    GROUP BY service
    ORDER BY registros_crudos DESC
    """
    df = con.sql(sql).df()
    tot = df.drop(columns=["service"]).sum()
    tot["service"] = "TOTAL"
    df = pd.concat([df, pd.DataFrame([tot])], ignore_index=True)
    df["registros_descartados"] = df["registros_crudos"] - df["registros_limpios"]
    df["pct_retenido"] = (df["registros_limpios"] / df["registros_crudos"] * 100).round(2)
    df.to_csv(OUT_TABLES / "01_bitacora_limpieza.csv", index=False)
    return df


def export_analytical_tables(con: duckdb.DuckDBPyConnection) -> None:
    """Genera las tablas de Unit Economics, pricing y geografia desde DuckDB."""

    queries = {
        "02_resumen_unit_economics.csv": """
            SELECT service,
                   COUNT(*) AS viajes,
                   ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_viajes,
                   ROUND(SUM(total) / 1e6, 2) AS ingresos_musd,
                   ROUND(100.0 * SUM(total) / SUM(SUM(total)) OVER (), 2) AS pct_ingresos,
                   ROUND(SUM(fare) / 1e6, 2) AS tarifa_base_musd,
                   ROUND(AVG(total), 2) AS ticket_promedio,
                   ROUND(MEDIAN(total), 2) AS ticket_mediano,
                   ROUND(AVG(miles), 2) AS millas_promedio,
                   ROUND(AVG(minutes), 2) AS minutos_promedio,
                   ROUND(60.0 * SUM(miles) / SUM(minutes), 2) AS velocidad_mph,
                   ROUND(SUM(total) / SUM(miles), 2) AS usd_por_milla,
                   ROUND(60.0 * SUM(total) / SUM(minutes), 2) AS ingreso_bruto_hora_ocupada,
                   ROUND(SUM(tips) / 1e6, 2) AS propinas_musd,
                   ROUND(100.0 * SUM(tips) / NULLIF(SUM(fare), 0), 2) AS propina_pct_fare,
                   ROUND(100.0 * SUM(CASE WHEN tips > 0 THEN 1 ELSE 0 END) / COUNT(*), 2) AS pct_viajes_con_propina,
                   ROUND(SUM(driver_pay) / 1e6, 2) AS pago_conductor_musd,
                   ROUND(60.0 * SUM(driver_pay) / SUM(minutes), 2) AS pago_conductor_hora_ocupada,
                   ROUND(100.0 * (SUM(fare) - SUM(driver_pay)) / NULLIF(SUM(fare), 0), 2) AS take_rate_pct_sobre_fare
            FROM trips
            GROUP BY service
            ORDER BY viajes DESC
        """,
        "03_uber_vs_lyft.csv": """
            SELECT license,
                   CASE license
                       WHEN 'HV0003' THEN 'Uber'
                       WHEN 'HV0005' THEN 'Lyft'
                       ELSE license
                   END AS plataforma,
                   COUNT(*) AS viajes,
                   ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS share_app_pct,
                   ROUND(SUM(total) / 1e6, 2) AS gasto_total_musd,
                   ROUND(SUM(fare) / 1e6, 2) AS tarifa_base_musd,
                   ROUND(SUM(driver_pay) / 1e6, 2) AS pago_conductor_musd,
                   ROUND(SUM(fare - driver_pay) / 1e6, 2) AS margen_bruto_plataforma_musd,
                   ROUND(100.0 * SUM(fare - driver_pay) / SUM(fare), 2) AS take_rate_fare_pct,
                   ROUND(AVG(total), 2) AS ticket_promedio,
                   ROUND(AVG(fare), 2) AS fare_promedio,
                   ROUND(AVG(driver_pay), 2) AS pago_conductor_promedio,
                   ROUND(AVG(fare - driver_pay), 2) AS margen_plataforma_por_viaje,
                   ROUND(SUM(total) / SUM(miles), 2) AS usd_por_milla,
                   ROUND(60.0 * SUM(driver_pay) / SUM(minutes), 2) AS pago_conductor_usd_hora,
                   ROUND(100.0 * SUM(tips) / SUM(fare), 2) AS propina_pct_fare,
                   ROUND(100.0 * SUM(CASE WHEN shared_match = 'Y' THEN 1 ELSE 0 END) / COUNT(*), 2) AS pct_shared_match
            FROM trips
            WHERE service = 'HVFHV'
            GROUP BY license
            ORDER BY viajes DESC
        """,
        "04_evolucion_mensual.csv": """
            SELECT CAST(month AS VARCHAR) AS mes,
                   service,
                   COUNT(*) AS viajes,
                   ROUND(SUM(total) / 1e6, 2) AS ingresos_musd,
                   ROUND(AVG(total), 2) AS ticket_promedio,
                   ROUND(SUM(total) / SUM(miles), 2) AS usd_por_milla,
                   ROUND(60.0 * SUM(miles) / SUM(minutes), 2) AS velocidad_mph,
                   ROUND(SUM(cbd) / 1e6, 2) AS cbd_musd
            FROM trips
            GROUP BY month, service
            ORDER BY month, viajes DESC
        """,
        "05_dinamica_horaria.csv": """
            SELECT hour,
                   service,
                   COUNT(*) AS viajes,
                   ROUND(AVG(total), 2) AS ticket_promedio,
                   ROUND(60.0 * SUM(miles) / SUM(minutes), 2) AS velocidad_mph,
                   ROUND(60.0 * SUM(total) / SUM(minutes), 2) AS ingreso_bruto_usd_hora,
                   ROUND(60.0 * SUM(driver_pay) / SUM(minutes), 2) AS driver_pay_usd_hora,
                   ROUND(100.0 * SUM(fare - driver_pay) / NULLIF(SUM(fare), 0), 2) AS take_rate_pct
            FROM trips
            GROUP BY hour, service
            ORDER BY hour, service
        """,
        "06_geografia_boroughs.csv": """
            SELECT COALESCE(z.Borough, 'Desconocido') AS borough,
                   t.service,
                   COUNT(*) AS viajes,
                   ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY t.service), 2) AS pct_dentro_servicio,
                   ROUND(SUM(t.total) / 1e6, 2) AS ingresos_musd,
                   ROUND(AVG(t.total), 2) AS ticket_promedio,
                   ROUND(SUM(t.total) / SUM(t.miles), 2) AS usd_por_milla
            FROM trips t
            LEFT JOIN zones z ON t.pu = z."LocationID"
            GROUP BY 1, 2
            ORDER BY t.service, viajes DESC
        """,
        "07_aeropuertos_economica.csv": """
            SELECT CASE
                       WHEN z.Zone IN ('JFK Airport', 'LaGuardia Airport', 'Newark Airport') THEN z.Zone
                       ELSE 'No Aeropuerto (Urbano)'
                   END AS segmento,
                   t.service,
                   COUNT(*) AS viajes,
                   ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY t.service), 2) AS pct_viajes_servicio,
                   ROUND(SUM(t.total) / 1e6, 2) AS ingresos_musd,
                   ROUND(100.0 * SUM(t.total) / SUM(SUM(t.total)) OVER (PARTITION BY t.service), 2) AS pct_ingresos_servicio,
                   ROUND(AVG(t.total), 2) AS ticket_promedio,
                   ROUND(AVG(t.miles), 2) AS millas_promedio,
                   ROUND(SUM(t.total) / SUM(t.miles), 2) AS usd_por_milla,
                   ROUND(60.0 * SUM(t.driver_pay) / SUM(t.minutes), 2) AS driver_pay_usd_hora
            FROM trips t
            LEFT JOIN zones z ON t.pu = z."LocationID"
            GROUP BY 1, 2
            ORDER BY 1, 3 DESC
        """,
        "08_curva_distancia.csv": """
            SELECT CASE
                       WHEN miles < 1 THEN '1. <1 mi'
                       WHEN miles < 2 THEN '2. 1-2 mi'
                       WHEN miles < 5 THEN '3. 2-5 mi'
                       WHEN miles < 10 THEN '4. 5-10 mi'
                       WHEN miles < 20 THEN '5. 10-20 mi'
                       ELSE '6. 20+ mi'
                   END AS rango_distancia,
                   service,
                   COUNT(*) AS viajes,
                   ROUND(AVG(total), 2) AS ticket_promedio,
                   ROUND(SUM(total) / SUM(miles), 2) AS usd_por_milla,
                   ROUND(SUM(driver_pay) / SUM(miles), 2) AS driver_pay_por_milla,
                   ROUND(100.0 * SUM(fare - driver_pay) / NULLIF(SUM(fare), 0), 2) AS take_rate_pct
            FROM trips
            GROUP BY 1, 2
            ORDER BY 1, 2
        """,
        "09_propinas_comparables.csv": """
            SELECT CASE
                       WHEN service IN ('Yellow', 'Green') AND payment = '1' THEN service || ' (Tarjeta)'
                       WHEN service IN ('Yellow', 'Green') AND payment = '2' THEN service || ' (Efectivo)'
                       WHEN service IN ('Yellow', 'Green') THEN service || ' (Otro)'
                       ELSE 'HVFHV (App)'
                   END AS segmento_pago,
                   COUNT(*) AS viajes,
                   ROUND(AVG(fare), 2) AS fare_promedio,
                   ROUND(AVG(tips), 2) AS propina_promedio,
                   ROUND(100.0 * SUM(tips) / NULLIF(SUM(fare), 0), 2) AS propina_pct_fare,
                   ROUND(100.0 * SUM(CASE WHEN tips > 0 THEN 1 ELSE 0 END) / COUNT(*), 2) AS pct_con_propina
            FROM trips
            GROUP BY 1
            ORDER BY viajes DESC
        """,
        "10_top_zonas_ingresos.csv": """
            SELECT t.pu AS location_id,
                   COALESCE(z.Zone, 'Desconocida') AS zona,
                   COALESCE(z.Borough, 'Desconocido') AS borough,
                   COUNT(*) AS viajes,
                   ROUND(SUM(t.total) / 1e6, 2) AS ingresos_musd,
                   ROUND(AVG(t.total), 2) AS ticket_promedio,
                   ROUND(SUM(t.total) / SUM(t.miles), 2) AS usd_por_milla
            FROM trips t
            LEFT JOIN zones z ON t.pu = z."LocationID"
            GROUP BY 1, 2, 3
            ORDER BY ingresos_musd DESC
            LIMIT 15
        """,
        "11_serie_diaria_servicios.csv": """
            SELECT CAST(trip_date AS VARCHAR) AS fecha,
                   service,
                   COUNT(*) AS viajes,
                   ROUND(SUM(total) / 1e6, 2) AS ingresos_musd,
                   ROUND(AVG(total), 2) AS ticket_promedio
            FROM trips
            GROUP BY 1, 2
            ORDER BY 1, 2
        """,
    }

    for fname, sql in queries.items():
        print(f"Generando {fname}...")
        df = con.sql(sql).df()
        df.to_csv(OUT_TABLES / fname, index=False)


def export_correlations(con: duckdb.DuckDBPyConnection) -> tuple[pd.DataFrame, int]:
    """Matriz de correlacion sobre una muestra reproducible de HVFHV."""
    df_sample = con.sql("""
        WITH base AS (
            SELECT miles, minutes, fare, tips, total, driver_pay,
                   speed_mph, usd_per_mile, tip_pct, take_rate
            FROM t_final
            WHERE service = 'HVFHV'
              AND fare > 0
              AND tip_pct IS NOT NULL
              AND take_rate IS NOT NULL
        )
        SELECT * FROM base
        USING SAMPLE reservoir(150000 ROWS) REPEATABLE (42)
    """).df()
    df_sample = df_sample.replace([np.inf, -np.inf], np.nan).dropna()
    cols = [
        "miles", "minutes", "fare", "tips", "total", "driver_pay",
        "speed_mph", "usd_per_mile", "tip_pct", "take_rate",
    ]
    corr = df_sample[cols].corr().round(3)
    corr.to_csv(OUT_TABLES / "12_correlaciones_hvfhv.csv")
    return corr, len(df_sample)


def export_pca(con: duckdb.DuckDBPyConnection) -> dict:
    """PCA sobre variables operativas y financieras de HVFHV.

    Estandariza las variables (media 0, desviacion 1), calcula todos los
    componentes y conserva los necesarios para explicar >= 85% de la varianza.
    """
    df = con.sql("""
        WITH base AS (
            SELECT miles, minutes, speed_mph, fare, driver_pay, total,
                   usd_per_mile, tip_pct, take_rate
            FROM t_final
            WHERE service = 'HVFHV'
              AND miles >= 0.1
              AND minutes >= 1
              AND driver_pay IS NOT NULL
              AND usd_per_mile BETWEEN 0 AND 100
              AND tip_pct BETWEEN 0 AND 1
              AND take_rate BETWEEN -0.1 AND 0.6
        )
        SELECT * FROM base
        USING SAMPLE reservoir(150000 ROWS) REPEATABLE (42)
    """).df()
    df = df.replace([np.inf, -np.inf], np.nan).dropna(subset=PCA_FEATURES)
    X = df[PCA_FEATURES].to_numpy(dtype=float)

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    pca = PCA(n_components=len(PCA_FEATURES), random_state=RANDOM_STATE)
    scores = pca.fit_transform(X_scaled)

    eigenvalues = pca.explained_variance_
    var_pct = pca.explained_variance_ratio_ * 100
    cum_pct = np.cumsum(var_pct)
    k_85 = int(np.argmax(cum_pct >= 85.0) + 1)
    k_kaiser = int((eigenvalues > 1.0).sum())
    k = k_85

    var_df = pd.DataFrame({
        "componente": [f"PC{i}" for i in range(1, len(eigenvalues) + 1)],
        "autovalor": np.round(eigenvalues, 4),
        "var_explicada_pct": np.round(var_pct, 2),
        "var_acumulada_pct": np.round(cum_pct, 2),
        "criterio_kaiser": ["Si" if ev > 1 else "No" for ev in eigenvalues],
        "retenido_85pct": ["Si" if i <= k else "No" for i in range(1, len(eigenvalues) + 1)],
    })
    var_df.to_csv(OUT_TABLES / "13_pca_varianza.csv", index=False)

    loadings_all = pca.components_.T * np.sqrt(eigenvalues)
    loadings = pd.DataFrame(
        loadings_all,
        index=PCA_FEATURES,
        columns=[f"PC{i}" for i in range(1, len(eigenvalues) + 1)],
    ).round(3)
    loadings.index.name = "variable"
    loadings["comunalidad_k"] = np.round((loadings_all[:, :k] ** 2).sum(axis=1), 3)
    loadings.reset_index().to_csv(OUT_TABLES / "14_pca_cargas.csv", index=False)

    rng = np.random.default_rng(RANDOM_STATE)
    sample_idx = rng.choice(len(scores), size=min(5000, len(scores)), replace=False)
    scores_df = pd.DataFrame(
        {f"PC{i}": scores[sample_idx, i - 1] for i in range(1, k + 1)}
    )
    for col in ["total", "usd_per_mile", "tip_pct", "take_rate", "miles"]:
        scores_df[col] = df[col].to_numpy()[sample_idx]
    scores_df.round(4).to_csv(OUT_TABLES / "15_pca_scores.csv", index=False)

    meta = {
        "n_muestra": int(len(df)),
        "variables": PCA_FEATURES,
        "componentes_85pct": k_85,
        "componentes_kaiser": k_kaiser,
        "componentes_retenidos": k,
        "varianza_acumulada_retenida_pct": round(float(cum_pct[k - 1]), 2),
        "varianza_pc1_pct": round(float(var_pct[0]), 2),
        "varianza_pc2_pct": round(float(var_pct[1]), 2),
        "varianza_pc3_pct": round(float(var_pct[2]), 2),
        "varianza_pc4_pct": round(float(var_pct[3]), 2) if len(var_pct) > 3 else None,
        "metodo": "Estandarizacion z-score + PCA (sklearn), muestra reservoir reproducible",
        "random_state": RANDOM_STATE,
    }
    (OUT_TABLES / "13_pca_resumen.json").write_text(
        json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return meta


def export_t_final_metadata(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    """Documenta esquema, targets y calidad de la T final."""
    describe = con.sql("DESCRIBE t_final").df()
    docs = pd.DataFrame(
        T_FINAL_DOCS,
        columns=["column_name", "grupo", "descripcion", "origen", "rol_modelado", "riesgo_fuga"],
    )
    dictionary = describe.merge(docs, on="column_name", how="left")
    dictionary = dictionary.rename(columns={"column_type": "tipo"})
    dictionary["grupo"] = dictionary["grupo"].fillna("Sin documentar")
    dictionary["descripcion"] = dictionary["descripcion"].fillna("")
    dictionary["origen"] = dictionary["origen"].fillna("")
    dictionary["rol_modelado"] = dictionary["rol_modelado"].fillna("")
    dictionary["riesgo_fuga"] = dictionary["riesgo_fuga"].fillna("")
    cols = ["column_name", "tipo", "grupo", "descripcion", "origen", "rol_modelado", "riesgo_fuga"]
    dictionary[cols].to_csv(OUT_TABLES / "17_diccionario_t_final.csv", index=False)

    stats = con.sql("""
        SELECT COUNT(*) AS filas,
               COUNT(DISTINCT service) AS servicios,
               MIN(pickup) AS fecha_min,
               MAX(pickup) AS fecha_max,
               SUM(CASE WHEN service = 'HVFHV' THEN 1 ELSE 0 END) AS viajes_hvfhv,
               SUM(CASE WHEN service = 'Yellow' THEN 1 ELSE 0 END) AS viajes_yellow,
               SUM(CASE WHEN service = 'Green' THEN 1 ELSE 0 END) AS viajes_green,
               SUM(CASE WHEN target_tip = 1 THEN 1 ELSE 0 END) AS viajes_con_propina,
               SUM(CASE WHEN target_tip_observable = 1 THEN 1 ELSE 0 END) AS viajes_tip_observable,
               SUM(CASE WHEN is_airport_pu = 1 THEN 1 ELSE 0 END) AS viajes_aeropuerto,
               SUM(CASE WHEN borough_pu = 'Manhattan' THEN 1 ELSE 0 END) AS viajes_manhattan
        FROM t_final
    """).df().iloc[0]
    total = int(stats["filas"])
    summary_rows = [
        ("filas_totales", f"{total:,}"),
        ("columnas", str(len(dictionary))),
        ("servicios", str(int(stats["servicios"]))),
        ("fecha_min", str(stats["fecha_min"])),
        ("fecha_max", str(stats["fecha_max"])),
        ("viajes_hvfhv", f"{int(stats['viajes_hvfhv']):,}"),
        ("pct_hvfhv", f"{100 * stats['viajes_hvfhv'] / total:.2f}%"),
        ("viajes_yellow", f"{int(stats['viajes_yellow']):,}"),
        ("pct_yellow", f"{100 * stats['viajes_yellow'] / total:.2f}%"),
        ("viajes_green", f"{int(stats['viajes_green']):,}"),
        ("pct_green", f"{100 * stats['viajes_green'] / total:.2f}%"),
        ("viajes_con_propina", f"{int(stats['viajes_con_propina']):,}"),
        ("pct_con_propina", f"{100 * stats['viajes_con_propina'] / total:.2f}%"),
        ("viajes_tip_observable", f"{int(stats['viajes_tip_observable']):,}"),
        ("pct_tip_observable", f"{100 * stats['viajes_tip_observable'] / total:.2f}%"),
        ("viajes_aeropuerto", f"{int(stats['viajes_aeropuerto']):,}"),
        ("pct_aeropuerto", f"{100 * stats['viajes_aeropuerto'] / total:.2f}%"),
        ("viajes_manhattan", f"{int(stats['viajes_manhattan']):,}"),
        ("pct_manhattan", f"{100 * stats['viajes_manhattan'] / total:.2f}%"),
        ("target_total", "total (regresion)"),
        ("target_tip", "target_tip: 1 si tips > 0 (clasificacion)"),
        ("filtro_propinas", "target_tip_observable = 1 para evitar sesgo de efectivo"),
    ]
    summary = pd.DataFrame(summary_rows, columns=["metrica", "valor"])
    summary.to_csv(OUT_TABLES / "16_resumen_t_final.csv", index=False)

    quality = con.sql("SUMMARIZE t_final").df()
    quality = quality.merge(
        dictionary[["column_name", "grupo", "descripcion"]],
        left_on="column_name",
        right_on="column_name",
        how="left",
    )
    quality.to_csv(OUT_TABLES / "18_calidad_t_final.csv", index=False)

    _write_data_dictionary_markdown(dictionary, summary)
    return dictionary


def _write_data_dictionary_markdown(dictionary: pd.DataFrame, summary: pd.DataFrame) -> None:
    lines = [
        "# Diccionario de datos — T final",
        "",
        "**Proyecto:** Estrategia Competitiva, Unit Economics y Pricing en Movilidad NYC (Q3 2026).",
        "",
        "**Fuente:** NYC Taxi & Limousine Commission (TLC Trip Record Data), archivos Parquet de "
        "Yellow, Green y HVFHV para julio–septiembre de 2026, más `taxi_zone_lookup.csv`.",
        "",
        "**Granularidad:** un viaje por fila. **Filas:** "
        f"{summary.loc[summary['metrica'] == 'filas_totales', 'valor'].iloc[0]}. "
        "**Columnas:** "
        f"{summary.loc[summary['metrica'] == 'columnas', 'valor'].iloc[0]}.",
        "",
        "## Targets y reglas de uso",
        "",
        "- `total`: target de regresión (gasto total del pasajero). No usar `fare`, `tips`, "
        "`tolls`, `tax`, `cong`, `airport`, `cbd`, `bcf`, `driver_pay`, `usd_per_mile`, "
        "`tip_pct` ni `take_rate` como features para predecirlo: son componentes o derivados del target.",
        "- `target_tip`: target de clasificación (1 si `tips > 0`). Para evitar el sesgo de "
        "propinas en efectivo no registradas, entrenar solo con `target_tip_observable = 1` "
        "(pagos con tarjeta en taxis y todos los viajes de apps).",
        "- `target_tip_observable`: bandera de calidad, no un target. Identifica si la propina "
        "es observable en la fuente.",
        "- `take_rate`: solo existe para HVFHV, porque TLC publica `driver_pay` únicamente para apps.",
        "",
        "## Diccionario",
        "",
        "| Columna | Tipo | Grupo | Descripción | Origen | Rol | Riesgo de fuga |",
        "|---|---|---|---|---|---|---|",
    ]
    for _, row in dictionary.iterrows():
        lines.append(
            f"| `{row['column_name']}` | {row['tipo']} | {row['grupo']} | "
            f"{row['descripcion']} | {row['origen']} | {row['rol_modelado']} | {row['riesgo_fuga']} |"
        )
    lines += [
        "",
        "## Calidad",
        "",
        "El perfil de calidad completo (nulos, mínimos, máximos, cuartiles y cardinalidad) "
        "se genera en `outputs/tables/18_calidad_t_final.csv` con `SUMMARIZE` de DuckDB.",
        "",
    ]
    (DOCS_DIR / "diccionario_datos.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    print("Conectando a DuckDB...")
    con = connect_readonly()

    audit_df = run_audit_raw(con)
    print("\n--- BITACORA DE LIMPIEZA ---")
    print(audit_df.to_string(index=False))

    export_analytical_tables(con)
    corr_df, n_corr = export_correlations(con)
    print(f"\n--- MATRIZ DE CORRELACION HVFHV (n={n_corr:,}) ---")
    print(corr_df.to_string())

    pca_meta = export_pca(con)
    print("\n--- PCA ---")
    print(json.dumps(pca_meta, indent=2, ensure_ascii=False))

    dictionary = export_t_final_metadata(con)
    print(f"\n--- T FINAL ---")
    print(f"Columnas documentadas: {len(dictionary)}")
    print((OUT_TABLES / "16_resumen_t_final.csv").read_text(encoding="utf-8"))

    con.close()
    print(f"\nTablas exportadas en: {OUT_TABLES}")
    print(f"Diccionario Markdown: {DOCS_DIR / 'diccionario_datos.md'}")


if __name__ == "__main__":
    main()
