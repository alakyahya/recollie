"""Preserve the user's existing notification command, then request collection."""
import sys,json,subprocess,urllib.request
from pathlib import Path
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root))
from backend.paths import PAGE
payload=sys.argv[-1] if len(sys.argv)>1 else '{}'
try:
 old=json.loads((root/'data'/'original-notify.json').read_text())
 if old:subprocess.run(old+[payload],timeout=25,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
except Exception:pass
try:
 token=(root/'data'/'api-token.txt').read_text().strip()
 req=urllib.request.Request(PAGE+'/api/scan',data=b'{}',headers={'Content-Type':'application/json','X-Recollie-Token':token})
 urllib.request.urlopen(req,timeout=3).close()
except Exception:pass # Periodic reconciliation retains the source if the service is offline.
