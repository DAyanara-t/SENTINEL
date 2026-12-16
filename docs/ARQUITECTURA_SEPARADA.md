# Arquitectura separada

```mermaid
flowchart TD
    C[Cliente] --> T[Tienda · 8001]
    T --> API[API comercial · 8002]
    V[Personal de ventas] --> ADM[Administración · 8002]
    ADM --> API
    API --> DB[(Base NovaMarket)]
    TEC[Equipo técnico] --> S[SENTINEL · 8000]
    S --> SD[(Base de investigaciones)]
    S --> MC[Cliente MCP]
    MC --> MS[MCP HTTP autenticado · Ventas]
    MS --> DB
```

Tienda: su backend es una pasarela de rutas públicas, no el sistema comercial. No incluye SQLAlchemy ni credenciales MCP. Administración y API comparten el dominio de Ventas, que es dueño de productos, pedidos y tickets. SENTINEL no importa módulos de NovaMarket, no monta sus carpetas ni usa su DATABASE_URL.

## Contrato MCP

- list_orders: lista operativa de pedidos, sin correo ni dirección.
- get_order: estado, incidente e intentos.
- get_order_events: evidencia comercial.
- get_runbook: procedimientos autorizados.
- list_tickets: estado y responsable de los casos.
- retry_order_sync: reintento idempotente con permiso firmado.
- create_ticket: escalamiento con permiso y deduplicación de caso abierto.

El transporte es Streamable HTTP en /mcp/. Se exige Authorization Bearer en cada petición. Las mutaciones exigen además un permiso HMAC con emisor, investigación, alcance de pedidos, aprobación y vencimiento. Ventas aplica las restricciones operativas y registra una clave idempotente por acción; no confía en el texto del modelo.

La credencial de servicio identifica un cliente confiable de la simulación; no es un sistema completo de autorización multiusuario. El permiso lo genera el operador determinista del agente después de validar la aprobación local.

## Persistencia e independencia

SENTINEL nuevo crea investigations, events y technician_sessions. NovaMarket crea orders, tickets, actions y tablas shop_* de productos, ventas, eventos, casos y sesiones. La tienda no crea tablas. Dos volúmenes PostgreSQL distintos en Docker; dos archivos SQLite distintos en local.

Un resultado remoto puede haberse confirmado aunque se corte la conexión antes de recibirlo. Reanudar una investigación conserva su ID y las claves de acciones, por lo que el servidor reconoce el resultado ya persistido. El grafo vuelve a ejecutarse; no hay checkpoints LangGraph de continuación exacta.

## Fuentes técnicas
- https://github.com/modelcontextprotocol/python-sdk
- https://github.com/langchain-ai/langchain-mcp-adapters
- https://reference.langchain.com/python/langchain/agents/factory/create_agent
