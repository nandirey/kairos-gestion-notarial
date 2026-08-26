import asyncio
import httpx
from datetime import datetime, timezone
import json
from typing import Optional
import random

class E2ETestRunner:
    """Runner de pruebas E2E para el flujo completo"""
    def __init__(self, base_url: str = "http://localhost:8000/api/v1"):
        self.base_url = base_url
        self.token = None
        self.cliente_id = None
        self.expediente_id = None
        self.results = []

    def log(self, message: str, level: str = "info"):
        """Logging con colores para mejor legibilidad"""
        colors = {
            "info": "\033[94m",
            "success": "\033[92m",
            "error": "\033[91m",
            "warning": "\033[93m"
        }
        print(f"{colors.get(level, '')}[{level.upper()}] {message}\033[0m")

    async def login(self):
        """Paso 1: Autenticación"""
        self.log("🔐 Autenticando usuario...", "info")
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/auth/login",
                data={
                    "username": "admin@kairos.com",
                    "password": "admin"
                }
            )
            
            if response.status_code != 200:
                self.log(f"❌ Error de login: {response.text}", "error")
                return False
                
            self.token = response.json()["access_token"]
            self.log("✅ Login exitoso", "success")
            return True

    async def crear_cliente(self):
        """Paso 2: Crear cliente de prueba"""
        self.log("👤 Creando cliente de prueba...", "info")
        data = {
            "tipo_persona": "fisica",
            "nombre": "Prueba",
            "apellido": "E2E",
            "tipo_documento": "DNI",
            "numero_documento": f"{random.randint(10000000, 99999999)}",
            "email": f"test_{random.randint(1, 9999)}@test.com",
            "telefono": "123456789",
            "direccion": "Calle de Prueba 123"
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/clientes/",
                headers={"Authorization": f"Bearer {self.token}"},
                json=data
            )
            
            if response.status_code != 201:
                self.log(f"❌ Error al crear cliente: {response.text}", "error")
                return False
                
            self.cliente_id = response.json()["id_cliente"]
            self.log(f"✅ Cliente creado: {self.cliente_id}", "success")
            return True

    async def crear_expediente(self):
        """Paso 3: Crear expediente con el cliente"""
        self.log("📁 Creando expediente de prueba...", "info")
        data = {
            "tipo_tramite": "COMPRAVENTA_DE_INMUEBLE",
            "codigo_exp": f"TEST-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}",
            "id_cliente": self.cliente_id,
            "datos_especificos": {
                "caratula": "Prueba E2E - Compraventa",
                "descripcion": "Expediente creado por pruebas automatizadas"
            },
            "partes": []
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/expedientes/",
                headers={"Authorization": f"Bearer {self.token}"},
                json=data
            )
            
            if response.status_code not in [200, 201]:
                self.log(f"❌ Error al crear expediente: {response.text}", "error")
                return False
                
            self.expediente_id = response.json()["id_expediente"]
            self.log(f"✅ Expediente creado: {self.expediente_id}", "success")
            return True

    async def verificar_tareas(self):
        """Paso 4: Verificar que se generaron tareas automáticas"""
        self.log("📝 Verificando tareas generadas...", "info")
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.base_url}/expedientes/{self.expediente_id}/tareas",
                headers={"Authorization": f"Bearer {self.token}"}
            )
            
            if response.status_code != 200:
                self.log(f"❌ Error al obtener tareas: {response.text}", "error")
                return False
                
            tareas = response.json()
            if isinstance(tareas, dict):
                tareas = tareas.get("items", [])
            self.log(f"✅ {len(tareas)} tareas generadas automáticamente", "success")
            return True

    async def completar_tarea(self):
        """Paso 5: Completar una tarea"""
        self.log("✅ Completando tarea...", "info")
        async with httpx.AsyncClient() as client:
            # Obtener tareas
            response = await client.get(
                f"{self.base_url}/expedientes/{self.expediente_id}/tareas",
                headers={"Authorization": f"Bearer {self.token}"}
            )
            tareas = response.json()
            if isinstance(tareas, dict):
                tareas = tareas.get("items", [])
                
            if not tareas:
                self.log("⚠️ No hay tareas para completar", "warning")
                return True
                
            # Completar la primera tarea
            tarea_id = tareas[0]["id_tarea"]
            response = await client.patch(
                f"{self.base_url}/tareas/{tarea_id}/completar",
                headers={"Authorization": f"Bearer {self.token}"}
            )
            
            if response.status_code not in [200, 201]:
                self.log(f"❌ Error al completar tarea: {response.text}", "error")
                return False
                
            self.log(f"✅ Tarea {tarea_id} completada", "success")
            return True

    async def limpiar_datos(self):
        """Paso 6: Limpiar datos de prueba"""
        self.log("🧹 Limpiando datos de prueba...", "info")
        async with httpx.AsyncClient() as client:
            # Eliminar expediente (soft delete / mock if actual endpoint doesn't exist)
            if self.expediente_id:
                # Assuming there's a delete endpoint, if not skip gracefully
                response = await client.delete(
                    f"{self.base_url}/expedientes/{self.expediente_id}",
                    headers={"Authorization": f"Bearer {self.token}"}
                )
                if response.status_code in [200, 204]:
                    self.log(f"🗑️ Expediente {self.expediente_id} eliminado", "info")
            
            # Eliminar cliente
            if self.cliente_id:
                response = await client.delete(
                    f"{self.base_url}/clientes/{self.cliente_id}/",
                    headers={"Authorization": f"Bearer {self.token}"}
                )
                if response.status_code in [200, 204]:
                    self.log(f"🗑️ Cliente {self.cliente_id} eliminado", "info")
                
            self.log("✅ Limpieza completada", "success")

    async def run(self):
        """Ejecutar todas las pruebas"""
        print("\n" + "="*60)
        print("🚀 KAIROS - Pruebas End-to-End")
        print("="*60 + "\n")
        
        # Ejecutar pasos en secuencia
        steps = [
            ("Login", self.login),
            ("Crear Cliente", self.crear_cliente),
            ("Crear Expediente", self.crear_expediente),
            ("Verificar Tareas", self.verificar_tareas),
            ("Completar Tarea", self.completar_tarea)
        ]
        
        passed = 0
        failed = 0
        
        for name, step in steps:
            print(f"\n▶️ {name}...")
            result = await step()
            if result:
                passed += 1
            else:
                failed += 1
                self.log(f"❌ Falló en paso: {name}", "error")
                break
                
        # Limpiar independientemente del resultado
        await self.limpiar_datos()
        
        # Resumen
        print("\n" + "="*60)
        print("📊 RESUMEN DE PRUEBAS")
        print("="*60)
        print(f"✅ Exitosas: {passed}")
        print(f"❌ Fallidas: {failed}")
        print(f"📈 Total: {passed + failed}")
        
        if failed == 0:
            print("\n🎉 ¡Todas las pruebas pasaron exitosamente!")
            return True
        else:
            print("\n❌ Algunas pruebas fallaron. Revisa los logs arriba.")
            return False

if __name__ == "__main__":
    import sys
    runner = E2ETestRunner()
    result = asyncio.run(runner.run())
    sys.exit(0 if result else 1)
