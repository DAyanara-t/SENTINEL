import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
if '--confirm' not in sys.argv:raise SystemExit('Detén la API. Esto borra pedidos, investigaciones, tickets y auditoría de la base configurada. Añade --confirm para continuar.')
from app.db import Base,engine,initialize
Base.metadata.drop_all(engine)
initialize()
print('Laboratorio restablecido. Reinicia la API.')
