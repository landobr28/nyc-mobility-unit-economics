"""
Orquestador del proyecto NYC Mobility (Q3 2026)
===============================================
Ejecuta el pipeline completo en el orden correcto:

    00 preparar datos -> 01 auditoria/EDA/PCA -> 02 graficas
    -> 03 dashboard -> 04 reporte Word -> 05 PDF -> 06 notebook -> 07 validacion

Ejemplos:
    python run_pipeline.py
    python run_pipeline.py --skip-download
    python run_pipeline.py --skip-download --skip-build --skip-notebook
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

PROYECTO_DIR = Path(__file__).resolve().parent
SCRIPTS_DIR = PROYECTO_DIR / "scripts"


def log(msg: str) -> None:
    print(f"\n{'=' * 78}\n{msg}\n{'=' * 78}", flush=True)


def run_step(name: str, args: list[str], env: dict[str, str] | None = None) -> None:
    log(name)
    start = time.perf_counter()
    result = subprocess.run([sys.executable, *args], cwd=PROYECTO_DIR, env=env)
    if result.returncode != 0:
        raise SystemExit(f"Fallo en: {name} (codigo {result.returncode})")
    print(f"OK: {name} ({time.perf_counter() - start:.1f}s)")


def execute_notebook(env: dict[str, str]) -> None:
    log("PASO 06 - Ejecutando notebook narrativo (puede tardar 2-4 minutos)")
    import nbformat
    from nbclient import NotebookClient

    # El kernel hereda el entorno del proceso: propaga el directorio de datos
    # alternativo para que el notebook use la misma base que el pipeline.
    os.environ["TLC_DATA_DIR"] = env["TLC_DATA_DIR"]

    notebook_path = PROYECTO_DIR / "notebooks" / "01_analisis_nyc_mobility.ipynb"
    nb = nbformat.read(notebook_path, as_version=4)
    client = NotebookClient(
        nb,
        timeout=900,
        kernel_name="python3",
        resources={"metadata": {"path": str(PROYECTO_DIR)}},
        allow_errors=False,
    )
    client.execute()
    nbformat.write(nb, notebook_path)
    print(f"OK: notebook ejecutado y guardado en {notebook_path}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Pipeline reproducible NYC Mobility.")
    parser.add_argument("--skip-download", action="store_true", help="Usa los Parquet ya descargados")
    parser.add_argument("--skip-build", action="store_true", help="No reconstruye la base DuckDB")
    parser.add_argument("--force-build", action="store_true", help="Reconstruye la base aunque exista")
    parser.add_argument("--skip-notebook", action="store_true", help="No re-ejecuta el notebook")
    parser.add_argument("--skip-pdf", action="store_true", help="No intenta convertir el DOCX a PDF")
    parser.add_argument("--export-t-final", action="store_true", help="Exporta la T final completa a Parquet")
    parser.add_argument("--data-dir", type=Path, default=None, help="Directorio de datos alternativo")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    env = os.environ.copy()
    data_dir = args.data_dir.resolve() if args.data_dir else PROYECTO_DIR / "data"
    env["TLC_DATA_DIR"] = str(data_dir)
    db_path = data_dir / "tlc.duckdb"

    t0 = time.perf_counter()

    if not args.skip_build:
        cmd = [str(SCRIPTS_DIR / "00_preparar_datos.py"), "--data-dir", str(data_dir)]
        if args.skip_download:
            cmd.append("--skip-download")
        if args.force_build:
            cmd.append("--force")
        if args.export_t_final:
            cmd.append("--export-t-final")
        run_step("PASO 00 - Descarga y construccion de la base DuckDB", cmd, env)
    else:
        if not db_path.exists():
            raise SystemExit(
                f"--skip-build requiere que exista {db_path}. "
                "Ejecuta sin --skip-build o construye la base con 00_preparar_datos.py."
            )
        log(f"PASO 00 - Omitido. Base existente: {db_path}")

    run_step("PASO 01 - Auditoria, tablas, correlacion, PCA y T final",
             [str(SCRIPTS_DIR / "01_auditoria_y_kpis.py")], env)
    run_step("PASO 02 - Graficas ejecutivas 300 DPI",
             [str(SCRIPTS_DIR / "02_generar_graficas.py")], env)
    run_step("PASO 03 - Dashboard HTML autocontenido",
             [str(SCRIPTS_DIR / "03_dashboard_interactivo.py")], env)
    run_step("PASO 04 - Reporte ejecutivo Word",
             [str(SCRIPTS_DIR / "04_generar_reporte_word.py")], env)

    if args.skip_pdf:
        log("PASO 05 - PDF omitido (--skip-pdf)")
    else:
        run_step("PASO 05 - PDF ejecutivo (Microsoft Word)",
                 [str(SCRIPTS_DIR / "06_generar_pdf.py")], env)

    if args.skip_notebook:
        log("PASO 06 - Notebook omitido (--skip-notebook)")
    else:
        execute_notebook(env)

    run_step("PASO 07 - Validacion de resultados",
             [str(SCRIPTS_DIR / "05_validar_resultados.py")], env)

    log(f"PIPELINE COMPLETO en {time.perf_counter() - t0:.1f}s")
    print("Entregables:")
    print("  reports/Proyecto_Modulo1_Unit_Economics_Movilidad_NYC.docx")
    print("  reports/Proyecto_Modulo1_Unit_Economics_Movilidad_NYC.pdf")
    print("  dashboard/dashboard_ejecutivo_nyc.html")
    print("  notebooks/01_analisis_nyc_mobility.ipynb")


if __name__ == "__main__":
    main()
