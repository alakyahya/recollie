import unittest,tempfile,json,sqlite3,gc
from contextlib import closing
from pathlib import Path
from unittest.mock import patch
from backend import sources
from backend.core import Store,Conflict,pack,unpack
from backend.sources import automatic,conversation,turn,read_export_md,read_codex_jsonl,read_source
class MemoryTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();base=Path(self.temp.name);self.s=Store(base/'db')
 def tearDown(self):self.s.close();self.temp.cleanup()
 def test_one_row_per_session_and_old_snapshots_resolve(self):
  a=conversation('Codex','same',[turn('user','aynı kullanıcı metni'),turn('assistant','aynı yanıt')],'first.jsonl')
  self.assertEqual(self.s.capture(a),'captured');first=self.s.db.execute("select hash from conversations where session_id='same'").fetchone()[0]
  b={**a,'source_path':'copy.jsonl'};self.assertEqual(self.s.capture(b),'duplicate')
  self.assertEqual(self.s.capture(a),'unchanged')
  # A continuation replaces the session row; the earlier hash resolves to the current snapshot.
  changed={**a,'source_path':'continuation.jsonl','turns':a['turns']+[turn('user','yeni karar')]};self.assertEqual(self.s.capture(changed),'updated')
  rows=self.s.db.execute("select hash,turn_count from conversations where session_id='same'").fetchall();self.assertEqual(len(rows),1);self.assertEqual(rows[0]['turn_count'],3)
  self.assertEqual(self.s.conversation(first)['hash'],rows[0]['hash']);self.assertEqual(len(self.s.conversation(first)['turns']),3)
  # A shorter copy from another source never replaces the fuller one.
  self.assertEqual(self.s.capture(b),'superseded');self.assertEqual(self.s.db.execute("select turn_count from conversations where session_id='same'").fetchone()[0],3)
  other_id={**a,'id':'different','source_path':'other.jsonl'};self.assertEqual(self.s.capture(other_id),'captured')
  image=conversation('Codex','image-only',[turn('user','',attachments=['first-image'])],'image.jsonl');self.assertEqual(self.s.capture(image),'captured')
  changed_image={**image,'turns':[turn('user','',attachments=['second-image'])]};self.assertEqual(self.s.capture(changed_image),'updated')
  self.assertEqual(self.s.db.execute('select count(*) from conversations').fetchone()[0],3)
  self.assertEqual(self.s.db.execute('select count(distinct hash) from history_blocks').fetchone()[0],3)
 def test_growing_partial_source_does_not_create_snapshots_per_scan(self):
  p=Path(self.temp.name)/'partial.jsonl';events=[{'type':'session_meta','payload':{'id':'partial'}},{'type':'event_msg','payload':{'type':'user_message','message':'görünen metin'}}]
  p.write_text('\n'.join(json.dumps(e) for e in events)+'\n{incomplete',encoding='utf-8')
  partial=read_codex_jsonl(p)[0];self.assertFalse(partial['complete'])
  self.assertEqual(self.s.capture(partial),'captured')
  # Invisible byte changes in the same partial file do not change the visible content.
  p.write_text('\n'.join(json.dumps(e) for e in events)+'\n{incomplete-but-longer',encoding='utf-8')
  self.assertEqual(self.s.capture(read_codex_jsonl(p)[0]),'unchanged')
  full={**partial,'source_path':'full.jsonl','complete':True}
  self.assertEqual(self.s.capture(full),'duplicate');self.assertEqual(self.s.db.execute('select complete from conversations').fetchone()[0],1)
 def test_repeated_evidence_in_later_snapshots_is_not_duplicated(self):
  quote='Bundan sonra hafıza kayıtlarında kaynak her zaman korunmalı ve silinmemeli.'
  a=conversation('Codex','evidence',[turn('user',quote)],'a.jsonl');self.s.capture(a)
  for extra in range(3):
   a={**a,'turns':a['turns']+[turn('assistant','yanıt '+str(extra))]};self.s.capture(a)
  notes=[n for n in self.s.all_notes() if n.get('origin')=='history_candidate']
  self.assertEqual(len(notes),1);self.assertEqual(len(notes[0]['sources']),1)
 def test_context_budget_and_review_isolation(self):
  self.s.put_note({'title':'Recollie kayıt akışı','body':'Geçerli kaynaklı bilgi.','project':'Recollie','status':'Geçerli'})
  self.s.put_note({'title':'Recollie belirsiz fikir','body':'Henüz karar değil.','project':'Recollie','status':'İncelemede'})
  result=self.s.context('Recollie','Recollie',200,'Codex');self.assertLessEqual(result['estimated_tokens'],200);self.assertTrue(all(n['status']=='Geçerli' for n in result['notes']));self.assertFalse(any('belirsiz' in n['title'] for n in result['notes']))
 def test_only_what_the_person_wrote_becomes_a_record(self):
  own='Kapak yazılarında her zaman kalın yazı kullan kanka.';order='Kapak yazılarını her zaman ince yazıyla üret ve kaydet.'
  begun=' (from the session that started this one):\nProje: kapaklar.\n\n'+order;sent={'kind':'user_role','thread_source':'sdk'}
  first=[('Claude','Background'+begun,sent),('Claude','Task'+begun,sent),
   ('Claude','<cross-session-message from="local_1" name="Kapaklar">\n\n'+order+'\n\n</cross-session-message>',sent),
   ('Claude','<side-sessions-event>Notlar yukarıda.\n\n'+order+'\n\n</side-sessions-event>',sent),
   ('Claude',order,{'kind':'agent_task','thread_source':'scheduled'}),
   ('Claude','This session is being continued from a previous conversation that ran out of context.\n\n'+order,sent),
   ('Hermes','[Continuing toward your standing goal]\n\n'+order,{'kind':'user_role','thread_source':''}),
   ('Codex','<heartbeat>\n<instructions>\n\n'+order+'\n\n</instructions>\n</heartbeat>',{'kind':'human','thread_source':'user'}),
   ('Codex',order,{'kind':'agent_task','thread_source':'subagent'}),
   ('Codex','# AGENTS.md instructions for C:\\Game\n\n<INSTRUCTIONS>\n\n'+order+'\n\n</INSTRUCTIONS>\n\n'+own,{'kind':'human','thread_source':'user'})]
  for n,(agent,text,origin) in enumerate(first):
   self.s.capture(conversation(agent,f's{n}',[{**turn('user',text),'source_origin':origin},turn('assistant','Tamam.'),turn('user',own)],f'{n}.jsonl'))
  self.assertEqual([(n['body'],len(n['sources'])) for n in self.s.all_notes()],[(own,len(first))])
  self.assertFalse(automatic(turn('user','',attachments=['yalnız bir resim'])))
 def test_an_order_of_a_script_or_an_agent_becomes_no_record(self):
  own='Kapak yazılarında her zaman kalın yazı kullan kanka.';order='Kapak yazılarını her zaman ince yazıyla üret ve kaydet.'
  base=Path(self.temp.name)/'home';logs=[]
  def log(place,*lines):p=base/place;p.parent.mkdir(parents=True,exist_ok=True);p.write_text('\n'.join(map(json.dumps,lines)),encoding='utf-8');logs.append(p)
  def codex(id,text,**meta):log(f'.codex/sessions/{id}.jsonl',{'type':'session_meta','payload':{'id':id,**meta}},{'type':'event_msg','payload':{'type':'user_message','message':text}})
  codex('script',order,source='exec',thread_source='user');codex('helper',order,source={'subagent':{'thread_spawn':{'parent_thread_id':'app'}}});codex('app',own,source='vscode',thread_source='user')
  def agy(app,n,*said):
   log(f'.gemini/{app}/brain/{n}0000000-0000-4000-8000-000000000000/transcript.jsonl',*({'step_index':step,'source':'USER_EXPLICIT','type':'USER_INPUT','content':text,'created_at':f'2026-07-10T18:20:{step:02}Z'} for step,text in said))
  agy('antigravity-cli',1,(9,order));agy('antigravity-cli',2,(0,own),(30,order));agy('antigravity',3,(0,order),(30,own));agy('antigravity',4,(0,own))
  (base/'.gemini/antigravity-cli/history.jsonl').write_text(json.dumps({'display':own,'timestamp':'1783707600000'}),encoding='utf-8')
  (base/'hermes').mkdir()
  for path,table,rows in ((base/'.gemini/antigravity/conversation_summaries.db','conversation_summaries(conversation_id,parent_conversation_id)',[('30000000-0000-4000-8000-000000000000','someone')]),
    (base/'hermes/state.db','sessions(id,source)',[('run','tool'),('talk','cli')]),(base/'hermes/state.db','messages(id,session_id,role,content,timestamp)',[(1,'run','user',order,1.0),(2,'talk','user',own,1.0)])):
   with closing(sqlite3.connect(path)) as db:db.execute('create table '+table);db.executemany(f"insert into {table} values({','.join('?'*len(rows[0]))})",rows);db.commit()
  with patch.object(sources,'home',lambda *parts:str(base.joinpath(*parts))),patch.dict(sources._AGY_METADATA,seen=None,of={},typed=None):
   for p in (*logs,base/'hermes/state.db'):
    for c in read_source(p):self.s.capture(c)
  gc.collect()  # until then sqlite3 keeps the file open
  self.assertEqual([(n['body'],sorted((s['agent'],s['session_id'][:6],s['turn']) for s in n['sources'])) for n in self.s.all_notes()],
   [(own,[('Antigravity','200000',0),('Antigravity','300000',1),('Antigravity','400000',0),('Codex','app',0),('Hermes','talk',0)])])
 def test_what_a_schedule_or_the_app_puts_into_the_queue_is_not_the_persons_word(self):
  own='Kapak yazılarında her zaman kalın yazı kullan kanka.';draft='Kapakları her zaman yatay üret ve adını klasöre yaz kanka.';note='Kapakları her zaman ince yazıyla üret ve asla bekleme.';notice='[Notice] Kapakları asla onaysız kullanma, cevap gelmesini bekle.'
  said=lambda text,**more:{'type':'user','message':{'role':'user','content':text},**more};came=lambda text,**more:{'type':'attachment','attachment':{'type':'queued_command','prompt':text,**more}}
  # Typed while Claude was working; typed and taken back; a note Claude had set for itself; a notice of the app.
  lines=[said('Başla',origin={'kind':'human'}),own,came(own,origin={'kind':'human'},humanTurn=True),draft,note,said(note,isMeta=True,turnOrigin='scheduled'),notice,came([{'type':'text','text':notice}],isMeta=True)]
  log=Path(self.temp.name)/'.claude/projects/C--Work/s.jsonl';log.parent.mkdir(parents=True)
  log.write_text('\n'.join(json.dumps({'sessionId':'s','timestamp':f'2026-01-01T10:00:{n:02}Z',**(line if isinstance(line,dict) else {'type':'queue-operation','operation':'enqueue','content':line})}) for n,line in enumerate(lines)),encoding='utf-8')
  [c]=read_source(log);kinds=['human']*3+['agent_task']*2;who=lambda turns:[t['source_origin']['kind'] for t in turns];stored=lambda:unpack(self.s.db.execute('select messages from conversations').fetchone()[0])
  self.assertEqual(([t['text'] for t in c['turns']],who(c['turns'])),(['Başla',own,draft,note,notice],kinds))
  self.s.capture(c);self.assertEqual({(n['body'],n['sources'][0]['turn']) for n in self.s.all_notes()},{(own,1),(draft,2)})
  # A copy from before this was known learns it from the same log, though no word changed.
  self.s.db.execute('update conversations set messages=?',(pack([{**t,'source_origin':{'kind':'human','thread_source':'queued'}} for t in stored()]),));self.s.db.commit()
  self.assertEqual((who(stored()),self.s.capture(c),who(stored()),len(self.s.all_notes())),(['human']*5,'unchanged',kinds,2))
 def test_what_was_typed_in_the_middle_of_the_work_is_read_where_the_queue_keeps_no_words(self):
  own='Kapak yazılarında her zaman kalın yazı kullan kanka.';other='Kapakları asla bana sormadan yayınlama kanka.'
  def came(text,who,**more):return {'type':'attachment','attachment':{'type':'queued_command','commandMode':'prompt','prompt':[{'type':'text','text':text},{'type':'image','source':{'data':'x'}}],'origin':{'kind':who}},**more}
  lines=[{'type':'user','message':{'role':'user','content':'Başla'}},{'type':'queue-operation','operation':'enqueue'},came(own,'human'),came(own,'human'),came('<task-notification>\nbitti\n</task-notification>','task-notification'),came(other,'peer'),came(other,'human',isSidechain=True)]
  log=Path(self.temp.name)/'.claude/projects/C--Work/m.jsonl';log.parent.mkdir(parents=True)
  log.write_text('\n'.join(json.dumps({'sessionId':'m','timestamp':f'2026-01-01T10:00:{n:02}Z',**line}) for n,line in enumerate(lines)),encoding='utf-8')
  [c]=read_source(log);self.assertEqual([(t['text'],t['source_origin']['kind']) for t in c['turns']],[('Başla','user_role'),(own,'human')])
  self.s.capture(c);self.assertEqual([(n['body'],n['sources'][0]['turn']) for n in self.s.all_notes()],[(own,1)])
 def test_a_quote_keeps_pointing_at_its_message_when_earlier_ones_are_found_later(self):
  own='Kapak yazılarında her zaman kalın yazı kullan kanka.'
  def talk(*texts):return conversation('Claude','q',[turn('user',t) for t in texts],'q.jsonl')
  self.s.capture(talk('Başla',own,'Devam'));[n]=self.s.all_notes();self.assertEqual(n['sources'][0]['turn'],1)
  self.s.capture(talk('Başla','Arada yazılan','Bir de bu',own,'Devam','Bitti'));[n]=self.s.all_notes();source=n['sources'][0]
  self.assertEqual((source['turn'],self.s.conversation(source['conversation'])['turns'][source['turn']]['text'],n['revision']),(3,own,1))
  # One that had moved before anybody looked after it is put right once.
  n=self.s.note(n['id']);n['sources'][0]['turn']=0;self.s._index_note(n);self.s.db.commit();self.s.meta('evidence-places','');self.s._tend()
  self.assertEqual(self.s.all_notes()[0]['sources'][0]['turn'],3)
 def test_a_quote_is_found_again_where_its_part_of_the_conversation_went_on_as_a_new_one(self):
  own='Kapak yazılarında her zaman kalın yazı kullan kanka.'
  def talk(id,*texts):return conversation('Codex',id,[turn('user',t) for t in texts],id+'.jsonl')
  self.s.capture(talk('first','Başla','Devam'));self.s.capture(talk('second','Merhaba',own));[n]=self.s.all_notes();right=dict(n['sources'][0])
  def moved():
   n=self.s.all_notes()[0];first=self.s.db.execute("select hash from conversations where session_id='first'").fetchone()[0]
   n['sources'][0].update(conversation=first,session_id='first',turn=9);self.s._index_note(n);self.s.db.commit();self.s.meta('evidence-places','1');self.s._tend()
   s=self.s.all_notes()[0]['sources'][0];return s['conversation'],s['session_id'],s['turn']
  self.assertEqual(moved(),(right['conversation'],'second',1))
  self.s.capture(talk('third',own));self.assertEqual(moved()[1:],('first',9))  # it stands in two places: nobody knows which one was meant
 def test_the_goal_of_the_person_is_taken_out_of_the_order_that_repeats_it(self):
  own='Kapak yazılarında her zaman kalın yazı kullan kanka.';rule='Hedef bitene kadar bu kuralları her zaman aynen uygula ve asla durma.'
  for n,tag in enumerate(('objective','untrusted_objective')):
   goal=f'<codex_internal_context source="goal">\nContinue working toward the active thread goal.\n\n{rule}\n\n<{tag}>\nKapakları üret.\n\n{own}\n</{tag}>\n\n{rule}\n\n</codex_internal_context>'
   self.s.capture(conversation('Codex',f'g{n}',[turn('user','Başla'),{**turn('user',goal),'source_origin':{'kind':'human','thread_source':'user'}}],f'g{n}.jsonl'))
  self.assertEqual([(n['body'],[(s['turn'],s['quote']) for s in n['sources']]) for n in self.s.all_notes()],[(own,[(1,own)]*2)])
 def test_declared_ollama_project_survives_reclassification(self):
  c=conversation('Ollama','scoped',[turn('user','Ya Sonra bilgilerini Recollie hafızasıyla karıştırma; bu kuralı her zaman koru.')],'ollama.json',title='Ya Sonra başvurusu');c['project']='Recollie'
  self.s.capture(c);self.assertTrue(self.s.all_notes());self.s.reclassify_candidates()
  self.assertTrue(all(n['project']=='Recollie' for n in self.s.all_notes()))
 def test_character_export_can_be_recovered_exactly(self):
  original='---\nid: "x"\nagent: "Codex"\ntitle: "Örnek"\n---\n\n### 👤 Kullanıcı\n\nkarar metni\n\n---\n\n### 💻 Codex\n\nyanıt metni\n\n---\n'
  p=Path(self.temp.name)/'legacy.md';p.write_text('\n'.join(original),encoding='utf-8')
  parsed=read_export_md(p);self.assertEqual(parsed[0]['turns'][0]['text'],'karar metni');self.assertEqual(parsed[0]['turns'][1]['text'],'yanıt metni')
if __name__=='__main__':unittest.main()
