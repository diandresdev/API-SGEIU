# Documentación Técnica y Bitácora — API SIGEIU (FastAPI)

Documentación técnica de referencia para el backend ciudadano `API-SIGEIU`, alineada al código activo y validada de extremo a extremo contra `PWA-SIGEIU` en entorno local.

---

## 1. Arquitectura y Stack

- **Framework:** FastAPI + Uvicorn (Python 3.13 en entorno local `.venv`; Python 3.12 + Debian Bookworm en `Dockerfile` para Render)
- **Acceso a datos:** `pyodbc` contra SQL Server (`IncidenciasMunicipalesDB`, con reintentos de conexión en `app/db/connection.py`)
- **Autenticación:** JWT Bearer (`PyJWT`, `HS256`) + hashing `pbkdf2_sha256` (240,000 iteraciones) compatible con `dbo.CIUDADANOS`
- **Prefijo base de API:** `/api/v1`
- **Archivos estáticos:** `/uploads` montado con `StaticFiles` en `app/main.py` apuntando a `settings.UPLOADS_DIR` (`API-SIGEIU/uploads/` por defecto o ruta configurable vía `UPLOADS_DIR`)

---

## 2. Contrato Real y Endpoints Activos

### Sistema y archivos estáticos
- `GET /health`
  - Verifica que la API responde y ejecuta `SELECT 1` contra la BD.
  - Respuesta `200 OK`: `{ "status": "ok", "db": "connected" }`.
- `GET /uploads/...`
  - Sirve archivos estáticos desde `settings.UPLOADS_DIR` (evidencias guardadas en `evidencias/{id_incidencia}/<uuid>.<ext>`).

### Autenticación ciudadana (`/api/v1/auth`)
- `POST /api/v1/auth/register` (`201 Created`)
  - **Body (`CiudadanoRegistroRequest`):** `{ dni (8 dígitos), nombres, apellidos, correo, celular (opcional), password (mín. 8) }`
  - **Respuesta (`CiudadanoPublicoResponse`):** `{ id_ciudadano, dni, nombres, apellidos, correo, celular, activo }`
  - Registra únicamente en `dbo.CIUDADANOS` (separado de `dbo.USUARIOS`) y valida unicidad de DNI/correo (`409 Conflict`).
- `POST /api/v1/auth/login` (`200 OK`)
  - **Body (`CiudadanoLoginRequest`):** `{ identifier (DNI o correo), password }`
  - **Respuesta (`TokenResponse`):** `{ access_token, token_type: "bearer", ciudadano: CiudadanoPublicoResponse }`
  - Emite JWT con claims `sub` (`id_ciudadano`), `dni` y `tipo: "ciudadano"`.

### Catálogos (`/api/v1/catalogos`)
- `GET /api/v1/catalogos/categorias` (`200 OK`, público)
  - Consulta `dbo.CATEGORIAS` donde `activo = 1`, ordenadas alfabéticamente.
  - **Respuesta (`list[CategoriaOut]`):** `[{ id_categoria, nombre_categoria, descripcion, id_area }]`.

### Incidencias y seguimiento (`/api/v1/incidencias`, requiere Bearer JWT ciudadano)
- `POST /api/v1/incidencias` (`201 Created`)
  - **Body (`IncidenciaCreate`):** `{ titulo, descripcion, ubicacion, referencia?, id_categoria, latitud?, longitud? }`
  - Ejecuta `dbo.SP_CREAR_INCIDENCIA_WEB`.
  - **Respuesta (`IncidenciaCreadaOut`):** `{ id_incidencia, codigo, titulo, estado, prioridad, origen, mensaje }`.
- `GET /api/v1/incidencias/mis-reportes` (`200 OK`)
  - Devuelve únicamente incidencias donde `i.id_ciudadano = <ciudadano autenticado>`.
  - **Respuesta (`list[IncidenciaResumenOut]`):** `[{ id_incidencia, codigo, titulo, descripcion, ubicacion, referencia, id_categoria, nombre_categoria, id_area_responsable, nombre_area, id_prioridad, nombre_prioridad, id_estado, nombre_estado, origen, latitud, longitud, fecha_reporte, fecha_actualizacion }]`.
- `GET /api/v1/incidencias/{id_incidencia}/timeline` (`200 OK`)
  - Valida propiedad de la incidencia (`404` si no existe o pertenece a otro ciudadano).
  - Devuelve estado actual e historial cronológico de `dbo.HISTORIAL_INCIDENCIAS` sin exponer comentarios internos del personal.
  - **Respuesta (`IncidenciaTimelineOut`):** `{ id_incidencia, codigo, titulo, estado_actual, fecha_reporte, fecha_actualizacion, eventos: [{ id_historial, tipo_cambio, estado_anterior, estado_nuevo, fecha_cambio, detalle }] }`.

### Evidencias (`/api/v1/incidencias/{id_incidencia}/evidencias`, requiere Bearer JWT ciudadano)
- `POST /api/v1/incidencias/{id_incidencia}/evidencias` (`201 Created`)
  - **Content-Type:** `multipart/form-data` con campo obligatorio `archivo` (`image/jpeg`, `image/jpg`, `image/png`, `image/webp`; máx. `5 MB`) y campo opcional `descripcion` (máx. 300).
  - Guarda el archivo físico en `settings.UPLOADS_DIR / "evidencias" / {id_incidencia} / <uuid>.<ext>` y registra `ruta_archivo = "uploads/evidencias/{id_incidencia}/<uuid>.<ext>"` en `dbo.EVIDENCIAS` (con limpieza del archivo físico si falla la inserción en BD).
  - **Respuesta (`EvidenciaSubidaOut`):** `{ evidencia: { id_evidencia, id_incidencia, nombre_archivo, ruta_archivo, tipo_archivo, descripcion, fecha_subida }, mensaje }`.
- `GET /api/v1/incidencias/{id_incidencia}/evidencias` (`200 OK`)
  - Lista las evidencias de la incidencia del ciudadano autenticado (`ruta_archivo` relativa bajo `uploads/...`, consumible vía `/uploads/...`).

> **Nota de contrato:** No existe `GET /api/v1/incidencias/{id_incidencia}` ni un endpoint público de mapa; la PWA resuelve el detalle de cada reporte directamente desde `mis-reportes` junto con `/timeline` y `/evidencias` (sin peticiones `404` adicionales).

---

## 3. Montaje Estático de `/uploads`, Limpieza y Preparación Docker/Render

- **Limpieza de routers duplicados en `app/main.py`:** Se eliminaron imports e inclusiones duplicadas de `auth`, `catalogos` e `incidencias`, dejando una única inclusión para `auth_router`, `catalogos_router`, `incidencias_router` y `evidencias_router` (eliminando advertencias de `Duplicate Operation ID` en OpenAPI).
- **Montaje estático de `/uploads` y ruta unificada (`app/core/config.py`, `app/main.py`, `app/routers/evidencias.py`):**
  - Se centralizó `UPLOADS_DIR` en `app/core/config.py` (configurable mediante la variable de entorno `UPLOADS_DIR`; por defecto `API-SIGEIU/uploads`).
  - `app/main.py` monta `StaticFiles(directory=str(settings.UPLOADS_DIR))` en `/uploads` y `app/routers/evidencias.py` guarda en `settings.UPLOADS_DIR / "evidencias" / str(id_incidencia)`, manteniendo `ruta_archivo = "uploads/evidencias/{id}/{archivo}"` en BD tanto en local como en Render Persistent Disk, sin depender del directorio de trabajo actual.
  - Se eliminó la carpeta residual vacía `app/uploads/`.
- **Dependencias de producción (`requirements.txt`):** Se agregaron `email-validator>=2.1.0` (requerido por `EmailStr`) y `python-multipart>=0.0.9` (requerido por `UploadFile` y `Form`).
- **Docker y SQL Server en la nube (`Dockerfile`, `.dockerignore`, `app/db/connection.py`):**
  - `Dockerfile` basado en `python:3.12-slim-bookworm` con instalación oficial de `unixodbc`, `unixodbc-dev` y `msodbcsql18` (`ODBC Driver 18 for SQL Server`), listo para desplegar en Render como servicio Docker.
  - `app/core/config.py` normaliza `CORS_ORIGINS` (eliminando barras finales) y `app/main.py` emite advertencias en logs si en `APP_ENV=production` se mantiene `CORS_ORIGINS=*` o la clave JWT por defecto.
  - `app/db/connection.py` soporta la variable opcional `DB_ENCRYPT` además de `DB_TRUST_SERVER_CERTIFICATE` y `DB_TRUSTED_CONNECTION`.

---

## 4. Variables de Entorno (`app/core/config.py` y `.env.example`)

| Variable | Uso | Valor local / producción (Render) |
|---|---|---|
| `APP_ENV` | Entorno de ejecución | `development` / `production` |
| `CORS_ORIGINS` | Orígenes permitidos separados por coma | `http://localhost:5173,http://127.0.0.1:5173` / `https://<tu-app>.vercel.app` |
| `UPLOADS_DIR` | Carpeta física de archivos `/uploads` | *(vacío en local → `./uploads`)* / `/var/data/uploads` (Persistent Disk) |
| `DB_DRIVER` | Driver ODBC | `ODBC Driver 18 for SQL Server` |
| `DB_SERVER` | Host de SQL Server / Azure SQL | `localhost` / `<servidor>.database.windows.net` |
| `DB_NAME` | Nombre de base de datos | `IncidenciasMunicipalesDB` |
| `DB_TRUSTED_CONNECTION` | Auth integrada Windows (`false` en nube) | `false` |
| `DB_USER` | Usuario SQL | `sa` / usuario SQL en nube |
| `DB_PASSWORD` | Contraseña SQL | `<CLAVE_SQL>` |
| `DB_ENCRYPT` | Cifrado TLS ODBC (opcional; `yes` en Azure SQL) | *(vacío en local)* / `yes` |
| `DB_TRUST_SERVER_CERTIFICATE` | Confiar en certificado TLS SQL | `true` (local) / `false` (Azure SQL) |
| `DB_TIMEOUT` | Timeout de conexión ODBC (seg) | `15` |
| `JWT_SECRET_KEY` | Secreto firma HS256 | Secreto largo aleatorio en producción |
| `JWT_ALGORITHM` | Algoritmo JWT | `HS256` |
| `JWT_EXPIRE_MINUTES` | Expiración del token en minutos | `1440` (24 horas) |

---

## 5. Bitácora de Pruebas y Verificación

- **Integración completa validada contra `PWA-SIGEIU` (`VITE_DEMO_MODE=false`):**
  - `POST /api/v1/auth/register` (`201`) y `POST /api/v1/auth/login` (`200`).
  - `GET /api/v1/catalogos/categorias` (`200`).
  - `POST /api/v1/incidencias` (`201 Created`) con asignación de `id_incidencia` y `codigo`.
  - `POST /api/v1/incidencias/{id}/evidencias` (`201`) y carga de imagen estática vía `GET /uploads/evidencias/...` (`200 OK`).
  - `GET /api/v1/incidencias/mis-reportes` (`200`), `GET /api/v1/incidencias/{id}/timeline` (`200`) y `GET /api/v1/incidencias/{id}/evidencias` (`200`).
- **Verificación de arranque e infraestructura (`app.main:app`):**
  - Importación y generación de esquema OpenAPI sin `UserWarning` ni `Duplicate Operation ID`.
  - `GET /health` → `200 OK` (`{"status": "ok", "db": "connected"}`).
  - `GET /uploads/evidencias/498/d233dd6c92c44d25bf707da25c901921.png` → `200 OK` (`image/png`).
  - Preflight `OPTIONS` CORS con `Origin: http://localhost:5173` → `200 OK`.
- **Endurecimiento para producción (Render + SQL Server en nube):**
  - `app/routers/incidencias.py`: normalización de `latitud`/`longitud` a `Decimal` de 7 decimales (`DECIMAL(10,7)`), `SET NOCOUNT ON` + barrido `cur.nextset()` antes de leer `@o_id_incidencia` / `@o_codigo`, y logging detallado (`logger.exception` + `traceback.print_exc`) ante `pyodbc.Error` o excepciones inesperadas.
  - `app/routers/evidencias.py`: logging detallado (`logger.exception` + `traceback.print_exc`) en errores SQL/archivo al guardar en `UPLOADS_DIR`.
  - `app/core/config.py`: `load_dotenv(BASE_DIR / ".env")` explícito para carga consistente en local.
  - `app/main.py`: `logging.basicConfig` hacia `stderr` para garantizar visibilidad de trazas en Render.
  - Probado `dbo.SP_CREAR_INCIDENCIA_WEB` con coordenadas fuera de Lima Cercado (`-11.958027, -76.997235` — Canto Grande / SJL) y alta precisión GPS sin restricción espacial en el SP.

---

## 6. Estado Final y Despliegue en Render (Listo al 100%)

El código, dependencias y `Dockerfile` de `API-SIGEIU` quedan listos para despliegue directo en **Render** (Environment: **Docker**):
1. Proveer SQL Server / Azure SQL / MonsterASP.NET (`db87582`) accesible desde internet con el esquema completo de `IncidenciasMunicipalesDB`:
   - Procedimiento `dbo.SP_CREAR_INCIDENCIA_WEB` y secuencia `dbo.SEQ_SIGEIU_CODIGO_INCIDENCIA`.
   - Registros base `'Pendiente'` en `dbo.ESTADOS` y `'Media'` en `dbo.PRIORIDADES`.
   - Columnas web (`referencia`, `id_ciudadano`, `origen` en `INCIDENCIAS`; `id_ciudadano`, `tipo_cambio`, `detalle` en `HISTORIAL_INCIDENCIAS`; `id_ciudadano` en `EVIDENCIAS`) y nulabilidad (`NULL`) en `INCIDENCIAS.id_usuario_registro`, `HISTORIAL_INCIDENCIAS.id_usuario` y `EVIDENCIAS.id_usuario`.
   - Permisos `EXECUTE` sobre `dbo.SP_CREAR_INCIDENCIA_WEB` y `UPDATE` sobre `dbo.SEQ_SIGEIU_CODIGO_INCIDENCIA` para el usuario SQL de conexión.
2. Crear un **Web Service** en Render conectado al repositorio `API-SIGEIU` con runtime **Docker** (detectará `Dockerfile` automáticamente).
3. Adjuntar un **Persistent Disk** (ej. mount path `/var/data/uploads`) y definir `UPLOADS_DIR=/var/data/uploads` para conservar las imágenes de evidencias entre reinicios/redeploys.
4. Configurar en Render las variables de entorno de BD, `APP_ENV=production`, `JWT_SECRET_KEY` seguro y `CORS_ORIGINS=https://<tu-app>.vercel.app`.
5. Verificar en producción `GET https://<tu-api>.onrender.com/health` → `{"status":"ok","db":"connected"}`.
