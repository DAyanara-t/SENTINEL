# Roadmap de versiones

## v0.1 entregada
Tailwind compilado, API, demo, investigador Gemini opcional, LangGraph, MCP stdio, políticas, aprobación de alcance, tickets, auditoría, idempotencia y Compose PostgreSQL.

## v0.2 — fiabilidad y agentes
- Worker externo y Redis, reclamación y reconciliación de trabajos pendientes.
- Checkpoints PostgreSQL para LangGraph e interrupt/Command para aprobaciones.
- Coordinador y operador LangChain con propuestas estructuradas; políticas fuera del LLM.
- Rutas condicionales de investigación adicional con límites.
- Aprobación exacta de propuesta, argumentos y versión del pedido.

## v0.3 — usuarios e integración
- Usuarios con hash de contraseña, sesiones, roles y autorización en cada endpoint/herramienta.
- MCP Streamable HTTP interno con autenticación, separación de servicios.
- Migraciones Alembic y claves foráneas.
- API independiente de NovaMarket para practicar fallos de red e idempotencia externa.

## v0.4 — observabilidad y evaluación
- SSE, métricas de latencia y consumo, pruebas de concurrencia PostgreSQL.
- Casos etiquetados, comparación de políticas y modelos.
- Frontend React/TypeScript, tema claro/oscuro y exportación.
- Despliegue y CI/CD.

No describir funciones futuras como implementadas en CV o demostración.
