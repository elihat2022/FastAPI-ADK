import os
import asyncio
import uuid
import logging
from typing import Optional
from dotenv import load_dotenv

# Cargar variables de entorno PRIMERO
load_dotenv()

# Configurar explícitamente que NO use Vertex AI
os.environ["GOOGLE_GENAI_USE_VERTEXAI"] = "false"

from multi_tool_agent import search_agent
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
from pydantic import BaseModel
from google.adk.agents import LlmAgent
from google.adk.tools.agent_tool import AgentTool
from google.adk.sessions import InMemorySessionService
from google.adk.runners import Runner
from google.genai import types

app = FastAPI(
    title="Agente de Búsqueda Web",
    description="API para procesar consultas usando un agente coordinador con capacidades de búsqueda web",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Configurar CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # En producción, especifica los dominios permitidos
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configurar logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

MODEL = os.getenv("MODEL", "gemini-2.0-flash")  # Valor por defecto

if not MODEL:
    logger.error("La variable de entorno MODEL no está configurada")
    raise ValueError("Debes configurar la variable de entorno MODEL")

logger.info(f"Usando modelo: {MODEL}")

# Configurar servicio de sesión
session_service = InMemorySessionService()
APP_NAME = "search_coordinator_app"

# Agente coordinador que maneja la delegación de tareas
agent_coordinator = LlmAgent(
    model=MODEL,
    name="agent_coordinator",
    description="Agente coordinador para manejar consultas y delegar tareas a agentes especializados",
    instruction="""
    Eres el agente coordinador principal. Tu responsabilidad es analizar las consultas del usuario y delegarlas al agente especializado apropiado.

    **Agentes especializados disponibles:**
    - search_agent: Maneja búsquedas web para información actualizada, noticias, datos específicos, etc.

    **Instrucciones:**
    1. Analiza la consulta del usuario cuidadosamente
    2. Si la consulta requiere información actualizada, específica o datos de internet, delega al 'search_agent'
    3. Para consultas generales que no requieren búsqueda web, responde directamente
    4. Siempre proporciona respuestas útiles y precisas
    """,
    tools=[AgentTool(agent=search_agent)]
)

# Configurar runner
runner = Runner(
    agent=agent_coordinator,
    app_name=APP_NAME,
    session_service=session_service
)

class QueryRequest(BaseModel):
    query: str

class QueryResponse(BaseModel):
    query: str
    response: str
    status: str
    session_id: str
    processing_time: Optional[float] = None

async def process_agent_query(query: str, user_id: str, session_id: str):
    """Procesa una consulta usando el agente coordinador"""
    import time
    start_time = time.time()
    
    try:
        logger.info(f"Procesando consulta: '{query[:100]}...' para usuario {user_id}")
        
        # Crear contenido del mensaje
        content = types.Content(role='user', parts=[types.Part(text=query)])
        
        final_response_text = "El agente no produjo una respuesta final."
        event_count = 0
        
        # Ejecutar el agente de forma asíncrona
        async for event in runner.run_async(
            user_id=user_id, 
            session_id=session_id, 
            new_message=content
        ):
            event_count += 1
            logger.debug(f"Evento {event_count}: {type(event).__name__}")
            
            if event.is_final_response():
                if event.content and event.content.parts:
                    final_response_text = event.content.parts[0].text
                    logger.info("Respuesta final obtenida del agente")
                elif event.actions and event.actions.escalate:
                    final_response_text = f"Agente escalado: {event.error_message or 'Sin mensaje específico.'}"
                    logger.warning("El agente escaló la consulta")
                break
        
        processing_time = time.time() - start_time
        logger.info(f"Consulta procesada exitosamente en {processing_time:.2f} segundos")
        
        return final_response_text, processing_time
    
    except Exception as e:
        processing_time = time.time() - start_time
        logger.error(f"Error procesando consulta después de {processing_time:.2f} segundos: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error procesando consulta: {str(e)}")

@app.get("/")
def read_root():
    return {
        "message": "API del Agente Coordinador está funcionando", 
        "version": "1.0",
        "status": "online",
        "endpoints": {
            "GET /": "Información de la API",
            "GET /health": "Estado de la aplicación",
            "GET /docs": "Documentación interactiva de la API",
            "POST /query": "Procesar consulta con el agente coordinador",
            "POST /query/debug": "Procesar consulta con información de debug"
        }
    }

@app.get("/health")
def health_check():
    return {
        "status": "healthy", 
        "agent": agent_coordinator.name,
        "model": MODEL,
        "session_service": "InMemorySessionService"
    }

@app.get("/test")
def test_endpoint():
    """Endpoint de prueba simple"""
    return {
        "message": "Test endpoint funcionando correctamente",
        "timestamp": "2025-08-19",
        "test": True
    }

@app.post("/query", response_model=QueryResponse)
async def process_query(body: QueryRequest):
    """Procesa una consulta usando el agente coordinador"""
    if not body.query.strip():
        raise HTTPException(status_code=400, detail="La consulta no puede estar vacía")
    
    try:
        # Generar IDs únicos para el usuario y sesión
        user_id = "user_api"
        session_id = str(uuid.uuid4())
        
        logger.info(f"Nueva consulta recibida - Session ID: {session_id}")
        
        # Crear sesión
        await session_service.create_session(
            app_name=APP_NAME,
            user_id=user_id,
            session_id=session_id
        )
        
        # Procesar la consulta
        response, processing_time = await process_agent_query(body.query, user_id, session_id)
        
        return QueryResponse(
            query=body.query,
            response=response,
            status="success",
            session_id=session_id,
            processing_time=processing_time
        )
    
    except HTTPException:
        # Re-raise HTTPExceptions tal como están
        raise
    except Exception as e:
        logger.error(f"Error inesperado en process_query: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error interno del servidor: {str(e)}")

@app.post("/query/debug")
async def process_query_debug(body: QueryRequest):
    """Procesa una consulta con información de debug detallada"""
    if not body.query.strip():
        raise HTTPException(status_code=400, detail="La consulta no puede estar vacía")
    
    try:
        user_id = "user_debug"
        session_id = str(uuid.uuid4())
        
        logger.info(f"Debug query - Session ID: {session_id}")
        
        # Crear sesión
        session = await session_service.create_session(
            app_name=APP_NAME,
            user_id=user_id,
            session_id=session_id
        )
        
        # Información detallada del procesamiento
        events_log = []
        content = types.Content(role='user', parts=[types.Part(text=body.query)])
        
        final_response_text = "El agente no produjo una respuesta final."
        
        async for event in runner.run_async(
            user_id=user_id, 
            session_id=session_id, 
            new_message=content
        ):
            event_info = {
                "type": type(event).__name__,
                "is_final": event.is_final_response(),
                "author": getattr(event, 'author', None)
            }
            events_log.append(event_info)
            
            if event.is_final_response():
                if event.content and event.content.parts:
                    final_response_text = event.content.parts[0].text
                break
        
        return {
            "query": body.query,
            "response": final_response_text,
            "session_id": session_id,
            "events_count": len(events_log),
            "events_log": events_log,
            "agent_config": {
                "name": agent_coordinator.name,
                "model": MODEL,
                "tools_count": len(agent_coordinator.tools) if hasattr(agent_coordinator, 'tools') else 0
            }
        }
    
    except Exception as e:
        logger.error(f"Error en debug query: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    port = int(os.getenv("PORT", 8000))
    host = os.getenv("HOST", "0.0.0.0")
    
    logger.info(f"Iniciando servidor en {host}:{port}")
    logger.info("Documentación disponible en:")
    logger.info(f"  - Swagger UI: http://localhost:{port}/docs")
    logger.info(f"  - ReDoc: http://localhost:{port}/redoc")
    
    uvicorn.run(
        app, 
        host=host, 
        port=port,
        log_level="info",
        access_log=True
    )
