import os
from dotenv import load_dotenv

# Cargar variables de entorno PRIMERO
load_dotenv()

# Configurar explícitamente que NO use Vertex AI
os.environ["GOOGLE_GENAI_USE_VERTEXAI"] = "false"

from google.adk.agents import LlmAgent
from google.adk.tools import google_search
from . import prompt

MODEL = os.getenv("MODEL", "gemini-2.0-flash-exp")  # Valor por defecto

if not MODEL:
    raise ValueError("La variable de entorno MODEL debe estar configurada")

# Agente especializado en búsqueda web
search_agent = LlmAgent(
    name="search_agent",
    model=MODEL,
    description="Agente especializado en búsqueda web que utiliza Google Search para encontrar información actualizada.",
    instruction=prompt.SEARCH_PROMPT,
    tools=[google_search],
    output_key="search_results"
)


