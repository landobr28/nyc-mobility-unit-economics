"""
Preparacion reproducible de datos - Movilidad NYC (TLC)
=======================================================
Descarga los archivos publicos de la NYC Taxi & Limousine Commission,
construye la base DuckDB y materializa la vista analitica `t_final`.

Uso:
    python scripts/00_preparar_datos.py
    python scripts/00_preparar_datos.py --skip-download
    python scripts/00_preparar_datos.py --force --export-t-final

Los datos crudos se guardan en `data/raw/`, la base en `data/tlc.duckdb`
y la T final opcional en `data/processed/t_final.parquet`.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import duckdb


PROYECTO_DIR = Path(__file__).resolve().parents[1]
DEFAULT_DATA_DIR = Path(os.environ.get("TLC_DATA_DIR", PROYECTO_DIR / "data"))
BASE_URL = "https://d37ci6vzurychx.cloudfront.net"
TRIP_URL = BASE_URL + "/trip-data"
ZONES_URL = BASE_URL + "/misc/taxi_zone_lookup.csv"
SERVICES = ("yellow", "green", "fhvhv")
AIRPORT_ZONES = ("JFK Airport", "LaGuardia Airport", "Newark Airport")


def log(msg: str) -> None:
    print(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}", flush=True)


def expected_files(raw_dir: Path, year: int, months: list[str]) -> dict[str, Path]:
    files = {}
    for service in SERVICES:
        for month in months:
            name = f"{service}_tripdata_{year}-{month}.parquet"
            files[name] = raw_dir / name
    files["taxi_zone_lookup.csv"] = raw_dir / "taxi_zone_lookup.csv"
    return files


def download_file(url: str, destination: Path, retries: int = 3) -> None:
    """Descarga un archivo con reintentos y valida que no quede vacio."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists() and destination.stat().st_size > 1_000:
        log(f"  ya existe: {destination.name} ({destination.stat().st_size / 1e6:.1f} MB)")
        return

    for attempt in range(1, retries + 1):
        try:
            log(f"  descargando {url} (intento {attempt}/{retries})")
            request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(request, timeout=120) as response:
                total = int(response.headers.get("Content-Length", 0))
                tmp = destination.with_suffix(destination.suffix + ".part")
                downloaded = 0
                with tmp.open("wb") as handle:
                    while True:
                        chunk = response.read(1024 * 1024 * 8)
                        if not chunk:
                            break
                        handle.write(chunk)
                        downloaded += len(chunk)
                        if total:
                            pct = 100 * downloaded / total
                            print(f"\r    {pct:5.1f}% ({downloaded / 1e6:,.0f} MB)", end="", flush=True)
                print()
                if downloaded < 1_000:
                    raise RuntimeError("archivo descargado demasiado pequeno")
                tmp.replace(destination)
                return
        except Exception as exc:  # noqa: BLE001 - se reintenta y se reporta
            log(f"  error: {exc}")
            if attempt == retries:
                raise RuntimeError(
                    f"No se pudo descargar {url}. Descarga el archivo manualmente en {destination}."
                ) from exc
            time.sleep(3 * attempt)


def download_raw(data_dir: Path, year: int, months: list[str]) -> None:
    raw_dir = data_dir / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    log("Descargando datos oficiales de NYC TLC...")
    for service in SERVICES:
        for month in months:
            name = f"{service}_tripdata_{year}-{month}.parquet"
            download_file(f"{TRIP_URL}/{name}", raw_dir / name)
    download_file(ZONES_URL, raw_dir / "taxi_zone_lookup.csv")


def build_database(
    data_dir: Path,
    year: int,
    months: list[str],
    force: bool = False,
    threads: int = 8,
    memory_limit: str = "8GB",
) -> Path:
    """Construye `trips` y la vista `t_final` en DuckDB a partir de los Parquet."""
    raw_dir = data_dir / "raw"
    db_path = data_dir / "tlc.duckdb"
    data_dir.mkdir(parents=True, exist_ok=True)

    files = expected_files(raw_dir, year, months)
    missing = [str(path) for path in files.values() if not path.exists()]
    if missing:
        raise FileNotFoundError(
            "Faltan archivos crudos:\n  " + "\n  ".join(missing)
            + "\nEjecuta sin --skip-download o descargalos desde https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page"
        )

    if db_path.exists() and not force:
        log(f"La base ya existe: {db_path} ({db_path.stat().st_size / 1e9:.1f} GB). Usa --force para reconstruirla.")
        return db_path

    log(f"Construyendo base DuckDB en {db_path} ...")
    con = duckdb.connect(str(db_path))
    con.execute(f"PRAGMA threads={threads}")
    con.execute(f"PRAGMA memory_limit='{memory_limit}'")
    tmp_dir = data_dir / "duckdb_tmp"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    con.execute("PRAGMA temp_directory='%s'" % tmp_dir.as_posix())

    zones_path = files["taxi_zone_lookup.csv"].as_posix().replace("'", "''")
    con.execute(f"CREATE OR REPLACE TABLE zones AS SELECT * FROM read_csv('{zones_path}', header=true)")

    y_list = [str(files[f"yellow_tripdata_{year}-{m}.parquet"]).replace("\\", "/") for m in months]
    g_list = [str(files[f"green_tripdata_{year}-{m}.parquet"]).replace("\\", "/") for m in months]
    h_list = [str(files[f"fhvhv_tripdata_{year}-{m}.parquet"]).replace("\\", "/") for m in months]
    y_paths = "[" + ", ".join(f"'{p}'" for p in y_list) + "]"
    g_paths = "[" + ", ".join(f"'{p}'" for p in g_list) + "]"
    h_paths = "[" + ", ".join(f"'{p}'" for p in h_list) + "]"

    start_date = f"{year}-{months[0]}-01"
    # El ultimo mes del trimestre termina el primer dia del mes siguiente.
    end_month = int(months[-1]) + 1
    end_year = year + (1 if end_month == 13 else 0)
    end_month = 1 if end_month == 13 else end_month
    end_date = f"{end_year}-{end_month:02d}-01"

    con.execute("DROP VIEW IF EXISTS t_final")
    con.execute("DROP TABLE IF EXISTS trips")
    log("Unificando y limpiando 9 archivos Parquet (puede tardar 2-5 minutos)...")
    con.execute(f"""
        CREATE TABLE trips AS
        WITH raw AS (
            SELECT 'Yellow' AS service,
                   CAST(VendorID AS VARCHAR) AS license,
                   tpep_pickup_datetime AS pickup,
                   tpep_dropoff_datetime AS dropoff,
                   PULocationID AS pu,
                   DOLocationID AS do_,
                   trip_distance AS miles,
                   fare_amount AS fare,
                   tip_amount AS tips,
                   tolls_amount AS tolls,
                   mta_tax + improvement_surcharge AS tax,
                   congestion_surcharge AS cong,
                   airport_fee AS airport,
                   cbd_congestion_fee AS cbd,
                   total_amount AS total,
                   NULL::DOUBLE AS driver_pay,
                   CAST(payment_type AS VARCHAR) AS payment,
                   CAST(passenger_count AS BIGINT) AS pax,
                   NULL::VARCHAR AS shared_match,
                   0::DOUBLE AS bcf
            FROM read_parquet({y_paths})
            UNION ALL
            SELECT 'Green',
                   CAST(VendorID AS VARCHAR),
                   lpep_pickup_datetime,
                   lpep_dropoff_datetime,
                   PULocationID,
                   DOLocationID,
                   trip_distance,
                   fare_amount,
                   tip_amount,
                   tolls_amount,
                   mta_tax + improvement_surcharge,
                   congestion_surcharge,
                   NULL,
                   cbd_congestion_fee,
                   total_amount,
                   NULL,
                   CAST(payment_type AS VARCHAR),
                   CAST(passenger_count AS BIGINT),
                   NULL,
                   0
            FROM read_parquet({g_paths})
            UNION ALL
            SELECT 'HVFHV',
                   hvfhs_license_num,
                   pickup_datetime,
                   dropoff_datetime,
                   PULocationID,
                   DOLocationID,
                   trip_miles,
                   base_passenger_fare,
                   COALESCE(tips, 0),
                   COALESCE(tolls, 0),
                   COALESCE(sales_tax, 0),
                   COALESCE(congestion_surcharge, 0),
                   COALESCE(airport_fee, 0),
                   COALESCE(cbd_congestion_fee, 0),
                   base_passenger_fare + COALESCE(tolls, 0) + COALESCE(sales_tax, 0)
                     + COALESCE(congestion_surcharge, 0) + COALESCE(airport_fee, 0)
                     + COALESCE(tips, 0) + COALESCE(cbd_congestion_fee, 0) + COALESCE(bcf, 0),
                   driver_pay,
                   'app',
                   NULL,
                   shared_match_flag,
                   COALESCE(bcf, 0)
            FROM read_parquet({h_paths})
        ),
        enriched AS (
            SELECT service, license, pickup, dropoff,
                   CAST(date_trunc('month', pickup) AS DATE) AS month,
                   CAST(pickup AS DATE) AS trip_date,
                   EXTRACT(hour FROM pickup)::TINYINT AS hour,
                   EXTRACT(isodow FROM pickup)::TINYINT AS dow,
                   pu, do_, miles,
                   date_diff('second', pickup, dropoff) / 60.0 AS minutes,
                   fare, tips, tolls, tax, cong, airport, cbd, bcf, total, driver_pay,
                   payment, pax, shared_match
            FROM raw
        )
        SELECT *
        FROM enriched
        WHERE pickup >= TIMESTAMP '{start_date}' AND pickup < TIMESTAMP '{end_date}'
          AND dropoff > pickup
          AND miles > 0 AND miles <= 100
          AND minutes BETWEEN 1 AND 240
          AND fare BETWEEN 0 AND 1000
          AND total BETWEEN 0 AND 1000
    """)

    log("Creando vista analitica `t_final`...")
    airport_list = ", ".join(f"'{z}'" for z in AIRPORT_ZONES)
    con.execute(f"""
        CREATE VIEW t_final AS
        SELECT t.*,
               zpu.Borough AS borough_pu,
               zpu.Zone AS zone_pu,
               zdo.Borough AS borough_do,
               zdo.Zone AS zone_do,
               CASE WHEN zpu.Zone IN ({airport_list}) THEN 1 ELSE 0 END AS is_airport_pu,
               ROUND(t.miles / NULLIF(t.minutes / 60.0, 0), 3) AS speed_mph,
               ROUND(t.total / NULLIF(t.miles, 0), 2) AS usd_per_mile,
               ROUND(t.tips / NULLIF(t.fare, 0), 4) AS tip_pct,
               CASE WHEN t.service = 'HVFHV'
                    THEN ROUND((t.fare - t.driver_pay) / NULLIF(t.fare, 0), 4) END AS take_rate,
               CASE WHEN t.tips > 0 THEN 1 ELSE 0 END AS target_tip,
               CASE WHEN t.service = 'HVFHV'
                      OR (t.service IN ('Yellow', 'Green') AND t.payment = '1')
                    THEN 1 ELSE 0 END AS target_tip_observable
        FROM trips t
        LEFT JOIN zones zpu ON t.pu = zpu."LocationID"
        LEFT JOIN zones zdo ON t.do_ = zdo."LocationID"
    """)

    counts = con.sql("SELECT service, COUNT(*) AS viajes FROM trips GROUP BY 1 ORDER BY 1").df()
    total = int(con.execute("SELECT COUNT(*) FROM trips").fetchone()[0])
    log("Resumen de la T final:")
    for row in counts.itertuples(index=False):
        log(f"  {row.service:8s} {row.viajes:>12,} viajes")
    log(f"  {'TOTAL':8s} {total:>12,} viajes")

    manifest = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "source": "NYC Taxi & Limousine Commission (TLC) Trip Record Data",
        "source_url": "https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page",
        "period": f"{start_date} a {end_date} (exclusive)",
        "services": list(SERVICES),
        "files": {name: {"bytes": path.stat().st_size} for name, path in files.items()},
        "rows_by_service": {str(k): int(v) for k, v in zip(counts["service"], counts["viajes"])},
        "rows_total": total,
        "database": str(db_path),
        "duckdb_version": duckdb.__version__,
    }
    manifest_path = data_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    log(f"Manifiesto: {manifest_path}")

    con.close()
    return db_path


def export_t_final(data_dir: Path) -> Path:
    """Exporta la T final completa a Parquet (no se versiona en Git)."""
    db_path = data_dir / "tlc.duckdb"
    out_path = data_dir / "processed" / "t_final.parquet"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(db_path), read_only=True)
    con.execute("PRAGMA threads=8")
    log(f"Exportando T final a {out_path} ...")
    out_sql = out_path.as_posix().replace("'", "''")
    con.execute(
        f"COPY (SELECT * FROM t_final) TO '{out_sql}' "
        "(FORMAT PARQUET, COMPRESSION ZSTD, ROW_GROUP_SIZE 1000000)"
    )
    con.close()
    log(f"T final exportada: {out_path} ({out_path.stat().st_size / 1e9:.1f} GB)")
    return out_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Descarga y construccion de la base NYC TLC.")
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    parser.add_argument("--year", type=int, default=2026)
    parser.add_argument("--months", default="07,08,09", help="Meses separados por coma, p. ej. 07,08,09")
    parser.add_argument("--skip-download", action="store_true")
    parser.add_argument("--force", action="store_true", help="Reconstruye la base aunque exista")
    parser.add_argument("--export-t-final", action="store_true")
    parser.add_argument("--threads", type=int, default=8)
    parser.add_argument("--memory-limit", default="8GB")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    months = [m.strip().zfill(2) for m in args.months.split(",") if m.strip()]
    data_dir = args.data_dir.resolve()
    log(f"Directorio de datos: {data_dir}")
    if not args.skip_download:
        download_raw(data_dir, args.year, months)
    db_path = build_database(
        data_dir,
        args.year,
        months,
        force=args.force,
        threads=args.threads,
        memory_limit=args.memory_limit,
    )
    if args.export_t_final:
        export_t_final(data_dir)
    log(f"Listo. Base disponible en: {db_path}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # noqa: BLE001
        print(f"ERROR: {exc}", file=sys.stderr)
        raise
