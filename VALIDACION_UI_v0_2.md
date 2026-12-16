# Validación v0.2

- Ocho pruebas Python aprobadas: circuito MCP, políticas, reanudación, ruta Gemini simulada, normalización de bloques históricos, protección frente a HTML no confiable y descarga PDF.
- Tras el ajuste final de paginación: pruebas específicas de normalización y PDF aprobadas nuevamente.
- Tailwind compilado y JavaScript sin errores de sintaxis.
- PDF de ejemplo renderizado e inspeccionado: títulos, listas, acentos, cabecera y pie legibles; sin resultados JSON ni metadatos del proveedor.
- No se realizó una llamada real a Gemini en este entorno. Se conserva la integración del proyecto y se prueba con proveedor simulado.
- No se ejecutó Docker/PostgreSQL ni Windows aquí. No se modifica el esquema de datos.
- Comprobación real con Chromium/Playwright: escritorio de 1900 px, tamaños intermedios de 1024 y 768 px, y móvil de 390 px sin desbordamiento horizontal.
- Temas claro y oscuro inspeccionados visualmente; persistencia al recargar comprobada.
- Descarga del PDF desde el botón comprobada y sin errores JavaScript en consola.
- Diagnóstico histórico convertido a HTML legible; no aparece el bloque “Resultados verificados” ni firmas internas.
