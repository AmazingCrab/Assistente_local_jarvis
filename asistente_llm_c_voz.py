import os
import sys
import vosk
import json
import subprocess
import time
import requests
from datetime import datetime

#   Dependencia de sistema:   espeak-ng

# Configuración
MODEL_PATH = "model-es"
SAMPLERATE = 16000
FFMPEG_BIN = "ffmpeg"
OLLAMA_URL = "http://localhost:11434/api/generate"

FFMPEG_COMMAND = [
    FFMPEG_BIN,
    '-f', 'pulse', '-i', 'default', '-ar', str(SAMPLERATE), '-ac', '1',
    '-af', 'highpass=f=100,lowpass=f=3500,afftdn=nf=-20,volume=1.8,loudnorm',
    '-f', 's16le', 'pipe:1'
]

def hablar(texto, voz="es", velocidad=120, pitch=50):
    """Hace que el asistente hable usando eSpeak"""
    try:
        comando = [
            'espeak', '-v', voz, 
            '-s', str(velocidad),     # Velocidad (80-400)
            '-p', str(pitch),         # Tono (0-99)
            texto
        ]
        subprocess.run(comando, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except Exception as e:
        print(f"❌ Error al hablar: {e}")
        return False

def consultar_llm(prompt, modelo="llama3.2:1b"):
    """Consulta la LLM local para entender la intención"""
    try:
        payload = {
            "model": modelo,
            "prompt": f"""Analiza esta frase y responde SOLO con JSON:
            Frase: "{prompt}"
            
            Responde con: {{"comando": "hora|fecha|apagar|saludo|calculadora|otro", "confianza": 0.0-1.0}}
            
            Comandos disponibles:
            - hora: cuando piden la hora
            - fecha: cuando piden la fecha  
            - apagar: cuando dicen detener, parar, cerrar
            - saludo: cuando saludan o dicen hola
            - calculadora: cuando mencionan cálculos
            - otro: cualquier otra cosa""",
            "stream": False
        }
        
        response = requests.post(OLLAMA_URL, json=payload, timeout=10)
        if response.status_code == 200:
            return response.json().get("response", "{}")
        else:
            return '{"comando": "otro", "confianza": 0.0}'
    except Exception as e:
        print(f"❌ Error LLM: {e}")
        return '{"comando": "otro", "confianza": 0.0}'

def ejecutar_comando_con_voz(texto):
    """Ejecuta comando y responde con voz"""
    print(f"🧠 Analizando: '{texto}'")
    
    # Consultar LLM para entender intención
    respuesta_llm = consultar_llm(texto)
    
    try:
        analisis = json.loads(respuesta_llm)
        comando = analisis.get("comando", "otro")
        confianza = analisis.get("confianza", 0.0)
        
        print(f"🎯 LLM detectó: {comando} (confianza: {confianza:.2f})")
        
        if confianza > 0.6:
            if comando == "hora":
                hora = datetime.now().strftime("%H:%M")
                mensaje = f"Son las {hora}"
                print(f"🕐 {mensaje}")
                hablar(mensaje)
                return "continuar"
                
            elif comando == "fecha":
                fecha = datetime.now().strftime("%d de %B de %Y")
                mensaje = f"Hoy es {fecha}"
                print(f"📅 {mensaje}")
                hablar(mensaje)
                return "continuar"
                
            elif comando == "saludo":
                mensaje = "¡Hola! Soy Jarvis, tu asistente personal"
                print(f"👋 {mensaje}")
                hablar(mensaje)
                return "continuar"
                
            elif comando == "apagar":
                mensaje = "Hasta luego, apagando el sistema"
                print(f"🛑 {mensaje}")
                hablar(mensaje)
                return "apagar"
                
            elif comando == "calculadora":
                mensaje = "Abriendo la calculadora"
                print(f"🧮 {mensaje}")
                hablar(mensaje)
                os.system("gnome-calculator &")
                return "continuar"
    
    except json.JSONDecodeError:
        print("❌ LLM no respondió JSON válido")
    
    # Fallback a detección simple
    texto_lower = texto.lower()
    if "hora" in texto_lower:
        hora = datetime.now().strftime("%H:%M")
        mensaje = f"Son las {hora}"
        print(f"🕐 {mensaje}")
        hablar(mensaje)
    elif "fecha" in texto_lower:
        fecha = datetime.now().strftime("%d de %B de %Y")
        mensaje = f"Hoy es {fecha}"
        print(f"📅 {mensaje}")
        hablar(mensaje)
    elif any(palabra in texto_lower for palabra in ["hola", "buenos días", "buenas tardes"]):
        mensaje = "¡Hola! ¿En qué puedo ayudarte?"
        print(f"👋 {mensaje}")
        hablar(mensaje)
    elif any(palabra in texto_lower for palabra in ["apagar", "detener", "parar"]):
        mensaje = "Hasta luego, apagando el sistema"
        print(f"🛑 {mensaje}")
        hablar(mensaje)
        return "apagar"
    else:
        mensaje = "No entendí el comando, por favor repite"
        print(f"❓ {mensaje}")
        hablar(mensaje)
    
    return "continuar"

def main():
    if not os.path.exists(MODEL_PATH):
        print(f"❌ Error: No encuentro el modelo Vosk en '{MODEL_PATH}'")
        sys.exit(1)

    print("🤖 Cargando asistente con voz...")
    try:
        model = vosk.Model(MODEL_PATH)
        rec = vosk.KaldiRecognizer(model, SAMPLERATE)
        rec.SetWords(True)
    except Exception as e:
        print(f"❌ Falló la carga Vosk: {e}")
        sys.exit(1)

    # Mensaje de bienvenida con voz
    hablar("Sistema de asistencia Jarvis activado")
    print("✅ Jarvis activado. Di 'Jarvis' seguido de un comando...")

    try:
        process = subprocess.Popen(FFMPEG_COMMAND, stdout=subprocess.PIPE, bufsize=8192)
        
        while True:
            data = process.stdout.read(4000)
            if not data:
                break
                
            if rec.AcceptWaveform(data):
                resultado = json.loads(rec.Result())
                texto = resultado.get("text", "").strip()
                
                if texto and any(palabra in texto.lower() for palabra in ["jarvis", "asistente"]):
                    print(f"\n📝 DETECTADO: '{texto}'")
                    accion = ejecutar_comando_con_voz(texto)
                    if accion == "apagar":
                        break
            
            # Feedback en tiempo real
            partial = json.loads(rec.PartialResult()).get("partial", "")
            if partial and any(palabra in partial.lower() for palabra in ["jarvis", "asistente"]):
                print(f"🎙️ Escuchando: {partial}", end='\r')

    except KeyboardInterrupt:
        print("\n\n🛑 Asistente detenido.")
    finally:
        if 'process' in locals():
            process.terminate()
        hablar("Sistema apagado")
        print("👋 Asistente finalizado")

if __name__ == "__main__":
    main()