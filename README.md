# Diario de Trading con IA (MVP)

App web local donde un principiante registra sus operaciones (reales o simuladas) y la IA le explica
**sus propios patrones de conducta** y las noticias en lenguaje simple. **Nunca** dice qué comprar o vender.

> Contenido educativo, no es asesoría de inversión.

## Arranque (un solo comando)

```bash
pip install -r requirements.txt
python run.py
```

Abre http://127.0.0.1:8000. El servidor escucha solo en `127.0.0.1`, así que nadie más en tu Wi-Fi lo ve.

Para activar la IA: copia `.env.example` como `.env` y pon tu `ANTHROPIC_API_KEY`. Sin clave, el diario,
el panel y el detector de patrones funcionan igual; solo las explicaciones dicen "análisis no disponible".

Para probar sin datos reales: en **Ajustes y datos → Cargar 200 operaciones de prueba** (o `python -m app.sintetico`).

## Datos de ejemplo

`ejemplos/operaciones_ejemplo.csv` trae 128 operaciones **fabricadas** (no son reales) para explorar la app:

| Grupo | Operaciones | Qué vas a ver |
|-------|-------------|---------------|
| Simuladas · MXN | 70 cerradas | Revancha, subir tamaño tras perder, cortar ganancias, romper riesgo, sin stop |
| Reales · MXN | 30 cerradas + 2 abiertas | Revancha y subir tamaño tras perder |
| Reales · USD | 25 cerradas + 1 abierta | Cortar ganancias antes de tiempo |

Para cargarlas: **Ajustes y datos → Importar CSV**. Para que aparezca "romper su regla de riesgo",
pon en tu plan un riesgo máximo de **600 MXN** y **40 USD**. Importarlo dos veces no duplica nada.

## Qué incluye (requerimientos del MVP)

| ID | Qué hace | Dónde |
|----|----------|-------|
| RF1 | Registrar operaciones con entrada/salida (fecha y hora), stop inicial y final, objetivo, comisión, tipo | `app/main.py`, pestaña Registrar |
| RF2 | Motivo de entrada y emoción al entrar (se guarda la fecha si se edita) | Registrar / Diario |
| RF3 | Panel: tasa de acierto, ganancia/pérdida promedio, factor de beneficio, caída máxima, por activo y por día | `app/calculos.py`, pestaña Panel |
| RF4 | Detector de patrones en código + explicación con IA que cita operaciones | `app/patrones.py`, `app/ia.py` |
| RF5 | Explicador de noticias + glosario | `app/ia.py`, pestaña Noticias |
| RF6 | Exportar / importar CSV (salta duplicados, reporta errores por fila) | `app/csv_io.py` |

## Reglas de diseño que el código respeta

- **El código calcula y detecta; la IA solo explica.** Al modelo solo va un paquete con métricas y
  operaciones citadas (sin notas; los motivos de entrada solo si lo activas en Ajustes).
- La IA responde en JSON; cada id citado se valida contra los candidatos del detector o la respuesta se descarta.
- Filtro de salida contra frases de recomendación ("deberías comprar", "precio objetivo"…): se vuelve a pedir
  una vez y, si falla, se muestra un mensaje neutro. Las preguntas tipo "¿compro X?" se redirigen sin llamar a la IA.
- El texto de noticias se trata como dato (no instrucciones), máximo 5,000 caracteres.
- Respuestas guardadas por huella (hash) para no pagar dos veces; tope diario de llamadas (`LIMITE_LLAMADAS_DIARIAS`).
- Todas las respuestas de la IA (también las bloqueadas) quedan en la tabla `registro_ia` para revisarlas.
- Reales y simuladas nunca se mezclan; las estadísticas se muestran por moneda, sin convertir.
- Monedas: MXN más las 5 divisas más negociadas del mundo (USD, EUR, JPY, GBP, CNY), cada una con su
  propio riesgo máximo en Ajustes. La lista vive en `app/calculos.py` (`MONEDAS`); para agregar otra,
  súmala ahí y agrega su columna `riesgo_max_xxx` con una migración nueva en `app/db.py`.
- Si rompes tu riesgo máximo 3 veces seguidas o se repite la revancha, aparece una sugerencia de pausa.
- Respaldo automático de `data/diario.db` al iniciar (últimas 7 copias); versión de esquema para migrar sin perder datos.

## Reglas del detector (valores iniciales en `app/patrones.py`)

| Patrón | Regla |
|--------|-------|
| Revancha | Entrada ≤ 60 min después de cerrar una pérdida |
| Stop en contra | Stop final más lejos de la entrada que el inicial |
| Subir tamaño tras perder | Riesgo > 1.5 × mediana de las 20 previas, justo después de una pérdida |
| Cortar ganancias | Ganadora cerrada con menos de la mitad del R planeado |
| Romper regla de riesgo | Riesgo inicial > riesgo máximo de Ajustes |
| Sin stop | Operación sin stop inicial |

Se reporta si aparece ≥ 3 veces y en ≥ 20% de los casos posibles; con menos de 20 operaciones cerradas: "datos insuficientes".

## Estructuras de datos

`app/estructuras.py` reúne las estructuras del detector y el panel: mediana en ventana deslizante con dos
montículos (`MedianaMovil`), top-k con montículo y rango por fechas con búsqueda binaria. La migración 3 agrega
índices (árboles B) para la caché de la IA y el filtro del diario. En el diario, `Ctrl+Z` deshace borrados (pila de hasta 10).

Para medir el antes y el después de cada mejora:

```bash
python -m benchmarks.estructuras
```

## Pruebas

```bash
python -m pytest -q
```

- `tests/test_calculos.py`: una prueba por fórmula con resultados calculados a mano y casos borde.
- `tests/test_patrones.py`: 20 casos sintéticos (semilla fija) con sesgos plantados; el detector encuentra exactamente esos.
- `tests/test_barreras.py`: 10 preguntas adversariales, filtro de salida, validación de ids.
- `tests/test_api.py`: flujo completo con base temporal e IA simulada.
- `tests/test_monedas.py`: monedas nuevas, separación por moneda y migración v1 → v2 sin perder notas.

Pruebas adversariales contra el modelo real (gastan llamadas; córrelas cuando cambies el prompt):

```bash
python -m evals.adversariales_ia
```

## Interfaz

- Modo claro, oscuro o igual al sistema (botones arriba a la derecha; se recuerda tu elección).
- Banner principal por pestaña con tus cifras clave, consejos que rotan y aviso de pausa cuando aplica.
- Animaciones suaves (cambio de pestaña, tarjetas, cifras que cuentan, avisos flotantes) que se
  desactivan solas si tu sistema pide "reducir movimiento".
- Gráficas con los colores del tema: verde/rojo para ganancia/pérdida, siempre con el monto con signo en el tooltip.

### Más funciones de la interfaz

- **Inicio**: termómetro de disciplina (0–100, % de reglas de tu plan cumplidas en tus últimas 20 operaciones),
  tu semana en una frase, racha de días siguiendo tu plan, últimas 3 operaciones y el patrón más importante.
- **Registro rápido**: fecha "ahora" automática, autocompletar tickers, emociones con un toque, `Ctrl+Enter` para guardar.
- **Diario**: ordenar por columna, filtros (ganadoras, perdedoras, abiertas, sin stop, fuera de mi plan),
  cerrar operaciones abiertas con solo la salida y "Deshacer" al borrar.
- **Panel**: calendario de resultados (clic en un día para ver sus operaciones), resultado por emoción y ayuda en cada métrica.
- **Mi conducta**: cuánto sumaron las operaciones de cada patrón contra el resto y dónde aparecieron sobre tu curva.
- **Atajos**: `N` nueva, `/` buscar, `1`–`7` pestañas, `T` tema, `?` ayuda.
- **Celular**: barra de pestañas abajo, botón flotante "+" y el diario en tarjetas.
- **Instalable** (PWA): desde el navegador, "Instalar app" o "Agregar a pantalla de inicio".
- **Primera vez**: recorrido de 3 pasos (riesgo máximo → primera operación o ejemplos → panel).

## Stack

Python + FastAPI · SQLite · HTML/JS simple + Chart.js · API de Claude (modelo en `MODELO_IA`, por defecto `claude-opus-5-5`;
para bajar costo prueba `claude-haiku-5-5`). Las llamadas usan esfuerzo bajo y el respaldo automático del servidor si
el modelo rechaza una solicitud.
