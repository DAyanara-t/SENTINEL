# Empresa NovaMarket — tres proyectos independientes

## Qué contiene cada ZIP

| Proyecto | Web | Datos que le pertenecen |
|---|---|---|
| SENTINEL | http://localhost:8000 | Investigaciones, evidencias, informes y sesiones técnicas |
| NOVAMARKET_TIENDA | http://localhost:8001 | Ninguna base: interfaz de clientes y pasarela de API pública |
| NOVAMARKET_VENTAS | http://localhost:8002 | Productos, inventario, pedidos, eventos comerciales, tickets y sesiones de ventas |

Cada ZIP incluye su carpeta principal. Descomprímelos en una misma carpeta de trabajo, por ejemplo:

```text
DEMO_EMPRESA/
├── SENTINEL/
├── NOVAMARKET_TIENDA/
└── NOVAMARKET_VENTAS/
```

Los proyectos no importan código ni abren archivos de datos de los otros. Pueden estar en distintas ubicaciones si configuras sus URLs; solo el script de pruebas integradas espera las tres carpetas hermanas.

## Instalación recomendada con Docker Desktop

No necesitas instalar PostgreSQL ni librerías Python en Windows para esta opción. Cada backend tiene su propio PostgreSQL y volumen, sin acceso compartido entre bases.

Antes de empezar, detén la versión anterior que ocupe el puerto 8000. No borres su carpeta ni sus volúmenes. Esta entrega se instala en carpetas nuevas y no migra automáticamente los datos del laboratorio anterior.

1. Abre Docker Desktop.
2. Desde cualquier terminal, crea una sola vez la red de comunicación:

```powershell
docker network create novamarket-demo
```

Si ya existe, continúa. Esta red comunica servicios, no comparte bases de datos.

3. Abre una terminal dentro de **NOVAMARKET_VENTAS**:

```powershell
Copy-Item .env.example .env
docker compose up --build -d
```

4. Abre otra terminal dentro de **NOVAMARKET_TIENDA**:

```powershell
Copy-Item .env.example .env
docker compose up --build -d
```

5. Abre otra terminal dentro de **SENTINEL**:

```powershell
Copy-Item .env.example .env
docker compose up --build -d
```

No repitas Copy-Item sobre un `.env` que ya configuraste: conserva sus valores. Como alternativa, cada proyecto incluye `INICIAR_DOCKER.bat`, que crea el `.env` solo cuando no existe, prepara la red y levanta su propio Compose.

Comprueba cada proyecto desde su carpeta:

```powershell
docker compose ps
docker compose logs --tail=60
```

## Accesos locales de demostración

- Ventas: utiliza la contraseña configurada en su `.env` (el proyecto de Ventas se distribuye por separado).
- SENTINEL: utiliza `TECHNICIAN_PASSWORD` de tu `.env`. La plantilla pública contiene un marcador de ejemplo, no una contraseña privada. Configura una contraseña propia.
- Tienda: no requiere iniciar sesión para comprar en el simulador.

Puedes cambiar las contraseñas en sus respectivos `.env`. Las sesiones de ventas y técnicos son independientes. No son usuarios individuales ni un sistema completo de roles.

## Conexión entre proyectos

SENTINEL y Ventas deben tener el mismo valor de `INTEGRATION_API_KEY`. Es una credencial local de servicio: no la ingresas en la interfaz ni se entrega a la tienda. Configura un valor privado compartido entre ambos `.env`; la plantilla pública de SENTINEL contiene un marcador, no la clave anterior. Si lo cambias, actualiza ambos archivos y recrea ambos servicios.

- En ejecución local: SENTINEL conecta a `http://localhost:8002/mcp/`.
- En Docker: Compose cambia esa URL a `http://novamarket-ventas:8002/mcp/` usando la red externa.
- La tienda consulta únicamente las operaciones públicas de la API de Ventas. En Docker usa el nombre del servicio; el navegador siempre accede por localhost:8001.
- Las URLs de navegación del navegador permanecen en localhost:8000/8001/8002. No las sustituyas por nombres internos de Docker.

No hace falta CORS: el navegador de la tienda consulta su propia pasarela, y esta llama a la API comercial desde el servidor. La pasarela no reenvía cookies ni permite rutas administrativas.

## Primera simulación completa

1. Entra a la tienda (8001), añade un producto y completa nombre, correo y dirección de prueba.
2. Confirma la compra. Guarda el número y código privado de seguimiento. El pago está simulado; no hay tarjeta, cobro ni correo real.
3. Entra a Ventas (8002), abre el pedido y selecciona “Error temporal al sincronizar despacho”. Procesa el pedido.
4. Pulsa “Investigar con SENTINEL”. Se abre el sistema técnico (8000), pide su contraseña y mantiene el pedido preseleccionado.
5. Crea una investigación, revisa el alcance y aprueba la ejecución.
6. SENTINEL consulta estado y eventos mediante MCP HTTP, emite un permiso firmado y ejecuta el reintento autorizado.
7. Ventas comprueba la firma, el pedido permitido, la caducidad, el tipo de error y el máximo de intentos. Guarda el resultado y devuelve la evidencia.
8. SENTINEL verifica el estado y genera el informe descargable en PDF.
9. Vuelve a Ventas: el pedido estará listo para despacho. Registra el despacho y confirma la entrega simulada.
10. En la tienda, usa “Seguir mi pedido”. El mismo pedido aparecerá entregado y mostrará su historial, incluida la recuperación MCP remota.

También puedes simular dirección insuficiente, inventario y fallo persistente. Esos casos se escalan a un ticket. En Ventas, “Registrar resolución humana” permite guardar la corrección y su justificación; después continúan despacho y entrega. Repetir una investigación no duplica un caso abierto del mismo pedido.

## Gemini

Solo SENTINEL usa Gemini. Copia manualmente tus valores GEMINI_API_KEY y GEMINI_MODEL al `.env` nuevo de SENTINEL y cambia AI_MODE=gemini. No copies indiscriminadamente todo el `.env` antiguo: las conexiones de esta versión son diferentes.

En modo demo no se llama a un LLM, pero sí se ejecutan LangGraph y MCP HTTP reales. En modo Gemini, el investigador LangChain tiene herramientas de lectura; las mutaciones permanecen controladas por reglas y permisos. No se necesita otra API externa.

Aplica cambios de configuración desde la carpeta correspondiente:

```powershell
docker compose up -d --force-recreate
```

## Si un sistema está apagado

- SENTINEL puede arrancar sin Ventas, consultar su historial local y descargar informes guardados. Las consultas o acciones comerciales muestran conexión no disponible.
- Ventas puede procesar operaciones normales sin SENTINEL; se pierde temporalmente el análisis del agente.
- La tienda muestra un mensaje si no puede registrar o consultar una compra porque Ventas no está disponible.
- Al volver a iniciar Ventas, las interfaces recuperan la comunicación. Un trabajo fallido de SENTINEL puede reanudarse con sus claves idempotentes.

## Uso sin Docker (SQLite independiente)

Python 3.12 recomendado. Dentro de cada proyecto:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe scripts\setup.py
```

Después, deja una terminal abierta por proyecto:

Ventas:
```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8002
```
Tienda:
```powershell
.\.venv\Scripts\python.exe -m uvicorn gateway:app --host 127.0.0.1 --port 8001
```
SENTINEL:
```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Cada uno incluye `INICIAR_WINDOWS.bat` para usos posteriores. No uses --reload para las primeras pruebas. No mezcles dos instancias en el mismo puerto.

## Conservación de datos anteriores

Esta es una separación de proyectos, no una migración automática del laboratorio monolítico. Conserva sus archivos y volúmenes originales. Los pedidos de NovaMarket comienzan con las compras nuevas, sin los cuatro pedidos sembrados de la versión anterior.

Si tu historial de SENTINEL está en SQLite, puedes respaldar y copiar su `sentinel.db` a la carpeta nueva SENTINEL antes de arrancar en modo local. La estructura de investigaciones se conserva y las tablas históricas de negocio, si existen en esa copia, no se consultan. No copies esa base a NovaMarket Ventas. Para PostgreSQL se requiere una migración específica; no reutilices el volumen comercial como base del agente.

## Límites actuales

Todo funciona como simulación local. Pagos, transporte y contacto con el cliente son ficticios. No hay publicación en Internet ni envío de correos. No hay monitor automático: el encargado inicia investigaciones. Las contraseñas y credenciales de la plantilla son marcadores de demostración y deben reemplazarse; el control de servicio es clave compartida y permisos firmados, no OAuth empresarial. No se implementaron Redis, workers externos, alta disponibilidad ni roles por usuario.

## Comprobaciones de esta entrega

- 11 pruebas unitarias/funcionales: 5 Ventas, 3 SENTINEL, 3 Tienda.
- Integración HTTP real con tres procesos y dos archivos SQLite distintos: compra, MCP remoto, recuperación, despacho, entrega y PDF.
- Navegador real con tres orígenes, accesos independientes, temas, descarga y seguimiento.
- Se apagó Ventas y se comprobó que SENTINEL conserva el acceso a su diagnóstico guardado.
- No se probaron Docker/PostgreSQL ni Windows en el entorno de construcción. Los Compose y comandos están preparados para probarlos en tu equipo. Gemini se conserva, sin una llamada real en esta validación.

## Pruebas reproducibles

Dentro de cada proyecto instala requirements-dev.txt y ejecuta `python -m pytest tests -q`. Usan bases temporales y proveedores simulados donde corresponde.

Con las tres carpetas hermanas y las dependencias de desarrollo de SENTINEL instaladas:

```powershell
.\.venv\Scripts\python.exe scripts\probar_empresa.py
```

Ese script inicia temporalmente los tres procesos en 8040/8041/8042, con bases y credenciales de prueba, comprueba el circuito completo y los detiene. No usa tus datos ni tu clave Gemini. Deben estar libres esos puertos.
