from pathlib import Path
import shutil
root=Path(__file__).resolve().parent.parent
if not (root/'.env').exists():shutil.copyfile(root/'.env.example',root/'.env');print('.env creado.')
else:print('.env conservado.')
