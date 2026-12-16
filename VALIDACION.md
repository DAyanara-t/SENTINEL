# Validación de la entrega v0.1

Entorno comprobado: Linux, Python 3.12. Dependencias en requirements-tested.txt.

## Resultado
- `python -m pytest tests -q`: **6 pruebas aprobadas**.
- Compilación Tailwind: correcta, CSS incluido.
- `node --check app/static/app.js`: correcto.
- Arranque real Uvicorn: correcto.

## Cobertura
1. Circuito completo con dos servidores MCP stdio reales: aprobar, reintentar, verificar y escalar; 1 pedido recuperado y 3 escalados desde base limpia.
2. Rechazo de acciones sin aprobación, fuera de alcance o sobre inventario; reutilización de resultado persistido.
3. Validación de pedidos desconocidos y rechazo de aprobación tras cancelación.
4. Ruta Gemini con proveedor simulado: solo herramientas de lectura disponibles y tokens agregados. No es prueba de una llamada real al proveedor.
5. Reanudación sin duplicar tickets.
6. Rechazo inmediato de modo Gemini sin clave configurada.

## No comprobado aquí
- Llamada real a Gemini: necesita una clave y modelo válidos del usuario.
- Docker y PostgreSQL: archivos preparados; Docker no está disponible en el entorno de verificación.
- Windows: guía preparada; las pruebas se ejecutaron en Linux.
- Prueba visual automatizada en navegador: no completada porque la descarga del navegador falló. Se verificaron HTML servido, JavaScript y CSS compilado.
- Concurrencia de múltiples workers, carga, sesiones de usuario y seguridad de producción: fuera del alcance v0.1.

No se atribuyen métricas de precisión del diagnóstico ni de ahorro a estas pruebas funcionales.
