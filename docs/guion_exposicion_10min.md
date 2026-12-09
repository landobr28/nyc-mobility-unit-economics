# Guion de exposición — Sábado 12 de diciembre (máximo 10 minutos)

**Reglas clave:** cámara encendida, máximo 10 minutos, presentar directo desde [`../dashboard/dashboard_ejecutivo_nyc.html`](../dashboard/dashboard_ejecutivo_nyc.html) (no hace falta PowerPoint) y **no leer código**.

**Antes de empezar:** abre el dashboard en pantalla completa, cierra notificaciones y ten a la mano la pestaña 6 (PCA y T final). Si falla el HTML, usa el PDF [`../reports/Proyecto_Modulo1_Unit_Economics_Movilidad_NYC.pdf`](../reports/Proyecto_Modulo1_Unit_Economics_Movilidad_NYC.pdf).

---

## Minutos 0:00 – 1:30 | Gancho, problema y mercado *(banner KPI + pestaña 1)*

**Qué mostrar:** banner superior con los 5 KPIs y la pestaña **1. Panorama y Cuota de Mercado**.

**Qué decir:**

> "¿Qué pasa si analizamos un mercado de **2,474 millones de dólares y 72.6 millones de viajes en un solo trimestre**? Todo mundo sabe que Uber y Lyft dominan la calle, pero hoy no vengo a mostrarles volumen: vengo a mostrarles **dónde está el margen, a qué hora pierde dinero un conductor y en qué rutas el taxi tradicional sigue siendo hasta 31% más barato**."

**Datos rápidos:**
- 73,273,894 registros crudos → 72,641,491 viajes limpios (**99.14%** retenido).
- Apps: **85.86%** de los viajes y **87.23%** del gasto ($2,158.0M de $2,473.9M).
- Yellow Taxi: 13.97% de viajes y $312.6M; Green: 0.17%.
- Procesado con DuckDB + Parquet, sin cargar 73M de filas en RAM.

---

## Minutos 1:30 – 3:30 | Unit economics: Uber vs Lyft *(pestaña 2)*

**Qué mostrar:** pestaña **2. Unit Economics: Uber vs Lyft**; pasa el mouse por las barras para mostrar los tooltips.

**Qué decir:**

> "Uber tiene el **72.8%** de los viajes de app y paga un poco mejor al conductor: **$65.40/hora ocupada** vs $64.01 de Lyft. Pero si miramos el **take rate** —qué porcentaje de la tarifa base se queda la plataforma— **Lyft extrae 24.26% vs 22.01% de Uber**. Eso le permite ganar **$6.39 de margen bruto por viaje** frente a $6.18 de Uber, incluso con un ticket menor: $32.86 vs $35.25."

**Idea clave:** Uber gana por escala; Lyft monetiza mejor cada viaje. El take rate no mide rentabilidad neta: no descuenta incentivos, soporte ni costos operativos.

---

## Minutos 3:30 – 5:00 | Pricing por distancia y aeropuertos *(pestaña 3)*

**Qué mostrar:** pestaña **3. Pricing, Distancia y Aeropuertos**.

**Qué decir:**

> "Si un pasajero pregunta cuándo conviene app vs taxi, la respuesta está en la curva de cruce. En viajes de menos de una milla, las apps tienen su **mayor take rate: 36.2%**, y aun así cuestan **$16.52/milla** frente a $24.36 del taxi. Entre 5 y 10 millas empatan en **~$6.40/milla**. Pero en viajes largos y en **JFK**, la historia se invierte: una app cobra en promedio **$103.46** frente a **$79.07** del Yellow Taxi, **+30.8% más caro**. JFK y LaGuardia concentran **$277.1M**, el 11.2% de todo el mercado, con solo 4.3% de los viajes."

**Idea clave:** el pricing de las apps es competitivo en trayectos cortos y urbanos, pero cobra prima en aeropuertos y viajes largos. Ahí el taxi tiene espacio para defender precio.

---

## Minutos 5:00 – 6:30 | La paradoja horaria y geografía *(pestaña 4)*

**Qué mostrar:** pestaña **4. Dinámica Horaria y Top Zonas**.

**Qué decir:**

> "La hora pico de las 18:00 parece el mejor momento por volumen, pero la congestión colapsa la velocidad y el pago al conductor cae a su valle de **$60.87/h a las 16:00**. En contraste, a las **4:00 AM**, con tráfico fluido (**22.7 mph**), el conductor gana **$77.22/h, +27%**, y la plataforma alcanza su mayor take rate: **25.5%**. Geográficamente, Yellow sigue encerrado en Manhattan (**87.4%** de sus viajes), mientras las apps capturaron Brooklyn, Queens y el Bronx."

**Idea clave:** la flota debería reasignar turnos, no solo aumentar horas. La demanda no es lo mismo que la rentabilidad.

---

## Minutos 6:30 – 7:30 | Propinas y correlaciones *(pestaña 5)*

**Qué mostrar:** pestaña **5. Propinas y Correlaciones**.

**Qué decir:**

> "Al comparar manzanas con manzanas —solo pagos con tarjeta en taxi, porque la TLC no registra efectivo— **91.3% de los viajes de taxi deja propina, 22.2% del fare**, contra solo **19.2% en apps, 4.6%**. La propina es una palanca independiente del take rate: su correlación con el margen de la plataforma es apenas **0.07**. Y la matriz muestra colinealidad severa: millas, duración, tarifa, total y pago al conductor correlacionan **0.80–0.99**."

**Idea clave:** la generosidad del pasajero no explica el margen de la plataforma; es una experiencia distinta. La colinealidad justifica el PCA.

---

## Minutos 7:30 – 9:00 | PCA y T final *(pestaña 6)*

**Qué mostrar:** pestaña **6. PCA y T Final**.

**Qué decir:**

> "Para reducir dimensionalidad sin perder información, estandarizamos nueve variables operativas y financieras y aplicamos PCA sobre una muestra reproducible de 150,000 viajes HVFHV. **Cuatro componentes retienen 94.1% de la varianza.** El PC1, con 55.7%, es la escala del viaje: millas, minutos, tarifa, total y pago se mueven juntos. El PC2, 18.3%, es la monetización por milla: USD/milla y take rate altos en viajes cortos y congestionados. El PC3, 10.5%, captura la propina; y el PC4, 9.6%, la velocidad y eficiencia. Kaiser habría sugerido dos componentes, pero nos habría hecho perder la señal de propina y velocidad; por eso priorizamos el umbral de 85%."

> "Con eso construimos la **T final**: 72.6 millones de filas, **36 columnas**, granularidad de un viaje por fila. Incluye contexto temporal, geografía, operación, finanzas y tres targets: `total` para regresión, `target_tip` para clasificación y `target_tip_observable` como filtro de calidad. **94.7% de los viajes tienen propina observable.** El contrato anti-fuga está documentado: para predecir `total` se excluyen fare, tips, peajes, impuestos y pago al conductor; para propinas se excluyen tips, total y tip_pct. La tabla queda lista para el Módulo 2."

**Idea clave:** el PCA demuestra que la estructura del viaje se resume en cuatro ejes; la T final convierte esa evidencia en un contrato de datos reproducible.

---

## Minutos 9:00 – 10:00 | Cierre ejecutivo

> "En conclusión: **Yellow Taxi debe defender aeropuertos y viajes largos**, donde gana por precio; **las plataformas tienen espacio en propinas y en incentivos de madrugada**; y el análisis deja una **T final de 72.6 millones de viajes, 36 columnas y reglas anti-fuga documentadas**, lista para modelos de demanda, pricing y propinas en el Módulo 2. Todo el pipeline es reproducible desde GitHub con un solo comando. Muchas gracias."

**Frase de cierre opcional:** "No entregamos un dataset: entregamos un proceso que reconstruye el dataset y las decisiones desde la fuente oficial."

---

## Preguntas probables de la instructora

**¿Cómo manejaste 73 millones de filas sin quedarte sin RAM?**  
Con Parquet y DuckDB: consultas SQL vectorizadas sobre disco. No cargamos 73M de filas en un DataFrame de Pandas.

**¿Por qué no comparaste propinas de Yellow total vs apps?**  
Porque la TLC no registra propinas en efectivo. Incluir efectivo sesgaría al taxi hacia abajo. Filtramos `target_tip_observable = 1`, que deja 94.74% de los viajes.

**¿Por qué el pago por hora ocupada de $65/h no es ingreso neto?**  
Porque divide `driver_pay` entre minutos de viaje activo; no descuenta tiempos muertos, gasolina, seguro ni mantenimiento.

**¿Por qué retuviste 4 componentes y no 2?**  
Kaiser sugiere 2 (73.98% de varianza), pero el umbral de 85% retiene 4 (94.10%) y conserva las señales de propina (PC3) y velocidad/eficiencia (PC4), que son relevantes para el negocio. La pérdida de información es solo 5.9%.

**¿Qué es una carga en PCA?**  
La correlación entre la variable original y el componente. Nos dice qué variables construyen cada eje; por ejemplo, PC1 carga alto en millas, minutos, tarifa, total y pago al conductor.

**¿La T final tiene fuga de información?**  
No, si se respeta el contrato: `total` no usa fare, tips, peajes, impuestos ni driver_pay; `target_tip` no usa tips, total ni tip_pct; y las propinas solo se modelan con `target_tip_observable = 1`.

**¿Por qué no entrenaste un modelo?**  
El alcance del Módulo 1 es adquisición, limpieza, EDA, visualización, reducción de dimensionalidad y T final. Entrenar sin validación temporal habría quedado fuera de alcance y sin métricas honestas.

**¿Qué harías distinto con más tiempo?**  
Validación temporal julio–agosto / septiembre, modelo de propensión de propina y clustering de zonas/horarios con los 4 componentes PCA.

**¿El dashboard necesita internet?**  
No. Es un HTML autocontenido con los recursos de Bokeh embebidos.

---

## Checklist técnico previo a la exposición

- [ ] Abrir el dashboard en Chrome/Edge y verificar las 6 pestañas.
- [ ] Tener el PDF abierto como respaldo.
- [ ] Cerrar Slack, correo y notificaciones del sistema.
- [ ] Probar audio y cámara 10 minutos antes.
- [ ] Ensayar una vez con cronómetro; objetivo: 9:20–9:40.
- [ ] No leer código ni diapositivas: el dashboard es la evidencia.
