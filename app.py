import json, os, re, sqlite3, urllib.request, urllib.error
from datetime import date, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse
from dotenv import load_dotenv
from contextlib import closing

load_dotenv()

ROOT=Path(__file__).parent
DB=Path(os.getenv('FOCUSFLOW_DB',str(ROOT/'focusflow.db')))

def connect():
    c=sqlite3.connect(DB); c.row_factory=sqlite3.Row
    c.execute('PRAGMA foreign_keys=ON')
    return c

def init():
    with closing(connect()) as conn:
        with conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS notes (
                    id INTEGER PRIMARY KEY,
                    title TEXT NOT NULL,
                    body TEXT NOT NULL,
                    summary TEXT NOT NULL,
                    mode TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
            """)

            conn.execute("""
                CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY,
                    note_id INTEGER NOT NULL
                        REFERENCES notes(id) ON DELETE CASCADE,
                    title TEXT NOT NULL,
                    owner TEXT,
                    due_date TEXT,
                    priority TEXT NOT NULL DEFAULT 'medium',
                    status TEXT NOT NULL DEFAULT 'todo'
                )
            """)

def fallback(text):
    
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    tasks = []

    for line in lines:
        action_pattern = (
            r'\b(action|todo|please|need to|needs to|must|will|'
            r'follow up|send|fix|review|prepare|complete|'
            r'submit|schedule|update|test|deploy)\b'
        )

        if not re.search(action_pattern, line, re.IGNORECASE):
            continue

        # Extract due date
        date_match = re.search(
            r'\b(20\d{2}-\d{2}-\d{2})\b',
            line
        )

        due_date = date_match.group(1) if date_match else None

        # Extract explicitly labelled owner
        owner_match = re.search(
            r'\b(?:owner|assigned to)\s*[:=]\s*'
            r'([A-Za-z]+(?:\s+[A-Za-z]+)?)',
            line,
            re.IGNORECASE
        )

        owner = owner_match.group(1) if owner_match else None

        # Extract natural-language owner
        if not owner:
            natural_owner = re.match(
                r'^([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)'
                r'\s+(?:needs to|will|must|should|has to)\b',
                line
            )

            if natural_owner:
                owner = natural_owner.group(1)

        # Clean up task description
        title = re.sub(
            r'^(?:action|todo)\s*[:=-]\s*',
            '',
            line,
            flags=re.IGNORECASE
        )

        if owner:
            title = re.sub(
                rf'^{re.escape(owner)}\s+'
                r'(?:needs to|will|must|should|has to)\s+',
                '',
                title,
                flags=re.IGNORECASE
            )

        # Remove deadline from title
        title = re.sub(
            r'\s+(?:by|due|before)\s+20\d{2}-\d{2}-\d{2}',
            '',
            title,
            flags=re.IGNORECASE
        )

        title = title.strip().rstrip('.')

        priority = (
            'high'
            if re.search(
                r'\b(urgent|critical|asap|high priority|blocker)\b',
                line,
                re.IGNORECASE
            )
            else 'medium'
        )

        tasks.append({
            'title': title,
            'owner': owner,
            'due_date': due_date,
            'priority': priority
        })

    summary = ' '.join(lines[:3])[:500]

    return {
        'summary': summary or 'No notes supplied.',
        'tasks': tasks
    }

def extract(text):
    key=os.getenv('GEMINI_API_KEY','').strip()
    print("Gemini API key loaded:", bool(key))
    if not key:return fallback(text),'offline'
    model=os.getenv('GEMINI_MODEL','gemini-3.5-flash-lite').strip()
    prompt=('Extract a concise summary (max 2 sentences) and explicit action items from the notes. '
      'Return ONLY JSON object with keys summary and tasks. Each task has title, owner, due_date, priority. '
      'due_date must be YYYY-MM-DD or null; owner must be a name explicitly stated or null. '
      'priority is high, medium or low. Do not invent owners, deadlines or tasks. '
      'Resolve relative dates only when unambiguous using today '+date.today().isoformat()+'. Notes:\n'+text)
    url='https://generativelanguage.googleapis.com/v1beta/models/'+model+':generateContent'
    payload=json.dumps({'contents':[{'parts':[{'text':prompt}]}],'generationConfig':{'responseMimeType':'application/json','temperature':0.1}}).encode()
    req=urllib.request.Request(url,data=payload,headers={'Content-Type':'application/json','x-goog-api-key':key})
    try:
        with urllib.request.urlopen(req,timeout=18) as response: raw=json.load(response)
        answer=raw['candidates'][0]['content']['parts'][0]['text']
        result=json.loads(answer)
        if not isinstance(result.get('summary'),str) or not isinstance(result.get('tasks'),list):raise ValueError('Invalid AI response')
        return result,'gemini'
    except (urllib.error.URLError,KeyError,ValueError,IndexError,TimeoutError) as e:
        print('Gemini unavailable; using offline extraction:',str(e)[:160]); return fallback(text),'offline'

def valid_task(t):
    if not isinstance(t,dict) or not str(t.get('title','')).strip():return None
    due=t.get('due_date'); due=due if isinstance(due,str) and re.fullmatch(r'\d{4}-\d{2}-\d{2}',due) else None
    if due:
        try:date.fromisoformat(due)
        except ValueError:due=None
    priority=t.get('priority','medium'); priority=priority if priority in ('low','medium','high') else 'medium'
    owner=t.get('owner'); owner=str(owner)[:100] if owner else None
    return (str(t['title'])[:240],owner,due,priority)

class Handler(BaseHTTPRequestHandler):
    def respond(self,status,data):
        body=json.dumps(data).encode(); self.send_response(status); self.send_header('Content-Type','application/json'); self.send_header('Content-Length',str(len(body))); self.end_headers(); self.wfile.write(body)
    def body(self):
        n=int(self.headers.get('Content-Length','0'))
        if n>100000:raise ValueError('Request too large')
        return json.loads(self.rfile.read(n))
    def do_GET(self):
        path=urlparse(self.path).path
        if path in ('/','/static/index.html'):
            b=(ROOT/'static/index.html').read_bytes();self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.end_headers();self.wfile.write(b);return
        if path=='/api/data':
            with connect() as c:
                notes=[dict(x) for x in c.execute('SELECT * FROM notes ORDER BY id DESC')]
                tasks=[dict(x) for x in c.execute('SELECT * FROM tasks ORDER BY CASE priority WHEN "high" THEN 0 WHEN "medium" THEN 1 ELSE 2 END, due_date IS NULL, due_date, id DESC')]
            self.respond(200,{'notes':notes,'tasks':tasks,'today':date.today().isoformat()});return
        self.respond(404,{'error':'Not found'})
    def do_POST(self):
        try:
            data=self.body();path=urlparse(self.path).path
            if path=='/api/notes':
                title=str(data.get('title','')).strip()[:120] or 'Untitled note';text=str(data.get('body','')).strip()
                if not text or len(text)>20000:raise ValueError('Notes must contain 1 to 20,000 characters')
                result,mode=extract(text)
                with connect() as c:
                    cur=c.execute('INSERT INTO notes(title,body,summary,mode,created_at) VALUES(?,?,?,?,?)',(title,text,result['summary'][:1000],mode,datetime.now().isoformat(timespec='seconds')))
                    for t in result['tasks'][:40]:
                        v=valid_task(t)
                        if v:c.execute('INSERT INTO tasks(note_id,title,owner,due_date,priority) VALUES(?,?,?,?,?)',(cur.lastrowid,*v))
                self.respond(201,{'ok':True,'mode':mode});return
            m=re.fullmatch(r'/api/tasks/(\d+)',path)
            if m:
                status=data.get('status');priority=data.get('priority')
                if status not in ('todo','doing','done',None) or priority not in ('low','medium','high',None):raise ValueError('Invalid status or priority')
                with connect() as c:
                    found=c.execute('SELECT id FROM tasks WHERE id=?',(int(m.group(1)),)).fetchone()
                    if not found:self.respond(404,{'error':'Task not found'});return
                    if status:c.execute('UPDATE tasks SET status=? WHERE id=?',(status,int(m.group(1))))
                    if priority:c.execute('UPDATE tasks SET priority=? WHERE id=?',(priority,int(m.group(1))))
                self.respond(200,{'ok':True});return
            self.respond(404,{'error':'Not found'})
        except (ValueError,json.JSONDecodeError) as e:self.respond(400,{'error':str(e)})
        except Exception as e:print('Server error:',e);self.respond(500,{'error':'Internal server error'})

if __name__=='__main__':
    init();port=int(os.getenv('PORT','8000'));print(f'FocusFlow running at http://localhost:{port}');ThreadingHTTPServer(('127.0.0.1',port),Handler).serve_forever()
