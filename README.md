# Asistente LLM de Voz (Jarvis)

Este es un asistente de voz basado en Python que utiliza **Vosk** para el reconocimiento de voz y un **Modelo de Lenguaje Grande (LLM) local** a través de Ollama para la interpretación avanzada de comandos. Utiliza la entrada de audio en tiempo real y responde por voz mediante eSpeak.

---

## Dependencias del Sistema

Las siguientes herramientas deben estar instaladas y accesibles en tu sistema operativo:

* **FFmpeg:** Necesario para capturar y preprocesar el audio del micrófono.
    * *Comando de ejemplo para Debian/Ubuntu:* `sudo apt install ffmpeg`
* **eSpeak-ng (o eSpeak):** Necesario para la síntesis de voz (Text-to-Speech) del asistente.
    * *Comando de ejemplo para Debian/Ubuntu:* `sudo apt install espeak-ng`
* **Servicio Ollama:** El servidor de Ollama debe estar corriendo en `http://localhost:11434` con el modelo LLM especificado cargado.

---

## Dependencias de Python

Instala las siguientes librerías de Python. Se recomienda usar un entorno virtual.

```bash
pip install vosk requests
