# Manual de Despliegue - KAIROS Plataforma de Gestión Notarial

## 📋 Requisitos Previos
- Docker y Docker Compose instalados
- Git para clonar el repositorio
- Puerto 80 y 8000 libres

## 🚀 Pasos Rápidos

### 1. Clonar el Repositorio
```bash
git clone https://github.com/tu-usuario/kairos.git
cd kairos
```

### 2. Configurar Variables de Entorno
```bash
# Backend
cp backend/.env.example backend/.env
# Editar backend/.env con tus valores

# Frontend
cp frontend/.env.example frontend/.env
# Editar frontend/.env con tu URL de API si es diferente
```

### 3. Levantar con Docker Compose
```bash
# Construir y levantar todos los servicios
docker-compose up -d --build

# Verificar que todos los contenedores están corriendo
docker-compose ps

# Ver logs (opcional)
docker-compose logs -f
```

### 4. Acceder a la Aplicación
- **Frontend**: [http://localhost](http://localhost/)
- **API Docs**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **Base de datos**: localhost:5432 (usuario: `kairos_user`, password: `kairos_pass`)

### 5. Credenciales por Defecto
El script de seed (`seed_all.py`) ejecutado al iniciar genera las siguientes credenciales para desarrollo:
- **Admin**: `admin@kairos.com` / `admin`
- **Notario**: `notario@kairos.com` / `notario`

## 🔧 Comandos Útiles

**Respaldo de Base de Datos**
```bash
docker exec kairos_postgres pg_dump -U kairos_user kairos_db > backup.sql
```

**Restaurar Base de Datos**
```bash
cat backup.sql | docker exec -i kairos_postgres psql -U kairos_user kairos_db
```

**Ver Logs**
```bash
# Todos los servicios
docker-compose logs -f

# Servicio específico
docker-compose logs -f backend
docker-compose logs -f frontend
```

**Detener y Eliminar**
```bash
# Detener contenedores
docker-compose down

# Detener y eliminar volúmenes (pérdida de datos de PostgreSQL)
docker-compose down -v
```

## 🔒 Seguridad en Producción
**CRÍTICO:** Cambiar las siguientes variables antes de producción:
- `SECRET_KEY` → Generar una nueva con `openssl rand -hex 32`
- `POSTGRES_PASSWORD` → Generar una contraseña segura
- Modificar `CORS_ORIGINS` para incluir solo tus dominios
- Cambiar credenciales de usuario por defecto en `seed_all.py` o directamente desde la base de datos tras el despliegue

## 📊 Monitoreo y Mantenimiento

**Health Checks**
```bash
# Verificar estado del backend
curl http://localhost:8000/health

# Verificar estado de la base de datos
curl http://localhost:8000/health/db
```

**Actualización**
```bash
# Traer cambios
git pull

# Reconstruir y reiniciar
docker-compose up -d --build
```

## 🐛 Troubleshooting

**Error: "Connection refused" al conectar a PostgreSQL**
```bash
# Verificar que PostgreSQL está corriendo
docker-compose ps postgres

# Ver logs de PostgreSQL
docker-compose logs postgres
```

**Error: "ModuleNotFoundError" en el backend**
```bash
# Reconstruir el backend con nuevas dependencias
docker-compose up -d --build backend
```

**Error: "Port already in use"**
```bash
# Cambiar el puerto en docker-compose.yml si el puerto 80 ya está en uso
ports:
  - "8080:80" # Cambiar puerto del frontend
```

## 📚 Recursos Adicionales
- **Documentación API**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **Página de estado**: [http://localhost:8000/health](http://localhost:8000/health)

## 📞 Soporte
Para soporte técnico, contactar a:
- Email: soporte@kairos.com
- Teléfono: +54 11 1234-5678
