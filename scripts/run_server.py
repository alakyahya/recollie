import os,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1];os.chdir(root);sys.path.insert(0,str(root))
if sys.stdout is not None:sys.stdout.reconfigure(encoding='utf-8')
if __name__=='__main__':
 import uvicorn
 from backend.paths import PORT
 uvicorn.run('backend.server:app',host='127.0.0.1',port=PORT,log_config=None,access_log=False)
