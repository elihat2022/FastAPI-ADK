#!/usr/bin/env python3
"""
Script alternativo para ejecutar el servidor con mejor manejo de errores
"""

import sys
import os
import logging
from pathlib import Path

# Agregar el directorio actual al path
sys.path.insert(0, str(Path(__file__).parent))

try:
    from dotenv import load_dotenv
    load_dotenv()
    
    # Configurar logging básico
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    logger = logging.getLogger(__name__)
    
    # Verificar configuración
    model = os.getenv("MODEL", "gemini-2.0-flash-exp")
    api_key = os.getenv("GOOGLE_API_KEY")
    
    logger.info(f"Modelo configurado: {model}")
    logger.info(f"API Key presente: {'Sí' if api_key else 'No'}")
    
    if not api_key:
        logger.warning("GOOGLE_API_KEY no está configurada - algunas funciones pueden no funcionar")
    
    # Importar y ejecutar la aplicación
    from main import app
    import uvicorn
    
    if __name__ == "__main__":
        port = int(os.getenv("PORT", 8000))
        host = os.getenv("HOST", "127.0.0.1")  # Usar localhost por defecto
        
        logger.info(f"=== Iniciando Servidor ===")
        logger.info(f"Host: {host}")
        logger.info(f"Puerto: {port}")
        logger.info(f"URLs importantes:")
        logger.info(f"  - API Root: http://{host}:{port}/")
        logger.info(f"  - Documentación: http://{host}:{port}/docs")
        logger.info(f"  - Health Check: http://{host}:{port}/health")
        logger.info(f"  - Test: http://{host}:{port}/test")
        logger.info("=== Presiona Ctrl+C para detener ===")
        
        uvicorn.run(
            app,
            host=host,
            port=port,
            log_level="info",
            access_log=True,
            reload=False
        )

except ImportError as e:
    print(f"Error de importación: {e}")
    print("Asegúrate de estar en el entorno virtual correcto y que todas las dependencias estén instaladas")
    sys.exit(1)
except Exception as e:
    print(f"Error inesperado: {e}")
    sys.exit(1)
