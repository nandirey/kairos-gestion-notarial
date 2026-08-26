from enum import Enum
from typing import Dict, List, Set

class Modulo(str, Enum):
    EXPEDIENTES = "expedientes"
    CLIENTES = "clientes"
    DOCUMENTOS = "documentos"
    TAREAS = "tareas"
    FINANZAS = "finanzas"
    SERVICIOS = "servicios_terceros"
    USUARIOS = "usuarios"
    CONFIGURACION = "configuracion"
    WORKFLOWS = "workflows"
    REPORTES = "reportes"

class Permiso(str, Enum):
    READ = "read"
    WRITE = "write"
    DELETE = "delete"
    ADMIN = "admin"

# Roles base
ROLES_BASE = {
    "ADMINISTRADOR": {
        "descripcion": "Control total del sistema",
        "permisos": {modulo.value: [Permiso.READ.value, Permiso.WRITE.value, Permiso.DELETE.value, Permiso.ADMIN.value] for modulo in Modulo}
    },
    "GERENTE": {
        "descripcion": "Gestión operativa completa",
        "permisos": {
            Modulo.EXPEDIENTES.value: [Permiso.READ.value, Permiso.WRITE.value, Permiso.DELETE.value],
            Modulo.CLIENTES.value: [Permiso.READ.value, Permiso.WRITE.value, Permiso.DELETE.value],
            Modulo.DOCUMENTOS.value: [Permiso.READ.value, Permiso.WRITE.value, Permiso.DELETE.value],
            Modulo.TAREAS.value: [Permiso.READ.value, Permiso.WRITE.value],
            Modulo.FINANZAS.value: [Permiso.READ.value, Permiso.WRITE.value],
            Modulo.SERVICIOS.value: [Permiso.READ.value, Permiso.WRITE.value],
            Modulo.USUARIOS.value: [Permiso.READ.value, Permiso.WRITE.value],
            Modulo.WORKFLOWS.value: [Permiso.READ.value],
            Modulo.REPORTES.value: [Permiso.READ.value]
        }
    },
    "NOTARIO": {
        "descripcion": "Profesional a cargo de expedientes",
        "permisos": {
            Modulo.EXPEDIENTES.value: [Permiso.READ.value, Permiso.WRITE.value],
            Modulo.CLIENTES.value: [Permiso.READ.value],
            Modulo.DOCUMENTOS.value: [Permiso.READ.value, Permiso.WRITE.value],
            Modulo.TAREAS.value: [Permiso.READ.value, Permiso.WRITE.value],
            Modulo.FINANZAS.value: [Permiso.READ.value],
            Modulo.SERVICIOS.value: [Permiso.READ.value],
            Modulo.REPORTES.value: [Permiso.READ.value]
        }
    },
    "ASISTENTE": {
        "descripcion": "Soporte administrativo",
        "permisos": {
            Modulo.EXPEDIENTES.value: [Permiso.READ.value, Permiso.WRITE.value],
            Modulo.CLIENTES.value: [Permiso.READ.value, Permiso.WRITE.value],
            Modulo.DOCUMENTOS.value: [Permiso.READ.value, Permiso.WRITE.value],
            Modulo.TAREAS.value: [Permiso.READ.value, Permiso.WRITE.value],
            Modulo.FINANZAS.value: [Permiso.READ.value]
        }
    },
    "AUDITOR": {
        "descripcion": "Supervisión y control",
        "permisos": {
            Modulo.EXPEDIENTES.value: [Permiso.READ.value],
            Modulo.CLIENTES.value: [Permiso.READ.value],
            Modulo.DOCUMENTOS.value: [Permiso.READ.value],
            Modulo.TAREAS.value: [Permiso.READ.value],
            Modulo.FINANZAS.value: [Permiso.READ.value],
            Modulo.SERVICIOS.value: [Permiso.READ.value],
            Modulo.USUARIOS.value: [Permiso.READ.value],
            Modulo.WORKFLOWS.value: [Permiso.READ.value],
            Modulo.REPORTES.value: [Permiso.READ.value]
        }
    },
    "CLIENTE_EXTERNO": {
        "descripcion": "Acceso limitado a sus expedientes",
        "permisos": {
            Modulo.EXPEDIENTES.value: [Permiso.READ.value],
            Modulo.DOCUMENTOS.value: [Permiso.READ.value],
            Modulo.TAREAS.value: [Permiso.READ.value]
        }
    }
}

def tiene_permiso(usuario, modulo: Modulo, permiso: Permiso) -> bool:
    """Verifica si un usuario tiene un permiso específico"""
    
    # Admin tiene todos los permisos
    if usuario.rol == "ADMINISTRADOR":
        return True
    
    # Verificar permisos granulares (sobrescriben rol base)
    if usuario.permisos:
        modulo_permisos = usuario.permisos.get(modulo.value, {})
        if permiso.value in modulo_permisos:
            return True
    
    # Verificar permisos del rol base
    if usuario.rol in ROLES_BASE:
        rol_permisos = ROLES_BASE[usuario.rol]["permisos"]
        if modulo.value in rol_permisos:
            return permiso.value in rol_permisos[modulo.value]
    
    return False

def get_permisos_usuario(usuario) -> Dict[str, List[str]]:
    """Obtiene todos los permisos de un usuario (rol base + granulares)"""
    
    permisos_usuario = {}
    
    # Permisos base del rol
    if usuario.rol in ROLES_BASE:
        # copy array inside
        permisos_usuario = {k: v.copy() for k, v in ROLES_BASE[usuario.rol]["permisos"].items()}
    
    # Sobrescribir/agregar permisos granulares
    if usuario.permisos:
        for modulo, permisos in usuario.permisos.items():
            if modulo in permisos_usuario:
                permisos_usuario[modulo] = list(set(permisos_usuario[modulo] + permisos))
            else:
                permisos_usuario[modulo] = permisos
    
    return permisos_usuario
