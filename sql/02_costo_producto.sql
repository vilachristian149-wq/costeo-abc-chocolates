-- Costo de fabricación y margen bruto por producto con los dos métodos.
-- Tradicional: los gastos de fábrica se reparten por hora de mano de obra directa (MOD).
-- ABC: cada producto paga las actividades que consume, a la tasa de tasas_actividad.
WITH tasa_tradicional AS (
    SELECT (SELECT SUM(monto_usd) FROM gastos_indirectos WHERE tipo = 'Fábrica')
           / (SELECT SUM(horas_mod) FROM ordenes_produccion) AS tasa_cif_hora_mod
),
tasa AS (
    SELECT actividad, tasa_usd FROM tasas_actividad
),
produccion AS (
    SELECT sku,
           SUM(kg) AS kg,
           SUM(horas_mod) AS horas_mod,
           SUM(horas_maquina) AS horas_maquina,
           SUM(cambios_formato) AS cambios,
           COUNT(*) AS ordenes,
           SUM(analisis_calidad) AS analisis
    FROM ordenes_produccion
    GROUP BY sku
),
ventas_sku AS (
    SELECT sku, SUM(venta_neta_usd) AS venta_neta_usd
    FROM ventas
    GROUP BY sku
),
costo AS (
    SELECT p.sku,
           p.producto,
           p.familia,
           pr.kg,
           v.venta_neta_usd,
           pr.kg * p.materiales_usd_kg AS materiales_usd,
           pr.horas_mod * (SELECT valor FROM parametros WHERE nombre = 'tarifa_mod_usd_hora') AS mod_usd,
           pr.horas_mod * (SELECT tasa_cif_hora_mod FROM tasa_tradicional) AS cif_tradicional_usd,
           pr.horas_maquina * ((SELECT tasa_usd FROM tasa WHERE actividad = 'MAQ')
                               + (SELECT tasa_usd FROM tasa WHERE actividad = 'INS'))
             + pr.cambios * (SELECT tasa_usd FROM tasa WHERE actividad = 'CAM')
             + pr.ordenes * (SELECT tasa_usd FROM tasa WHERE actividad = 'PLA')
             + pr.analisis * (SELECT tasa_usd FROM tasa WHERE actividad = 'CAL')
             + p.presentaciones * (SELECT tasa_usd FROM tasa WHERE actividad = 'PRE') AS cif_abc_usd
    FROM productos AS p
    JOIN produccion AS pr ON pr.sku = p.sku
    JOIN ventas_sku AS v ON v.sku = p.sku
)
SELECT sku,
       producto,
       familia,
       kg,
       venta_neta_usd,
       materiales_usd + mod_usd + cif_tradicional_usd AS costo_tradicional_usd,
       materiales_usd + mod_usd + cif_abc_usd AS costo_abc_usd,
       (materiales_usd + mod_usd + cif_tradicional_usd) / kg AS costo_tradicional_usd_kg,
       (materiales_usd + mod_usd + cif_abc_usd) / kg AS costo_abc_usd_kg,
       1 - (materiales_usd + mod_usd + cif_tradicional_usd) / venta_neta_usd AS margen_tradicional_pct,
       1 - (materiales_usd + mod_usd + cif_abc_usd) / venta_neta_usd AS margen_abc_pct,
       RANK() OVER (ORDER BY 1 - (materiales_usd + mod_usd + cif_tradicional_usd) / venta_neta_usd DESC)
           AS ranking_tradicional,
       RANK() OVER (ORDER BY 1 - (materiales_usd + mod_usd + cif_abc_usd) / venta_neta_usd DESC) AS ranking_abc
FROM costo
ORDER BY venta_neta_usd DESC;
