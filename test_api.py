#!/usr/bin/env python3
"""
Script para probar la API del agente de búsqueda
"""
import requests
import json
import sys

def test_api(base_url="http://localhost:8000"):
    """Prueba la API del agente"""
    
    print("🔍 Probando API del Agente de Búsqueda")
    print("=" * 50)
    
    # Test 1: Health check
    print("\n1. Verificando estado de salud...")
    try:
        response = requests.get(f"{base_url}/health")
        if response.status_code == 200:
            print("✅ API funcionando correctamente")
            health_data = response.json()
            print(f"   Agente: {health_data.get('agent')}")
            print(f"   Modelo: {health_data.get('model')}")
        else:
            print(f"❌ Error en health check: {response.status_code}")
            return
    except Exception as e:
        print(f"❌ No se pudo conectar a la API: {e}")
        print("   Asegúrate de que el servidor esté ejecutándose:")
        print("   python agent/main.py")
        return
    
    # Test 2: Consulta simple
    print("\n2. Probando consulta simple...")
    test_query = "¿Cuáles son las últimas noticias sobre inteligencia artificial?"
    
    try:
        response = requests.post(
            f"{base_url}/query",
            json={"query": test_query},
            timeout=30
        )
        
        if response.status_code == 200:
            data = response.json()
            print("✅ Consulta procesada exitosamente")
            print(f"   Consulta: {data['query']}")
            print(f"   Respuesta: {data['response'][:200]}...")
            print(f"   Tiempo de procesamiento: {data.get('processing_time', 'N/A')}s")
            print(f"   Session ID: {data['session_id']}")
        else:
            print(f"❌ Error procesando consulta: {response.status_code}")
            print(f"   Respuesta: {response.text}")
    
    except Exception as e:
        print(f"❌ Error en la consulta: {e}")
    
    # Test 3: Debug query
    print("\n3. Probando consulta con debug...")
    try:
        response = requests.post(
            f"{base_url}/query/debug",
            json={"query": "¿Qué es Python?"},
            timeout=30
        )
        
        if response.status_code == 200:
            data = response.json()
            print("✅ Consulta debug exitosa")
            print(f"   Eventos procesados: {data['events_count']}")
            print(f"   Configuración del agente: {data['agent_config']}")
        else:
            print(f"❌ Error en consulta debug: {response.status_code}")
    
    except Exception as e:
        print(f"❌ Error en debug query: {e}")

if __name__ == "__main__":
    base_url = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000"
    test_api(base_url)
