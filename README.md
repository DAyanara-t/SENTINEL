# SENTINEL | AI Operations Agent

**Agente de inteligencia artificial para investigar incidencias operativas, recuperar pedidos bloqueados y escalar casos que requieren intervención humana.**

Proyecto académico de portafolio · NovaMarket (empresa ficticia) · Simulación de operaciones de e-commerce.

SENTINEL convierte un objetivo escrito en lenguaje natural en una investigación organizada. Consulta pedidos, evidencias y procedimientos, aplica acciones autorizadas bajo reglas de negocio y genera un informe con los resultados. El objetivo es demostrar cómo conectar agentes de IA con procesos empresariales sin conceder al modelo permisos ilimitados.

![Centro operativo de SENTINEL](docs/capturas/01-centro-operativo.webp)

## Funcionalidades principales

- Panel operativo con indicadores de pedidos bloqueados, recuperación y tickets.
- Investigación de incidentes mediante **LangGraph**, con selección de pedidos y objetivo en lenguaje natural.
- Diagnóstico basado en información operativa; modo Gemini opcional para análisis asistido por IA.
- Conexión a herramientas de negocio mediante **Model Context Protocol (MCP)**: consulta de pedidos, eventos y procedimientos.
- Aprobación humana o ejecución automática restringida a operaciones permitidas.
- Recuperación de errores temporales con un reintento controlado y verificación del estado.
- Escalamiento de conflictos de inventario, dirección incompleta o fallos persistentes mediante tickets.
- Historial de investigaciones, trazabilidad de acciones y exportación de informes en PDF.
- Interfaz web responsive, con temas claro y oscuro.

## Capturas del sistema

### 1. Centro operativo

El panel superior muestra el alcance de la investigación, los indicadores y el historial de resultados. La captura corresponde al laboratorio local.

### 2. Gestión de pedidos

![Pedidos del simulador](docs/capturas/02-pedidos.webp)

Estado de cada pedido, incidencia y número de intentos. Los cuatro casos de demostración permiten verificar la recuperación de un fallo temporal y el escalamiento de los casos restantes.

### 3. Administración de ventas (NovaMarket)

![Administración de ventas de NovaMarket](docs/capturas/03-administracion-ventas.webp)

El equipo de ventas gestiona pedidos y despacho, y puede derivar incidencias a SENTINEL. Esta interfaz pertenece al proyecto complementario `NOVAMARKET_VENTAS`. Se anonimizaron los datos de contacto y el identificador del pedido de la captura.

### 4. Tienda de clientes (NovaMarket)

![Tienda de NovaMarket](docs/capturas/04-tienda-novamarket.webp)

Catálogo, carrito y seguimiento de pedidos con pago simulado. Esta interfaz pertenece al proyecto complementario `NOVAMARKET_TIENDA`.

> Las capturas son evidencia de las distintas etapas de desarrollo, no una demo web pública. La tienda y el sistema de ventas se distribuyen por separado; su código no está incluido en este repositorio.

## Tecnologías

| Área | Herramientas |
| --- | --- |
| Backend y API | Python, FastAPI, Pydantic |
| Agentes e IA | LangGraph, LangChain, Google Gemini (opcional) |
| Integración | MCP por stdio en el laboratorio y Streamable HTTP en la versión integrada |
| Persistencia | SQLAlchemy, SQLite y PostgreSQL |
| Frontend | HTML, CSS, JavaScript y Tailwind CSS |
| Informes | ReportLab, Markdown-It |
| Infraestructura y pruebas | Docker, Docker Compose, pytest |

## Arquitectura del agente

```mermaid
flowchart LR
    A[Objetivo y pedidos seleccionados] --> B[Control de alcance y aprobación]
    B --> C[LangGraph: investigar]
    C --> D[MCP: pedidos, eventos y procedimientos]
    D --> E[Diagnóstico por reglas o Gemini]
    E --> F[Política de acciones permitidas]
    F --> G[Reintento y verificación]
    F --> H[Escalar ticket]
    G --> I[Informe y auditoría]
    H --> I
    I --> J[PDF e historial]
```

El LLM solo recibe herramientas de lectura. Las acciones de recuperación y escalamiento se controlan con reglas deterministas, no con el texto generado por el modelo. En la versión integrada el servidor de ventas valida permisos firmados, alcance y acciones idempotentes. El agente tiene su propia base de investigaciones, separada de la base comercial.

## Cómo probar SENTINEL sin claves de IA

El repositorio conserva **dos versiones del proyecto**:

| Versión | Código | Alcance |
| --- | --- | --- |
| Laboratorio local v0.2 | `app/` | Simulación autónoma con cuatro pedidos ficticios, MCP local y una base SQLite. No necesita NovaMarket ni Gemini. |
| Agente integrado | `backend/`, `frontend/` | Versión más reciente con autenticación técnica, MCP remoto y bases separadas. Requiere `NOVAMARKET_VENTAS` para investigar pedidos. |

### Opción A — Demo local autónoma (recomendada para revisar el portafolio)

Con Docker Desktop iniciado, abre la terminal de VS Code en la carpeta del repositorio:

```powershell
docker build -t sentinel-demo .
docker run --rm -p 127.0.0.1:8000:8000 -e AI_MODE=demo -e DATABASE_URL=sqlite:////tmp/sentinel-demo.db sentinel-demo python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Abre **http://localhost:8000**. Selecciona los cuatro pedidos, crea una investigación y aprueba. El laboratorio ejecuta las herramientas MCP locales, no llama a Gemini ni a servicios reales. La base del contenedor es temporal; detenerlo elimina los datos de la sesión. Si el puerto 8000 está ocupado, detén el servicio anterior.

Sin Docker, con Python 3.12 en PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:AI_MODE='demo'
$env:DATABASE_URL='sqlite:///sentinel-demo.db'
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Utiliza una base independiente del agente integrado. No compartas ni subas los archivos `.db`.

### Opción B — Integración empresarial con NovaMarket

Para reproducir todo el flujo comercial necesitas los tres proyectos:

| Aplicación | Web local | Disponibilidad |
| --- | --- | --- |
| SENTINEL | http://localhost:8000 | Incluido aquí |
| NOVAMARKET_TIENDA | http://localhost:8001 | Proyecto separado |
| NOVAMARKET_VENTAS | http://localhost:8002 | Proyecto separado |

1. Copia `.env.example` a `.env` (si todavía no existe).
2. Cambia `TECHNICIAN_PASSWORD` por tu contraseña local y configura `INTEGRATION_API_KEY` con el mismo valor privado en SENTINEL y Ventas. Nunca publiques este archivo.
3. Configura y levanta los servicios complementarios siguiendo la [guía de integración](GUIA_EMPRESA.md).
4. Ejecuta `INICIAR_DOCKER.bat` en Windows o utiliza:

```powershell
docker network create novamarket-demo
docker compose up --build -d
```

Si la red ya existe, omite el primer comando. Accede a 8000, inicia sesión con la contraseña que configuraste e investiga un pedido de NovaMarket. El agente puede arrancar aunque Ventas esté apagado; las consultas de negocio no estarán disponibles hasta conectar MCP.

### Activar Gemini (opcional)

En tu `.env` privado, modifica los valores siguientes con tus propias credenciales:

```dotenv
AI_MODE=gemini
GEMINI_API_KEY=tu_clave_privada
GEMINI_MODEL=nombre_de_modelo_disponible
```

El modo integrado usa la clave para el diagnóstico; las mutaciones se mantienen controladas por reglas. No dejes el modo Gemini activo en pruebas públicas con datos reales. En modo demo no se usa IA generativa; sí se ejecuta el flujo de investigación y las herramientas. Para el laboratorio en Docker autónomo, configura las variables localmente si deseas activar Gemini (no incluyas el archivo `.env` en la imagen).

## Estructura del repositorio

```text
SENTINEL/
├── app/                # Laboratorio autónomo y servidores MCP locales
├── backend/            # API del agente integrado, MCP remoto y autenticación
├── frontend/           # Interfaz de la versión integrada
├── docs/               # Arquitectura, guía y capturas
├── scripts/            # Configuración y pruebas de integración
├── tests/              # Pruebas funcionales de ambas versiones
├── .env.example        # Variables de entorno sin secretos
├── compose.yaml        # Docker Compose del agente integrado
├── Dockerfile
└── README.md
```

## Pruebas y alcance

Instala las dependencias de desarrollo y ejecuta las pruebas por versión para aislar las variables de entorno y las bases temporales:

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest tests/test_system.py -q
python -m pytest tests/test_sentinel.py -q
```

La documentación original registra validaciones funcionales del laboratorio y de la versión integrada. Consulta [VALIDACION.md](VALIDACION.md), [VALIDACION_UI_v0_2.md](VALIDACION_UI_v0_2.md) y [GUIA_EMPRESA.md](GUIA_EMPRESA.md). No se ha verificado nuevamente en esta publicación una ejecución completa en Docker, PostgreSQL ni una llamada real a Gemini. La integración HTTP de los tres sistemas requiere sus repositorios complementarios.

Es un proyecto académico, no un sistema comercial de producción: pagos, clientes, productos y operaciones son simulados. No incluye despliegue público, gestión de roles empresariales ni conexión con plataformas de pago reales.

## Documentación adicional

- [Arquitectura del laboratorio](docs/ARQUITECTURA.md)
- [Arquitectura de los tres proyectos separados](docs/ARQUITECTURA_SEPARADA.md)
- [Guía de integración empresarial](GUIA_EMPRESA.md)
- [Demo y presentación para CV](docs/DEMO_Y_CV.md)
- [Roadmap](docs/ROADMAP.md)

**Portafolio de Ingeniería de Ciencia de Datos con Inteligencia Artificial.**
