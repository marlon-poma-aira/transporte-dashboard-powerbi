# Dashboard de Gestión para una Empresa de Transporte de Carga Pesada

**Power BI · SQL Server · DAX** — proyecto de práctica con datos simulados.

Dashboard de cuatro páginas que responde las preguntas que se hace el dueño de una empresa de transporte de carga: **¿cuánto gano de cada sol que facturo?**, **¿le alcanza la caja el jueves?**, **¿qué camiones trabajan y cuáles me cuestan?** y **¿qué rutas y clientes valen la pena?**

> **Aviso importante:** este es un proyecto de ejercicio. Todos los datos y cifras son **simulados** (se generaron con un script de Python creado con ayuda de IA) y no corresponden a ninguna empresa real. Los usé para explicar cómo funciona el modelo de negocio de una empresa de transporte y para aplicar mis habilidades de SQL y Power BI a un sector que conozco por experiencia laboral previa.

## Por qué este proyecto

Trabajé en una empresa de transporte, donde preparaba reportes semanales de pagos para la Gerencia y gestionaba detracciones (SPOT). Con este proyecto quise volver a ese sector aplicando lo que aprendí después: modelado de datos en SQL Server, medidas DAX y diseño de dashboards en Power BI.

## Capturas

| Rentabilidad | Liquidez y factoring |
|---|---|
| <img width="874" height="481" alt="image" src="https://github.com/user-attachments/assets/4235f2ef-fa98-4518-acd9-172861270884" />| <img width="872" height="483" alt="image" src="https://github.com/user-attachments/assets/60272090-3492-45e9-a465-35718b8da188" />|

| Flota y combustible | Rutas y clientes |
|---|---|
| <img width="872" height="487" alt="image" src="https://github.com/user-attachments/assets/5af09852-bf2c-43f1-b673-d2cff429991a" /> |<img width="869" height="490" alt="image" src="https://github.com/user-attachments/assets/91480f59-7fa9-4702-bc99-09fafbc7839d" />|

## El modelo de negocio (simulado)

- **Flota:** 30 camiones de 30 toneladas (20 en leasing y 10 propios).
- **Rutas:** Lima–Uchiza, Uchiza–Lima, Lima–Pucallpa, Uchiza–Pucallpa, Uchiza–Chanchamayo y Uchiza–Huánuco.
- **Clientes:** 8 empresas agroindustriales ficticias (aceite, envases, cartones, fertilizantes, jabones).
- **Factoring:** la empresa factura a sus clientes con plazos de 45 a 75 días, pero cede esas facturas a una financiera que le adelanta el 90% en 1 o 2 semanas. A cambio paga una tasa que corre hasta que el cliente paga, así que **un cliente que se atrasa sale más caro**.
- **Pagos semanales:** la empresa paga combustible, peajes, conductores y otros gastos **cada jueves**, y la liquidez se mide por semana.

## Hallazgos principales (datos simulados, julio 2025 – septiembre 2026)

**Rentabilidad**
- Ingresos de S/ 13.3 M en 2,247 viajes. El margen operativo es de 12.9% y, **después del factoring, baja a 9.2%**.
- El factoring cuesta 4.4% de lo cobrado y se lleva el 28.6% de la utilidad operativa.
- De cada S/ 100 facturados, S/ 34 van a combustible y S/ 20 a costos fijos.
- El margen operativo cae de 16% en abril de 2026 a 8% en agosto: el diésel sube y las tarifas no.

**Liquidez**
- La empresa genera caja (S/ 2.98 M acumulados), pero en **15 de 56 semanas paga más de lo que cobra**. 12 de esas 15 semanas incluyen el día 10, cuando se juntan cuotas de leasing y seguros (≈ S/ 179 mil).
- Un cliente (Envases) cuesta **9.5%** de factoring frente a 3.0% del cliente principal, porque paga 42 días tarde. Concentra el 25% de la cartera pendiente.
- Cartera pendiente de S/ 2.42 M, con 16.9% vencida y un atraso máximo de 40 días.

**Flota y combustible**
- Utilización de la flota: 80.9%. Cae a 72.5% en febrero.
- El camión 22 rinde 13% menos kilómetros por galón (31% más consumo desde febrero de 2026).
- El camión 17 pasa 88 días en taller (mediana de la flota: 31) y termina con margen negativo.
- Los camiones propios dejan en promedio S/ 132 mil de margen operativo; los de leasing, S/ 19 mil.

**Rutas y clientes**
- El cliente principal aporta 24.9% del ingreso y los tres mayores, 52%.
- Uchiza–Huánuco deja S/ 735 por viaje frente a S/ 2,400–3,000 en las demás rutas, con 37% de km en vacío.
- Un cliente hace esperar 31 horas en la descarga, frente a 8–12 horas en los demás.

## Herramientas

| Herramienta | Uso en el proyecto |
|---|---|
| **SQL Server** | Modelo relacional, vistas, `LEFT JOIN`, `CASE`, funciones de ventana, cálculo de saldos, atrasos y semanas con cierre en jueves |
| **Power BI** | Modelo en estrella, calendario en DAX, relaciones inactivas con `USERELATIONSHIP`, 4 páginas interactivas |
| **DAX** | Márgenes, factoring, flujo semanal y acumulado, utilización de flota y rendimiento de combustible |
| **Python** (pandas, numpy) | Script que genera los datos simulados de forma reproducible, creado con ayuda de IA |

## Datos

11 tablas en CSV:

| Tipo | Tablas |
|---|---|
| Dimensiones | `dim_camion`, `dim_conductor`, `dim_cliente`, `dim_ruta` |
| Hechos | `fact_viajes`, `fact_gastos_viaje`, `fact_mantenimiento`, `fact_costos_fijos`, `fact_facturas`, `fact_cobros`, `fact_estado_flota_diario` |

La **fecha de corte** del análisis es el 30/09/2026.

## Vistas SQL

| Vista | Una fila por… | Responde |
|---|---|---|
| `vw_viajes` | viaje | Margen, km por galón, % de km en vacío, esperas y puntualidad |
| `vw_facturas` | factura | Costo del factoring, aging y vencimientos por semana |
| `vw_flujo_caja` | movimiento | Entradas y salidas semanales (cierre jueves) |
| `vw_utilizacion_camion_mes` | camión y mes | Días en ruta, parado y en taller |
| `vw_rentabilidad_camion_mes` | camión y mes | Ingreso, costos y margen |

```sql
-- Semana que cierra el jueves (1900-01-04 fue jueves)
DATEADD(DAY, (7 - (DATEDIFF(DAY, '19000104', fecha) % 7)) % 7, fecha) AS semana_cierre
```

## Medidas DAX principales

```dax
Margen Operativo = [Margen Directo] - [Costo Mantenimiento] - [Costo Fijo]

Margen Neto = [Margen Operativo] - [Costo Factoring]

Costo Factoring % Venta = DIVIDE([Costo Factoring], [Subtotal Cobrado])

Flujo Neto = [Entradas] - [Salidas]

Utilizacion % = DIVIDE([Dias Operativos], [Dias])

Mediana Km por Galon = MEDIANX(ALL(dim_camion[placa]), [Km por Galon])
```

## Estructura del repositorio

```
transporte-dashboard-powerbi/
├── data/                       # 11 CSV simulados
├── python/
│   └── generar_datos_transporte.py
├── sql/
│   └── vistas_transporte.sql
├── powerbi/
│   ├── Transporte.pbix
│   └── tema_transporte.json
├── images/                     # capturas del dashboard
└── README.md
```

## Cómo reproducirlo

1. Ejecuta `python/generar_datos_transporte.py` para crear los 11 CSV (requiere `pandas` y `numpy`).
2. En SQL Server, crea la base `DemoTransporte` e importa los CSV con *Importar archivo plano*. Usa el tipo `date` para las fechas y revisa con `MIN` y `MAX` que no hayan quedado con el día y el mes invertidos (`fact_costos_fijos` es la tabla donde puede pasar).
3. Ejecuta `sql/vistas_transporte.sql` para crear las 5 vistas.
4. Abre `powerbi/Transporte.pbix` y, en *Transformar datos → Configuración de origen de datos*, apunta al nombre de tu servidor.

## Limitaciones

- Los datos son simulados: las conclusiones sirven para ilustrar el modelo, no describen ningún negocio real.
- No se modelan detracciones, sueldos administrativos ni intereses de préstamos.
- El costo del factoring de las facturas aún pendientes no está incluido.
- El retorno en vacío se carga al viaje siguiente del camión.

## Próximos pasos

- Actualización automática de los datos con refresco programado.
- Alertas de semanas con déficit proyectado y de clientes con atraso.
- Seguridad por filas (RLS) para que cada responsable vea solo su información.

## Autor

**Marlon Poma Aira** — [LinkedIn](https://linkedin.com/in/marlon-poma-aira)
