# Agente de Búsqueda Web con Google ADK

Este proyecto implementa un agente coordinador de búsqueda web usando Google Agent Development Kit (ADK), siguiendo el patrón de delegación de equipos de agentes del tutorial oficial.

## Arquitectura

### Agente Coordinador (`agent_coordinator`)

- **Función**: Agente principal que recibe consultas del usuario
- **Responsabilidad**: Analiza las consultas y delega a agentes especializados
- **Herramientas**: AgentTool que puede delegar al `search_agent`

### Agente de Búsqueda (`search_agent`)

- **Función**: Agente especializado en búsqueda web
- **Responsabilidad**: Realizar búsquedas en Google y procesar resultados
- **Herramientas**: google_search (herramienta nativa de ADK)

## Configuración

1. **Copia el archivo de configuración**:

   ```bash
   cp .env.example .env
   ```

2. **Configura las variables de entorno en `.env`**:

   ```env
   MODEL=gemini-2.0-flash
   GOOGLE_API_KEY=tu_google_api_key_aqui
   ```

3. **Instala las dependencias**:
   ```bash
   pip install -r requirements.txt
   ```

## Uso

### Ejecutar el servidor

```bash
python agent/main.py
```

### Endpoints disponibles

- **GET** `/`: Información de la API
- **GET** `/health`: Estado de salud de la aplicación
- **POST** `/query`: Procesar consulta con el agente

### Ejemplo de uso

```bash
curl -X POST "http://localhost:8000/query" \
     -H "Content-Type: application/json" \
     -d '{"query": "¿Cuáles son las últimas noticias sobre inteligencia artificial?"}'
```

### Respuesta esperada

```json
{
  "query": "¿Cuáles son las últimas noticias sobre inteligencia artificial?",
  "response": "Basado en mi búsqueda web...",
  "status": "success",
  "session_id": "uuid-de-la-sesion"
}
```

## Patrón de Delegación

El proyecto sigue el patrón de delegación del tutorial de Google ADK:

1. **Análisis**: El coordinador analiza la consulta del usuario
2. **Delegación**: Si requiere búsqueda web, delega al `search_agent`
3. **Procesamiento**: El agente especializado ejecuta la búsqueda
4. **Respuesta**: El resultado se devuelve al usuario a través del coordinador

## Estructura del Proyecto

```
agent/
├── main.py                    # FastAPI app y agente coordinador
├── multi_tool_agent/
│   ├── __init__.py           # Exporta el search_agent
│   ├── agent.py              # Definición del agente de búsqueda
│   └── prompt.py             # Prompts e instrucciones
├── .env.example              # Ejemplo de configuración
└── requirements.txt          # Dependencias
```

## Personalización

### Agregar nuevos agentes especializados

1. Crear el agente en `multi_tool_agent/`
2. Agregarlo como herramienta en el coordinador:
   ```python
   tools=[
       AgentTool(agent=search_agent),
       AgentTool(agent=nuevo_agente)
   ]
   ```

### Modificar el comportamiento de búsqueda

Edita el archivo `multi_tool_agent/prompt.py` para cambiar las instrucciones del agente de búsqueda.

## Referencias

- [Google ADK Tutorial - Agent Team](https://google.github.io/adk-docs/tutorials/agent-team/#step-3-building-an-agent-team-delegation-for-greetings-farewells)
- [Google ADK Documentation](https://google.github.io/adk-docs/)
