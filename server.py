"""VisitRelay: source-linked appointment preparation, not diagnosis."""
import json,os,sqlite3,secrets,time,hashlib,io,wave,subprocess,tempfile,threading,mimetypes
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from http.cookies import SimpleCookie
from urllib.parse import urlparse
from contextlib import contextmanager
from demo_records import TEMPLATES, CATEGORIES as DEMO_CATEGORIES
ROOT=Path(__file__).parent
DB=Path(os.environ.get('VISIT_DB',str(ROOT/'data/visitrelay.db')));DB.parent.mkdir(parents=True,exist_ok=True)
PREFIX=os.environ.get('VISIT_PREFIX','').rstrip('/')
VOSK_PYTHON=os.environ.get('VOSK_PYTHON','python3')
VOSK_MODEL=os.environ.get('VOSK_MODEL',str(ROOT/'models/vosk-model-small-en-us-0.15'))
LOCK=threading.BoundedSemaphore(1)
CATEGORIES=('Concern','Timing','Medication note','Access need','Question','Other')
class Problem(Exception):
 def __init__(self,status,message):self.status=status;self.message=message
def digest(s):return hashlib.sha256(s.encode() if isinstance(s,str) else s).hexdigest()
def uid():return secrets.token_hex(10)
@contextmanager
def db():
 c=sqlite3.connect(DB,timeout=15);c.row_factory=sqlite3.Row;c.execute('PRAGMA foreign_keys=ON')
 try:yield c;c.commit()
 except:c.rollback();raise
 finally:c.close()
def init():
 with db() as c:
  c.execute('PRAGMA journal_mode=WAL');c.executescript('''
  CREATE TABLE IF NOT EXISTS workspaces(id TEXT PRIMARY KEY,created REAL);
  CREATE TABLE IF NOT EXISTS sessions(hash TEXT PRIMARY KEY,workspace TEXT,role TEXT,expires REAL);
  CREATE TABLE IF NOT EXISTS tickets(hash TEXT PRIMARY KEY,workspace TEXT,role TEXT,expires REAL);
  CREATE TABLE IF NOT EXISTS cases(id TEXT PRIMARY KEY,workspace TEXT,title TEXT,status TEXT,version INTEGER,created REAL,audio BLOB,audio_sha TEXT,words TEXT,segments TEXT,questions TEXT,release TEXT);
  CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY AUTOINCREMENT,workspace TEXT,case_id TEXT,role TEXT,event TEXT,detail TEXT,created REAL);
  CREATE TABLE IF NOT EXISTS demo_cases(case_id TEXT PRIMARY KEY REFERENCES cases(id) ON DELETE CASCADE,workspace TEXT,template_key TEXT,scenario TEXT,sample TEXT,UNIQUE(workspace,template_key));
  ''')
def auth(c,token):
 m=c.execute('SELECT * FROM sessions WHERE hash=? AND expires>?',(digest(token),time.time())).fetchone()
 if not m:raise Problem(401,'Start an isolated demo workspace.')
 return dict(m)
def role(m,wanted):
 if m['role']!=wanted:raise Problem(403,'This action belongs to the '+wanted+' view.')
def case(c,id,m):
 x=c.execute('SELECT * FROM cases WHERE id=? AND workspace=?',(id,m['workspace'])).fetchone()
 if not x:raise Problem(404,'Case not found in this workspace.')
 return dict(x)
def log(c,m,id,event,detail):
 c.execute('INSERT INTO audit(workspace,case_id,role,event,detail,created) VALUES(?,?,?,?,?,?)',(m['workspace'],id,m['role'],event,json.dumps(detail),time.time()))
def encode(x):return json.dumps(x,ensure_ascii=False,separators=(',',':'))

def demo_info(c,id):
 row=c.execute('SELECT template_key,scenario,sample FROM demo_cases WHERE case_id=?',(id,)).fetchone()
 if not row:return None
 meta=dict(row)
 template=next((t for t in TEMPLATES if t['key']==meta['template_key']),None)
 if template:meta['scenario']=template['scenario']
 return meta

def audio_bytes(c,x):
 if x['audio']:return x['audio']
 meta=demo_info(c,x['id'])
 if meta and meta['sample'] in ('timing','access','medicine','hearing'):
  return (ROOT/'web/samples'/(meta['sample']+'.wav')).read_bytes()
 return None

def seed_demos(c,m):
 # Caller owns BEGIN IMMEDIATE: adding fixtures is atomic and repeatable per workspace.
 available=max(0,12-c.execute('SELECT COUNT(*) FROM cases WHERE workspace=?',(m['workspace'],)).fetchone()[0])
 loaded={r[0] for r in c.execute('SELECT template_key FROM demo_cases WHERE workspace=?',(m['workspace'],))}
 corpus={x['id']:x for x in json.loads((ROOT/'web/samples/recognized.json').read_text(encoding='utf-8'))['clips']}
 added=0
 for t in TEMPLATES:
  if t['key'] in loaded or added>=available:continue
  clip=corpus.get(t['sample']);now=time.time();id=uid();segments=json.loads(encode(clip['segments'])) if clip else []
  audio_sha=clip['audio_sha256'] if clip else None
  if clip and digest((ROOT/'web/samples'/(t['sample']+'.wav')).read_bytes())!=audio_sha:
   raise ValueError('Sample recording changed; rebuild the sample recognition corpus.')
  checked=t.get('checked',len(segments))
  for i,s in enumerate(segments):
   s['category']=DEMO_CATEGORIES[t['sample']][i];s['verified']=i<checked
   if s['verified']:
    s['note']='Illustrative checked state for this sample; not a real patient review.'
    if t['sample']=='hearing' and s['id']=='2':
     s['text']='i prefer a written appointment summary'
     s['note']='Example correction against the synthetic recording: restored a; appointment is singular.'
  qs=[dict(id=uid(),text=q,answer=a,asked=now) for q,a in t.get('questions',[])]
  meta=dict(template_key=t['key'],scenario=t['scenario'],sample=t['sample'],
            notice='Illustrative preloaded workflow snapshot; confirmations and replies are staged. No real patient or staff activity.')
  release=None
  if t['status']=='locked':
   release=dict(title=t['title'],segments=segments,questions=qs,audio_sha256=audio_sha,created=now,demo=meta,
                notice='Fictional sample handoff. Patient-prepared information, not diagnosis, triage, a prescription or a verified medical record.')
   release['sha256']=digest(encode(release))
  # Synthetic audio is shared by reference, not duplicated in every demo case.
  c.execute('INSERT INTO cases VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',
            (id,m['workspace'],t['title'],t['status'],1,now,None,audio_sha,
             encode(clip['words'] if clip else []),encode(segments),encode(qs),encode(release) if release else None))
  c.execute('INSERT INTO demo_cases VALUES(?,?,?,?,?)',(id,m['workspace'],t['key'],t['scenario'],t['sample']))
  log(c,{**m,'role':'demo'},id,'demo.loaded',{'template':t['key'],'illustrative_starting_state':t['status'],'notice':meta['notice']})
  added+=1
 return added
def groups(words):
 chunks=[];current=[]
 for w in words:
  if current and (w['start']-current[-1]['end']>.65 or len(current)>=12):chunks.append(current);current=[]
  current.append(w)
 if current:chunks.append(current)
 return [{'id':str(i+1),'start':p[0]['start'],'end':p[-1]['end'],'original':' '.join(w['word'] for w in p),
          'text':' '.join(w['word'] for w in p),'confidence':round(sum(w['conf'] for w in p)/len(p),3),'category':'Other','verified':False,'note':''} for i,p in enumerate(chunks)]
def validate_wav(raw):
 if len(raw)>2000000:raise ValueError('Maximum WAV size is 2 MB.')
 try:
  with wave.open(io.BytesIO(raw)) as w:
   if w.getnchannels()!=1 or w.getsampwidth()!=2 or w.getframerate()!=16000:raise ValueError('Use mono, 16-bit, 16 kHz PCM WAV.')
   secs=w.getnframes()/16000
   if not 0<secs<=45:raise ValueError('Use a recording under 45 seconds.')
 except wave.Error:raise ValueError('Not a valid PCM WAV.')
 return secs
def public_case(c,x,m):
 d={k:v for k,v in x.items() if k not in ('audio','words')}
 for k in ('segments','questions','release'):d[k]=json.loads(d[k]) if d[k] else ([] if k!='release' else None)
 d['demo']=demo_info(c,x['id']);d['has_audio']=bool(x['audio'] or (d['demo'] and d['demo']['sample']))
 d['recognition_source']='precomputed' if d['demo'] and d['demo']['sample'] and not x['audio'] else 'inference'
 d['audit']=[dict(a) for a in c.execute('SELECT role,event,detail,created FROM audit WHERE case_id=? ORDER BY id',(x['id'],))]
 return d
def versioned(c,id,m,b,allowed):
 c.execute('BEGIN IMMEDIATE');x=case(c,id,m)
 if x['version']!=b.get('version'):raise Problem(409,'This case changed. Refresh before saving.')
 if x['status'] not in allowed:raise Problem(409,'This action is unavailable in the current case state.')
 return x
def api(method,path,b,token):
 with db() as c:
  if method=='POST' and path=='/api/start':
   c.execute('BEGIN IMMEDIATE')
   if c.execute('SELECT COUNT(*) FROM workspaces').fetchone()[0]>=150:raise Problem(429,'Public demo workspace quota reached.')
   wid=uid();c.execute('INSERT INTO workspaces VALUES(?,?)',(wid,time.time()));s=secrets.token_urlsafe(32)
   c.execute('INSERT INTO sessions VALUES(?,?,?,?)',(digest(s),wid,'patient',time.time()+604800))
   seed_demos(c,{'workspace':wid,'role':'demo'})
   return {'session':s},201
  if method=='POST' and path=='/api/session':
   c.execute('BEGIN IMMEDIATE');t=c.execute('SELECT * FROM tickets WHERE hash=? AND expires>?',(digest(str(b.get('ticket',''))),time.time())).fetchone()
   if not t:raise Problem(401,'One-use session link is expired or already used.')
   c.execute('DELETE FROM tickets WHERE hash=?',(t['hash'],));s=secrets.token_urlsafe(32)
   c.execute('INSERT INTO sessions VALUES(?,?,?,?)',(digest(s),t['workspace'],t['role'],time.time()+604800));return {'session':s},200
  m=auth(c,token)
  if method!='GET':
   if c.execute('SELECT COUNT(*) FROM audit WHERE workspace=?',(m['workspace'],)).fetchone()[0]>500:raise Problem(429,'Demo workspace write limit reached.')
   if sum(p.stat().st_size for p in (DB,Path(str(DB)+'-wal')) if p.exists())>250000000:raise Problem(429,'Public demo disk limit reached.')
  if method=='GET' and path=='/api/state':
   rows=[]
   for x in c.execute('SELECT * FROM cases WHERE workspace=? ORDER BY created DESC,rowid DESC',(m['workspace'],)):
    rows.append({**{k:x[k] for k in ('id','title','status','version','created')},'demo':demo_info(c,x['id'])})
   loaded=c.execute('SELECT COUNT(*) FROM demo_cases WHERE workspace=?',(m['workspace'],)).fetchone()[0]
   return {'role':m['role'],'workspace':m['workspace'],'cases':rows,'model':'Vosk small-en-us-0.15','demo_templates_available':len(TEMPLATES),'demo_templates_loaded':loaded},200
  if method=='POST' and path=='/api/demo-records':
   c.execute('BEGIN IMMEDIATE');added=seed_demos(c,m)
   return {'added':added},201
  if method=='POST' and path=='/api/invite':
   # Both trusted members of a self-owned demo workspace may mint the paired role.
   target=b.get('role')
   if target not in ('patient','staff'):raise ValueError('Invalid role.')
   c.execute('DELETE FROM tickets WHERE expires<?',(time.time(),))
   if c.execute('SELECT COUNT(*) FROM tickets WHERE workspace=?',(m['workspace'],)).fetchone()[0]>10:raise Problem(429,'Use an existing link or wait 30 minutes.')
   t=secrets.token_urlsafe(32);c.execute('INSERT INTO tickets VALUES(?,?,?,?)',(digest(t),m['workspace'],target,time.time()+1800));return {'ticket':t},201
  if method=='POST' and path=='/api/cases':
   role(m,'patient')
   c.execute('BEGIN IMMEDIATE')
   if c.execute('SELECT COUNT(*) FROM cases WHERE workspace=?',(m['workspace'],)).fetchone()[0]>=12:raise Problem(429,'Twelve cases per demonstration workspace.')
   id=uid();title=str(b.get('title','Routine appointment prep')).strip()[:100] or 'Routine appointment prep'
   c.execute('INSERT INTO cases VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',(id,m['workspace'],title,'draft',1,time.time(),None,None,'[]','[]','[]',None));log(c,m,id,'case.created',{'title':title});return {'id':id},201
  parts=path.strip('/').split('/')
  if len(parts)<3 or parts[:2]!=['api','cases']:raise Problem(404,'Unknown endpoint.')
  id=parts[2];x=case(c,id,m)
  if method=='GET' and len(parts)==3:return public_case(c,x,m),200
  action=parts[3] if len(parts)>3 else ''
  if method=='POST' and action=='transcribe':
   role(m,'patient');version=b.get('version');sample=b.get('sample')
   if x['status']!='draft' or version!=x['version']:raise Problem(409,'Refresh this draft before transcribing.')
   if sample not in ('visit','timing','access','medicine','hearing'):raise ValueError('Choose a bundled fictional recording.')
   raw=(ROOT/'web/samples'/(sample+'.wav')).read_bytes();validate_wav(raw)
   if not LOCK.acquire(False):raise Problem(503,'Speech model is busy. Retry when the other job finishes.')
   try:
    begin=time.monotonic()
    with tempfile.TemporaryDirectory(prefix='visitrelay-') as td:
     wav=Path(td)/'sample.wav';wav.write_bytes(raw)
     p=subprocess.run([VOSK_PYTHON,str(ROOT/'asr_worker.py'),str(wav),VOSK_MODEL],capture_output=True,timeout=55,check=True,
          env={**os.environ,'OMP_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1'})
     words=json.loads(p.stdout);segments=groups(words)
    elapsed=round(time.monotonic()-begin,3)
   except subprocess.TimeoutExpired:raise Problem(504,'Speech recognition timed out. No draft changed.')
   except (subprocess.CalledProcessError,FileNotFoundError):raise Problem(503,'Vosk runtime or model is unavailable. See run instructions.')
   finally:LOCK.release()
   # Compare again after model execution: another editor may have changed the draft.
   c.execute('BEGIN IMMEDIATE');x=case(c,id,m)
   if x['version']!=version or x['status']!='draft':raise Problem(409,'The draft changed during recognition; no result overwrote it.')
   if not segments:raise ValueError('No speech recognized. No result was saved.')
   c.execute('UPDATE cases SET audio=?,audio_sha=?,words=?,segments=?,version=version+1 WHERE id=?',(raw,digest(raw),encode(words),encode(segments),id))
   log(c,m,id,'speech.transcribed',{'model':'vosk-small-en-us-0.15','sample':sample,'words':len(words),'seconds':elapsed,'audio_sha256':digest(raw)})
   return {'words':len(words),'segments':len(segments),'seconds':elapsed},200
  if method=='PATCH' and action=='segments' and len(parts)==5:
   role(m,'patient');x=versioned(c,id,m,b,('draft',));segments=json.loads(x['segments']);found=False
   for seg in segments:
    if seg['id']==parts[4]:
     text=str(b.get('text','')).strip()
     if not text or len(text)>800:raise ValueError('A reviewed excerpt needs 1–800 characters.')
     if b.get('category') not in CATEGORIES:raise ValueError('Choose a valid note section.')
     seg.update(text=text,category=b['category'],verified=b.get('verified') is True,note=str(b.get('note',''))[:500]);found=True
   if not found:raise Problem(404,'Excerpt not found.')
   c.execute('UPDATE cases SET segments=?,version=version+1 WHERE id=?',(encode(segments),id));log(c,m,id,'excerpt.reviewed',{'segment':parts[4],'text':text,'verified':b.get('verified') is True});return {'saved':True},200
  if method=='POST' and action=='confirm':
   role(m,'patient');x=versioned(c,id,m,b,('draft',));segments=json.loads(x['segments'])
   if not segments or any(not s['verified'] for s in segments):raise Problem(409,'Review every excerpt against the recording first.')
   c.execute("UPDATE cases SET status='patient_confirmed',version=version+1 WHERE id=?",(id,));log(c,m,id,'patient.confirmed',{'excerpts':len(segments)});return {'confirmed':True},200
  if method=='POST' and action=='question':
   role(m,'staff');x=versioned(c,id,m,b,('patient_confirmed','needs_reply'));qs=json.loads(x['questions']);text=str(b.get('text','')).strip()
   if not 1<=len(text)<=500 or len(qs)>=12:raise ValueError('Use a 1–500 character question; at most 12.')
   qs.append({'id':uid(),'text':text,'answer':'','asked':time.time()});c.execute("UPDATE cases SET questions=?,status='needs_reply',version=version+1 WHERE id=?",(encode(qs),id));log(c,m,id,'staff.question',{'text':text});return {'saved':True},201
  if method=='POST' and action=='answer' and len(parts)==5:
   role(m,'patient');x=versioned(c,id,m,b,('needs_reply',));qs=json.loads(x['questions']);text=str(b.get('text','')).strip()
   if not 1<=len(text)<=800:raise ValueError('Use a 1–800 character answer.')
   matches=[q for q in qs if q['id']==parts[4]]
   if not matches:raise Problem(404,'Question not found.')
   matches[0]['answer']=text;c.execute('UPDATE cases SET questions=?,version=version+1 WHERE id=?',(encode(qs),id));log(c,m,id,'patient.answer',{'question':parts[4],'text':text});return {'saved':True},200
  if method=='POST' and action=='ready':
   role(m,'staff');x=versioned(c,id,m,b,('patient_confirmed','needs_reply'));qs=json.loads(x['questions'])
   if any(not q['answer'] for q in qs):raise Problem(409,'Wait for the unanswered clarifications.')
   c.execute("UPDATE cases SET status='ready',version=version+1 WHERE id=?",(id,));log(c,m,id,'staff.ready',{});return {'ready':True},200
  if method=='POST' and action=='reopen':
   role(m,'patient');x=versioned(c,id,m,b,('patient_confirmed','needs_reply','ready'))
   c.execute("UPDATE cases SET status='draft',version=version+1 WHERE id=?",(id,));log(c,m,id,'patient.reopened',{'reason':'Patient requested another review'});return {'draft':True},200
  if method=='POST' and action=='release':
   role(m,'patient');x=versioned(c,id,m,b,('ready',))
   payload={'title':x['title'],'segments':json.loads(x['segments']),'questions':json.loads(x['questions']),'audio_sha256':x['audio_sha'],'created':time.time(),
            'notice':'Patient-prepared information, not diagnosis, triage, a prescription or a verified medical record.'}
   meta=demo_info(c,id)
   if meta:payload['demo']={**meta,'notice':'This record began as an illustrative sample; initial confirmations and replies were staged.'}
   payload['sha256']=digest(encode(payload));c.execute("UPDATE cases SET status='locked',release=?,version=version+1 WHERE id=?",(encode(payload),id));log(c,m,id,'handoff.released',{'sha256':payload['sha256']});return payload,201
  raise Problem(404,'Action not found.')

class Handler(BaseHTTPRequestHandler):
 def setup(self):super().setup();self.connection.settimeout(25)
 def log_message(self,*a):pass
 def do_GET(self):self.handle_req()
 def do_POST(self):self.handle_req()
 def do_PATCH(self):self.handle_req()
 def handle_req(self):
  try:
   path=urlparse(self.path).path
   if PREFIX and path.startswith(PREFIX):path=path[len(PREFIX):] or '/'
   cookies=SimpleCookie(self.headers.get('Cookie',''));token=cookies['visit_session'].value if 'visit_session' in cookies else ''
   if path.startswith('/api/cases/') and path.endswith('/audio') and self.command=='GET':
    with db() as c:m=auth(c,token);x=case(c,path.split('/')[3],m);raw=audio_bytes(c,x)
    if not raw:raise Problem(404,'No recording saved.')
    return self.send_raw(200,raw,'audio/wav')
   if path.startswith('/api/'):
    n=int(self.headers.get('Content-Length',0))
    if n>100000:raise Problem(413,'Request too large.')
    if self.command!='GET' and self.headers.get('Origin') and urlparse(self.headers['Origin']).netloc!=self.headers.get('Host'):raise Problem(403,'Cross-origin write rejected.')
    b=json.loads(self.rfile.read(n)) if n else {};d,status=api(self.command,path,b,token);session=d.pop('session',None)
    return self.send_raw(status,encode(d).encode(),'application/json; charset=utf-8',session)
   file=(ROOT/'web'/path.lstrip('/')).resolve()
   if not file.is_relative_to((ROOT/'web').resolve()):raise Problem(404,'Not found.')
   if file.is_dir():file=file/'index.html'
   if not file.is_file():raise Problem(404,'Not found.')
   self.send_raw(200,file.read_bytes(),mimetypes.guess_type(str(file))[0] or 'application/octet-stream')
  except (Problem,ValueError,TypeError,KeyError) as e:self.send_raw(e.status if isinstance(e,Problem) else 400,encode({'error':e.message if isinstance(e,Problem) else str(e)}).encode(),'application/json')
  except Exception:
   import traceback;traceback.print_exc();self.send_raw(500,b'{"error":"Internal error; no partial change committed."}','application/json')
 def send_raw(self,status,raw,typ,session=None):
  self.send_response(status);self.send_header('Content-Type',typ);self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Referrer-Policy','no-referrer');self.send_header('Content-Length',str(len(raw)))
  self.send_header('Content-Security-Policy',"default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self'; img-src 'self' data:; media-src 'self'; frame-ancestors 'none'")
  if session:self.send_header('Set-Cookie','visit_session='+session+'; HttpOnly; SameSite=Strict; Max-Age=604800; Path='+ (PREFIX+'/' if PREFIX else '/')+('; Secure' if self.headers.get('X-Forwarded-Proto')=='https' else ''))
  self.end_headers();self.wfile.write(raw)
if __name__=='__main__':
 init();port=int(os.environ.get('VISIT_PORT','8777'));print('VisitRelay',port,flush=True);ThreadingHTTPServer(('127.0.0.1',port),Handler).serve_forever()
