# SENTINEL v0.2 — Presentación e informes

## Cambios
- El área principal utiliza todo el ancho disponible; formulario compacto e informe en la columna derecha.
- Historial compacto con selección automática de la investigación más reciente.
- Diagnóstico con títulos, listas, negritas y párrafos; HTML del modelo deshabilitado para renderizado seguro.
- Normalización de respuestas Gemini nuevas e históricas: se extrae texto y se omiten firmas y metadatos de la presentación.
- Se elimina el bloque visible “Resultados verificados” y su JSON. Las evidencias permanecen guardadas internamente.
- Auditoría legible y plegable, sin JSON expuesto en la pantalla.
- Selector claro/noche con preferencia persistida en el navegador.
- Botón “Descargar PDF” en cada investigación; incluye objetivo, estado, fecha, alcance, resumen operativo y diagnóstico.
- Fuentes y Tailwind compilados incluidos: no requiere CDN ni Node para ejecutar.

## Aplicar a tu instalación actual
1. Descomprime este ZIP en una carpeta temporal.
2. Copia su contenido sobre la carpeta SENTINEL actual, reemplazando archivos de código.
3. Conserva tu `.env`, `sentinel.db` (si usas SQLite) y el volumen PostgreSQL existente. Este paquete no incluye credenciales ni una base de datos para sobrescribirlos.
4. En PowerShell, desde tu carpeta actual:

```powershell
docker compose up -d --build api
```

5. Abre http://localhost:8000 y pulsa Ctrl+F5.
6. Selecciona una investigación anterior: su diagnóstico también se limpiará al visualizarlo, sin cambiar los datos guardados.
7. Prueba el selector de tema y “Descargar PDF”.

No ejecutes reset_demo ni docker compose down -v para actualizar: no hace falta borrar datos.

Si ejecutas sin Docker:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Detén primero la instancia anterior. Usa el mismo `.env` y base de datos.

## Archivos principales modificados
- app/static/index.html
- app/static/app.js
- app/static/style.css
- app/static/tailwind.css
- app/graph.py
- app/main.py
- app/presentation.py (nuevo)
- app/reports.py (nuevo)
- app/assets/ (fuentes del PDF y licencia)
- requirements.txt y requirements-dev.txt
- tests/test_system.py

## Alcance técnico
No se modifica el motor operativo ni la política de tickets. La aprobación sigue siendo por investigación; las tareas siguen en el proceso API. Este cambio no incorpora roles, Redis ni checkpoints.
