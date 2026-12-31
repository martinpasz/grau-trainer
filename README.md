# Grau Trainer

Prototipo local de entrenador de ajedrez: carga un PGN, evalúa las posiciones con Stockfish y muestra los momentos con mayor pérdida de evaluación. Ofrece cuatro perfiles de enseñanza y, de manera opcional, una explicación generada por OpenAI a partir de los datos del motor.

## Ejecutar en esta computadora

Hacé doble clic en `Iniciar Grau Trainer.cmd`. Se abre el navegador y el motor queda funcionando mientras la ventana de la terminal esté abierta. Python portátil, python-chess y Stockfish 19 ya están preparados en `.runtime` en esta computadora; esa carpeta no se sube al repositorio.

Para importar una partida pública de Lichess, pegá su enlace o ID en el campo de Lichess, hacé clic en «Importar partida» y después elegí tu color y analizala. Se requiere conexión a internet. También podés subir o pegar el PGN. La aplicación admite partidas de ajedrez estándar; no inicia sesión ni importa partidas privadas.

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

La profundidad es una aproximación configurable: las evaluaciones pueden cambiar con más tiempo. Los perfiles modifican la instrucción del coach, no la fuerza del motor. Se muestran tableros y líneas en notación algebraica. El sistema no incorpora todavía una biblioteca de teoría ni procesa PDF; para ello se necesita una fuente autorizada, extracción, búsqueda y citas verificables. Las respuestas de IA pueden contener errores y deben contrastarse con la posición y el motor. No se pretende inferir la causa mental de una jugada con certeza.

Las piezas son [Sahne de BarioIsCoding](https://github.com/BarioIsCoding/Sahne-Chess-Checkers-Pieces), distribuidas bajo MIT-0. Los archivos y la licencia están en `assets/sahne/`.
