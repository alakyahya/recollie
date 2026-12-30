import json,sys,uuid,urllib.request
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]));from backend.paths import PAGE
sys.stdout.reconfigure(encoding='utf-8')
session=uuid.uuid4().hex;model=sys.argv[1] if len(sys.argv)>1 else 'qwen3:1.7b';project=sys.argv[2] if len(sys.argv)>2 else 'Tümü';messages=[]
print('Recollie · Ollama. Model:',model,'· project:',project,'· /bye ends it')
while True:
 try:prompt=input('You > ')
 except (EOFError,KeyboardInterrupt):break
 if prompt.strip()=='/bye':break
 if not prompt.strip():continue
 messages.append({'role':'user','content':prompt})
 data={'model':model,'messages':messages,'stream':False,'think':False,'recollie_session_id':session,'recollie_project':project,'keep_alive':0}
 try:
  req=urllib.request.Request(PAGE+'/api/chat',data=json.dumps(data,ensure_ascii=False).encode(),headers={'Content-Type':'application/json'})
  result=json.load(urllib.request.urlopen(req,timeout=180));text=result.get('message',{}).get('content','');print('Ollama >',text);messages.append({'role':'assistant','content':text})
  print('Memory:',len(result.get('recollie_context',{}).get('notes',[])),'records')
 except Exception as e:print('Error:',e);messages.pop()
