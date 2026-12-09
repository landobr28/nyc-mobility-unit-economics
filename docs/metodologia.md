# Metodología del proyecto

**Estrategia Competitiva, Unit Economics y Pricing en la Movilidad de Nueva York (Q3 2026)**  
Proyecto final — Módulo 1 | Diplomado en Ciencia de Datos  
Autor: Orlando Bárcena Romero

Este documento registra las decisiones técnicas, los supuestos y los límites del análisis. Su objetivo es que cualquier persona pueda reconstruir los resultados desde la fuente oficial y entender por qué se tomó cada decisión.

---

## 1. Pregunta de negocio y alcance

### 1.1 Preguntas

1. **Competencia y cobertura:** ¿cómo se reparten el mercado Yellow Taxi, Green Taxi y las plataformas HVFHV (Uber/Lyft) por viajes, ingresos, borough y zona?
2. **Unit economics:** ¿cuánto se queda la plataforma por viaje (take rate), cuánto recibe el conductor y cómo difieren Uber y Lyft?
3. **Eficiencia operativa:** ¿en qué horas conviene conducir y cómo afecta la congestión al ingreso por hora ocupada?
4. **Pricing:** ¿cómo varía el precio por milla con la distancia, qué prima cobran los aeropuertos y dónde hay espacio para competir por precio?
5. **Preparación para modelar:** ¿qué estructura latente tienen las variables operativas y financieras, y cuál es la tabla final con targets y reglas anti-fuga?

### 1.2 Alcance

- **Periodo:** 1 de julio a 30 de septiembre de 2026 (Q3 2026).
- **Servicios:** Yellow Taxi, Green Taxi y HVFHV (Uber y Lyft).
- **Exclusión:** FHV tradicional (limusinas y bases locales) porque no reporta tarifa, propina ni pago al conductor con el nivel de detalle necesario.
- **Tipo de estudio:** descriptivo y de preparación de datos. **No se entrena un modelo predictivo**; se construye y documenta la T final para los módulos siguientes.

---

## 2. Adquisición y gobernanza de datos

### 2.1 Fuente

- **Portal:** [NYC Taxi & Limousine Commission — Trip Record Data](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page)
- **Archivos:** `yellow_tripdata_2026-{07,08,09}.parquet`, `green_tripdata_2026-{07,08,09}.parquet`, `fhvhv_tripdata_2026-{07,08,09}.parquet` y `taxi_zone_lookup.csv`.
- **Volumen crudo:** 73,273,894 registros, ~1.6 GB en Parquet.
- **Naturaleza:** datos públicos, anonimizados en origen. No contienen PII de pasajeros ni conductores.
- **Gobernanza:** los archivos crudos, la base DuckDB y la T final exportada **no se versionan** en Git; se reconstruyen con `scripts/00_preparar_datos.py`. El repositorio solo distribuye código y resultados agregados.

### 2.2 Arquitectura

```text
Parquet crudo (9 archivos)
        │
        ▼
DuckDB  ──►  zones (catálogo de 265 zonas)
        │
        ▼
trips   (esquema homogéneo + filtros de calidad)
        │
        ▼
t_final (36 columnas: contexto, geografía, operación, finanzas, targets)
        │
        ├──► outputs/tables/*.csv   (18 tablas agregadas)
        ├──► outputs/charts/*.png   (8 figuras)
        ├──► dashboard/*.html
        └──► reports/*.docx / *.pdf
```

Se eligió **DuckDB + Parquet** porque permite consultas SQL vectorizadas sobre disco sin cargar 73M de filas en RAM. El procesamiento completo corre en una laptop de 16 GB.

---

## 3. Homologación de esquemas

Los tres servicios tienen columnas distintas. Se mapearon a un esquema común:

| Campo final | Yellow | Green | HVFHV |
|---|---|---|---|
| `pickup` / `dropoff` | `tpep_*_datetime` | `lpep_*_datetime` | `pickup_datetime` / `dropoff_datetime` |
| `miles` | `trip_distance` | `trip_distance` | `trip_miles` |
| `fare` | `fare_amount` | `fare_amount` | `base_passenger_fare` |
| `tips` | `tip_amount` | `tip_amount` | `tips` |
| `tolls` | `tolls_amount` | `tolls_amount` | `tolls` |
| `tax` | `mta_tax` + `improvement_surcharge` | equivalente | `sales_tax` |
| `total` | `total_amount` | `total_amount` | `base_passenger_fare + tolls + sales_tax + congestion_surcharge + airport_fee + cbd_congestion_fee + tips` |
| `driver_pay` | — | — | `driver_pay` |
| `payment` | `payment_type` | `payment_type` | `NULL` (siempre app) |
| `pax` | `passenger_count` | `passenger_count` | `passenger_count` |
| `shared_match` | — | — | `shared_match_flag` |

**Decisión:** en Yellow y Green no existe `driver_pay`; por eso el take rate y el margen de plataforma solo se calculan para HVFHV. Forzar un take rate en taxi requeriría supuestos externos y rompería la comparabilidad.

---

## 4. Limpieza y bitácora

### 4.1 Reglas secuenciales

Se aplicaron cinco filtros en este orden, registrando cuántas filas elimina cada uno:

1. **Fecha fuera de Q3 2026:** `pickup >= 2026-07-01` y `pickup < 2026-10-01`.
2. **Cronología inválida:** `dropoff > pickup`.
3. **Distancia anómala:** `miles > 0` y `miles <= 100`.
4. **Duración anómala:** `minutes BETWEEN 1 AND 240`.
5. **Montos anómalos:** `fare BETWEEN 0 AND 1000` y `total BETWEEN 0 AND 1000`.

### 4.2 Resultado

| Servicio | Crudos | Fecha | Dropoff | Distancia | Duración | Montos | Limpios | Retención |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| HVFHV | 62,402,410 | 0 | 3 | 16,020 | 5,532 | 7,717 | 62,373,138 | 99.95% |
| Yellow | 10,742,869 | 29 | 133,703 | 389,665 | 35,875 | 36,303 | 10,147,294 | 94.46% |
| Green | 128,615 | 13 | 73 | 5,587 | 1,726 | 157 | 121,059 | 94.13% |
| **Total** | **73,273,894** | **42** | **133,779** | **411,272** | **43,133** | **44,177** | **72,641,491** | **99.14%** |

**Interpretación:** la mayor pérdida ocurre en Yellow por distancias en cero o superiores a 100 millas y por viajes con `dropoff` anterior o igual al `pickup` (taxímetros mal cerrados). En HVFHV la retención es casi total porque la plataforma ya valida los registros en origen.

### 4.3 Decisiones que no se tomaron

- **No se imputaron valores:** un viaje con distancia cero no es un dato faltante, es un registro inválido; imputarlo introduciría sesgo.
- **No se recortaron outliers de tarifa:** se excluyeron solo montos fuera de rango físico; los percentiles altos se conservan y se tratan visualmente con p99.
- **No se eliminaron viajes compartidos:** `shared_match` es una variable de negocio, no un error.

---

## 5. Variables derivadas

| Variable | Fórmula | Uso |
|---|---|---|
| `minutes` | `date_diff('second', pickup, dropoff) / 60` | Duración del viaje. |
| `speed_mph` | `miles / (minutes / 60)` | Eficiencia y congestión. |
| `usd_per_mile` | `total / miles` | Precio unitario. |
| `tip_pct` | `tips / fare` | Generosidad relativa. |
| `take_rate` | `(fare - driver_pay) / fare` (solo HVFHV) | Monetización de la plataforma. |
| `target_tip` | `1` si `tips > 0`, `0` en caso contrario | Target de clasificación. |
| `target_tip_observable` | `1` si HVFHV o (Yellow/Green con `payment = '1'`) | Filtro de propinas observables. |
| `is_airport_pu` | `1` si la zona de origen es JFK, LaGuardia o Newark | Segmentación de pricing. |

**Regla de propinas:** en taxi, el efectivo no se registra. Un `tips = 0` en un viaje pagado en efectivo no significa "no dejó propina", sino "no observable". Por eso el target de propinas solo debe usarse con `target_tip_observable = 1`. Cobertura: 94.74% de los viajes (68,818,727).

---

## 6. Análisis exploratorio y KPIs

### 6.1 Métricas vs KPIs vs insights

| Nivel | Definición | Ejemplo |
|---|---|---|
| **Métrica** | Número descriptivo sin umbral | Ticket promedio, viajes, millas. |
| **KPI** | Métrica con objetivo o comparación | Take rate, pago por hora ocupada, % de propinas. |
| **Insight** | Interpretación accionable | "A las 4 AM el conductor gana 27% más por hora que a las 16h". |

### 6.2 Definiciones clave

- **Cuota de viajes:** participación de cada servicio en el total de viajes limpios.
- **Cuota de ingresos:** participación en el `total` cobrado al pasajero.
- **Ticket promedio:** `total` medio por viaje.
- **Pago por hora ocupada:** `driver_pay / (minutes / 60)`; **no es ingreso neto** (no descuenta tiempos muertos, combustible, seguro ni mantenimiento).
- **Take rate:** `(fare - driver_pay) / fare`; mide el porcentaje de la tarifa base que retiene la plataforma antes de costos operativos.
- **Prima de aeropuerto:** diferencia porcentual del ticket promedio en JFK/LaGuardia frente al urbano.

### 6.3 Comparación justa de propinas

Se comparan únicamente viajes con propina observable:
- Yellow/Green con `payment = '1'` (tarjeta).
- HVFHV completo (la propina se registra en la app).

No se compara "taxi total" contra "apps": incluir efectivo subestimaría artificialmente al taxi.

---

## 7. Correlación

- **Muestra:** 150,000 viajes HVFHV, muestreo `reservoir(150000 ROWS) REPEATABLE (42)`.
- **Variables (10):** `miles`, `minutes`, `fare`, `tips`, `total`, `driver_pay`, `speed_mph`, `usd_per_mile`, `tip_pct`, `take_rate`.
- **Método:** correlación de Pearson sobre la muestra, sin imputación; se eliminan `inf`/`NaN`.
- **Hallazgo:** bloque de colinealidad severa entre distancia, duración, tarifa, total y pago al conductor (r = 0.80–0.99). La velocidad y el USD/milla forman un segundo eje con correlación inversa (r = -0.27). La propina relativa es casi independiente del take rate (r = 0.07).

**Por qué una muestra:** calcular la matriz sobre 62M de filas no cambia las conclusiones y multiplica el costo computacional. La muestra es reproducible con semilla fija.

---

## 8. Reducción de dimensionalidad (PCA)

### 8.1 Preparación

- **Muestra:** 150,000 viajes HVFHV, semilla 42.
- **Variables (9):** `miles`, `minutes`, `speed_mph`, `fare`, `driver_pay`, `total`, `usd_per_mile`, `tip_pct`, `take_rate`.
- **Filtros:** `miles >= 0.1`, `minutes >= 1`, `driver_pay` no nulo, `usd_per_mile` entre 0 y 100, `tip_pct` entre 0 y 1, `take_rate` entre -0.1 y 0.6.
- **Estandarización:** z-score (`StandardScaler`) para que las magnitudes en dólares no dominen el análisis.
- **Implementación:** `sklearn.decomposition.PCA`, `random_state=42`.

### 8.2 Criterio de retención

- **Criterio principal:** varianza acumulada ≥ 85%.
- **Resultado:** 4 componentes retienen **94.10%**.
- **Kaiser (autovalor > 1):** sugiere 2 componentes (73.98%).
- **Decisión:** se retienen 4 porque el umbral de 85% conserva las señales de propina (PC3) y velocidad/eficiencia (PC4), relevantes para el negocio. La pérdida de información es 5.90%.

| Componente | Autovalor | Varianza | Acumulada | Lectura |
|---|---:|---:|---:|---|
| PC1 | 5.014 | 55.71% | 55.71% | Escala/intensidad: millas, minutos, tarifa, total y pago se mueven juntos. |
| PC2 | 1.644 | 18.27% | 73.98% | Monetización por milla: USD/milla y take rate altos en viajes cortos/congestionados; se opone a la velocidad. |
| PC3 | 0.945 | 10.50% | 84.48% | Propina: `tip_pct` domina; el take rate carga negativo. |
| PC4 | 0.866 | 9.62% | 94.10% | Velocidad/eficiencia: viajes rápidos vs lentos con mayor duración relativa. |

### 8.3 Uso posterior

- **Clustering y modelos lineales:** usar los 4 componentes (sin colinealidad, 94.1% de varianza).
- **Pricing:** conservar las variables originales porque son interpretables en dólares y minutos.
- **PC1–PC4 no se incluyen en la T final** para evitar inflar el contrato de datos; se recalculan desde las variables originales con la misma receta.

---

## 9. T final

### 9.1 Granularidad y contrato

- **Filas:** 72,641,491.
- **Columnas:** 36.
- **Granularidad:** un viaje por fila.
- **Servicios:** 3 (HVFHV, Yellow, Green).
- **Periodo:** 2026-07-01 a 2026-09-30.
- **Vista:** `t_final` en DuckDB; exportación opcional a Parquet (`--export-t-final`).

### 9.2 Targets y reglas anti-fuga

| Target | Tipo | Features permitidas | Variables a excluir |
|---|---|---|---|
| `total` | Regresión | distancia, duración, hora, día, zona, servicio, aeropuerto | `fare`, `tips`, `tolls`, `tax`, `cong`, `airport`, `cbd`, `bcf`, `driver_pay`, `usd_per_mile`, `tip_pct`, `take_rate` |
| `target_tip` | Clasificación | distancia, duración, hora, día, zona, servicio, fare | `tips`, `total`, `tip_pct` |
| `take_rate` | Auxiliar (solo HVFHV) | variables operativas y de servicio | `fare`, `driver_pay` |

- **Filtro obligatorio para propinas:** `target_tip_observable = 1`.
- **Validación temporal sugerida:** entrenar con julio–agosto y probar con septiembre.
- **`payment`:** puede usarse como feature de propinas, pero no como proxy del target; en HVFHV es nulo.

### 9.3 Distribución

| Servicio | Viajes | % |
|---|---:|---:|
| HVFHV | 62,373,138 | 85.86% |
| Yellow | 10,147,294 | 13.97% |
| Green | 121,059 | 0.17% |

- Viajes con propina > 0 en toda la base: 18,050,201 (24.85%).
- Viajes con propina observable: 68,818,727 (94.74%).
- Viajes con origen en aeropuerto: 3,105,532 (4.28%).

---

## 10. Validación y reproducibilidad

### 10.1 Validación automática

`scripts/05_validar_resultados.py` comprueba:

- Existencia y tamaño de 19 tablas, 8 figuras, DOCX, PDF, dashboard, notebook y diccionario.
- Registros crudos (73,273,894), limpios (72,641,491) y retención (99.14%).
- Suma de viajes e ingresos por servicio.
- Forma de la matriz de correlación (10×10).
- Componentes PCA (4) y varianza acumulada (94.1%).
- Filas (72,641,491) y columnas (36) de la T final.
- Conteo directo en DuckDB.

### 10.2 Semillas y muestreo

- `random_state=42` en PCA y notebook.
- `USING SAMPLE reservoir(150000 ROWS) REPEATABLE (42)` en correlación y PCA.
- `reservoir(50000 ROWS) REPEATABLE (42)` en la matriz de modelado del notebook.

### 10.3 Entorno probado

| Paquete | Versión |
|---|---|
| Python | 3.13.14 |
| DuckDB | 2.0.0 |
| pandas | 2.3.3 |
| NumPy | 2.3.5 |
| scikit-learn | 1.7.2 |
| Matplotlib | 3.10.7 |
| Seaborn | 0.13.2 |
| Bokeh | 3.10.2 |
| Pillow | 12.0.0 |
| nbformat / nbclient | 5.10.4 / 0.10.4 |

### 10.4 Costo computacional

- **Disco:** ~9.3 GB (1.6 GB crudo + 5.7 GB DuckDB + 2.0 GB T final opcional).
- **Tiempo:** 20–40 minutos para el pipeline completo en una laptop típica; la descarga y la construcción de la base dominan el tiempo.
- **Memoria:** DuckDB procesa sobre disco; no se requiere cargar 73M de filas en RAM.

---

## 11. Limitaciones

1. **Pago por hora ocupada ≠ ingreso neto.** No descuenta tiempos muertos, combustible, seguro ni mantenimiento.
2. **Propinas en efectivo no observables.** Toda comparación usa `target_tip_observable = 1`.
3. **Corte trimestral.** Q3 2026 no captura estacionalidad anual ni cambios regulatorios posteriores.
4. **Sin modelo predictivo.** El alcance del Módulo 1 termina en la T final; no hay métricas de desempeño fuera de muestra.
5. **Take rate solo HVFHV.** Yellow y Green no reportan `driver_pay`; no se imputa.
6. **Datos autorreportados por la plataforma.** La calidad depende de la TLC y de los proveedores; los filtros mitigan pero no eliminan el sesgo de origen.

---

## 12. Reproducción

```bash
git clone https://github.com/landobr28/nyc-mobility-unit-economics.git
cd nyc-mobility-unit-economics
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install -r requirements.txt
python run_pipeline.py
```

Si los datos ya existen:

```bash
python run_pipeline.py --skip-download
```

Para regenerar solo tablas y entregables:

```bash
python run_pipeline.py --skip-download --skip-build --skip-notebook
```

---

*Documento metodológico del Proyecto Final del Módulo 1 — Diplomado en Ciencia de Datos. Diciembre 2026.*
