"""Read local agent transcripts. Source files are never modified."""
import os,json,re,sqlite3,hashlib,collections,time
from pathlib import Path
from contextlib import closing
from datetime import datetime,timezone
from html import unescape
from urllib.parse import unquote
from .options import places,roots
from .paths import home,LOCAL,ROAMING,WINDOWS
from .lang import say,wording

ROOTS=roots()
OWN=str(Path(__file__).resolve().parents[1])
EXCLUDED={'file-history','shell-snapshots','session-env','telemetry','plugins','subagents','.git','node_modules','.pnpm','.venv','venv','__pycache__','site-packages','Library','Temp','obj','dist','.next','models','blobs','torch','.sandbox','.sandbox-secrets','browser_recordings','generated_images','image_cache','audio_cache','archived-interface-demos'}
SECRET={'.credentials.json','credentials.json','auth.json','oauth_creds.json','.env','id_ed25519','id_ed25519.pub','cap_sid','google_accounts.json'}
def digest(value):return hashlib.sha256(value.encode('utf-8') if isinstance(value,str) else value).hexdigest()
def compact(value):return json.dumps(value,ensure_ascii=False,separators=(',',':'),sort_keys=True)
def source_time(value):
 """Seconds since 1970. Native providers mix Unix seconds, milliseconds and ISO timestamps."""
 try:
  numeric=float(value)
  return numeric/1000 if abs(numeric)>100_000_000_000 else numeric
 except (TypeError,ValueError):
  try:
   stamp=datetime.fromisoformat(str(value).replace('Z','+00:00'))
   if stamp.tzinfo is None:stamp=stamp.replace(tzinfo=timezone.utc)
   return stamp.timestamp()
  except (TypeError,ValueError,OverflowError):return float('-inf')
def clean_user(text):
 for tag in ('environment_context','ADDITIONAL_METADATA','USER_SETTINGS_CHANGE','recommended_plugins','permissions','appshot','recollie-memory'):
  text=re.sub(r'<'+tag+r'\b[^>]*>[\s\S]*?</'+tag+r'>','',text)
 text=re.sub(r'</?USER_REQUEST>','',text)
 return text.replace('\r\n','\n').strip()
def text_parts(content):
 if isinstance(content,str):return content,[]
 if not isinstance(content,list):return '',[]
 texts=[];attachments=[]
 for part in content:
  if not isinstance(part,dict):continue
  if part.get('text') is not None:texts.append(str(part['text']))
  elif part.get('type') in ('image','input_image','image_url','localImage','imageUrl','file','input_file','audio','input_audio','video','input_video'):
   attachments.append(digest(compact(part)))
 return '\n'.join(texts),attachments
def turn(role,text,time=None,attachments=None):
 if role not in ('user','assistant') or (not str(text or '').strip() and not attachments):return None
 text=str(text or '');exact_signature=digest(text.replace('\r\n','\n'))
 text=clean_user(text) if role=='user' else text.replace('\r\n','\n').strip()
 return {'role':role,'text':text,'time':str(time or ''),'attachments':attachments or [],'exact_signature':exact_signature} if text or attachments else None
# What an agent puts in front of a message: the rules of the folder, a skill, the page that is open.
WRAPPER=re.compile(r'\s*(?:# AGENTS\.md instructions[^\n<]*\s*)?<(?!pasted_content)([A-Za-z]+(?:[_-][A-Za-z]+)+|INSTRUCTIONS|skill|heartbeat|wake)\b[^>]*>[\s\S]*?</\1>')
BRIEF=re.compile(r'(?:Background|Task) \(from the session that started this one\)')  # what Claude writes for a session that it starts
GOAL=re.compile(r'\s*<codex_internal_context source="goal">[\s\S]*?<((?:untrusted_)?objective)>\s*([\s\S]*?)\s*</\1>')  # Codex goes on with a goal
REQUEST=re.compile(r'^#+ *My request\b[^\n]*?:',re.M|re.I)
def spoken(wrapper):
 """What the person said inside such a wrapper: in a thread, in a voice call, in answer to a question."""
 tag,text=wrapper[1],wrapper[0]
 if tag=='wake':found=re.findall(r'<message\b[^>]*\bfrom="human"[^>]*>([\s\S]*?)</message>',text)
 elif tag=='realtime_delegation':found=re.findall(r'<input>([\s\S]*?)</input>',text)
 elif tag=='send_user_message_question_reply':found=[json.loads(answer,strict=False) for answer in re.findall(r'"answer":("(?:[^"\\]|\\.)*")',text)]
 else:return ''
 return unescape('\n'.join(found))
def unwrapped(text):
 while (wrapper:=WRAPPER.match(text)):text=spoken(wrapper)+text[wrapper.end():]
 return text.strip()
def typed(t):
 """What the person wrote in this message: nothing where another session, a schedule or a program wrote it.
 A goal stands only in the orders with which Codex goes on with it, so it is taken from there."""
 text=t.get('text') or ''
 if (t.get('source_origin') or {}).get('kind')=='agent_task' or BRIEF.match(text):return ''
 goal=GOAL.match(text);own=unwrapped(text) or (goal[2] if goal else '');return '' if noise(own) else own
def automatic(t):
 """Whether a message has the role of the person and nothing that the person wrote."""
 return bool(t.get('text')) and not typed(t)
def opening(turns):
 """The first message in which somebody says something, without what the agent put in front of it."""
 return next((text for text in (unwrapped(t['text']) for t in turns if t['role']=='user') if text),'')
LINK=re.compile(r'\[([^\]\n]+)\]\((?:[A-Za-z]:[\\/][^()\n]*|[^()\s]+)\)')
def said(text):
 """What somebody wrote, without what the agent put around it; a link reads as its name."""
 text=unwrapped(text);request=REQUEST.search(text)
 return LINK.sub(r'\1',text[request.end():] if request else text).strip()
def asked(turns):
 for t in turns:
  if t['role']=='user' and not noise(unwrapped(t['text'])):
   text=said(t['text'])
   if text:yield text
def words(turns):
 """What the person wrote in a conversation, message by message."""
 return list(asked(turns))
UNNAMED=say('Conversation')  # stands in for a title; earlier ones are in Turkish
GREETING=re.compile(r'(?:(?:'+wording('greeting')+r')(?![\w\'’-])(?:[\s"]|[,.!?:;)😄👋]+(?=\s|$))*)+',re.I)
SENTENCE=re.compile(r'\n|(?<=[:;])\s+|(?<=[.!?])\s+(?![a-zçğıöşü])')
ATTACHED=re.compile(r'@"[A-Za-z]:[\\/][^"\n]+"')  # a file that was handed over with a message
LABEL=re.compile(r'(?:\S+ ){0,3}\S+:|(?:[\w./\\-]+\.\w{2,5}[\s,.;]*)+')  # announces what follows, or only names files
PARENTS=re.compile(r'(?<![A-Za-z])[A-Za-z]:[\\/]+(?:[^\\/\n"\'<>|*?:]{1,80}[\\/]+)+(?=[\w.(])')
def flat(text):
 """Text on one line: links as their names, without the marks of Markdown and HTML."""
 return ' '.join(re.sub(r'^(?:[#>*+•\s–—-]|\d+[.)]\s)+|<[^<>]+>|\*\*|`','',unescape(LINK.sub(r'\1',text))).split())
def plain(text,limit=110):
 """Text as a title: short, and a file by its name alone."""
 text=PARENTS.sub('',flat(text)).rstrip(' ,;:')
 return text if len(text)<=limit else text[:limit].rsplit(' ',1)[0].rstrip(' ,;:-')+'…'
def bare(title):
 """Whether this says nothing about what a conversation is about."""
 return title in ('',UNNAMED,'Konuşma') or bool(GREETING.fullmatch(title))
def opens_with(turns,title):
 """Whether this title only repeats how the conversation begins, or says nothing."""
 return bare(flat(title)) or flat(next(asked(turns),'')).startswith(flat(title))
def title_of(turns,before=()):
 """A title for a conversation that nobody gave a name: the first line that says what it is about, or that its agent answered.
 `before` are earlier orders that begin with the same words; then the title begins where this one is no longer like them."""
 greeting=label=''
 for text in asked(turns):
  alike=max((len(os.path.commonprefix((text,other))) for other in before if other!=text),default=0)
  start=max((m.end() for m in SENTENCE.finditer(text) if m.end()<=alike),default=0)
  for line in map(flat,ATTACHED.sub('',text[start:]).splitlines()):
   met=GREETING.match(line);rest=line[met.end():] if met else line
   if len(re.findall(r'\w\w',rest))>(1 if met else 0):
    if not LABEL.fullmatch(rest):return plain(rest)
    label=label or plain(rest)
   greeting=greeting or met and line or ''
  if label:return label
 return greeting or next((plain(line) for t in turns if t['role']=='assistant' for line in t['text'].splitlines() if re.search(r'\w\w',line) and line[0] not in '{['),UNNAMED)
GARBLED=re.compile('(?:[\u00c2-\u00c5\u00e2\u00f0][\u0080-\u00bf\u0152\u0153\u0160\u0161\u0178\u017d\u017e\u0192\u02c6\u02dc\u2013-\u2122\u20ac]{1,3})+')
def mended(text):
 """UTF-8 that some program read as Windows-1252 and saved like that, once or twice, in its own letters again."""
 def letters(found):
  try:return b''.join(bytes([ord(ch)]) if ord(ch)<256 else ch.encode('cp1252') for ch in found[0]).decode('utf-8')
  except UnicodeError:return found[0]
 for _ in range(3):
  before,text=text,GARBLED.sub(letters,text)
  if text==before:break
 return text
def noise(text):return text.startswith(('Side conversation boundary.','[Continuing toward your standing goal]','[Your active task list was preserved','The following is the Codex agent history','You are tasked','Resume work at','You are `/root`','Continue working toward the active thread goal','<multi_agent','Treat the transcript delta','This session is being continued from a previous conversation'))
def conversation(agent,id,turns,path,title='',cwd='',created='',selector='',complete=True,parent='',program=None):
 """`title` is the name that the agent or the person gave it, '' when it has none. `parent` is the conversation that started this
 one; `program` says whether a script or another agent held it, None when the source does not know."""
 turns=[{**t,'source_origin':{'kind':'agent_task','thread_source':''}} if program and t['role']=='user' else t for t in turns if t]
 if not cwd:
  for t in turns[:12]:
   if t['role']!='user':continue
   m=re.search(r'[A-Za-z]:[\\/][^\n"<>]+' if WINDOWS else r'(?<![\w:/.])/(?:Users|home)/[^\s"<>]+',t['text'])
   if m:cwd=m.group(0);break
 return {'agent':agent,'id':str(id),'title':plain(title or ''),'cwd':cwd or '', 'created':str(created or ''),'turns':turns,'source_path':str(path),'selector':selector,'complete':complete,'parent':parent or '','program':program}
def fingerprint(path):
 parts=[];path=str(path)
 # Only databases have a write-ahead log beside them.
 for f in (path,path+'-wal') if path.lower().endswith(('.sqlite','.db','.vscdb')) else (path,):
  try:s=os.stat(f)
  except OSError:continue
  parts.append([s.st_size,s.st_mtime_ns])
 return compact(parts)

def slashed(path):return str(path).lower().replace('\\','/')
def history_root(root):
 if str(root) in places():return True
 parts=[x.lower() for x in Path(root).parts]
 return any(x in ('.claude','.codex','.gemini','.ollama','hermes','ollama') for x in parts)
def left_out(folder,name):
 """Folders without conversations. Antigravity also stores each transcript cut into byte-sized pieces; the whole file sits beside them."""
 return name in EXCLUDED or name=='chunks' and folder.endswith(os.sep+'logs') or name in ('repos','snapshot') and folder.endswith(os.sep+'opencode') or name in ('data','runtime','backups','tests') and folder==OWN
def transcript(path):
 """Whether a file holds conversations, by its place and name alone."""
 low=slashed(path);name=low.rpartition('/')[2];ext=os.path.splitext(name)[1]
 if ext not in ('.jsonl','.json','.db','.sqlite','.vscdb'):return low.endswith('/.ollama/history')  # what was typed in its command line; there are no answers in it
 if ext=='.vscdb':return low.endswith('/cursor/user/globalstorage/state.vscdb')
 if name in SECRET or name.startswith(('auth.json','oauth')) or 'source-inventory' in name:return False
 if '/.copilot/' in low:return '/session-state/' in low and name=='events.jsonl'
 if '/workspacestorage/' in low or '/emptywindowchatsessions/' in low:return ext in ('.json','.jsonl') and low.split('/')[-2] in ('chatsessions','emptywindowchatsessions')
 if '/share/opencode/' in low:return ext=='.db' and name.startswith('opencode')
 if ext=='.jsonl':return '/.claude/projects/' in low or any(w in low for w in ('session','transcript','history','conversation'))
 if ext=='.json':return 'request_dump' in name or 'conversation' in name or name.startswith('session-') and '/.gemini/' in low
 return name in ('state.db','db.sqlite','thread_history_1.sqlite') or '/antigravity/conversations/' in low or 'hermes' in low and ('state' in name or 'snapshot' in low)
def source(path):
 """The transcript this file belongs to, or None. What is new in a database stands in the log beside it at first."""
 path=path.removesuffix('-wal');folder=next((root for root in ROOTS if path.startswith(root+os.sep)),None)
 if not folder or not transcript(path):return None
 for name in path[len(folder)+1:].split(os.sep)[:-1]:
  if left_out(folder,name):return None
  folder+=os.sep+name
 return path
def discover(listed):
 """Every transcript below the roots. The agents' own folders are walked. A work folder holds hundreds of thousands of files and
 hardly ever a transcript; the file catalog knows them, and listed(root) gives their number and those that may be one."""
 found=set();roots=[];errors=[]
 for root in ROOTS:
  if history_root(root):
   files=[folder+os.sep+name for folder,names in walked(root,errors) for name in names];count=len(files);found.update(filter(transcript,files))
  else:count,files=listed(root);found.update(filter(source,files))
  roots.append({'path':root,'exists':os.path.isdir(root),'files_considered':count})
 return sorted(found),roots,errors
def elsewhere(entry):
 """A junction of Windows is a folder to Python 3.11. What it leads to is read where it really is, not a second time through the link."""
 return os.name=='nt' and entry.stat(follow_symlinks=False).st_reparse_tag==0xA0000003
def walked(root,errors):
 """Like os.walk, which asks the disk once more about each folder."""
 waiting=[root] if os.path.isdir(root) else []
 while waiting:
  folder=waiting.pop();names=[]
  try:
   with os.scandir(folder) as entries:
    for e in entries:
     if not e.is_dir():names.append(e.name)
     elif e.is_dir(follow_symlinks=False) and not left_out(folder,e.name) and not elsewhere(e):waiting.append(e.path)
  except OSError as error:errors.append(str(error))
  yield folder,names

_growing=collections.OrderedDict()  # path -> (what was read, how far, the last bytes before that, when): large transcripts that are being written
def read_log(path,Log):
 """A transcript that grows by lines. What a large one said so far is kept while it is being written, and only its new lines are read."""
 key=str(path);log,end,tail,_=_growing.pop(key,None) or (Log(),0,b'',0);cut=False
 with open(path,'rb') as f:
  f.seek(end-len(tail))
  if f.read(len(tail))!=tail:log,end=Log(),0;f.seek(0)  # it was written anew
  for line in f:
   try:j=json.loads(line.decode('utf-8')) if line.strip() else None
   except ValueError:
    if not line.endswith(b'\n'):cut=True;break  # the line is still being written, or never was finished
    log.malformed=True;j=None
   end+=len(line)
   if isinstance(j,dict):log.add(j)
  if end>1_000_000 and time.time()-os.path.getmtime(path)<1800:f.seek(end-256);_growing[key]=(log,end,f.read(256),time.monotonic())
 result=log.result(path,not (log.malformed or cut))
 if log.malformed or cut:
  for item in result:item['parser_warning']='Malformed JSONL record; preserved as an incomplete source.'
 return result
def forget_logs(quiet=1800):
 """Let go of transcripts nobody has written to for a while."""
 for key in [k for k,kept in _growing.items() if time.monotonic()-kept[3]>quiet]:del _growing[key]

class CodexLog:
 """event_msg is the visible message stream; response_item is its fallback, not a second conversation."""
 def __init__(self):self.events=[];self.responses=[];self.meta={};self.prompts={};self.malformed=False
 def add(self,j):
  p=j.get('payload') or {};kind=j.get('type');stamp=j.get('timestamp','')
  if (j.get('display') or j.get('text')) and j.get('session_id'):self.prompts.setdefault(j['session_id'],[]).append(turn('user',j.get('display') or j.get('text'),j.get('ts')))
  if kind=='session_meta':self.meta=p
  elif kind=='event_msg':
   role={'user_message':'user','agent_message':'assistant'}.get(p.get('type'))
   if role:self.events.append(turn(role,p.get('message',''),stamp))
  elif kind=='response_item' and p.get('type')=='message' and p.get('role') in ('user','assistant') and p.get('channel')!='analysis':
   text,files=text_parts(p.get('content'));self.responses.append(turn(p['role'],text,stamp,files))
 def result(self,path,complete):
  has_attachments=any(t and t.get('attachments') for t in self.responses)
  turns=[t for t in self.responses if t] if has_attachments else [t for t in self.events if t] or [t for t in self.responses if t]
  if not turns and self.prompts:return [conversation('Codex',id,items,path,selector='cli:'+id,complete=False) for id,items in self.prompts.items()]
  id=self.meta.get('id') or Path(path).stem
  return [annotate_codex_origin(conversation('Codex',id,turns,path,title=codex_name(id),cwd=self.meta.get('cwd'),created=self.meta.get('timestamp'),complete=complete and not has_attachments),self.meta)]
def read_codex_jsonl(path):return read_log(path,CodexLog)
CLAUDE_NOISE=re.compile(r'<(agent-message|system-reminder|command-name|command-message|command-args|local-command-stdout|local-command-stderr|local-command-caveat|task-notification|bash-input|bash-stdout|bash-stderr)\b[^>]*>[\s\S]*?</\1>')
class ClaudeLog:
 """Claude Code: visible user prompts and assistant text; tools and thinking are skipped."""
 def __init__(self):self.turns=[];self.meta={};self.title='';self.queued=[];self.marked=[];self.malformed=False
 def add(self,j):
  kind=j.get('type')
  if kind in ('custom-title','agent-name'):self.title=j.get('customTitle') or j.get('agentName') or self.title;return
  if kind=='queue-operation' and j.get('operation')=='enqueue' and isinstance(j.get('content'),str):
   # Messages typed while Claude was working are queued; they are the person's own words too.
   text=CLAUDE_NOISE.sub('',j['content']).strip()
   if text and not text.startswith('<'):self.queued.append((j.get('timestamp') or '',text))
   return
  # What a schedule or the app put into the queue comes out of it with a mark: such words are not the person's.
  given=j.get({'user':'message','attachment':'attachment'}.get(kind,''))
  given=given if isinstance(given,dict) else {}
  if given and (j.get('isMeta') or given.get('isMeta')):self.marked.append(text_parts(given.get('content',given.get('prompt')))[0])
  # What was typed in the middle of the work comes out of the queue as an attachment; with a picture, the words stand only there.
  if kind=='attachment' and given.get('type')=='queued_command' and (given.get('origin') or {}).get('kind')=='human' and not j.get('isSidechain') and not given.get('isMeta'):
   text=CLAUDE_NOISE.sub('',text_parts(given.get('prompt'))[0]).strip()
   if text:self.queued.append((given.get('timestamp') or j.get('timestamp') or '',text))
   return
  # Compaction summaries are written by Claude in the user role; they are not the user's words.
  if kind not in ('user','assistant') or j.get('isMeta') or j.get('isSidechain') or j.get('isCompactSummary') or j.get('isVisibleInTranscriptOnly'):return
  for key,field in (('id','sessionId'),('cwd','cwd'),('created','timestamp')):self.meta.setdefault(key,j.get(field))
  content=(j.get('message') or {}).get('content')
  if kind=='user':
   if isinstance(content,list) and any(isinstance(x,dict) and x.get('type')=='tool_result' for x in content):return
   origin=j.get('origin') or {}
   # Background task completions are system notices; scheduled triggers are automated prompts.
   if origin.get('kind')=='task-notification' and origin.get('subkind')!='scheduled-trigger':return
   text,files=text_parts(content);text=CLAUDE_NOISE.sub('',text).strip()
   if origin.get('subkind')=='scheduled-trigger':text=re.sub(r'^<scheduled-task\b[^>]*>\s*','',text).replace('</scheduled-task>','').strip()
   t=turn('user',text,j.get('timestamp'),files)
   if t:t['source_origin']={'kind':'agent_task' if origin.get('kind')=='task-notification' else origin.get('kind') or 'user_role','thread_source':'scheduled' if origin.get('subkind')=='scheduled-trigger' else j.get('promptSource') or ''}
  else:
   parts=[x.get('text','') for x in content if isinstance(x,dict) and x.get('type')=='text'] if isinstance(content,list) else [content or '']
   t=turn('assistant','\n'.join(p for p in parts if p),j.get('timestamp'))
  if t:self.turns.append(t)
 def result(self,path,complete):
  # Sessions started in a temporary folder are scratch or tool runs (claude -p), not the person's work.
  if 'appdata/local/temp' in str(self.meta.get('cwd') or '').lower().replace(chr(92),'/'):return []
  # A queued message usually reappears as a normal prompt; keep only the ones that never did.
  norm=lambda value:' '.join(str(value).split())[:400]
  turns=self.turns[:];said={norm(t['text']) for t in turns if t['role']=='user'};long={k for k in said if len(k)>40};seen=set()
  marked={norm(CLAUDE_NOISE.sub('',text)) for text in self.marked}
  for stamp,text in self.queued:
   key=norm(text)
   if key in said or key in seen or len(key)>40 and any(k.startswith(key) or key.startswith(k) for k in long):continue
   seen.add(key);t=turn('user',text,stamp)
   if t:turns.append({**t,'source_origin':{'kind':'agent_task' if key in marked else 'human','thread_source':'queued'}})
  turns.sort(key=lambda t:str(t.get('time') or ''))
  # Consecutive assistant text blocks of one reply are a single visible message.
  merged=[]
  for t in turns:
   if merged and t['role']=='assistant' and merged[-1]['role']=='assistant':
    merged[-1]={**merged[-1],'text':merged[-1]['text']+'\n\n'+t['text'],'exact_signature':digest(merged[-1]['exact_signature']+t['exact_signature'])}
   else:merged.append(t)
  return [conversation('Claude',self.meta.get('id') or Path(path).stem,merged,path,title=self.title,cwd=self.meta.get('cwd') or '',created=self.meta.get('created') or '',complete=complete)]
def read_claude_jsonl(path):return read_log(path,ClaudeLog)
class AgyLog:
 def __init__(self):self.turns=[];self.order=None;self.created='';self.malformed=False
 def add(self,j):
  role='user' if j.get('source')=='USER_EXPLICIT' and j.get('type')=='USER_INPUT' else 'assistant' if j.get('source')=='MODEL' and j.get('type')=='PLANNER_RESPONSE' else None
  if not role:return
  text,attachments=text_parts(j.get('content',''));t=turn(role,text,j.get('created_at'),attachments)
  if t:t['exact_signature']=digest(compact(j));self.turns.append(t)
  if j.get('step_index')==0:self.order=t
  self.created=self.created or j.get('created_at','')
 def result(self,path,complete):
  id=next((p for p in Path(path).parts if re.fullmatch(r'[0-9a-f-]{36}',p)),Path(path).stem)
  return [agy_conversation(path,id,self.turns,self.order,created=self.created,complete=complete and '/chunks/' not in slashed(path))]
def agy_conversation(path,id,turns,order,**more):
 """A conversation of Antigravity, with who wrote its messages. When an agent started it, `order`, the message at its very beginning, is
 that agent's; what comes later the person wrote. In the command line the person wrote what was typed there; the rest is from scripts."""
 known=agy_metadata().get(id,{});line='/antigravity-cli/' in slashed(path)
 def marked(t):
  own=None if t['role']!='user' else _AGY_METADATA['typed'](id,t['text'],t['time']) if line else False if t is order and known.get('parent') else None
  return t if own is None else {**t,'source_origin':{'kind':'human' if own else 'agent_task','thread_source':'cli' if line else 'subagent'}}
 return conversation('Antigravity',id,map(marked,turns),path,**{**known,'program':None},**more)  # every message has its own answer
def read_agy_jsonl(path):return read_log(path,AgyLog)
def ro_db(path):return sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro',uri=True,timeout=30)
def codex_metadata(ids=None):
 """Codex's own table of its sessions: of these ids, or of all."""
 p=Path(home('.codex','state_5.sqlite'))
 if not p.exists():return {}
 with closing(ro_db(p)) as c:
  columns={r[1] for r in c.execute('pragma table_info(threads)')}
  fields=['id','title','cwd','created_at']+[name for name in ('source','thread_source','agent_path','agent_nickname') if name in columns]
  # A thread that nobody named has its whole first message for a title.
  title='name' if 'name' in columns else "case when title=first_user_message then '' else title end" if 'first_user_message' in columns else 'title'
  result={};chosen=() if ids is None else tuple(ids)[:900]
  for row in c.execute(f"select id,{title},{','.join(fields[2:])} from threads"+('' if ids is None else f" where id in ({','.join('?'*len(chosen))})"),chosen):
   meta=dict(zip(fields,row));meta['created']=meta.pop('created_at');result[meta.pop('id')]=meta
  return result

def codex_name(id):
 try:return codex_metadata([id]).get(id,{}).get('title') or ''
 except sqlite3.Error:return ''
WRITTEN_IN=('user','realtime_voice','agent_created_thread')  # by the person; an agent can open a thread for them
def codex_origin(meta):
 """Native origin, independent of a transport message's role='user'. `codex exec` is how scripts and other agents give an order."""
 source=meta.get('source');thread_source='exec' if source=='exec' else meta.get('thread_source') or ''
 if isinstance(source,str) and source.startswith('{'):
  try:source=json.loads(source)
  except ValueError:pass
 subagent=source.get('subagent') if isinstance(source,dict) else None
 spawn=subagent.get('thread_spawn') or {} if isinstance(subagent,dict) else {}
 generated=bool(spawn or isinstance(source,dict) and 'subagent' in source or meta.get('parent_thread_id') or meta.get('agent_path') or thread_source not in ('',*WRITTEN_IN))
 kind='agent_task' if generated else 'human' if thread_source in WRITTEN_IN or source in ('vscode','cli') else 'unknown'
 return {'kind':kind,'thread_source':thread_source or ('subagent' if generated else ''),'agent_path':meta.get('agent_path') or spawn.get('agent_path') or '', 'parent_thread_id':meta.get('parent_thread_id') or spawn.get('parent_thread_id') or ''}

def codex_kin(meta):
 origin=codex_origin(meta)
 return {'parent':origin['parent_thread_id'],'program':None if origin['kind']=='unknown' else origin['kind']=='agent_task'}
def annotate_codex_origin(item,meta):
 origin=codex_origin(meta);item.update(codex_kin(meta),source_origin=origin)
 for t in item['turns']:
  if t['role']=='user':t['source_origin']=origin.copy()
 return item

def source_origin(item,source_turn=None,metadata=None):
 """Resolve old snapshots from native metadata without rewriting originals."""
 if source_turn and source_turn.get('role')=='user' and automatic(source_turn):return {'thread_source':'',**(source_turn.get('source_origin') or {}),'kind':'agent_task'}
 if item.get('agent')!='Codex':return (source_turn or {}).get('source_origin') or {'kind':'user_role','thread_source':''}
 stored=(source_turn or {}).get('source_origin') or item.get('source_origin')
 if stored and stored.get('kind')=='agent_task':return stored
 try:known=(codex_metadata([item.get('session_id') or item.get('id')]) if metadata is None else metadata).get(item.get('session_id') or item.get('id'),{})
 except (OSError,sqlite3.Error):known={}
 if known:
  native=codex_origin(known)
  if native['kind']!='unknown':return native
 if stored and stored.get('kind')!='unknown':return stored
 for source in item.get('sources',[]):
  path=Path(source.get('path',''))
  if path.suffix!='.jsonl' or not path.is_file():continue
  try:
   with path.open(encoding='utf-8') as handle:first=json.loads(handle.readline())
   if first.get('type')=='session_meta' and first.get('payload',{}).get('id')==(item.get('session_id') or item.get('id')):
    return codex_origin(first['payload'])
  except (OSError,ValueError):continue
 return {'kind':'unknown','thread_source':''}
_DB_SEEN={}
def read_codex_db(path):
 metadata=codex_metadata()
 with ro_db(path) as c:
  ids=c.execute('select thread_id,next_rollout_ordinal from thread_history_projection_state').fetchall()
  seen=_DB_SEEN.setdefault(str(path),{})
  for id,ordinal in ids:
   if seen.get(id)==ordinal:continue
   turns=[];malformed=False
   for ts,kind,data in c.execute("select created_at_ms,item_type,item_json from thread_items where thread_id=? and item_type in ('userMessage','agentMessage') order by rollout_ordinal",(id,)):
    try:j=json.loads(data)
    except ValueError:malformed=True;continue
    if kind=='userMessage':
     txt,files=text_parts(j.get('content'));t=turn('user',txt,ts,files)
     if t:t['exact_signature']=digest(compact(j.get('content')))
    else:t=turn('assistant',j.get('text',''),ts)
    if t:turns.append(t)
   m=metadata.get(id,{})
   result=conversation('Codex',id,turns,path,title=m.get('title',''),cwd=m.get('cwd',''),created=m.get('created',''),selector='thread:'+id)
   annotate_codex_origin(result,m)
   if malformed:result.update(complete=False,parser_warning='Malformed visible item; preserved as an incomplete source.')
   yield result
   seen[id]=ordinal
def columns(db,table,*names):
 """These columns for a select; one that an older version of the agent does not have reads as empty."""
 have={r[1] for r in db.execute(f'pragma table_info({table})')};return ','.join(name if name in have else "''" for name in names)
HERMES_HELD={'tool':True,'telegram':False,'tui':False}  # by a program; 'cli' and 'acp' can be either
def read_hermes_db(path):
 with ro_db(path) as c:
  for id,title,created,cwd,parent,source in c.execute('select '+columns(c,'sessions','id','title','started_at','cwd','parent_session_id','source')+' from sessions'):
   turns=[]
   for role,text,ts in c.execute("select role,content,timestamp from messages where session_id=? and role in ('user','assistant') order by id",(id,)):
    t=turn(role,text,ts)
    if t:turns.append(t)
   yield conversation('Hermes',id,turns,path,title=title or '',cwd=cwd or '',created=created,selector='session:'+id,parent=parent,program=HERMES_HELD.get(source))
def read_ollama_db(path):
 with ro_db(path) as c:
  tables={r[0] for r in c.execute("select name from sqlite_master where type='table'")}
  for id,title,created in c.execute('select id,title,created_at from chats'):
   turns=[]
   for message_id,role,text,ts in c.execute("select id,role,content,created_at from messages where chat_id=? and role in ('user','assistant') order by id",(id,)):
    attachments=[digest(compact([name,digest(data or b'')])) for name,data in c.execute('select filename,data from attachments where message_id=? order by id',(message_id,))] if 'attachments' in tables else []
    t=turn(role,text,ts,attachments)
    if t:turns.append(t)
   yield conversation('Ollama',id,turns,path,title=title,created=created,selector='chat:'+id)

def local_path(uri):
 """The folder behind an address like file:///c%3A/Work, in the way this computer writes it."""
 uri=str(uri or '');path=unquote(uri.partition('?')[0])
 if not path.startswith('file://'):return path
 path=path[7:]
 return path.lstrip('/').replace('/','\\') if re.match(r'/[A-Za-z]:',path) else path

def replayed(path):
 """A chat of VS Code. A .json is its state; a .jsonl begins with a state and goes on with what changed in it."""
 text=Path(path).read_text(encoding='utf-8',errors='replace')
 if str(path).endswith('.json'):return json.loads(text),True
 state,whole=None,True
 for line in text.splitlines():
  try:
   if not line.strip():continue
   entry=json.loads(line);kind,keys=entry.get('kind'),entry.get('k') or []
   if kind==0:state=entry.get('v');continue
   at=state
   for key in keys[:-1]:at=at[key]
   if kind==1:
    if isinstance(at,list) and keys[-1]==len(at):at.append(entry.get('v'))
    else:at[keys[-1]]=entry.get('v')
   elif kind==3:at.pop(keys[-1],None)
   elif kind==2:
    kept=at[keys[-1]] if isinstance(at,list) else at.setdefault(keys[-1],[])
    if entry.get('i') is not None:del kept[entry['i']:]
    kept.extend(entry.get('v') or [])
  except (ValueError,KeyError,IndexError,TypeError,AttributeError):whole=False  # a line that is still being written, or one of a newer form
 return state,whole
def read_vscode_chat(path):
 state,whole=replayed(path)
 if not isinstance(state,dict):return []
 turns=[]
 for r in state.get('requests') or []:
  said=r.get('message') or '';at=r.get('timestamp')
  turns.append(turn('user',said if isinstance(said,str) else said.get('text') or '',at))
  parts=[]
  for part in r.get('response') or []:
   if isinstance(part,str):parts.append(part)
   elif isinstance(part,dict) and part.get('kind') in (None,'markdownContent'):
    value=part.get('value',part.get('content'));parts.append(value if isinstance(value,str) else (value or {}).get('value') or '')
  turns.append(turn('assistant',''.join(parts),at))
 try:cwd=local_path(json.loads((Path(path).parents[1]/'workspace.json').read_text(encoding='utf-8')).get('folder'))
 except (OSError,ValueError):cwd=''
 return [conversation('Copilot',state.get('sessionId') or Path(path).stem,turns,path,title=state.get('customTitle') or '',cwd=cwd,created=state.get('creationDate') or '',complete=whole)]
class CopilotLog:
 """The command line of Copilot, and the sessions VS Code holds with it: one line for each event."""
 def __init__(self):self.turns=[];self.meta={};self.malformed=False
 def add(self,j):
  kind,data,stamp=j.get('type'),j.get('data') or {},j.get('timestamp') or ''
  if kind=='session.start':
   where=data.get('context') or {};self.meta={'id':data.get('sessionId'),'created':data.get('startTime') or stamp,'cwd':where.get('cwd') or where.get('gitRoot') or ''}
  elif kind=='session.title_changed':self.meta['title']=data.get('title') or ''
  elif kind in ('user.message','assistant.message') and not data.get('parentToolCallId') and not j.get('agentId'):  # not what a helper was told and said
   if kind=='user.message' and str(data.get('source') or 'user').startswith(('skill','system','command')):return
   files=[digest(compact(f)) for f in data.get('attachments') or []]
   t=turn(kind.split('.')[0],data.get('content') or '',stamp,files)
   if t:self.turns.append(t)
 def result(self,path,complete):
  folder=Path(path).parent;title=self.meta.get('title') or ''
  if not title:
   try:
    known=re.search(r'(?m)^(?:name|summary):[ \t]*(\S.*)$',(folder/'workspace.yaml').read_text(encoding='utf-8'));title=known[1].strip('"\' ') if known and known[1][0] not in '|>' else ''
   except OSError:pass
  return [conversation('Copilot',self.meta.get('id') or folder.name,self.turns,path,title=title,cwd=self.meta.get('cwd') or '',created=self.meta.get('created') or '',complete=complete)]
def read_copilot_cli(path):return read_log(path,CopilotLog)
_CURSOR_SEEN={}  # what each conversation was like when it was read: the database can hold many gigabytes
def read_cursor_db(path):
 seen=_CURSOR_SEEN.setdefault(str(path),{});where={}
 with closing(ro_db(path)) as c:
  tables={r[0] for r in c.execute("select name from sqlite_master where type='table'")}
  if 'cursorDiskKV' not in tables:return
  def value(key):
   row=c.execute('select value from cursorDiskKV where key=?',(key,)).fetchone()
   try:return json.loads(row[0]) if row and row[0] else {}
   except ValueError:return {}
  if 'ItemTable' in tables:
   row=c.execute("select value from ItemTable where key='composer.composerHeaders'").fetchone()
   try:heads=json.loads(row[0]).get('allComposers') or [] if row else []
   except (ValueError,AttributeError):heads=[]
   where={h.get('composerId'):h for h in heads if isinstance(h,dict)}
  # A range of keys is found by the index; "like" would read the whole table.
  for (key,) in c.execute("select key from cursorDiskKV where key>='composerData:' and key<'composerData;'").fetchall():
   data=value(key);id=data.get('composerId') or key.partition(':')[2];mark=digest(compact(data))
   if not data or seen.get(id)==mark:continue
   order=data.get('fullConversationHeadersOnly') or [];turns=[]
   for bubble in (value(f'bubbleId:{id}:{b.get("bubbleId")}') for b in order) if order else data.get('conversation') or []:
    role={1:'user',2:'assistant'}.get(bubble.get('type'))
    t=turn(role,bubble.get('text') or '',bubble.get('createdAt') or (bubble.get('timingInfo') or {}).get('clientStartTime') or '')
    if t:turns.append(t)
   place=data.get('workspaceIdentifier') or where.get(id,{}).get('workspaceIdentifier') or {};uri=place.get('uri') or {}
   cwd=uri.get('fsPath') or local_path(uri.get('external')) if isinstance(uri,dict) else local_path(uri)
   yield conversation('Cursor',id,turns,path,title=data.get('name') or '',cwd=cwd or '',created=data.get('createdAt') or '',selector='composer:'+id,program=True if data.get('subagentInfo') else None)
   seen[id]=mark
def read_opencode_db(path):
 with closing(ro_db(path)) as c:
  newer='session_message' in {r[0] for r in c.execute("select name from sqlite_master where type='table'")}
  for id,title,folder,parent,created in c.execute('select '+columns(c,'session','id','title','directory','parent_id','time_created')+' from session').fetchall():
   turns=[]
   for data,at,parts in c.execute("select m.data,m.time_created,(select json_group_array(json(p.data)) from (select data from part where message_id=m.id order by id) p) from message m where m.session_id=? order by m.time_created,m.id",(id,)):
    text='\n\n'.join(p.get('text') or '' for p in json.loads(parts or '[]') if p.get('type')=='text' and not p.get('synthetic') and not p.get('ignored'))
    turns.append(turn(json.loads(data).get('role'),text,at))
   if newer and not turns:  # version 2 keeps the whole message in one place
    for role,data,at in c.execute('select type,data,time_created from session_message where session_id=? order by seq',(id,)):
     j=json.loads(data);turns.append(turn(role,j.get('text') or text_parts([p for p in j.get('content') or [] if isinstance(p,dict) and p.get('type')=='text'])[0],at))
   yield conversation('OpenCode',id,turns,path,title='' if re.match(r'(?:New|Child) session - ',title or '') else title,cwd=folder,created=created,selector='session:'+id,parent=parent,program=True if parent else None)

def pb_varint(b,i):
 value=0;shift=0
 while i<len(b):
  q=b[i];i+=1;value|=(q&127)<<shift
  if q<128:return value,i
  shift+=7
  if shift>63:raise ValueError('invalid protobuf varint')
 raise ValueError('truncated protobuf')
def pb_fields(b):
 out=[];i=0
 while i<len(b):
  tag,i=pb_varint(b,i);n,w=tag>>3,tag&7
  if n==0:raise ValueError('invalid protobuf field')
  if w==0:v,i=pb_varint(b,i)
  elif w==2:
   length,i=pb_varint(b,i)
   if i+length>len(b):raise ValueError('truncated protobuf field')
   v=b[i:i+length];i+=length
  elif w in (1,5):length=8 if w==1 else 4;v=b[i:i+length];i+=length
  else:raise ValueError('unsupported protobuf wire type')
  out.append((n,w,v))
 return out
def pb_value(b,n):return next((v for f,w,v in pb_fields(b) if f==n),None)
_AGY_METADATA={'seen':None,'of':{},'typed':None}
def agy_metadata():
 """What Antigravity itself notes about its conversations: title, folder, the one that started it, and whether a program gave the order.
 The app and the command line each have their own list; the command line keeps what was typed there by hand, too."""
 lists=[Path(home('.gemini',app,'conversation_summaries.db')) for app in ('antigravity','antigravity-cli')];typed=Path(home('.gemini','antigravity-cli','history.jsonl'))
 seen=[fingerprint(p) for p in (*lists,typed)]
 if _AGY_METADATA['seen']!=seen:
  found={};by_hand=typed_by_hand(typed)
  for p in lists:
   if not p.exists():continue
   with closing(ro_db(p)) as c:
    fields=columns(c,'conversation_summaries','conversation_id','title','workspace_uris','parent_conversation_id','app_data_dir','last_user_input_time')
    for id,title,uris,parent,app,last in c.execute(f'select {fields} from conversation_summaries'):
     try:items=json.loads(uris or '[]');uri=items[0] if items else ''
     except ValueError:uri=uris or ''
     known=found.setdefault(id,{'title':'','cwd':'','parent':'','program':None});cwd=local_path(uri)
     known.update({key:value for key,value in (('title',title),('cwd',cwd),('parent',parent)) if value})
     own=by_hand(id,'',last,True) if app=='antigravity-cli' else None
     if own is not None:known['program']=not own
  _AGY_METADATA.update(seen=seen,of=found,typed=by_hand)
 return _AGY_METADATA['of']
def typed_by_hand(history):
 """What was typed into the command line stands in its history: the words, the moment and the conversation, which its first message does not
 have yet. The answer says whether a message is one of these, or with `any_` whether one of its conversation is; None for one from before
 the history, or when there is none."""
 lines=[]
 for line in history.read_text('utf-8','replace').splitlines() if history.exists() else ():
  try:j=json.loads(line);lines.append((' '.join(j['display'].split()),source_time(j.get('timestamp')),j.get('conversationId') or ''))
  except (ValueError,KeyError,TypeError,AttributeError):continue
 def typed(id,text,time,any_=False):
  start,cut,_=' '.join(text.split()).partition('<truncated ');at=source_time(time)  # without a command in front; a long one without its middle
  if any(start and (words.endswith(start) or cut and start.strip() in words) or abs(at-when)<3 and where in ('',id) or any_ and where==id for words,when,where in lines):return True
  return False if lines and at>=lines[0][1] else None
 return typed
def origins():
 """What the agents' own lists say about their conversations: (agent, id) -> some of 'title', 'parent', 'program' and 'cwd'."""
 found={('Codex',id):{**codex_kin(meta),'title':meta['title'],'cwd':meta['cwd']} for id,meta in codex_metadata().items()}
 found.update({('Antigravity',id):known for id,known in agy_metadata().items()})
 hermes=(LOCAL/'hermes' if WINDOWS else Path(home('.hermes')))/'state.db'
 if hermes.exists():
  with closing(ro_db(hermes)) as c:
   for id,parent,source in c.execute('select '+columns(c,'sessions','id','parent_session_id','source')+' from sessions'):
    found['Hermes',id]={'parent':parent,'program':HERMES_HELD.get(source)}
 return found
def read_agy_db(path):
 turns=[];issues=[];order=None
 with ro_db(path) as c:
  id=Path(path).stem
  for idx,kind,payload,fmt in c.execute('select idx,step_type,step_payload,step_format from steps where step_type in (14,15) order by idx'):
   if not payload:continue
   try:
    outer=pb_value(payload,19 if kind==14 else 20)
    if not isinstance(outer,bytes):continue
    text=pb_value(outer,2 if kind==14 else 1)
    if isinstance(text,bytes):text=text.decode('utf-8')
    else:continue # Planner tool-only steps have no visible assistant text.
    t=turn('user' if kind==14 else 'assistant',text)
    if t:t['exact_signature']=digest(payload);turns.append(t)
    if idx==0:order=t
   except (ValueError,UnicodeDecodeError) as e:issues.append(f'step {idx}: {e}')
 if issues:raise ValueError('; '.join(issues[:5]))
 return [agy_conversation(path,id,turns,order,selector='trajectory:'+id)]

def read_export_md(path):
 text=Path(path).read_text(encoding='utf-8',errors='replace')
 # A legacy export wrote one character per line. Recover it only when the characteristic
 # shape is exact and a valid conversation frontmatter is reconstructed.
 if text.startswith('-\n-\n-\n'):
  if not all(c=='\n' for c in text[1::2]):raise ValueError('damaged legacy export; exact recovery not proven')
  text=text[::2] # Exact inverse of "\\n".join(original_string), including original newlines.
 head=re.match(r'^---\s*\n([\s\S]*?)\n---\s*\n',text)
 if not head:return []
 import yaml
 try:meta=yaml.safe_load(head[1]) or {}
 except yaml.YAMLError:
  meta={m.group(1):m.group(2) for m in re.finditer(r'^(\w+):\s*"(.*)"\s*$',head[1],re.M)}
 agent=meta.get('agent')
 if agent not in ('Codex','Hermes','Ollama','Antigravity','Gemini'):return []
 turns=[]
 sections=re.split(r'^### (👤 Kullanıcı|💻 Codex|🪐 Antigravity|🕊️ Hermes|🦙 Ollama|🤖 Gemini|✨ Gemini)\s*$',text[head.end():],flags=re.M)
 for i in range(1,len(sections)-1,2):
  label,body=sections[i],sections[i+1]
  body=re.sub(r'^\s*\*[^\n]+\*\s*\n','',body)
  body=re.sub(r'\n---\s*\n?\s*$','',body).strip()
  # Export-only tool/thought callouts are not visible conversation text.
  body=re.sub(r'^> \[!(thought|example)\][\s\S]*?(?=\n[^>]|\Z)','',body,flags=re.M).strip()
  t=turn('user' if 'Kullanıcı' in label else 'assistant',body)
  if t:turns.append(t)
 return [conversation(agent,meta.get('id') or Path(path).stem,turns,path,title=meta.get('title',''),cwd=meta.get('cwd',''),created=meta.get('date',''),complete=False)]
def read_json(path):
 j=json.loads(Path(path).read_text(encoding='utf-8',errors='replace'))
 if not isinstance(j,dict):return []
 def messages(value,depth=0):
  if depth>4:return None
  if isinstance(value,str):
   try:value=json.loads(value)
   except ValueError:return None
  if not isinstance(value,dict):return None
  if isinstance(value.get('messages'),list):return value['messages']
  if isinstance(value.get('history'),list):return value['history']
  for key in ('request','body','request_body','payload'):
   result=messages(value.get(key),depth+1)
   if result is not None:return result
  return None
 msgs=messages(j)
 if not isinstance(msgs,list):return []
 agent='Hermes' if 'hermes' in str(path).lower() else 'Antigravity' if 'antigravity' in str(path) else 'Gemini' if '.gemini' in str(path) else 'Ollama'
 turns=[]
 for m in msgs:
  if not isinstance(m,dict):continue
  role=m.get('role') or {'model':'assistant','gemini':'assistant'}.get(m.get('type'),m.get('type'))
  txt,files=text_parts(m.get('content') or m.get('text') or m.get('parts') or '')
  t=turn(role,txt,m.get('timestamp') or m.get('created_at'),files)
  if t:turns.append(t)
 id=j.get('session_id') or j.get('conversation_id') or j.get('sessionId') or Path(path).stem
 return [conversation(agent,id,turns,path,created=j.get('startTime') or j.get('created_at',''),complete=False)]
def read_source(path):
 p=Path(path);low=slashed(p)
 if p.name=='history' and '.ollama' in low:return [conversation('Ollama','cli-history', [turn('user',p.read_text(encoding='utf-8',errors='replace'))],p,title=say('Ollama CLI prompt history'),complete=False)]
 if p.suffix=='.jsonl':
  if p.name=='history.jsonl' and 'antigravity-cli' in low:
   turns=[]
   for line in p.read_text(encoding='utf-8').splitlines():
    try:j=json.loads(line);turns.append(turn('user',j.get('display',''),j.get('timestamp')))
    except ValueError:continue
   return [conversation('Antigravity','cli-history',turns,p,title=say('Antigravity CLI prompt history'),complete=False)]
  if '/.claude/projects/' in low:return read_claude_jsonl(p)
  if '/session-state/' in low and '/.copilot/' in low:return read_copilot_cli(p)
  if 'chatsessions/' in low:return read_vscode_chat(p)
  if '.gemini' in low:return read_agy_jsonl(p)
  return read_codex_jsonl(p)
 if p.suffix=='.vscdb':return read_cursor_db(p)
 if p.suffix in ('.sqlite','.db'):
  with closing(ro_db(p)) as c:tables={r[0] for r in c.execute("select name from sqlite_master where type='table'")}
  if 'thread_items' in tables:return read_codex_db(p)
  if 'trajectory_meta' in tables:return read_agy_db(p)
  if {'session','message','part'}<=tables:return read_opencode_db(p)
  if {'sessions','messages'}<=tables:return read_hermes_db(p)
  if {'chats','messages'}<=tables:return read_ollama_db(p)
  raise ValueError('unrecognized conversation database schema')
 if p.suffix=='.md':return read_export_md(p)
 if p.suffix=='.json':return read_vscode_chat(p) if 'chatsessions/' in low else read_json(p)
 return []
