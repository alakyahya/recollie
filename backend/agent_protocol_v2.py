"""Observable agent handoffs. Traces prove a response was returned, not model compliance."""
import inspect,json,math,re
from fastapi import APIRouter,HTTPException,Body
from .core import compact,now
from .readcache import answer
from .lang import say

router=APIRouter(prefix='/api/v2')
STORE=None
PROPOSE=None

def setup(store,propose_callback=None):
 global STORE,PROPOSE
 STORE=store;PROPOSE=propose_callback
 with store.lock:
  store.db.execute('''create table if not exists agent_sessions(
   agent text,session_id text,project text,state text,opened_at text,closed_at text,last_seen text,
   open_count integer default 0,close_count integer default 0,budget integer,returned_tokens integer,
   note_ids text,working_ids text,proposals_requested integer default 0,proposals_saved integer default 0,
   proposals_rejected integer default 0,primary key(agent,session_id))''');store.db.commit();store.watch('agent_sessions')

def identifier(data,key,maximum=200):
 value=data.get(key)
 if not isinstance(value,str) or not value.strip() or len(value)>maximum or re.search(r'[\x00-\x1f]',value):raise HTTPException(422,say('{key} must be a text that is not empty',key=key))
 return value.strip()

def session_value(row):
 if not row:return None
 result=dict(row)
 for key in ('note_ids','working_ids'):result[key]=json.loads(result[key] or '[]')
 return result

def cost(value):return math.ceil(len(compact(value))/2)

@router.post('/agent-sessions/open')
def session_open(data:dict=Body(...)):
 data=dict(data);agent=identifier(data,'agent',120);sid=identifier(data,'session_id');project=STORE.project_called(identifier(data,'project',120))
 if not isinstance(data.get('query',''),str):raise HTTPException(422,say('query must be text'))
 raw_budget=data.get('budget',1800)
 if isinstance(raw_budget,bool) or not isinstance(raw_budget,int):raise HTTPException(422,say('budget must be a whole number'))
 budget=max(600,min(raw_budget,4000));at=now()
 with STORE.lock:
  existing=STORE.db.execute('select state from agent_sessions where agent=? and session_id=?',(agent,sid)).fetchone()
  if existing and existing['state']=='closing':raise HTTPException(409,say('The session is being closed; open it again when that is done'))
  context=STORE.context(data.get('query',''),project,max(200,budget-250),agent)
  response={'session':{'agent':agent,'session_id':sid,'project':project,'state':'open'},'context':context,'budget':budget,'estimated_tokens':0,'trace_rule':say('The context that was given is noted; this does not prove that the model used it.')}
  given=len(context['notes'])+len(context.get('working_context',[]));told=len(context['general_rules'])
  while cost(response)>budget-10:
   if context['notes']:context['notes'].pop()
   elif context.get('working_context'):context['working_context'].pop()
   elif len(context.get('query',''))>80:context['query']=context['query'][:80]
   elif context['general_rules']:context['general_rules'].pop()
   else:break
   context['estimated_tokens']=cost(context)
  response['estimated_tokens']=cost(response)+3
  # What did not fit after all was not given, so it is not noted as read.
  row=STORE.db.execute('select id,note_ids from usage order by id desc limit 1').fetchone();noted=json.loads(row['note_ids']);rules=len(noted)-given
  left=[n['id'] for n in context['notes']]+[n['id'] for n in context.get('working_context',[])]
  if len(left)<given or len(context['general_rules'])<told:STORE.db.execute('update usage set note_ids=? where id=?',(compact(left+noted[given:given+max(0,rules-(told-len(context['general_rules'])))]),row['id']))
  STORE.db.execute('''insert into agent_sessions(agent,session_id,project,state,opened_at,closed_at,last_seen,open_count,close_count,budget,returned_tokens,note_ids,working_ids)
   values(?,?,?,'open',?,null,?,1,0,?,?,?,?)
   on conflict(agent,session_id) do update set project=excluded.project,state='open',opened_at=excluded.opened_at,closed_at=null,last_seen=excluded.last_seen,open_count=open_count+1,budget=excluded.budget,returned_tokens=excluded.returned_tokens,note_ids=excluded.note_ids,working_ids=excluded.working_ids''',
   (agent,sid,project,at,at,budget,response['estimated_tokens'],compact([n['id'] for n in context['notes']]),compact([n['id'] for n in context.get('working_context',[])])))
  STORE.db.commit();STORE.event('agent_session_opened',{'agent':agent,'session_id':sid,'project':project,'returned_note_ids':[n['id'] for n in context['notes']],'returned_working_ids':[n['id'] for n in context.get('working_context',[])],'estimated_tokens':response['estimated_tokens']})
  return response

def bounded_result(note):
 # Successful proposals can contain thousands of provenance references; keep IDs addressable.
 result={k:note.get(k) for k in ('id','title','project','status','revision','record_result')}
 result['sources_total']=note.get('sources_total',len(note.get('sources',[])));return result

@router.post('/agent-sessions/close')
def session_close(data:dict=Body(...)):
 data=dict(data);agent=identifier(data,'agent',120);sid=identifier(data,'session_id');proposals=data.get('proposals',[])
 if not isinstance(proposals,list) or len(proposals)>12 or any(not isinstance(p,dict) for p in proposals):raise HTTPException(422,say('proposals may hold at most 12 records'))
 with STORE.lock:
  row=STORE.db.execute('select * from agent_sessions where agent=? and session_id=?',(agent,sid)).fetchone()
  if not row:raise HTTPException(404,say('Open this agent session first'))
  if row['state']=='closed':
   if proposals:raise HTTPException(409,say('The session is closed already; use memory_record to save more'))
   return {'session':session_value(row),'proposals':[],'summary_persisted':False,'already_closed':True}
  if row['state']!='open':raise HTTPException(409,say('The session is already being closed'))
  project=row['project']
  STORE.db.execute("update agent_sessions set state='closing',last_seen=? where agent=? and session_id=?",(now(),agent,sid));STORE.db.commit()
 results=[]
 for proposal in proposals:
  if PROPOSE is None:
   results.append({'status':'not_saved','error':say('The record checker is not connected. Use memory_find_evidence and memory_record.')});continue
  # Session batching accepts record content/evidence, never arbitrary lifecycle or record IDs.
  allowed=('title','body','project','kind','certainty','evidence','scope','why','tags','note','valid_from','valid_until')
  payload={k:proposal[k] for k in allowed if k in proposal};payload.update(project=proposal.get('project') or project,author=agent)
  try:
   record=PROPOSE(payload)
   if inspect.isawaitable(record):raise RuntimeError(say('The record checker must answer at once'))
   if hasattr(record,'status_code') and record.status_code>=400:
    results.append({'status':'rejected','status_code':record.status_code,'error':say('Not saved, because of the check of the record or because another version was newer.')});continue
   if not isinstance(record,dict) or not record.get('id'):raise RuntimeError(say('The checker returned no record id'))
   results.append({'status':'saved','record':bounded_result(record)})
  except HTTPException as error:results.append({'status':'rejected','status_code':error.status_code,'error':str(error.detail)[:700]})
  except Exception:
   # Do not expose token-bearing tool payloads or internal traces in durable memory.
   results.append({'status':'rejected','error':say('The record could not be saved. Try again with memory_record and the same source.')})
 with STORE.lock:
  at=now();saved=sum(r['status']=='saved' for r in results);rejected=sum(r['status']!='saved' for r in results)
  STORE.db.execute("update agent_sessions set state='closed',closed_at=?,last_seen=?,close_count=close_count+1,proposals_requested=proposals_requested+?,proposals_saved=proposals_saved+?,proposals_rejected=proposals_rejected+? where agent=? and session_id=?",(at,at,len(proposals),saved,rejected,agent,sid));STORE.db.commit()
  STORE.event('agent_session_closed',{'agent':agent,'session_id':sid,'proposals_requested':len(proposals),'saved':saved,'rejected':rejected,'record_ids':[r['record']['id'] for r in results if r.get('record')]})
  result=session_value(STORE.db.execute('select * from agent_sessions where agent=? and session_id=?',(agent,sid)).fetchone())
 return {'session':result,'proposals':results,'summary_persisted':False,'rule':say('The free summary of the session was not kept as memory; every lasting record had its own source checked.')}

AGENT_NAMES={'claude':'Claude','claude code':'Claude','claude-code':'Claude','codex':'Codex','codex cli':'Codex','hermes':'Hermes','ollama':'Ollama','antigravity':'Antigravity','gemini':'Gemini','gemini cli':'Gemini','cursor':'Cursor','copilot':'Copilot','github copilot':'Copilot','vs code':'Copilot','vscode':'Copilot','opencode':'OpenCode','open code':'OpenCode','claude desktop':'Claude Desktop'}
def canonical_agent(name):
 low=str(name or '').strip().lower()
 if low in AGENT_NAMES:return AGENT_NAMES[low]
 # Subagents report as "Codex /root" or "Codex calendar audit"; they belong to their parent agent.
 for prefix,canonical in (('codex','Codex'),('/root','Codex'),('claude','Claude'),('hermes','Hermes'),('antigravity','Antigravity'),('gemini','Gemini'),('ollama','Ollama'),('cursor','Cursor'),('copilot','Copilot'),('github copilot','Copilot'),('opencode','OpenCode')):
  if low.startswith(prefix):return canonical
 if low in ('cli','memory_cli','unknown',''):return 'Komut satırı'
 return name

@router.get('/agent-activity')
def agent_activity_answer():return answer(STORE,'agent-activity',('conversations','usage','events','agent_sessions'),agent_activity)

def agent_activity():
 merged=_agent_activity()
 # Clients report themselves under different names ("Claude Code", "claude"); one agent, one card.
 agents={}
 for row in merged['agents']:
  name=canonical_agent(row['agent'])
  name=next((known for known in agents if known.lower()==name.lower()),name) # "Helper" and "helper" are one agent
  if name not in agents:agents[name]={**row,'agent':name,'aliases':[]};item=agents[name]
  else:
   item=agents[name]
   for key in ('source_conversations','context_reads','memory_writes','total_sessions','open_sessions'):item[key]=(item.get(key) or 0)+(row.get(key) or 0)
   for key in ('last_context_read','last_memory_write','last_session_seen'):item[key]=max(filter(None,[item.get(key),row.get(key)]),default=None)
  if row['agent']!=name:item['aliases'].append(row['agent'])
 merged['agents']=sorted(agents.values(),key=lambda a:-(a['source_conversations']+a['context_reads']))
 for row in merged['sessions']:row['agent']=canonical_agent(row['agent'])
 for row in merged['recent_context']:row['agent']=canonical_agent(row['agent'])
 return merged

def _agent_activity():
 db=STORE.reader();sources={};writes={}
 for r in STORE.sessions():sources[r['agent']]=sources.get(r['agent'],0)+1
 usage={r['agent']:dict(r) for r in db.execute('select agent,count(*) context_reads,max(at) last_context_read from usage group by agent')}
 for row in db.execute("select json_extract(details,'$.actor') actor,count(*) n,max(at) last from events where type='note_updated' group by 1"):writes[row['actor'] or 'unknown']={'memory_writes':row['n'],'last_memory_write':row['last']}
 sessions=[session_value(r) for r in db.execute('select * from agent_sessions order by last_seen desc limit 100')]
 groups={r['agent']:dict(r) for r in db.execute("select agent,count(*) total_sessions,sum(state='open') open_sessions,max(last_seen) last_session_seen from agent_sessions group by agent")}
 agents=[]
 for agent in sorted(set(sources)|set(usage)|set(writes)|set(groups)):
  agents.append({'agent':agent,'source_conversations':sources.get(agent,0),'context_reads':usage.get(agent,{}).get('context_reads',0),'last_context_read':usage.get(agent,{}).get('last_context_read'),**writes.get(agent,{'memory_writes':0,'last_memory_write':None}),**{k:v for k,v in groups.get(agent,{'total_sessions':0,'open_sessions':0,'last_session_seen':None}).items() if k!='agent'}})
 recent_context=[{**dict(r),'note_ids':json.loads(r['note_ids'] or '[]')} for r in db.execute('select at,agent,project,budget,returned_tokens,note_ids from usage order by id desc limit 30')]
 return {'agents':agents,'sessions':sessions,'recent_context':recent_context,'trace_rule':say('Collecting sources, giving context, writing records and the session protocol are separate things. Nobody claims that a model really followed a context.')}
