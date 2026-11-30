# Evaluación histórica del simulador

Se simula desde el primer día de cada mes de 2021 y 2022, 24 cortes fijos. Hospitalización general y UCI se evalúan con el error absoluto medio diario en camas. El error de fecha del pico es la distancia en días entre los primeros máximos de cada ventana, incluidos sus extremos. Para muertes se usa el error absoluto del total nuevo del período. El CSV muestra cada corte, la media por horizonte y el número de cortes comparables por indicador.

La referencia de ocupación mantiene el último valor observado. La de muertes mantiene el promedio diario de la semana anterior. Si una ventana carece de un valor necesario para una comparación, se omiten ambos resultados de ese indicador. Una celda vacía significa dato insuficiente.

El ajuste de Stan mira hacia adelante 14 días. Para cada corte se toma el estado ajustado 30 días antes y las fracciones hospitalarias y el Rt medios de las siete filas que terminan en esa fecha. El simulador propaga ese estado hasta el corte, ajusta sala y UCI a los registros de ese día compensando el cambio en infecciosos y susceptibles, y calcula los días posteriores. Se mantiene el mismo objetivo Rt, se permiten 5.000 camas UCI para evitar imponer un límite histórico desconocido y se mantiene la vacunación diaria media (esquema completo más refuerzos) de la semana que termina en cada inicio de integración. Son supuestos de esta evaluación.

Se usan los archivos históricos archivados hoy. El margen temporal evita usar filas ajustadas con la ventana futura evaluada, aunque los archivos pueden incluir revisiones posteriores de los registros. Los resultados describen este escenario retrospectivo. Los picos se refieren a la ventana evaluada y pueden caer en el primer o último día.

Desde la raíz del backend, ejecutar `python tests/model/historical_evaluation.py` con NumPy y SciPy. El programa escribe los resultados en CSV en la salida estándar. [Resultados por corte](evaluacion-historica.csv).
