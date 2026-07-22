from fastapi import FastAPI
from pydantic import BaseModel 
from dotenv import load_dotenv
from google.adk.agents import LlmAgent
from google.adk.tools.agent_tool import AgentTool
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.adk.memory import InMemoryMemoryService

from google.genai import types
from multi_tool_agent import search_agent
import uuid
import uvicorn
import os
load_dotenv()


"""
1. Agent Coordinator
2. Runner Configuration
3. Session Configuration
4. Configure and process the query
"""
app = FastAPI()

# Agent coordinator
session_service = InMemorySessionService()
memory_service = InMemoryMemoryService()


MODEL = os.getenv("MODEL", "gemini-2.0-flash-exp")  
APP_NAME = "search_coordinator_app"
agent_coordinator = LlmAgent(
    name = "agent_coordinator",
    model=MODEL,
    description = "Coordinates the various agents",
    tools=[AgentTool(agent=search_agent)],
    instruction="""
    Eres el agente coordinador principal. Tu responsabilidad es analizar las consultas del usuario y delegarlas al agente especializado apropiado.

    **Agentes especializados disponibles:**
    - search_agent: Maneja búsquedas web para información actualizada, noticias, datos específicos, etc.

    **Instrucciones:**
    1. Analiza la consulta del usuario cuidadosamente
    2. Si la consulta requiere información actualizada, específica o datos de internet, delega al 'search_agent'
    3. Para consultas generales que no requieren búsqueda web, responde directamente
    4. Siempre proporciona respuestas útiles y precisas

    """
)

runner = Runner(
    agent=agent_coordinator,
    app_name=APP_NAME,
    session_service=session_service,
    memory_service=memory_service
)


# Procesar la consulta
async def process_agent_query(query: str, user_id: str, session_id: str):
    try:
        # 1. buscar en la memoria conversaciones pasadas
        conversation_context = await memory_service.search_memory( app_name=APP_NAME,query=query, user_id=user_id)
        # 2. crear un promor con moemoria si existe
        enhanced_query = query
        if conversation_context.memories:
            memory_context = "From our past conversations, I remember:\n"
            memory_context += f"{conversation_context.memories}\n\n"
            memory_context += f"Current question: {query}"
            enhanced_query = memory_context
        # 3. Preparar el contenido de la consulta
        content = types.Content(role='user', parts=[types.Part(text=(enhanced_query))])

        event_count = 0
        # 4. Ejecutar el agente de forma asíncrona
        async for event in runner.run_async(
            user_id=user_id, 
            session_id=session_id, 
            new_message=content
        ):
            event_count += 1
            if event.is_final_response():
                if event.content and event.content.parts:
                    final_response_text = event.content.parts[0].text
                elif event.actions and event.actions.escalate:
                    final_response_text = f"Agente escalado: {event.error_message or 'Sin mensaje específico.'}"
                break
        # 5. Agregar a session. a la memoria
        session = await session_service.get_session(
            app_name=APP_NAME,
            user_id=user_id,
            session_id=session_id
        )
        if session:
            await memory_service.add_session_to_memory(session)

        return final_response_text
    except Exception as e:
        return {"error": str(e)}
    
    


class QueryRequest(BaseModel):
    query: str


@app.get("/")
def read_root():
    return {"Hello": "World"}

@app.post("/query")
async def process_query(body: QueryRequest):
    try:
        # Generar IDs únicos para el usuario y sesión
        user_id = "user_api"
        session_id = str(uuid.uuid4())
        # Crear sesión
        await session_service.create_session(
            app_name=APP_NAME,
            user_id=user_id,
            session_id=session_id
        )
        # Procesar la consulta
        response = await process_agent_query(body.query, user_id, session_id)
        return {"response": response}
    except Exception as e:
        return {"error": str(e)}


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)