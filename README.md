<p align="center">
  <img src="docs/assets/readme/banner.png" alt="ComedorUNI: colas virtuales en tiempo real para el comedor universitario" width="100%">
</p>

<p align="center">
  <a href="https://github.com/francito69/SW707U-CS2-ComedorUni/actions/workflows/ci.yml"><img src="https://github.com/francito69/SW707U-CS2-ComedorUni/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI"></a>
  <img src="https://img.shields.io/badge/versión-2.0.0-9D1414" alt="Versión 2.0.0">
  <img src="https://img.shields.io/badge/pruebas-110%20✓-10B981" alt="110 pruebas">
  <img src="https://img.shields.io/badge/cobertura-95%25-10B981" alt="Cobertura 95%">
  <img src="https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white" alt="Python 3.12">
  <img src="https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white" alt="FastAPI">
  <img src="https://img.shields.io/badge/Expo-React%20Native-000020?logo=expo&logoColor=white" alt="Expo">
</p>

<p align="center">
  <b>Una app móvil que reemplaza la cola física del comedor universitario por una cola virtual en tiempo real.</b><br>
  El estudiante verifica su matrícula, confirma su identidad con una selfie, saca su turno desde el celular
  y llega al comedor solo cuando lo llaman.
</p>

> [!NOTE]
> **Aviso.** ComedorUNI es un prototipo académico desarrollado de forma independiente para el curso **SW707U Construcción de Software II**. **No está afiliado oficialmente** a la Universidad Nacional de Ingeniería ni a su comedor universitario.

<p align="center">
  <a href="#-cómo-funciona">Cómo funciona</a> ·
  <a href="#-arquitectura">Arquitectura</a> ·
  <a href="#-lo-más-interesante-por-dentro">Por dentro</a> ·
  <a href="#-ejecutar-en-local">Ejecutar en local</a> ·
  <a href="#-calidad">Calidad</a> ·
  <a href="#-equipo">Equipo</a>
</p>

---

## 🍽️ El problema

En la Universidad Nacional de Ingeniería (UNI), cientos de estudiantes hacen cola de pie, a veces por horas, para conseguir una de las raciones limitadas del comedor. La cola física desperdicia tiempo, no es transparente sobre cuántas raciones quedan y no impide que alguien guarde el lugar de otro.

**ComedorUNI** traslada esa cola al celular, de forma justa y verificable:

- Solo entran estudiantes **matriculados**: la app lee sus datos desde el Portal Alumnos UNI.
- Cada turno pertenece a **una persona real**, verificada por reconocimiento facial.
- Las **raciones se respetan**: el servidor nunca entrega más cupos de los que hay, aunque miles de personas se unan a la vez.
- Si alguien no se presenta, **su cupo pasa automáticamente** al siguiente.

## 📱 Cómo funciona

<p align="center">
  <img src="docs/assets/readme/flujo.png" alt="Flujo de la app: inicio de sesión, selfie, menú, ticket en cola, llamado y atendido" width="100%">
</p>

| # | Pantalla | Qué ocurre | Detrás de escena |
|:-:|---|---|---|
| 1 | **Inicia sesión** | El estudiante entra con su cuenta del Portal Alumnos UNI en un WebView (integración demostrativa para pruebas académicas). | La app envía código, nombre, foto y créditos de la sesión → `POST /parse-data` |
| 2 | **Selfie** | Se toma una foto para confirmar su identidad. | DeepFace (Facenet) compara la selfie con la foto oficial → `POST /verify-biometric` |
| 3 | **Menú del día** | Ve los platos y su aporte nutricional y se une a la cola del turno activo. | La reserva de cupo es transaccional → `POST /queue/join` |
| 4 | **Ticket en cola** | Recibe un ticket digital con su número. | WebSocket `/queue/ws/{sid}`; si está inactivo, el servidor le pregunta *“¿Sigues en la cola?”* |
| 5 | **¡Te llaman!** | Le llega una notificación push y tiene 3 minutos para confirmar. | Evento `turno.llamado` en RabbitMQ → Expo Push + WebSocket |
| 6 | **Atendido** | Confirma su presencia en el comedor. ¡Buen provecho! | `POST /queue/confirm`; si no confirma a tiempo, el cupo pasa al siguiente |

> Las imágenes de este README se generaron a partir de los componentes reales de [`frontend/src/app`](frontend/src/app).

## 🏛 Arquitectura

Un **monolito modular** en FastAPI, acompañado de servicios de infraestructura especializados:

```mermaid
flowchart LR
    APP["📱 App móvil<br/>React Native · Expo"]
    API["⚡ API FastAPI<br/>REST + WebSockets<br/>varios workers Uvicorn"]
    PG[("🐘 PostgreSQL<br/>alumnos · turnos · historial")]
    RD[("🔴 Redis<br/>sesiones · pub/sub · locks")]
    MQ[["🐇 RabbitMQ<br/>eventos de turnos"]]
    DF["🧠 DeepFace<br/>reconocimiento facial"]
    PUSH["🔔 Expo Push"]

    APP -- "HTTPS / WSS" --> API
    API --> PG
    API <--> RD
    API -- "turno.*" --> MQ
    MQ -- "turno.llamado" --> PUSH
    PUSH -. notificación .-> APP
    API --> DF
```

| Capa | Tecnología | Rol |
|---|---|---|
| App móvil | React Native, Expo Router, TypeScript | Flujo de 6 pantallas, WebView del portal, cámara y notificaciones push |
| API | FastAPI, Uvicorn | REST, WebSockets de cola y de sesión, validación en la frontera |
| Datos | PostgreSQL 15 | Fuente de verdad; control de aforo con `SELECT … FOR UPDATE` |
| Tiempo real | Redis 7 | Sesiones con TTL, bus de WebSockets entre workers y lock de líder |
| Mensajería | RabbitMQ 3 | Desacopla notificaciones (M4) y trazabilidad histórica (M5) |
| Biometría | DeepFace (Facenet) | Verificación de identidad, con un monitor de *data/concept drift* |
| Entrega | Docker Compose, GitHub Actions, Cloudflare Tunnel | Despliegue reproducible y CI con quality gates |

La arquitectura completa está documentada en el [modelo C4 de 4 niveles](docs/c4/README.md) y en las [vistas 4+1](docs/arquitectura-4plus1.md).

## 🔍 Lo más interesante por dentro

- **Sin sobreventa de raciones.** El conteo de cupos ocurre dentro de un bloqueo `SELECT … FOR UPDATE`. El caso se reprodujo contra PostgreSQL real y se validó con una prueba de carga de 2000 usuarios en Locust ([`benchmarks/`](benchmarks/README.md)).
- **WebSockets escalables.** Varios workers de Uvicorn comparten los eventos de la cola mediante Redis pub/sub ([`src/shared/ws_bus.py`](src/shared/ws_bus.py)). Una sola instancia, elegida con un lock distribuido, ejecuta las tareas periódicas.
- **La cola nunca se frena.** Un worker de inactividad cancela a quien no confirma en 3 minutos y llama a las siguientes personas.
- **Arquitectura orientada a eventos.** `turno.llamado`, `turno.atendido` y los demás eventos viajan por RabbitMQ con colas durables, reintentos y consumidores idempotentes.
- **Resiliencia.** Circuit breaker, publicación *best-effort* con timeout y respuestas 503 limpias cuando PostgreSQL o Redis no están disponibles ([`src/shared/resilience.py`](src/shared/resilience.py)).
- **Design by Contract y programación defensiva.** Precondiciones y postcondiciones explícitas ([`src/shared/contratos.py`](src/shared/contratos.py)), SQL siempre parametrizado y validación estricta de cada entrada.
- **MLOps.** Un monitor de *data drift* y *concept drift* vigila las distancias del modelo facial (`GET /mlops/drift`). Un agente basado en AST mide la complejidad ciclomática del código (`GET /mlops/arqueologia`).
- **Observabilidad.** Métricas RED en `/metrics` y un `request_id` en cada línea de log.

### 🔒 Privacidad biométrica

- El reconocimiento facial tiene **alcance académico**: sirve para demostrar que el turno pertenece a quien lo pidió, no para identificar personas.
- **No se guardan fotos en la base de datos.** La foto de referencia solo vive en la sesión temporal de Redis, y la selfie se compara en memoria y se descarta.
- `GET /mlops/drift` analiza **solo métricas numéricas** (distancia entre rostros, latencia y si se aprobó), en una ventana en memoria de las últimas 500 verificaciones.

## 🚀 Ejecutar en local

**Requisitos:** Python 3.12, Node.js 20+ y Docker.

```bash
# 1. Infraestructura (PostgreSQL :5433, Redis :6379, RabbitMQ :5672 / panel :15672)
docker compose up -d postgres redis rabbitmq

# 2. Backend
python -m venv .venv
source .venv/bin/activate          # Windows: .\.venv\Scripts\Activate.ps1
cp .env.example .env               # Windows: Copy-Item .env.example .env
pip install -r requirements.txt
python run.py                      # API en http://localhost:8000 · Swagger en /docs

# 3. App móvil (en otra terminal)
cd frontend/src
cp .env.example .env               # EXPO_PUBLIC_API_URL=http://<tu-IP-LAN>:8000
npm ci
npm start                          # escanea el QR con Expo Go, o usa `npm run web`
```

<details>
<summary><b>Despliegue tipo producción (stack completo en Docker y túnel público)</b></summary>

> [!WARNING]
> El túnel de Cloudflare expone el backend a internet: úsalo **solo para demos controladas**. `.env.prod` y `.env.tunnel` no vienen en el repositorio; créalos con **secretos propios** (contraseñas de base de datos, RabbitMQ y token de GitHub) y nunca uses valores por defecto.

```powershell
# Backend con varios workers y servicios en contenedores (requiere .env.prod)
docker compose -f deployment/docker-compose.prod.yml --env-file .env.prod up -d --build --wait

# Windows: stack de producción + túnel de Cloudflare + publicación de la URL para la app
.\start_all.bat -Prod
```
</details>

## ✅ Calidad

Cada push a `main` pasa por un pipeline de **quality gates** en [GitHub Actions](.github/workflows/ci.yml):

| Gate | Herramienta | Estado actual |
|---|---|---|
| Cadena de suministro | `pip-audit` (informativo: `continue-on-error`) | sin vulnerabilidades conocidas en el último run |
| Estilo y sintaxis | `flake8` | ✔ |
| Seguridad (SAST) | `bandit` (severidad media/alta) | 0 hallazgos |
| Pruebas | `pytest` | 125 pruebas: 110 en CI y 15 de integración contra PostgreSQL real |
| Cobertura | `pytest-cov` + gate propio | 95 % en los módulos críticos (mínimo exigido: 85 %) |

```bash
pip install -r requirements-dev.txt
docker compose -f benchmarks/docker-compose.carga.yml up -d postgres   # base aislada para integración
python -m pytest tests
```

## 📁 Estructura

```text
├── src/            API FastAPI: módulos auth, queues, config, reassignment… y utilidades compartidas
├── tests/          pruebas unitarias, de contratos, concurrencia, resiliencia e integración
├── frontend/src/   app móvil (Expo Router): index, home, ticket
├── config/         migraciones SQL y especificación OpenAPI
├── deployment/     docker-compose de producción
├── benchmarks/     pruebas de carga con Locust
├── scripts/        herramientas: arranque, acoplamiento, arqueología AST
└── docs/           documentación técnica, C4, 4+1, ADR y material del curso
```

## 📚 Documentación

- [Documento técnico final (v2.0)](docs/DocumentoTecnicoFinal.md)
- [Modelo C4](docs/c4/README.md) · [Vistas 4+1](docs/arquitectura-4plus1.md) · [Decisiones de arquitectura (ADR)](docs/adr/)
- [Historial de versiones](CHANGELOG.md)
- [Material académico del curso SW707U](docs/README-SW707U.md): rúbrica, línea base, guiones de exposición
- [Prototipo interactivo en Figma](https://www.figma.com/make/CoKplsedJ59U6BkDTlJLht/ComedorUni)

## 👥 Equipo

Proyecto integrador del curso **SW707U Construcción de Software II**, Facultad de Ingeniería Industrial y de Sistemas, Universidad Nacional de Ingeniería (semestre 2026-II).

- **Franz Joe Inga Champi**
- **Yazid Elio Fernandez Dueñas**

Docente: Aníbal Javier Guillén Vásquez.
