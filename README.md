@"

\# Planificación multiobjetivo de rutas de drones



\## Descripción



Proyecto desarrollado para la Actividad 2 de la asignatura Diseño Avanzado de Algoritmos.



El objetivo es planificar rutas de drones en entornos urbanos considerando tres criterios:

\- Minimizar la distancia recorrida.

\- Reducir el riesgo asociado a las zonas restringidas.

\- Minimizar el número de paradas de recarga.



Se consideran restricciones geométricas, zonas de exclusión aérea y capacidad de batería.



\## Algoritmos implementados



1\. \*\*Branch and Bound:\*\* búsqueda con poda y comparación multiobjetivo.

2\. \*\*Heurística geométrica:\*\* construcción voraz de rutas mediante comprobación de segmentos y restricciones.

3\. \*\*Recocido simulado:\*\* metaheurística que parte de una solución inicial heurística e intenta mejorarla.



\## Estructura del proyecto



\- `exact\_bb/`: implementación de Branch and Bound.

\- `geo\_heuristic/`: heurística geométrica.

\- `metaheuristic/`: recocido simulado.

\- `instances/`: instancias de 10, 15, 20 y 25 destinos.

\- `results/`: mediciones y soluciones obtenidas.

\- `plots/`: gráficas de los resultados.

\- `common.py`: funciones comunes de geometría, costes y validación.

\- `generar\_instancias.py`: generación de instancias.

\- `medir\_rendimiento.py`: ejecución de experimentos y medición.

\- `generar\_graficas.py`: generación de gráficas.

\- `verificar\_csv.py`: comprobación de las soluciones guardadas.

\- `verificar\_ruta.py`: verificación de rutas.

\- `test\_common.py`: pruebas de las funciones comunes.



\## Requisitos



\- Python 3.14 o compatible.

\- Matplotlib 3.11 o compatible.



Instalación de la dependencia gráfica:



```bash

py -m pip install matplotlib

