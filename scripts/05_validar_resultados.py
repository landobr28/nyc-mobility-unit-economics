"""
Validacion automatica de entregables y cifras clave
===================================================
Comprueba que el pipeline produjo las tablas, figuras, reportes y la T final,
y que los totales publicados coinciden con los artefactos generados.

Uso:
    python scripts/05_validar_resultados.py
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pandas as pd


PROYECTO_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = Path(os.environ.get("TLC_DATA_DIR", PROYECTO_DIR / "data"))
TABLES_DIR = PROYECTO_DIR / "outputs" / "tables"
CHARTS_DIR = PROYECTO_DIR / "outputs" / "charts"
REPORTS_DIR = PROYECTO_DIR / "reports"
DASHBOARD_DIR = PROYECTO_DIR / "dashboard"
NOTEBOOK = PROYECTO_DIR / "notebooks" / "01_analisis_nyc_mobility.ipynb"

EXPECTED_TABLES = [
    "01_bitacora_limpieza.csv",
    "02_resumen_unit_economics.csv",
    "03_uber_vs_lyft.csv",
    "04_evolucion_mensual.csv",
    "05_dinamica_horaria.csv",
    "06_geografia_boroughs.csv",
    "07_aeropuertos_economica.csv",
    "08_curva_distancia.csv",
    "09_propinas_comparables.csv",
    "10_top_zonas_ingresos.csv",
    "11_serie_diaria_servicios.csv",
    "12_correlaciones_hvfhv.csv",
    "13_pca_varianza.csv",
    "13_pca_resumen.json",
    "14_pca_cargas.csv",
    "15_pca_scores.csv",
    "16_resumen_t_final.csv",
    "17_diccionario_t_final.csv",
    "18_calidad_t_final.csv",
]

EXPECTED_CHARTS = [
    "01_participacion_y_unit_economics.png",
    "02_curva_distancia_y_take_rate.png",
    "03_dinamica_horaria_rentabilidad.png",
    "04_geografia_boroughs_y_top_zonas.png",
    "05_aeropuertos_y_propinas.png",
    "06_matriz_correlacion_hvfhv.png",
    "07_pca_varianza_y_cargas.png",
    "08_pca_biplot.png",
]


def fail(errors: list[str], message: str) -> None:
    errors.append(message)
    print(f"  FALLA: {message}")


def main() -> int:
    errors: list[str] = []
    print("Validando estructura de entregables...")

    for name in EXPECTED_TABLES:
        path = TABLES_DIR / name
        if not path.exists() or path.stat().st_size == 0:
            fail(errors, f"tabla ausente o vacia: {name}")

    for name in EXPECTED_CHARTS:
        path = CHARTS_DIR / name
        if not path.exists() or path.stat().st_size < 30_000:
            fail(errors, f"figura ausente o demasiado pequena: {name}")

    docs = [
        REPORTS_DIR / "Proyecto_Modulo1_Unit_Economics_Movilidad_NYC.docx",
        REPORTS_DIR / "Proyecto_Modulo1_Unit_Economics_Movilidad_NYC.pdf",
        DASHBOARD_DIR / "dashboard_ejecutivo_nyc.html",
        NOTEBOOK,
        PROYECTO_DIR / "docs" / "diccionario_datos.md",
    ]
    for path in docs:
        if not path.exists() or path.stat().st_size < 1_000:
            fail(errors, f"entregable ausente o vacio: {path.relative_to(PROYECTO_DIR)}")

    if errors:
        print(f"\nVALIDACION FALLIDA: {len(errors)} problema(s).")
        return 1

    print("Validando cifras clave...")
    bit = pd.read_csv(TABLES_DIR / "01_bitacora_limpieza.csv")
    total = bit[bit["service"] == "TOTAL"].iloc[0]
    if int(total["registros_crudos"]) != 73_273_894:
        fail(errors, f"registros crudos inesperados: {int(total['registros_crudos']):,}")
    if int(total["registros_limpios"]) != 72_641_491:
        fail(errors, f"registros limpios inesperados: {int(total['registros_limpios']):,}")
    if abs(float(total["pct_retenido"]) - 99.14) > 0.01:
        fail(errors, f"retencion inesperada: {total['pct_retenido']}")

    res = pd.read_csv(TABLES_DIR / "02_resumen_unit_economics.csv")
    if int(res["viajes"].sum()) != 72_641_491:
        fail(errors, f"suma de viajes inesperada: {int(res['viajes'].sum()):,}")
    if not 2473.0 <= float(res["ingresos_musd"].sum()) <= 2475.0:
        fail(errors, f"ingresos totales fuera de rango: {res['ingresos_musd'].sum():.2f}")

    corr = pd.read_csv(TABLES_DIR / "12_correlaciones_hvfhv.csv", index_col=0)
    if corr.shape != (10, 10):
        fail(errors, f"matriz de correlacion con forma inesperada: {corr.shape}")

    pca_meta = json.loads((TABLES_DIR / "13_pca_resumen.json").read_text(encoding="utf-8"))
    if int(pca_meta["componentes_retenidos"]) != 4:
        fail(errors, f"componentes PCA inesperados: {pca_meta['componentes_retenidos']}")
    if abs(float(pca_meta["varianza_acumulada_retenida_pct"]) - 94.1) > 0.05:
        fail(errors, f"varianza PCA inesperada: {pca_meta['varianza_acumulada_retenida_pct']}")

    tf = pd.read_csv(TABLES_DIR / "16_resumen_t_final.csv").set_index("metrica")["valor"]
    if tf["filas_totales"] != "72,641,491":
        fail(errors, f"filas de T final inesperadas: {tf['filas_totales']}")
    if tf["columnas"] != "36":
        fail(errors, f"columnas de T final inesperadas: {tf['columnas']}")

    dic = pd.read_csv(TABLES_DIR / "17_diccionario_t_final.csv")
    if len(dic) != 36:
        fail(errors, f"diccionario con {len(dic)} columnas, se esperaban 36")
    if dic["descripcion"].isna().any():
        fail(errors, "hay columnas sin descripcion en el diccionario")

    db_path = DATA_DIR / "tlc.duckdb"
    if db_path.exists():
        try:
            import duckdb

            con = duckdb.connect(str(db_path), read_only=True)
            n = int(con.execute("SELECT COUNT(*) FROM t_final").fetchone()[0])
            con.close()
            if n != 72_641_491:
                fail(errors, f"conteo de t_final inesperado: {n:,}")
        except Exception as exc:  # noqa: BLE001
            fail(errors, f"no se pudo validar DuckDB: {exc}")
    else:
        print(f"  Aviso: no existe {db_path}; se omite la validacion de DuckDB.")

    if errors:
        print(f"\nVALIDACION FALLIDA: {len(errors)} problema(s).")
        for error in errors:
            print(f"  - {error}")
        return 1

    print("\nVALIDACION OK")
    print(f"  Tablas: {len(EXPECTED_TABLES)}")
    print(f"  Figuras: {len(EXPECTED_CHARTS)}")
    print(f"  T final: {tf['filas_totales']} viajes, {tf['columnas']} columnas")
    print(f"  PCA: {pca_meta['componentes_retenidos']} componentes, "
          f"{pca_meta['varianza_acumulada_retenida_pct']}% varianza")
    print(f"  Ingresos: ${res['ingresos_musd'].sum():,.2f}M")
    return 0


if __name__ == "__main__":
    sys.exit(main())
