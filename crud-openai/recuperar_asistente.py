"""
Intentar recuperar la configuración (modelo, instrucciones, herramientas) del antiguo Assistant.
La Assistants API se apagó el 26/08/2026, así que puede devolver 404.
Si responde, guarda las instrucciones en crud-openai/instrucciones_asistente.txt
"""

import json
import os
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv()

ASSISTANT_ID = os.getenv("ASSISTANT_ID", "asst_C7z5xqHOSlOFDbXWL9YaFhNR")
SALIDA = Path(__file__).resolve().parent / "instrucciones_asistente.txt"


def main():
    print(f"🔎 Consultando assistant {ASSISTANT_ID}")
    respuesta = requests.get(
        f"https://api.openai.com/v1/assistants/{ASSISTANT_ID}",
        headers={
            "Authorization": f"Bearer {os.getenv('OPENAI_API_KEY')}",
            "OpenAI-Beta": "assistants=v2",
        },
        timeout=30,
    )
    print(f"HTTP {respuesta.status_code}")

    if respuesta.status_code != 200:
        print(respuesta.text)
        return

    asistente = respuesta.json()
    print(f"Nombre:       {asistente.get('name')}")
    print(f"Modelo:       {asistente.get('model')}")
    print(f"Temperatura:  {asistente.get('temperature')}")
    print(f"Herramientas: {json.dumps(asistente.get('tools'))}")
    print(f"Recursos:     {json.dumps(asistente.get('tool_resources'))}")

    instrucciones = asistente.get("instructions") or ""
    SALIDA.write_text(instrucciones, encoding="utf-8")
    print(f"\n✅ Instrucciones ({len(instrucciones)} caracteres) guardadas en {SALIDA}")


if __name__ == "__main__":
    main()
