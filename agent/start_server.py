#!/usr/bin/env python3
"""
Script mejorado para configurar y ejecutar el servidor correctamente
"""

import os
import sys
from pathlib import Path

# Configurar variables de entorno ANTES de cualquier importación
os.environ["GOOGLE_GENAI_USE_VERTEXAI"] = "false"

# Limpiar cualquier configuración de Google Cloud que pueda interferir
for key in list(os.environ.keys()):
    if key.startswith("GOOGLE_CLOUD"):
        del os.environ[key]
    elif key == "GCLOUD_PROJECT":
        del os.environ[key]

# Agregar el directorio actual al path
sys.path.insert(0, str(Path(__file__).parent))

try:
    from dotenv import load_dotenv
    load_dotenv(override=True)  # Override=True para forzar los valores del .env
    
    # Configurar explícitamente
    os.environ["GOOGLE_GENAI_USE_VERTEXAI"] = "false"
    
    import logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    logger = logging.getLogger(__name__)
    
    # Verificar configuración
    model = os.getenv("MODEL", "gemini-2.0-flash-exp")
    api_key = os.getenv("GOOGLE_API_KEY")
    use_vertex = os.getenv("GOOGLE_GENAI_USE_VERTEXAI", "false").lower()
    
    logger.info(f"Modelo configurado: {model}")
    logger.info(f"API Key presente: {'Sí' if api_key else 'No'}")
    logger.info(f"Usar Vertex AI: {use_vertex}")
    
    if not api_key:
        logger.error("GOOGLE_API_KEY no está configurada")
        sys.exit(1)
    
    if use_vertex != "false":
        logger.warning("GOOGLE_GENAI_USE_VERTEXAI debería ser 'false' para usar la API directa")
        os.environ["GOOGLE_GENAI_USE_VERTEXAI"] = "false"
    
    # Importar la aplicación
    from main import app
    import uvicorn
    
    if __name__ == "__main__":
        port = int(os.getenv("PORT", 8000))
        host = os.getenv("HOST", "127.0.0.1")
        
        logger.info("=== Configuración Final ===")
        logger.info(f"GOOGLE_GENAI_USE_VERTEXAI: {os.environ.get('GOOGLE_GENAI_USE_VERTEXAI')}")
        logger.info(f"MODEL: {model}")
        logger.info(f"Host: {host}:{port}")
        logger.info("=== Iniciando Servidor ===")
        
        uvicorn.run(
            app,
            host=host,
            port=port,
            log_level="info",
            access_log=True,
            reload=False
        )

except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
