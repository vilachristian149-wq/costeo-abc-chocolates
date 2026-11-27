-- Costeo ABC, etapas 1 y 2: costo de cada actividad y tasa por unidad de inductor.
-- Etapa 1: cada cuenta de gasto se reparte entre actividades según la encuesta de tiempos.
-- Etapa 2: la tasa es el costo de la actividad dividido entre el volumen total de su inductor.
WITH costo_actividad AS (
    SELECT e.actividad,
           SUM(g.monto_usd * e.porcentaje) AS costo_usd
    FROM encuesta_actividades AS e
    JOIN gastos_indirectos AS g ON g.cuenta = e.cuenta
    GROUP BY e.actividad
),
volumen_inductor AS (
    SELECT 'MAQ' AS actividad, SUM(horas_maquina) AS volumen FROM ordenes_produccion
    UNION ALL SELECT 'INS', SUM(horas_maquina) FROM ordenes_produccion
    UNION ALL SELECT 'CAM', SUM(cambios_formato) FROM ordenes_produccion
    UNION ALL SELECT 'PLA', COUNT(*) FROM ordenes_produccion
    UNION ALL SELECT 'CAL', SUM(analisis_calidad) FROM ordenes_produccion
    UNION ALL SELECT 'PRE', SUM(presentaciones) FROM productos
    UNION ALL SELECT 'PED', COUNT(*) FROM pedidos
    UNION ALL SELECT 'DES', SUM(entregas) FROM pedidos
)
SELECT a.actividad,
       a.descripcion,
       a.inductor,
       a.nivel,
       c.costo_usd,
       v.volumen,
       c.costo_usd / v.volumen AS tasa_usd,
       c.costo_usd / SUM(c.costo_usd) OVER () AS participacion
FROM actividades AS a
JOIN costo_actividad AS c ON c.actividad = a.actividad
JOIN volumen_inductor AS v ON v.actividad = a.actividad
ORDER BY c.costo_usd DESC;
