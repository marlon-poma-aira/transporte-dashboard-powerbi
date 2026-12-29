CREATE DATABASE DemoTransporte

use DemoTransporte

--Revisión de tablas importadas
SELECT 'fact_viajes' AS tabla, COUNT(*) AS filas FROM dbo.fact_viajes                 UNION ALL
SELECT 'fact_gastos_viaje',    COUNT(*) FROM dbo.fact_gastos_viaje                    UNION ALL
SELECT 'fact_mantenimiento',   COUNT(*) FROM dbo.fact_mantenimiento                   UNION ALL
SELECT 'fact_costos_fijos',    COUNT(*) FROM dbo.fact_costos_fijos                    UNION ALL
SELECT 'fact_facturas',        COUNT(*) FROM dbo.fact_facturas                        UNION ALL
SELECT 'fact_cobros',          COUNT(*) FROM dbo.fact_cobros                          UNION ALL
SELECT 'fact_estado_flota_diario', COUNT(*) FROM dbo.fact_estado_flota_diario
order by count(*) desc;

--VISTA vw_viajes  (una fila por viaje)

CREATE OR ALTER VIEW vw_viajes AS
WITH gastos AS (
	SELECT 
		id_viaje,
		SUM(CASE WHEN categoria='Combustible' THEN monto ELSE 0 END) AS costo_combustible,
		SUM(CASE WHEN categoria='Peajes' THEN monto ELSE 0 END) AS costo_peajes,
		SUM(CASE WHEN categoria='Viaticos' THEN monto ELSE 0 END) AS costo_viaticos,
		SUM(CASE WHEN categoria='Pago conductor' THEN monto ELSE 0 END) AS costo_conductor,
		SUM(monto) AS costo_directo
	FROM fact_gastos_viaje
	GROUP BY id_viaje),
base AS (
	SELECT 
	    v.id_viaje,
        v.id_camion,  ca.placa,
        v.id_conductor, cd.conductor,
        v.id_cliente, cl.cliente, cl.rubro,
        v.id_ruta,    r.ruta, r.origen, r.destino,
        v.id_factura, v.producto,
        v.fecha_salida, v.fecha_llegada, v.fecha_cierre,
        v.toneladas, v.ocupacion_pct,
        v.km_cargado, v.km_vacio, v.km_cargado + v.km_vacio AS km_total,
        v.ingreso, v.galones,
        v.llegada_a_tiempo, v.dias_transito,
        v.horas_espera_carga, v.horas_espera_descarga,
        g.costo_combustible, g.costo_peajes, g.costo_viaticos, g.costo_conductor,
        g.costo_directo
    FROM fact_viajes v
    JOIN dim_camion ca ON v.id_camion=ca.id_camion
    JOIN dbo.dim_conductor cd ON cd.id_conductor = v.id_conductor
    JOIN dbo.dim_cliente   cl ON cl.id_cliente   = v.id_cliente
    JOIN dbo.dim_ruta      r  ON r.id_ruta       = v.id_ruta
    LEFT JOIN gastos       g  ON g.id_viaje      = v.id_viaje
    )
SELECT *,
    ingreso - costo_directo AS margen_directo,
    CAST((ingreso - costo_directo)*100 / NULLIF(ingreso,0)  AS decimal(6,2)) AS margen_directo_pct,
    CAST(km_vacio * 100 / NULLIF(km_total,0)                AS decimal(6,2)) AS pct_km_vacio,
    CAST(km_total / NULLIF(galones,0)                       AS decimal(6,2)) AS km_por_galon,
    CAST(costo_directo / NULLIF(km_total,0)                 AS decimal(8,2)) AS costo_por_km,
    CAST(ingreso / NULLIF(km_total,0)                       AS decimal(8,2)) AS ingreso_por_km
FROM base
GO

--VISTA vw_facturas  (una fila por factura)
select *
from fact_cobros
group by tipo

CREATE OR ALTER VIEW vw_facturas AS 
WITH cobros AS (
    SELECT id_factura,
           SUM(CASE WHEN tipo = 'Adelanto factoring' THEN monto_cobrado ELSE 0 END) AS adelanto_recibido,
           SUM(CASE WHEN tipo = 'Saldo neto de factoring' THEN monto_cobrado ELSE 0 END) AS saldo_recibido
    FROM fact_cobros
    GROUP BY id_factura),
base AS (
    SELECT
        f.id_factura, f.nro_factura,
        f.id_cliente, c.cliente, c.rubro, c.plazo_pago_dias, c.tasa_factoring_mensual,
        f.fecha_emision, f.fecha_vencimiento, f.fecha_adelanto, f.fecha_pago_cliente,
        f.subtotal, f.igv, f.monto_total,
        f.costo_factoring, f.dias_financiados, f.estado,
        ISNULL(co.adelanto_recibido, 0) AS adelanto_recibido,
        ISNULL(co.saldo_recibido, 0)    AS saldo_recibido,
        CAST('2026-09-30' AS date)      AS fecha_corte      -- unica fecha de corte
    FROM fact_facturas f 
    JOIN dim_cliente c ON c.id_cliente = f.id_cliente
    LEFT JOIN cobros co        ON co.id_factura = f.id_factura   -- LEFT: conserva facturas sin cobros
    ),
calc AS (
    SELECT *,
    CASE WHEN estado = 'Pendiente' AND fecha_corte > fecha_vencimiento 
         THEN DATEDIFF(DAY,fecha_vencimiento,fecha_corte) ELSE 0 END AS dias_atraso,
    CASE WHEN estado = 'Pendiente'
         THEN DATEDIFF(DAY,fecha_corte,fecha_vencimiento) ELSE 0 END AS dias_para_vencer
    FROM base
    )
SELECT
    *,
    -- Cuanto debe el cliente y cuanto falta recibir la empresa
    CASE WHEN estado = 'Pendiente' THEN monto_total ELSE 0 END                         AS monto_pendiente_cliente,
    CASE WHEN estado = 'Pendiente' THEN monto_total - adelanto_recibido ELSE 0 END     AS saldo_por_recibir_empresa,

    -- Costo del factoring como % de la venta (sin IGV)
    CAST(costo_factoring * 100.0 / NULLIF(subtotal, 0) AS decimal(6,2))                AS costo_factoring_pct,

    -- Dias que el cliente se paso del plazo (solo facturas cobradas)
    CASE WHEN estado = 'Cobrada'
         THEN DATEDIFF(DAY, fecha_vencimiento, fecha_pago_cliente) END                 AS dias_retraso_pago,

    -- Dias entre emision y adelanto de la financiera
    DATEDIFF(DAY, fecha_emision, fecha_adelanto)                                       AS dias_hasta_adelanto,

    -- Tramos de antiguedad (solo pendientes)
    CASE
        WHEN estado = 'Cobrada'   THEN 'Cobrada'
        WHEN dias_atraso = 0      THEN 'Por vencer'
        WHEN dias_atraso <= 15    THEN '1-15 dias'
        WHEN dias_atraso <= 30    THEN '16-30 dias'
        ELSE '+30 dias'
    END AS tramo_antiguedad,
    CASE
        WHEN estado = 'Cobrada'   THEN 0
        WHEN dias_atraso = 0      THEN 1
        WHEN dias_atraso <= 15    THEN 2
        WHEN dias_atraso <= 30    THEN 3
        ELSE 4
    END AS orden_tramo,

    -- Jueves de la semana de vencimiento (1900-01-04 fue jueves)
    DATEADD(DAY, (7 - (DATEDIFF(DAY, '19000104', fecha_vencimiento) % 7)) % 7, fecha_vencimiento)
        AS semana_cierre_vencimiento
FROM calc;
GO

--VISTA vw_flujo_caja  (una fila por movimiento de dinero)
CREATE OR ALTER VIEW vw_flujo_caja AS 
WITH mov AS (
    SELECT fecha_cobro AS fecha, 'Entrada' AS sentido, tipo AS concepto, monto_cobrado AS monto
    FROM fact_cobros
    UNION ALL
    SELECT fecha_pago, 'Salida', categoria, monto
    FROM fact_gastos_viaje
    UNION ALL
    SELECT fecha_pago, 'Salida', 'Mantenimiento ' + tipo, costo
    FROM fact_mantenimiento
    UNION ALL
    SELECT fecha_pago, 'Salida', concepto, monto
    FROM fact_costos_fijos
    )
SELECT
    fecha,
    sentido,
    concepto,
    monto,
    CASE WHEN sentido = 'Entrada' THEN monto ELSE -monto END AS monto_neto,
    -- Semana que cierra el jueves
    DATEADD(DAY, (7 - (DATEDIFF(DAY, '19000104', fecha) % 7)) % 7, fecha) AS semana_cierre
FROM mov
WHERE fecha <= '2026-09-30';
GO

   
/* VALIDACION vw_flujo_caja */
SELECT sentido, SUM(monto) AS total
FROM dbo.vw_flujo_caja
GROUP BY sentido;
-- ESPERADO: Entrada 14,657,521.28 | Salida 11,513,625.60

SELECT COUNT(*) AS filas, MIN(fecha_pago) AS primera, MAX(fecha_pago) AS ultima
FROM dbo.fact_costos_fijos;
-- ESPERADO: 2,100 filas | 2025-07-10 | 2026-09-10

SELECT YEAR(fecha_pago) AS anio, MONTH(fecha_pago) AS mes, COUNT(*) AS filas
FROM dbo.fact_costos_fijos
GROUP BY YEAR(fecha_pago), MONTH(fecha_pago)
ORDER BY anio, mes;
-- ESPERADO: 15 meses consecutivos (jul-2025 a sep-2026), cada uno con 140 filas
--           (los meses de 2026 tienen 140 filas igual que los de 2025)


SELECT * INTO dbo.fact_costos_fijos_bak FROM dbo.fact_costos_fijos;   -- respaldo

-- 1) fecha_pago: se invierte el día y el mes
UPDATE dbo.fact_costos_fijos
SET fecha_pago = DATEFROMPARTS(YEAR(fecha_pago), DAY(fecha_pago), MONTH(fecha_pago));

-- 2) revisa si "mes" también quedó invertida (debe ser siempre día 1)
SELECT DAY(mes) AS dia, COUNT(*) AS filas FROM dbo.fact_costos_fijos GROUP BY DAY(mes);

--Si devuelve días distintos de 1, ejecuta además:
UPDATE dbo.fact_costos_fijos
SET mes = DATEFROMPARTS(YEAR(mes), DAY(mes), MONTH(mes));




WITH semanal AS (
    SELECT
        semana_cierre,
        SUM(CASE WHEN sentido = 'Entrada' THEN monto ELSE 0 END) AS entradas,
        SUM(CASE WHEN sentido = 'Salida'  THEN monto ELSE 0 END) AS salidas
    FROM dbo.vw_flujo_caja
    WHERE semana_cierre BETWEEN '2025-09-04' AND '2026-09-24'
    GROUP BY semana_cierre
)
SELECT
    semana_cierre,
    entradas,
    salidas,
    entradas - salidas AS flujo_neto,
    SUM(entradas - salidas) OVER (ORDER BY semana_cierre ROWS UNBOUNDED PRECEDING) AS flujo_acumulado
FROM semanal
ORDER BY semana_cierre;
/* ESPERADO: 56 semanas | 15 con flujo neto negativo
             peor semana: 2025-12-11 con -140,449.69
             promedio semanal: entradas ~234 mil, salidas ~181 mil */
GO

--VISTA vw_utilizacion_camion_mes  (dias por estado, por camion y mes)
select id_camion, DATEFROMPARTS(year(fecha),month(fecha),1), count(*) dias_operativo
FROM dbo.fact_estado_flota_diario 
where estado IN ('En ruta cargado', 'En ruta vacio', 'Carga/Descarga')
group by id_camion, DATEFROMPARTS(year(fecha),month(fecha),1)
order by DATEFROMPARTS(year(fecha),month(fecha),1), dias_operativo


select *
from dbo.vw_utilizacion_camion_mes

CREATE OR ALTER VIEW dbo.vw_utilizacion_camion_mes AS
SELECT
    e.id_camion,
    c.placa,
    DATEFROMPARTS(YEAR(e.fecha), MONTH(e.fecha), 1) AS mes,
    COUNT(*)                                                                    AS dias,
    SUM(CASE WHEN e.estado = 'En ruta cargado' THEN 1 ELSE 0 END)               AS dias_en_ruta_cargado,
    SUM(CASE WHEN e.estado = 'En ruta vacio'   THEN 1 ELSE 0 END)               AS dias_en_ruta_vacio,
    SUM(CASE WHEN e.estado = 'Carga/Descarga'  THEN 1 ELSE 0 END)               AS dias_carga_descarga,
    SUM(CASE WHEN e.estado = 'Espera'          THEN 1 ELSE 0 END)               AS dias_espera,
    SUM(CASE WHEN e.estado = 'Parado'          THEN 1 ELSE 0 END)               AS dias_parado,
    SUM(CASE WHEN e.estado = 'Taller'          THEN 1 ELSE 0 END)               AS dias_taller,
    SUM(CASE WHEN e.estado IN ('En ruta cargado', 'En ruta vacio', 'Carga/Descarga')
             THEN 1 ELSE 0 END)                                                 AS dias_operativos,
    SUM(e.km_dia)                                                               AS km_gps
FROM dbo.fact_estado_flota_diario e
JOIN dbo.dim_camion c ON c.id_camion = e.id_camion
GROUP BY e.id_camion, c.placa, DATEFROMPARTS(YEAR(e.fecha), MONTH(e.fecha), 1);
GO

/* VALIDACION vw_utilizacion_camion_mes */
SELECT SUM(dias) AS dias_totales,                                              -- 13,710 (30 camiones x 457 dias)
       CAST(SUM(dias_operativos) * 100.0 / SUM(dias) AS decimal(5,1)) AS utilizacion_pct   -- 80.9
FROM dbo.vw_utilizacion_camion_mes;
GO

--VISTA vw_rentabilidad_camion_mes  (ingreso, costos y margen)
CREATE OR ALTER VIEW dbo.vw_rentabilidad_camion_mes AS
WITH mov AS (
    -- Ingresos y km (mes = mes de salida del viaje)
    SELECT id_camion, DATEFROMPARTS(YEAR(fecha_salida), MONTH(fecha_salida), 1) AS mes,
           ingreso AS ingreso, CAST(0 AS decimal(14,2)) AS costo_viaje,
           CAST(0 AS decimal(14,2)) AS costo_mantenimiento, CAST(0 AS decimal(14,2)) AS costo_fijo,
           km_cargado + km_vacio AS km, 1 AS viajes
    FROM dbo.fact_viajes
    UNION ALL
    -- Gastos del viaje (se asignan al mes de salida del viaje)
    SELECT g.id_camion, DATEFROMPARTS(YEAR(v.fecha_salida), MONTH(v.fecha_salida), 1),
           0, g.monto, 0, 0, 0, 0
    FROM dbo.fact_gastos_viaje g
    JOIN dbo.fact_viajes v ON v.id_viaje = g.id_viaje
    UNION ALL
    -- Mantenimiento (mes de ingreso al taller)
    SELECT id_camion, DATEFROMPARTS(YEAR(fecha_ingreso), MONTH(fecha_ingreso), 1),
           0, 0, costo, 0, 0, 0
    FROM dbo.fact_mantenimiento
    UNION ALL
    -- Costos fijos mensuales
    SELECT id_camion, mes, 0, 0, 0, monto, 0, 0
    FROM dbo.fact_costos_fijos
)
SELECT
    m.id_camion,
    c.placa,
    m.mes,
    SUM(m.viajes)                  AS viajes,
    SUM(m.km)                      AS km,
    SUM(m.ingreso)                 AS ingreso,
    SUM(m.costo_viaje)             AS costo_viaje,
    SUM(m.costo_mantenimiento)     AS costo_mantenimiento,
    SUM(m.costo_fijo)              AS costo_fijo,
    SUM(m.ingreso) - SUM(m.costo_viaje) - SUM(m.costo_mantenimiento) - SUM(m.costo_fijo) AS margen
FROM mov m
JOIN dbo.dim_camion c ON c.id_camion = m.id_camion
GROUP BY m.id_camion, c.placa, m.mes;
GO

/* VALIDACION vw_rentabilidad_camion_mes
   Es margen ANTES de factoring (el factoring se mide por factura, no por camion). */
SELECT SUM(ingreso) AS ingreso,        -- 13,303,656.79
       SUM(margen)  AS margen          -- aprox. 1,709,611 (12.9% del ingreso)
FROM dbo.vw_rentabilidad_camion_mes;

-- Camiones con peor margen total (esperado: el 17 aparece al final con aprox. -66 mil)
SELECT TOP 5 id_camion, placa, SUM(margen) AS margen_total
FROM dbo.vw_rentabilidad_camion_mes
GROUP BY id_camion, placa
ORDER BY margen_total ;
GO

/* =====================================================================
   7. CONSULTAS DE ANALISIS (para practicar y para preparar la reunion)
   ===================================================================== */

-- Q1. Combustible: ranking de camiones por km/galon y distancia a la mediana de la flota
--     ESPERADO: el camion 22 es el ultimo (~6.8 km/gal); la mediana ronda 7.85

WITH t AS (
    SELECT id_camion, placa,
           SUM(km_total) * 1.0 / SUM(galones) AS km_gal
    FROM dbo.vw_viajes
    GROUP BY id_camion, placa
)
SELECT RANK() OVER (ORDER BY km_gal DESC)           AS puesto,
       id_camion, placa,
       CAST(km_gal AS decimal(5,2))                 AS km_por_galon,
       CAST(km_gal - AVG(km_gal) OVER () AS decimal(5,2)) AS dif_vs_promedio
FROM t
ORDER BY puesto;


-- Q2. El camion 22: antes y despues de febrero de 2026
--     ESPERADO: ~7.91 antes y ~6.05 despues
SELECT CASE WHEN fecha_salida < '2026-02-01' THEN 'Antes de feb-2026' ELSE 'Desde feb-2026' END AS periodo,
       COUNT(*)                                         AS viajes,
       CAST(SUM(km_total) * 1.0 / SUM(galones) AS decimal(5,2)) AS km_por_galon
FROM dbo.vw_viajes
WHERE id_camion = 22
GROUP BY CASE WHEN fecha_salida < '2026-02-01' THEN 'Antes de feb-2026' ELSE 'Desde feb-2026' END;

/* dim_calendario = ADDCOLUMNS(CALENDAR(DATE(2025,07,01),DATE(2026,12,31)), "Año", YEAR([Date]),
    "Mes N", MONTH([Date]),
    "Mes", FORMAT([Date], "MMM","es-ES"),
    "AñoMes", FORMAT([Date], "yyyy-MM"),
    "Trimestre", "T" & QUARTER([Date]))

Dia Sem N = WEEKDAY(dim_calendario[Date],2)

Dia Sem = SWITCH(dim_calendario[Dia Sem N],1,"Lun",2,"Mar",3,"Mie",4, "Jue", 5, "Vie", 6, "Sáb", 7, "Dom")
    */