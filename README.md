<div align="center">
  <h1>🏙️ API-SIGEIU</h1>
  <p><b>Backend REST para el Sistema de Gestión de Incidencias Urbanas (SIGEIU).</b></p>

  <p>
    <a href="https://api-sgeiu.onrender.com/docs">
      <img src="https://img.shields.io/badge/API-Live_en_Render-46E3B7?style=for-the-badge&logo=render&logoColor=black" alt="API en Render" />
    </a>
    <img src="https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python" />
    <img src="https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI" />
    <img src="https://img.shields.io/badge/SQL%20Server-CC2927?style=for-the-badge&logo=microsoftsqlserver&logoColor=white" alt="SQL Server" />
    <img src="https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white" alt="Docker" />
  </p>
</div>

---

## 🎯 ¿Qué hace este proyecto?

Esta API es el núcleo que conecta el **[Portal Ciudadano (PWA-SIGEIU)](https://github.com/diandresdev/PWA-SIGEIU)** con la aplicación de escritorio encargada de la gestión municipal en Lima. Permite recibir reportes ciudadanos (incluyendo imágenes) y sincronizarlos automáticamente con el panel de atención.

---

## 🌐 Despliegue en producción

La API está desplegada en **Render** con Docker y despliegue automático desde GitHub:

- **URL base:** [https://api-sgeiu.onrender.com](https://api-sgeiu.onrender.com/)
- **Documentación interactiva (Swagger):** [https://api-sgeiu.onrender.com/docs](https://api-sgeiu.onrender.com/docs)

> **Nota:** Al estar alojada en una instancia gratuita de Render, el servicio se suspende por inactividad y la primera petición puede tardar 50 segundos o más en responder mientras se reactiva. La raíz `/` devuelve `404`; utiliza `/docs` para explorar y probar los endpoints.

---

## 🛠️ Stack Tecnológico

- **Lenguaje y Framework:** Python · FastAPI
- **Base de datos:** SQL Server
- **Contenedores y despliegue:** Docker (`Dockerfile` y `.dockerignore`) · Render
- **Configuración:** Variables de entorno con `.env` (plantilla en `.env.example`)

---

## 📂 Estructura del repositorio

```text
API-SGEIU/
├── app/                            # Routers, modelos y lógica de la API
├── .dockerignore                   # Archivos excluidos de la imagen Docker
├── .env.example                    # Plantilla de variables de entorno
├── DOCUMENTACION_Y_BITACORA_API.md # Documentación técnica y bitácora
├── Dockerfile                      # Configuración de contenedor
├── requirements.txt                # Dependencias de Python
└── README.md
