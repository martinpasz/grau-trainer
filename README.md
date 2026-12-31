# Grau Trainer

Prototipo local de entrenador de ajedrez: carga un PGN, evalúa las posiciones con Stockfish y permite recorrer todas las jugadas en orden desde la posición inicial. Ofrece cuatro perfiles de enseñanza y, de manera opcional, una explicación de cada jugada generada por OpenAI a partir de los datos del motor.

## Ejecutar en esta computadora

Hacé doble clic en `Iniciar Grau Trainer.cmd`. Se abre el navegador y el motor queda funcionando mientras la ventana de la terminal esté abierta. Python portátil, python-chess y Stockfish 19 ya están preparados en `.runtime` en esta computadora; esa carpeta no se sube al repositorio.

Para importar una partida pública de Lichess, pegá su enlace o ID en el campo de Lichess, hacé clic en «Importar partida» y después elegí tu color y analizala. Se requiere conexión a internet. También podés subir o pegar el PGN. La aplicación admite partidas de ajedrez estándar; no inicia sesión ni importa partidas privadas.

Las aperturas se identifican localmente por posición usando la base abierta [chess-openings de Lichess](https://github.com/lichess-org/chess-openings) (CC0), incluida en `assets/openings`. Si no existe un nombre para la posición actual se muestra la última apertura reconocida. La base da nombres y ECO, no estadísticas de partidas ni una valoración de las jugadas. El explorador en vivo de Lichess requiere autenticación y no está conectado en esta versión.

## Libros de teoría

Colocá los PDF en `teoria/` y abrí `Actualizar libros.cmd` para crear o actualizar un índice local por página. Si los archivos son escaneados, se necesita `pdftoppm` y Tesseract con idioma inglés; en esta computadora se preparó Tesseract dentro de `.runtime`. El OCR puede tardar varios minutos y se puede reanudar. En otras computadoras instalá ambas herramientas, ponelas en PATH y ejecutá `python theory.py`.

El análisis muestra referencias que coinciden con ciertos temas presentes en la posición. Son sugerencias de lectura, no una demostración de que el concepto explique la jugada. La numeración corresponde a las páginas del PDF, que pueden diferir del número impreso. Los PDF y su índice no se incluyen en GitHub. Al activar el coach de IA, fragmentos breves de los libros pueden enviarse a OpenAI junto al análisis. El OCR puede contener errores y no interpreta de manera fiable los diagramas.

## Ejecutar en otra computadora

Requisitos: Python 3.10 o posterior, Stockfish instalado y disponible en PATH (o su ruta completa en `STOCKFISH_PATH`). En una terminal:

```sh
python -m venv .venv
```

Activar el entorno (`.venv\Scripts\activate` en Windows o `source .venv/bin/activate` en macOS/Linux), y luego:

```sh
pip install -r requirements.txt
python app.py
```

Abrir http://127.0.0.1:8000. Para habilitar la explicación con IA, configurar `OPENAI_API_KEY` como variable de entorno antes de iniciar el servidor; opcionalmente configurar `OPENAI_MODEL`. La clave queda en el servidor, nunca en el navegador. Las llamadas a la API pueden tener costo y envían los datos de la partida y del análisis al proveedor cuando se selecciona la opción de IA. Sin clave, Stockfish funciona igual.

El servidor está limitado a localhost y es para uso personal. Antes de publicarlo hacen falta un servicio de despliegue, autenticación, límites de uso y concurrencia, protección contra abuso y una política de privacidad. GitHub Pages por sí solo no ejecuta este servidor. Stockfish es software GPL: respetar su licencia y obligaciones de distribución si se distribuye junto con la aplicación.

## Alcance

La profundidad es una aproximación configurable: las evaluaciones pueden cambiar con más tiempo. Los perfiles modifican la instrucción del coach, no la fuerza del motor. Se muestran tableros y líneas en notación algebraica. Las referencias teóricas son coincidencias aproximadas por tema, no un análisis completo de la partida. Las respuestas de IA pueden contener errores y deben contrastarse con la posición y el motor. No se pretende inferir la causa mental de una jugada con certeza.

## Chat con el entrenador

Seleccioná una jugada para ver observaciones calculadas localmente y hacer preguntas. Para generar respuestas conversacionales, configurá `OPENAI_API_KEY` como variable de entorno antes de iniciar `app.py` (por ejemplo, en PowerShell: `$env:OPENAI_API_KEY = "tu_clave"`; luego `.runtime\python\python.exe app.py --open`). No pegues la clave en el chat ni la guardes en el repositorio. El uso de la API puede tener costo. Una suscripción de ChatGPT no configura automáticamente la API. Las posiciones, preguntas, historial de esa jugada y fragmentos pertinentes de los libros se envían a OpenAI al preguntar; las observaciones automáticas se calculan localmente. La conversación se mantiene en la pestaña y se pierde al recargarla.

Las piezas son [Sahne de BarioIsCoding](https://github.com/BarioIsCoding/Sahne-Chess-Checkers-Pieces), distribuidas bajo MIT-0. Los archivos y la licencia están en `assets/sahne/`.
