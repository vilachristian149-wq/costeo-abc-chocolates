# Costeo ABC y rentabilidad en una planta de chocolates

> **Caso sintético.** Los datos son simulados y la empresa es ficticia. Los clientes se identifican por
> código y tipo de negocio, sin nombres reales.

## El problema

Una planta de chocolates vende diez productos a dieciséis clientes: coberturas y cacao en polvo a granel
para la industria, tabletas para supermercados y tiendas, una marca blanca para una cadena, bombones y una
caja navideña. Reparte sus USD 2.5 millones de gastos de fábrica según las horas de mano de obra directa
de cada producto, y sus gastos de venta como un porcentaje parejo de la venta.

Con ese método, todos los productos y todos los clientes parecen rentables. Los bombones tienen 34 % de
margen, empatados con la tableta 70 % como los productos más rentables. La gerencia quiere crecer en
bombones y en marca blanca.

## La propuesta

Costear con **ABC (costeo basado en actividades)** para ver qué cuesta realmente cada producto y cada cliente:

1. **De las cuentas a las actividades.** Una encuesta de tiempos reparte cada cuenta de gasto entre ocho
   actividades: operar máquinas, cambiar formato, planear órdenes, controlar calidad, mantener
   presentaciones, sostener la planta, atender pedidos y despachar.
2. **De las actividades a los productos y clientes.** Cada actividad tiene un inductor (horas máquina,
   cambios de formato, órdenes, análisis, presentaciones, pedidos, entregas) y una tasa por unidad.
3. **Rentabilidad por producto y por cliente** con los dos métodos, sobre el mismo gasto total.
4. **Escenarios de mejora** valorizados a la tasa de cada actividad.

## Resultados

### Productos

| Producto | Margen con el método actual | Margen con ABC | Costo ABC frente al actual |
|---|---:|---:|---:|
| Tableta 70 %, 80 g | 33.6 % | 40.7 % | −11 % |
| Tableta de leche, 80 g | 27.7 % | 35.6 % | −11 % |
| Cobertura 70 % a granel | 23.9 % | 25.7 % | −2 % |
| Nibs cubiertos, 150 g | 27.8 % | 24.5 % | +5 % |
| Tableta con aguaymanto, 80 g | 30.9 % | 23.7 % | +10 % |
| Cobertura de leche a granel | 21.3 % | 23.2 % | −2 % |
| Cacao en polvo, saco de 25 kg | 20.6 % | 21.6 % | −1 % |
| **Bombones surtidos, caja de 12** | **33.6 %** | **−6.3 %** | **+60 %** |
| **Tableta marca blanca** | **10.4 %** | **−9.9 %** | **+23 %** |
| **Caja navideña surtida** | **21.3 %** | **−11.9 %** | **+42 %** |

![Margen por producto](outputs/charts/01_margen_producto.png)

El método actual carga los gastos según la mano de obra, pero lo que encarece a los bombones no es la mano
de obra: son lotes de 110 kg que exigen 18 cambios de formato por tonelada, cien veces más que la cobertura
a granel, más ocho presentaciones con sus artes y registros sanitarios. Los tres productos que pierden
dinero suman 9 % de la venta y restan USD 108K al margen.

![Costo por actividad](outputs/charts/03_actividades.png)

### Clientes

Los siete clientes más rentables, todos industriales, de exportación o la cadena de supermercados B,
generan el 88 % de la utilidad. La cadena de supermercados A es la sexta más rentable con el método actual
(USD 178K) y la única que pierde dinero con ABC (USD −17K): compra la marca blanca y cada pedido se entrega
en seis locales.

![Utilidad por cliente](outputs/charts/02_utilidad_clientes.png)

### Escenarios

| Medida | Impacto anual |
|---|---:|
| Lote mínimo: duplicar el lote de bombones, caja navideña, marca blanca y aguaymanto | USD 240K |
| Pedido mínimo: 30 % menos pedidos y entregas en supermercados y tiendas | USD 172K |
| Subir 12 % el precio de la marca blanca, con el mismo volumen | USD 90K |
| **Total** | **USD 502K (+20 % de la utilidad)** |

![Escenarios](outputs/charts/04_escenarios.png)

Las dos primeras medidas liberan capacidad: horas de cambio de formato, de planeamiento, de laboratorio,
de despacho y de atención. Ese costo solo se vuelve ahorro si la empresa ajusta esa capacidad o la usa para
vender más.

### ¿Depende de la encuesta de tiempos?

En parte. La encuesta es el supuesto más débil del ABC. Si las actividades de lote pesaran 25 % menos de lo
que dice la encuesta, la marca blanca seguiría perdiendo dinero, la caja navideña quedaría en equilibrio y
los bombones pasarían a ganar 7 %. Antes de decidir sobre bombones y caja navideña conviene medir con
registros reales cuánto duran los cambios de formato. El análisis está en el notebook 02.

## Notebooks

| Notebook | Contenido |
|---|---|
| [01_datos_sql](notebooks/01_datos_sql.ipynb) | Ventas por canal, complejidad por producto y costeo ABC en SQL, validado frente a pandas |
| [02_costeo_abc](notebooks/02_costeo_abc.ipynb) | Costeo paso a paso, comparación de métodos y sensibilidad a la encuesta |
| [03_clientes_escenarios](notebooks/03_clientes_escenarios.ipynb) | Utilidad por cliente, curva de ballena, costo de servir y escenarios |

## Cómo se calcula

- **Método actual:** gastos de fábrica / horas de MOD del año = USD 44.81 por hora de MOD. Los gastos de
  venta se reparten como 4.9 % de la venta neta.
- **Etapa 1 del ABC:** costo de la actividad = Σ (monto de la cuenta × % de la encuesta).
- **Etapa 2 del ABC:** tasa = costo de la actividad / volumen total de su inductor.
- **Costo ABC del producto:** materiales + MOD + Σ (tasa × inductor que consume).
- **Utilidad del cliente:** venta neta − costo ABC de lo que compra − pedidos × tasa − entregas × tasa.
- Los dos métodos reparten el mismo gasto: el costo total y la utilidad total son iguales; cambia a quién
  se le asigna.

## Herramientas

| Herramienta | Uso en el proyecto |
|---|---|
| **SQL (SQLite)** | Tasas por actividad, costo por producto y curva de ballena con funciones de ventana (`sql/`) |
| **Python** | Datos sintéticos, costeo con los dos métodos, escenarios y gráficos (`src/`) |
| **Excel** | Modelo con fórmulas vivas: cambiar un gasto, la encuesta o un inductor recalcula todo (`excel/`) |
| **Power BI** | Modelo en estrella listo para el tablero (`powerbi/`) |
| **Jupyter** | Tres notebooks que recorren el análisis paso a paso (`notebooks/`) |
| **pytest** | Pruebas de conciliación: todo el gasto llega a las actividades y los dos métodos suman lo mismo (`tests/`) |

Los resultados se calculan dos veces, en SQL y en pandas, y coinciden. El Excel recalcula los mismos
valores con sus propias fórmulas.

## Estructura

```
├── data/
│   ├── raw/           maestros, pedidos, ventas, órdenes de producción, gastos y encuesta
│   └── processed/     tasas, costo por producto, utilidad por cliente y escenarios
├── notebooks/         01 SQL, 02 costeo ABC, 03 clientes y escenarios
├── sql/               consultas de tasas, costo por producto y rentabilidad por cliente
├── src/               pipeline en Python
├── excel/             modelo con fórmulas
├── powerbi/           datos en estrella
├── outputs/           gráficos
└── tests/             pruebas
```

## Cómo reproducirlo

```bash
pip install -r requirements.txt
python src/run_all.py
python -m pytest
```

Todo el caso se regenera con la semilla fija de `src/config.py`, donde también están los supuestos.

## Autor

**Christian Vila Ramos** · Bachiller en Ingeniería Industrial, Universidad de Lima ·
[LinkedIn](https://www.linkedin.com/in/christianvilaramos/)
