# Diccionario de datos — T final

**Proyecto:** Estrategia Competitiva, Unit Economics y Pricing en Movilidad NYC (Q3 2026).

**Fuente:** NYC Taxi & Limousine Commission (TLC Trip Record Data), archivos Parquet de Yellow, Green y HVFHV para julio–septiembre de 2026, más `taxi_zone_lookup.csv`.

**Granularidad:** un viaje por fila. **Filas:** 72,641,491. **Columnas:** 36.

## Targets y reglas de uso

- `total`: target de regresión (gasto total del pasajero). No usar `fare`, `tips`, `tolls`, `tax`, `cong`, `airport`, `cbd`, `bcf`, `driver_pay`, `usd_per_mile`, `tip_pct` ni `take_rate` como features para predecirlo: son componentes o derivados del target.
- `target_tip`: target de clasificación (1 si `tips > 0`). Para evitar el sesgo de propinas en efectivo no registradas, entrenar solo con `target_tip_observable = 1` (pagos con tarjeta en taxis y todos los viajes de apps).
- `target_tip_observable`: bandera de calidad, no un target. Identifica si la propina es observable en la fuente.
- `take_rate`: solo existe para HVFHV, porque TLC publica `driver_pay` únicamente para apps.

## Diccionario

| Columna | Tipo | Grupo | Descripción | Origen | Rol | Riesgo de fuga |
|---|---|---|---|---|---|---|
| `service` | VARCHAR | Contexto | Servicio: Yellow, Green o HVFHV (Uber/Lyft). | Esquema unificado | Segmentacion | Ninguno |
| `license` | VARCHAR | Contexto | VendorID en taxis; licencia HV0003 (Uber) o HV0005 (Lyft) en HVFHV. | TLC | Segmentacion | Ninguno |
| `pickup` | TIMESTAMP | Tiempo | Fecha y hora de recogida. | TLC | Contexto temporal | Ninguno |
| `dropoff` | TIMESTAMP | Tiempo | Fecha y hora de fin del viaje. | TLC | Contexto temporal | Ninguno |
| `month` | DATE | Tiempo | Mes de recogida (DATE truncado). | Derivada | Contexto temporal | Ninguno |
| `trip_date` | DATE | Tiempo | Fecha de recogida. | Derivada | Contexto temporal | Ninguno |
| `hour` | TINYINT | Tiempo | Hora de recogida (0-23). | Derivada | Feature | Ninguno |
| `dow` | TINYINT | Tiempo | Dia ISO de la semana (1=lunes, 7=domingo). | Derivada | Feature | Ninguno |
| `pu` | INTEGER | Geografia | LocationID TLC de origen (1-265). | TLC | Feature / join | Ninguno |
| `do_` | INTEGER | Geografia | LocationID TLC de destino (1-265). | TLC | Feature / join | Ninguno |
| `miles` | DOUBLE | Operacion | Distancia del viaje en millas (filtrada 0-100). | TLC | Feature | Ninguno |
| `minutes` | DOUBLE | Operacion | Duracion en minutos (filtrada 1-240). | Derivada | Feature | Ninguno |
| `fare` | DOUBLE | Finanzas | Tarifa base cobrada al pasajero. | TLC | Feature / target auxiliar | Alta para predecir total |
| `tips` | DOUBLE | Finanzas | Propina reportada; en efectivo suele no registrarse. | TLC | Target auxiliar | Alta para target_tip |
| `tolls` | DOUBLE | Finanzas | Peajes pagados. | TLC | Feature | Alta para predecir total |
| `tax` | DOUBLE | Finanzas | Impuestos: MTA + improvement surcharge (taxis) o sales tax (HVFHV). | TLC | Feature | Alta para predecir total |
| `cong` | DOUBLE | Finanzas | Recargo por congestion. | TLC | Feature | Alta para predecir total |
| `airport` | DOUBLE | Finanzas | Cargo por aeropuerto. | TLC | Feature | Alta para predecir total |
| `cbd` | DOUBLE | Finanzas | CBD Congestion Fee. | TLC | Feature | Alta para predecir total |
| `bcf` | DOUBLE | Finanzas | Black Car Fund (solo HVFHV). | TLC | Feature | Alta para predecir total |
| `total` | DOUBLE | Finanzas | Gasto total del pasajero (target de regresion). | TLC / reconstruido | Target | Es el target: no usar como feature |
| `driver_pay` | DOUBLE | Finanzas | Pago al conductor; solo disponible en HVFHV. | TLC | Target auxiliar | Alta para predecir total |
| `payment` | VARCHAR | Calidad | Codigo de pago TLC en taxis; 'app' en HVFHV. | TLC | Feature / filtro | Medio para target_tip |
| `pax` | BIGINT | Operacion | Pasajeros reportados; null en HVFHV. | TLC | Feature | Ninguno |
| `shared_match` | VARCHAR | Operacion | Y/N si el viaje fue compartido; null en taxis. | TLC | Feature | Ninguno |
| `borough_pu` | VARCHAR | Geografia | Borough de origen (join con taxi_zone_lookup). | Join TLC | Feature | Ninguno |
| `zone_pu` | VARCHAR | Geografia | Zona de origen (join con taxi_zone_lookup). | Join TLC | Feature | Ninguno |
| `borough_do` | VARCHAR | Geografia | Borough de destino (join con taxi_zone_lookup). | Join TLC | Feature | Ninguno |
| `zone_do` | VARCHAR | Geografia | Zona de destino (join con taxi_zone_lookup). | Join TLC | Feature | Ninguno |
| `is_airport_pu` | INTEGER | Geografia | 1 si el origen es JFK, LaGuardia o Newark. | Derivada | Feature | Ninguno |
| `speed_mph` | DOUBLE | Operacion | Velocidad promedio = millas / (minutos/60). | Derivada | Feature | Ninguno |
| `usd_per_mile` | DOUBLE | Finanzas | Gasto total por milla = total / millas. | Derivada | Feature | Alta para predecir total |
| `tip_pct` | DOUBLE | Finanzas | Propina como proporcion del fare = tips / fare. | Derivada | Feature / target auxiliar | Alta para target_tip |
| `take_rate` | DOUBLE | Finanzas | Margen de plataforma = (fare - driver_pay) / fare; solo HVFHV. | Derivada | Feature / target auxiliar | Alta para predecir total |
| `target_tip` | INTEGER | Target | 1 si tips > 0; 0 si no. En efectivo el 0 no es concluyente. | Derivada | Target clasificacion | Es el target: no usar tips/total |
| `target_tip_observable` | INTEGER | Calidad | 1 si la propina es observable (tarjeta o app); 0 en efectivo taxi. | Derivada | Filtro | No es target: usar para filtrar |

## Calidad

El perfil de calidad completo (nulos, mínimos, máximos, cuartiles y cardinalidad) se genera en `outputs/tables/18_calidad_t_final.csv` con `SUMMARIZE` de DuckDB.
