# Arquitectura SENTINEL v0.1

## Contexto
NovaMarket, comercio electrónico ficticio, necesita recuperar pedidos bloqueados. SENTINEL investiga con herramientas y conserva evidencia. La primera versión prioriza un circuito completo y reproducible.

## Flujo implementado
```mermaid
flowchart TD
    U[Usuario] --> UI[Interfaz Tailwind]
    UI --> API[FastAPI]
    API --> A{Autonomía elegida}
    A -->|Revisión| P[Aprobación del alcance]
    A -->|Automática| G[LangGraph]
    P -->|Aprobar| G
    G --> I[Investigador]
    I --> C[Cliente MCP]
    C --> O[MCP operaciones stdio]
    C --> T[MCP tickets stdio]
    O --> DB[(SQLite o PostgreSQL)]
    T --> DB
    I --> OP[Operador por políticas]
    OP --> C
    OP --> V[Verificar resultado]
    V --> R[Informe y auditoría]
    R --> DB
    DB --> API
```

No hay Redis ni worker externo. BackgroundTasks ejecuta una investigación asincrónica dentro del proceso API. Un solo proceso de API es el despliegue soportado. La interfaz consulta estado cada cuatro segundos.

## Gemini y autonomía
`create_agent` recibe un ChatGoogleGenerativeAI y dos herramientas MCP de lectura. El agente decide si consulta y cómo sintetiza el diagnóstico. El alcance de la ejecución está seleccionado en la interfaz; no se deducen fechas ni filtros del texto libre. Los permisos no provienen del prompt.

El grafo superior es fijo: investigar → operar → reportar. No hay replanificación LLM del operador ni varios agentes autónomos. El operador verifica cada reintento y escala cuando no hay recuperación. Límites: un intento por pedido; 10 pasos para investigador; 180 segundos para la ejecución del grafo; proveedor con timeout y un reintento. El descubrimiento inicial de herramientas se realiza antes del timeout global del grafo.

## MCP
Se usa FastMCP del SDK `mcp` con stdio. MultiServerMCPClient descubre herramientas y las adapta a LangChain. Los procesos reciben DATABASE_URL y usan el mismo entorno Python. Los servidores no se exponen por HTTP ni requieren claves externas. Las herramientas de escritura solo se entregan al operador determinista, no al investigador LLM. Los procesos locales y su entorno se consideran confiables en esta entrega.

## Modelo relacional
```mermaid
erDiagram
    INVESTIGATIONS ||--o{ EVENTS : registra
    INVESTIGATIONS ||--o{ ACTIONS : ejecuta
    INVESTIGATIONS ||--o{ TICKETS : escala
    ORDERS ||--o{ ACTIONS : recibe
    ORDERS ||--o{ TICKETS : origina
```

Las relaciones de la figura son lógicas: esta versión utiliza claves de referencia y claves compuestas lógicas, sin constraints FOREIGN KEY en todos los modelos. La versión posterior incorporará migraciones y restricciones explícitas.

- orders: estado, tipo de error y número de intentos.
- investigations: objetivo, alcance, aprobación, estado JSON y clave de solicitud única.
- actions: clave idempotente, pedido y resultado.
- tickets: clave única por investigación/pedido y motivo.
- events: cambios, verificaciones y evidencia.

## Consistencia
Reintentar comprueba investigación activa, alcance, aprobación y tipo de error. La actualización condicional de pedido, acción y evento se confirma en una transacción. Un resultado ya persistido se devuelve sin repetir la acción. Ticket y evento se confirman juntos. Una clave de solicitud repetida devuelve la investigación existente.

El arranque convierte investigaciones running o queued en interrupted. Reanudar vuelve a ejecutar el grafo; no hay checkpoint durable de LangGraph. Las acciones previas se reconocen por sus claves o estado del pedido. Los trabajos queued interrumpidos también pueden reanudarse al reiniciar; un worker con reconciliación automática queda pendiente. La demo no promete exactly-once para sistemas externos; las mutaciones actuales solo afectan la misma base transaccional.

## API
| Endpoint | Uso |
|---|---|
| GET /health | Salud y modo |
| GET /api/config | Configuración pública sin secretos |
| GET /api/orders | Pedidos ficticios |
| GET /api/tickets | Incidencias |
| POST /api/runs | Crear con objetivo, alcance, autonomía y request_key |
| GET /api/runs | Historial |
| GET /api/runs/{id} | Estado, resultados y eventos |
| POST /api/runs/{id}/approve | Aprobar alcance |
| POST /api/runs/{id}/reject | Rechazar |
| POST /api/runs/{id}/resume | Reejecutar tras fallo o interrupción |

## Interfaz
HTML semántico + JavaScript sin framework + Tailwind 3.4 compilado, sin CDN. Vistas: centro operativo, pedidos, tickets y arquitectura. Los valores provenientes de API se escapan antes de insertarse como HTML. No se almacena ni muestra razonamiento privado del modelo; solo herramientas, resultados y diagnóstico final.

## Fuentes técnicas
- https://reference.langchain.com/python/langchain/agents/factory/create_agent
- https://reference.langchain.com/python/langchain-google-genai/chat_models/ChatGoogleGenerativeAI
- https://github.com/langchain-ai/langchain-mcp-adapters
- https://github.com/modelcontextprotocol/python-sdk
- https://ai.google.dev/gemini-api/docs/api-key
- https://tailwindcss.com/docs


## Actualización v0.2
Interfaz de ancho completo con temas claro/noche. `presentation.py` normaliza bloques de Gemini y renderiza Markdown con HTML deshabilitado, también para investigaciones guardadas en v0.1. `reports.py` genera PDF con ReportLab y fuentes locales. Endpoint nuevo: `GET /api/runs/{id}/report.pdf`. La interfaz usa `presentation.diagnosis_html` y elimina el bloque técnico de resultados; las evidencias originales permanecen en estado/auditoría.
