# Estrategia Competitiva, Unit Economics y Pricing en la Movilidad de Nueva York (Q3 2026)

**Proyecto final — Módulo 1 | Diplomado en Ciencia de Datos**  
**Autor:** Orlando Bárcena Romero · [github.com/landobr28](https://github.com/landobr28)

Análisis reproducible de **73,273,894 registros crudos** de la NYC Taxi & Limousine Commission, de los cuales se conservan **72,641,491 viajes limpios (99.14%)** de Yellow Taxi, Green Taxi y plataformas HVFHV (Uber y Lyft) entre julio y septiembre de 2026. El proyecto cubre adquisición, limpieza auditada, EDA, visualización, reducción de dimensionalidad (correlación + PCA) y la construcción de una **T final lista para modelar**.

---

## Entregables

| Entregable | Archivo | Descripción |
|---|---|---|
| **Documento ejecutivo** | [`reports/Proyecto_Modulo1_Unit_Economics_Movilidad_NYC.docx`](reports/Proyecto_Modulo1_Unit_Economics_Movilidad_NYC.docx) | Informe de 17 páginas sin código, con planteamiento, limpieza, EDA, PCA, T final, conclusiones y Anexo A con el diccionario completo. |
| **Versión PDF** | [`reports/Proyecto_Modulo1_Unit_Economics_Movilidad_NYC.pdf`](reports/Proyecto_Modulo1_Unit_Economics_Movilidad_NYC.pdf) | Copia de lectura rápida del documento ejecutivo. |
| **Dashboard interactivo** | [`dashboard/dashboard_ejecutivo_nyc.html`](dashboard/dashboard_ejecutivo_nyc.html) | HTML autocontenido (Bokeh) con 6 pestañas; no requiere servidor ni internet. |
| **Notebook reproducible** | [`notebooks/01_analisis_nyc_mobility.ipynb`](notebooks/01_analisis_nyc_mobility.ipynb) | Narrativa ejecutable de todo el análisis, con salidas y 8 visualizaciones. |
| **Diccionario de datos** | [`docs/diccionario_datos.md`](docs/diccionario_datos.md) | Contrato de las 36 columnas de la T final, roles de modelado y reglas anti-fuga. |
| **Metodología** | [`docs/metodologia.md`](docs/metodologia.md) | Decisiones técnicas, filtros, supuestos y límites del análisis. |
| **Guion de exposición** | [`docs/guion_exposicion_10min.md`](docs/guion_exposicion_10min.md) | Guion de 10 minutos alineado con las 6 pestañas del dashboard. |
| **Guion de exposición (PDF)** | [`docs/guion_exposicion_10min.pdf`](docs/guion_exposicion_10min.pdf) | Versión imprimible del guion, con mapa de tiempos, preguntas probables y checklist. |

---

## Hallazgos principales

| Hallazgo | Evidencia |
|---|---|
| **Las apps dominan el volumen y el gasto** | 85.86% de los viajes y 87.23% del gasto ($2,158.0M de $2,473.9M). Yellow Taxi: 13.97% de viajes y $312.6M. |
| **Lyft monetiza mejor cada viaje** | Take rate de 24.26% vs 22.01% de Uber y margen bruto de $6.39 vs $6.18 por viaje, pese a un ticket menor ($32.86 vs $35.25). |
| **La hora pico no es la más rentable** | A las 18h se concentra la demanda, pero a las 16h el pago al conductor cae a $60.87/h; a las 4h sube a $77.22/h (+27%) con 22.7 mph de velocidad promedio. |
| **Los aeropuertos son la palanca de pricing** | 4.28% de los viajes generan 11.2% del gasto. En JFK una app cobra $103.46 en promedio vs $79.07 del taxi (+30.8%). |
| **La propina es independiente del take rate** | Con tarjeta, 91.33% de los viajes de taxi dejan propina (22.21% del fare); en apps solo 19.22% (4.56%). |
| **Colinealidad severa justifica PCA** | Distancia, duración, tarifa, total y pago al conductor correlacionan 0.80–0.99. Cuatro componentes retienen 94.10% de la varianza de 9 variables. |

> Cifras verificables en `outputs/tables/` y validadas automáticamente por `scripts/05_validar_resultados.py`.

---

## Inicio rápido

### Requisitos

- Python **3.13** (probado en Windows 11; compatible con macOS/Linux)
- ~10 GB de disco libre (1.6 GB de Parquet crudo + 5.7 GB de DuckDB + 2 GB de T final opcional)
- Conexión a internet solo para la primera descarga

```bash
git clone https://github.com/landobr28/nyc-mobility-unit-economics.git
cd nyc-mobility-unit-economics
python -m venv .venv

# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
python run_pipeline.py
```

El pipeline completo descarga los datos, construye la base DuckDB, genera las tablas, figuras, dashboard, reporte Word, ejecuta el notebook y valida las cifras clave. En una laptop típica tarda **20–40 minutos** (la descarga y la construcción de la base son los pasos más pesados).

### Ejecuciones parciales

```bash
# Los Parquet ya están descargados
python run_pipeline.py --skip-download

# La base DuckDB ya existe: solo regenerar tablas y entregables
python run_pipeline.py --skip-download --skip-build --skip-notebook

# Exportar también la T final completa a Parquet (2 GB)
python run_pipeline.py --export-t-final

# Usar un directorio de datos alternativo
python run_pipeline.py --data-dir D:\datos\tlc
```

También se puede ejecutar cada etapa por separado:

```bash
python scripts/00_preparar_datos.py      # descarga + DuckDB + vista t_final
python scripts/01_auditoria_y_kpis.py   # limpieza, 18 tablas, correlación y PCA
python scripts/02_generar_graficas.py    # 8 figuras a 300 DPI
python scripts/03_dashboard_interactivo.py
python scripts/04_generar_reporte_word.py
python scripts/06_generar_pdf.py          # opcional, requiere Word en Windows
python scripts/05_validar_resultados.py
```

---

## Pipeline

```text
NYC TLC (Parquet)                    DuckDB                         Entregables
─────────────────     ─────────────────────────────     ──────────────────────────────
9 archivos + zonas →  trips (limpieza auditada)      →  outputs/tables/*.csv (18)
                       t_final (36 columnas)            outputs/charts/*.png (8)
                       correlación + PCA                dashboard/*.html
                                                        reports/*.docx + *.pdf
                                                        notebooks/*.ipynb
```

| Etapa | Script | Qué produce |
|---|---|---|
| 0. Adquisición | `00_preparar_datos.py` | Descarga 9 Parquet + catálogo de zonas, construye `trips`, valida y crea la vista `t_final`; escribe `manifest.json`. |
| 1. Auditoría y EDA | `01_auditoria_y_kpis.py` | Bitácora de limpieza, 12 tablas analíticas, matriz de correlación (n=150,000), PCA, resumen/diccionario/calidad de la T final. |
| 2. Visualización | `02_generar_graficas.py` | 8 figuras ejecutivas en 300 DPI. |
| 3. Dashboard | `03_dashboard_interactivo.py` | Dashboard Bokeh autocontenido de 6 pestañas. |
| 4. Reporte | `04_generar_reporte_word.py` | DOCX nativo (OOXML) con tablas, recuadros y gráficas. |
| 5. PDF | `06_generar_pdf.py` | Convierte el DOCX a PDF con Word (Windows). Si no hay Word, se omite sin romper el pipeline. |
| 6. Notebook | `run_pipeline.py` (nbclient) | Ejecuta `notebooks/01_analisis_nyc_mobility.ipynb` y guarda las salidas. |
| 7. Validación | `05_validar_resultados.py` | Comprueba existencia, tamaño y consistencia de cifras clave. |

### Limpieza aplicada

Se auditó el **100% de los registros** con cinco filtros secuenciales, registrando cuántas filas elimina cada uno:

1. Fecha de recogida dentro de Q3 2026.
2. Cronología válida (`dropoff > pickup`).
3. Distancia entre 0 y 100 millas.
4. Duración entre 1 y 240 minutos.
5. Tarifa base y total entre $0 y $1,000.

Resultado: **632,403 registros descartados (0.86%)** y una retención global de **99.14%**.

### Reducción de dimensionalidad

- **Correlación de Pearson** sobre 10 variables operativas y financieras (muestra reproducible de 150,000 viajes HVFHV, semilla 42).
- **PCA** sobre 9 variables estandarizadas (z-score): 4 componentes retienen **94.10%** de la varianza.
  - **PC1 (55.71%)**: escala/intensidad del viaje.
  - **PC2 (18.27%)**: monetización por milla.
  - **PC3 (10.50%)**: propina.
  - **PC4 (9.62%)**: velocidad/eficiencia.
- Kaiser habría sugerido 2 componentes (73.98%); se priorizó el criterio de varianza acumulada ≥85% para conservar las señales de propina y velocidad.

### T final

La vista `t_final` tiene **72,641,491 filas y 36 columnas** con granularidad de un viaje por fila. Incluye contexto temporal, geografía, operación, finanzas y targets:

- `total` → regresión de tarifa total.
- `target_tip` → clasificación de propina.
- `target_tip_observable` → filtro obligatorio (`= 1`) para evitar el sesgo de propinas en efectivo: 94.74% de los viajes son observables.

Reglas anti-fuga y diccionario completo: [`docs/diccionario_datos.md`](docs/diccionario_datos.md).

---

## Estructura del repositorio

```text
nyc-mobility-unit-economics/
├── run_pipeline.py              # Orquestador end-to-end
├── requirements.txt
├── scripts/
│   ├── 00_preparar_datos.py
│   ├── 01_auditoria_y_kpis.py
│   ├── 02_generar_graficas.py
│   ├── 03_dashboard_interactivo.py
│   ├── 04_generar_reporte_word.py
│   └── 05_validar_resultados.py
├── notebooks/
│   └── 01_analisis_nyc_mobility.ipynb
├── outputs/
│   ├── tables/                  # 18 CSV + metadatos JSON
│   └── charts/                  # 8 PNG a 300 DPI
├── reports/                     # DOCX + PDF ejecutivos
├── dashboard/                   # HTML autocontenido
├── docs/                        # diccionario, metodología y guion
└── data/                        # gitignored: se reconstruye con el pipeline
```

---

## Reproducibilidad

- **Semillas fijas:** `random_state=42` y muestreo `reservoir(...) REPEATABLE (42)` en correlación, PCA y matriz de modelado.
- **Consultas vectorizadas:** DuckDB procesa 73.3M de filas sobre disco; no se cargan en RAM.
- **Rutas relativas:** todos los scripts resuelven la raíz del proyecto desde `__file__`.
- **Validación automática:** `05_validar_resultados.py` verifica conteos, ingresos, forma de la matriz, componentes PCA y columnas de la T final.
- **Datos fuera del repositorio:** los Parquet crudos, la base DuckDB y la T final exportada están en `.gitignore`; se reconstruyen desde la fuente oficial.

Entorno probado: Python 3.13.14, DuckDB 2.0.0, pandas 2.3.3, NumPy 2.3.5, scikit-learn 1.7.2, Matplotlib 3.10.7, Seaborn 0.13.2, Bokeh 3.10.2.

---

## Fuente y licencia

- **Datos:** [NYC Taxi & Limousine Commission — Trip Record Data](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page). Datos públicos y anonimizados; sujetos a los términos de uso del portal.
- **Código:** licencia [MIT](LICENSE). Este repositorio no redistribuye los archivos crudos ni la base DuckDB.

---

## Limitaciones

- El pago por hora ocupada **no es ingreso neto**: no descuenta tiempos muertos, combustible, seguro ni mantenimiento.
- Las propinas en efectivo del taxi no se registran; toda comparación de propinas usa el filtro `target_tip_observable = 1`.
- El análisis es descriptivo y de preparación de datos; **no entrena modelos predictivos** (alcance del Módulo 1).
- Los datos de Q3 2026 son un corte trimestral: no capturan estacionalidad anual.

---

*Proyecto final del Módulo 1 — Diplomado en Ciencia de Datos. Diciembre 2026.*
