import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from backend.config import settings
if not settings.gemini_api_key:raise SystemExit('Configura GEMINI_API_KEY en .env primero.')
from google import genai
try:
    for model in genai.Client(api_key=settings.gemini_api_key).models.list():
        methods=getattr(model,'supported_actions',None) or []
        if not methods or 'generateContent' in methods:
            print(model.name, ' | ', ', '.join(methods))
except Exception as e:
    raise SystemExit('No se pudo listar modelos ('+type(e).__name__+'). Revisa clave, permisos y conexión.')
