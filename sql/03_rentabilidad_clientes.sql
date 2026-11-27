-- Utilidad por cliente con costeo ABC y curva de ballena.
-- Margen de lo que compra (a costo ABC por kg) menos el costo de atenderlo: pedidos y entregas.
WITH compras AS (
    SELECT v.cliente,
           SUM(v.kg) AS kg,
           SUM(v.venta_neta_usd) AS venta_neta_usd,
           SUM(v.kg * c.costo_abc_usd_kg) AS costo_producto_usd
    FROM ventas AS v
    JOIN costo_producto AS c ON c.sku = v.sku
    GROUP BY v.cliente
),
servicio AS (
    SELECT cliente,
           COUNT(*) AS pedidos,
           SUM(entregas) AS entregas
    FROM pedidos
    GROUP BY cliente
),
utilidad AS (
    SELECT cl.cliente,
           cl.descripcion,
           cl.canal,
           co.kg,
           co.venta_neta_usd,
           co.costo_producto_usd,
           s.pedidos,
           s.entregas,
           s.pedidos * (SELECT tasa_usd FROM tasas_actividad WHERE actividad = 'PED')
             + s.entregas * (SELECT tasa_usd FROM tasas_actividad WHERE actividad = 'DES') AS costo_servir_usd
    FROM clientes AS cl
    JOIN compras AS co ON co.cliente = cl.cliente
    JOIN servicio AS s ON s.cliente = cl.cliente
)
SELECT cliente,
       descripcion,
       canal,
       venta_neta_usd,
       costo_producto_usd,
       costo_servir_usd,
       venta_neta_usd - costo_producto_usd - costo_servir_usd AS utilidad_usd,
       (venta_neta_usd - costo_producto_usd - costo_servir_usd) / venta_neta_usd AS margen_pct,
       kg / pedidos AS kg_por_pedido,
       SUM(venta_neta_usd - costo_producto_usd - costo_servir_usd)
           OVER (ORDER BY venta_neta_usd - costo_producto_usd - costo_servir_usd DESC
                 ROWS UNBOUNDED PRECEDING)
         / SUM(venta_neta_usd - costo_producto_usd - costo_servir_usd) OVER () AS utilidad_acumulada_pct
FROM utilidad
ORDER BY utilidad_usd DESC;
