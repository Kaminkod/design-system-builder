"""
intake_page — the opening questionnaire for a new design system project.

    python3 intake_page.py <out.html> [--questions path.json] [--title "Design system intake"]
                           [--prefill answers.json] [--ask] [--eyebrow "…"] [--sub "…"]

--ask turns the page into a two-way questionnaire (any question list, not only the intake):
every question gets an "Ask Claude" button, there is a "Your questions for Claude" section with
"Ask a general question", and a "Send to Claude" button in the bar (needs the comments capability).
Questions save to the db collection `notes` (doc id = target with unsafe characters as "-"):
{target: "q:<question id>" | "gen:<ts>", label, group, kind: "comment", comment, updatedAt}.
Answer by writing a `reply` field onto that doc (ArtifactData update); the page shows "Claude: …"
and marks it answered. Editing the question text clears the old reply.
Publish with capabilities {"db": {}, "user": {}, "comments": {}} (+ "assets" for file questions).
A question may also carry "suggest": "…" (shown as "My suggestion", nothing is pre-selected).
A question may also carry "example": "<html>" — a small static preview (inert, not clickable) shown under the help text.
Use the .ux-* classes defined in EX_CSS so examples follow the page's light/dark tokens.
--eyebrow / --sub replace the small line above the title and the paragraph under it.

--prefill fills in what Claude already knows, for the person to check. The file maps question
ids to a value, or to {"value": ..., "guess": true, "note": "why"}:
    {"name": "Northwind", "truth": {"value": "Figma screens", "guess": true, "note": "Figma is newer"}}
A value is a string, or a list of options for multi questions; choice/multi values must match an
option exactly. Prefilled answers show as "Filled in by Claude" (or "Claude's guess") with a
"Looks right" button; editing or confirming saves them as the person's answer. Pressing "I'm done"
saves every prefilled answer still untouched with prefilled: true, so the db holds the full set.

Publish the output with the Artifact tool and capabilities {"db": {}, "user": {}, "assets": {}}.
Questions with "files": true (in the questions JSON) get an "Add a file" button: uploads go to the
artifact's asset store and their ids land in that answer's doc as files: [{id, name, size, type}].
HTML is stored as text/plain. Read a file with the Artifact tool: action "read", the artifact url,
path = the asset id.
Answers save to the artifact db collection `answers`, one document per question id:
{value: string | string[], updatedAt}. When the person presses "I'm done", the page
writes answers/_status {done: true}. Read everything with ArtifactData action "list"
on collection "answers". A doc with prefilled: true was never checked by the person.
"""
import html, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ui_font import font_face

E = html.escape
HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(os.path.dirname(HERE), "assets")
# File types the artifact asset store accepts. HTML is stored as text/plain (byte for byte).
ACCEPT = ".html,.htm,.pdf,.png,.jpg,.jpeg,.gif,.webp,.svg,.txt,.md,.css,.js,.json,.csv,.woff2,.woff,.ttf,.otf"


def load_prefill(path, questions):
    """Read and check a prefill file; returns {id: {value, guess, note}}."""
    with open(path, encoding="utf-8") as f:
        raw = json.load(f)
    qs = {q["id"]: q for s in questions for q in s["questions"]}
    out, problems = {}, []
    for qid, entry in raw.items():
        e = entry if isinstance(entry, dict) else {"value": entry}
        v = e.get("value")
        q = qs.get(qid)
        if not q:
            problems.append(f"{qid}: no such question")
            continue
        if q["type"] == "multi":
            v = v if isinstance(v, list) else [v]
            bad = [x for x in v if x not in q["options"]]
            if bad:
                problems.append(f"{qid}: not an option: {bad}")
                continue
        elif q["type"] == "choice":
            if v not in q["options"]:
                problems.append(f"{qid}: not an option: {v!r}")
                continue
        elif not isinstance(v, str):
            problems.append(f"{qid}: expected text")
            continue
        out[qid] = {"value": v, "guess": bool(e.get("guess")), "note": e.get("note", "")}
    if problems:
        sys.exit("prefill problems:\n  " + "\n  ".join(problems))
    return out


CM_ICON = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 5h14v10H9l-4 4z"/></svg>'

ASK_JS = r"""
let notes={},cm=null,sending=false;
const nkey=t=>t.replace(/[^A-Za-z0-9_.~:@+-]/g,'-');
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const live=()=>Object.values(notes).filter(n=>n&&n.comment);
function thread(n){return '<p class="you"><b>You:</b> '+esc(n.comment)+'</p>'+(n.reply?'<p class="cl"><b>Claude:</b> '+esc(n.reply)+'</p>':'<p class="wait">Waiting for Claude&#39;s answer</p>')}
function renderAsk(){
  $$('.iq').forEach(w=>{const th=w.querySelector('.ask-thread');if(!th)return;const n=notes[nkey('q:'+w.id.slice(2))],has=!!(n&&n.comment);
    th.innerHTML=has?thread(n):'';th.hidden=!has;w.querySelector('.ask-btn span').textContent=has?'Edit question':'Ask Claude'});
  const gen=live().filter(n=>String(n.target).startsWith('gen:')).sort((a,b)=>a.target<b.target?-1:1);
  $('#gen-list').innerHTML=gen.length?gen.map(n=>'<div class="gen-item">'+thread(n)+'<button type="button" class="ask-btn" data-ask="'+esc(n.target)+'"><span>Edit question</span></button></div>').join(''):'<p class="help">Nothing yet. Use <b>Ask a general question</b> in the bar.</p>';
  const open=live().filter(n=>!n.reply).length;$('#waiting').hidden=!open;$('#waiting').textContent=open+' waiting for Claude';
}
function boxFor(t){return t.startsWith('q:')?document.querySelector('#w-'+CSS.escape(t.slice(2))+' .ask-box'):$('#gen-box')}
function openAsk(t){const box=boxFor(t);if(!box)return;box.dataset.t=t;box.hidden=false;const n=notes[nkey(t)],ta=box.querySelector('textarea');
  ta.value=n?n.comment:'';box.querySelector('[data-ask-del]').hidden=!n;box.scrollIntoView({block:'nearest',behavior:'smooth'});ta.focus({preventScroll:true})}
async function writeNote(t,body){const k=nkey(t);if(body)notes[k]=body;else delete notes[k];renderAsk();
  if(!db){$('#sync').textContent='Open on claude.ai to save';return}
  try{body?await db.collection('notes').doc(k).set(body):await db.collection('notes').doc(k).delete();$('#sync').textContent='Saved'}catch(e){$('#sync').textContent=e&&e.code==='invalid_argument'?'View only':'Could not save, try again'}}
document.addEventListener('click',e=>{
  const g=e.target.closest('[data-ask-gen]');if(g){if(canWrite)openAsk('gen:'+Date.now());return}
  const b=e.target.closest('[data-ask]');if(b){if(canWrite)openAsk(b.dataset.ask);return}
  const box=e.target.closest('.ask-box');if(!box)return;const t=box.dataset.t;
  if(e.target.closest('[data-ask-cancel]')){box.hidden=true;return}
  if(e.target.closest('[data-ask-del]')){box.hidden=true;writeNote(t,null);return}
  if(e.target.closest('[data-ask-save]')){const txt=box.querySelector('textarea').value.trim();box.hidden=true;if(!txt)return;
    const prev=notes[nkey(t)],isQ=t.startsWith('q:');
    const label=isQ?document.querySelector('#w-'+CSS.escape(t.slice(2))+' label.q').firstChild.textContent:'General question';
    const body={target:t,label,group:isQ?'Question':'General question',kind:'comment',comment:txt,updatedAt:new Date().toISOString()};
    if(prev&&prev.reply&&prev.comment===txt)body.reply=prev.reply;writeNote(t,body)}});
let askOn=false;
function startAsk(){if(askOn||!db)return;askOn=true;db.collection('notes').onSnapshot(s=>{notes={};s.docs.forEach(d=>notes[d.id]=d.data());renderAsk()},()=>{});
  (async()=>{try{cm=window.claude?await window.claude.use('comments'):null}catch(_){cm=null}$('#send').hidden=!cm})()}
async function sendToClaude(done){const btn=$('#send');if(!cm||sending)return;sending=true;btn.textContent='Sending…';
  try{const st=await cm.canSendToClaude();if(st!=='available')throw{code:st==='no_session'?'no_session':'unavailable'};
    const open=live().filter(n=>!n.reply),g=open.filter(n=>String(n.target).startsWith('gen:')).length;
    const page=(document.querySelector('h1')||{}).textContent||document.title;
    const text=(done?'Finished: ':'Questions sent: ')+page+'. '+$('#count').textContent+'. '+open.length+' question'+(open.length===1?'':'s')+' for Claude to answer'+(g?' ('+g+' general)':'')+'. Please read the answers and notes and reply on the page.';
    await cm.sendToClaude({anchor:await cm.anchorFor(btn),text});btn.textContent='Sent to Claude ✓';setTimeout(()=>{btn.textContent='Send to Claude'},20000)}
  catch(x){btn.textContent='Send to Claude';$('#sync').textContent=x&&x.code==='no_session'?"Claude isn't connected: tell Claude in the chat":x&&x.code==='consent_required'?'Allow commenting to send':"Couldn't send: tell Claude in the chat"}
  finally{sending=false}}
$('#send').addEventListener('click',()=>sendToClaude(false));
startAsk();
"""


EX_CSS = """
.ux{font-size:13px;color:var(--text);display:flex;flex-wrap:wrap;align-items:center;gap:8px}
.ux.col{flex-direction:column;align-items:stretch}
.ux-b{display:inline-flex;align-items:center;gap:6px;height:32px;padding:0 14px;border-radius:8px;font-size:13px;font-weight:500;background:var(--card);color:var(--text-strong);box-shadow:inset 0 0 0 1px var(--border-strong)}
.ux-b.pri{background:var(--inverse);color:var(--on-inverse);box-shadow:none}
.ux-b.gh{background:transparent;box-shadow:none}
.ux-b.del{background:var(--no-bg);color:var(--no-text);box-shadow:none}
.ux-b.sm{height:26px;padding:0 10px;font-size:12px}
.ux-b.dis{opacity:.45}
.ux-ib{display:inline-flex;align-items:center;justify-content:center;width:32px;height:32px;border-radius:8px;box-shadow:inset 0 0 0 1px var(--border);color:var(--text-strong)}
.ux-ib.gh{box-shadow:none}
.ux svg{width:16px;height:16px;flex:none}
.ux-in{display:flex;align-items:center;gap:8px;height:34px;min-width:200px;padding:0 10px;border-radius:8px;background:var(--card);box-shadow:inset 0 0 0 1px var(--border);color:var(--text-3)}
.ux-in.fill{color:var(--text)}
.ux-in.foc{box-shadow:inset 0 0 0 1px var(--text-strong),0 0 0 3px var(--selected);color:var(--text)}
.ux-in.err{box-shadow:inset 0 0 0 1px var(--no-text)}
.ux-in.dis{background:var(--inset);opacity:.6}
.ux-in .end{margin-left:auto}
.ux-ta{min-width:260px;height:72px;padding:8px 10px;border-radius:8px;background:var(--card);box-shadow:inset 0 0 0 1px var(--border);color:var(--text-3)}
.ux-fl{display:flex;flex-direction:column;gap:4px;font-size:12px}
.ux-fl b{font-weight:600;color:var(--text-strong)}
.ux-fl .h{color:var(--text-2)}
.ux-fl .e{color:var(--no-text)}
.ux-cb{display:inline-flex;align-items:center;gap:8px}
.ux-cb i{width:16px;height:16px;border-radius:4px;box-shadow:inset 0 0 0 1.5px var(--border-strong);display:inline-flex;align-items:center;justify-content:center;color:var(--on-inverse)}
.ux-cb i.on{background:var(--inverse);box-shadow:none}
.ux-cb i.r{border-radius:50%}
.ux-cb i.r.on{background:transparent;box-shadow:inset 0 0 0 5px var(--inverse)}
.ux-sw{width:32px;height:18px;border-radius:999px;background:var(--border-strong);position:relative;display:inline-block}
.ux-sw::after{content:"";position:absolute;top:2px;left:2px;width:14px;height:14px;border-radius:50%;background:#fff}
.ux-sw.on{background:var(--inverse)}
.ux-sw.on::after{left:16px;background:var(--on-inverse)}
.ux-chip{display:inline-flex;align-items:center;gap:6px;height:26px;padding:0 8px 0 10px;border-radius:999px;background:var(--card);box-shadow:inset 0 0 0 1px var(--border);font-size:12px;color:var(--text-strong)}
.ux-badge{display:inline-flex;align-items:center;height:20px;padding:0 8px;border-radius:999px;font-size:11px;font-weight:600;background:var(--card);color:var(--text);box-shadow:inset 0 0 0 1px var(--border)}
.ux-badge.brand{background:var(--inverse);color:var(--on-inverse);box-shadow:none}
.ux-badge.ok{background:var(--ok-bg);color:var(--ok-text);box-shadow:none}
.ux-badge.warn{background:var(--warn-bg);color:var(--warn-text);box-shadow:none}
.ux-badge.no{background:var(--no-bg);color:var(--no-text);box-shadow:none}
.ux-tag{display:inline-flex;align-items:center;height:22px;padding:0 8px;border-radius:6px;font-size:11px;box-shadow:inset 0 0 0 1px var(--border);color:var(--text-2)}
.ux-av{width:28px;height:28px;border-radius:50%;background:var(--inset);box-shadow:inset 0 0 0 1px var(--border);display:inline-flex;align-items:center;justify-content:center;font-size:11px;font-weight:600;color:var(--text-strong);flex:none}
.ux-av.sm{width:22px;height:22px;font-size:10px}
.ux-av.lg{width:36px;height:36px;font-size:13px}
.ux-card{background:var(--card);border-radius:10px;box-shadow:inset 0 0 0 1px var(--border);padding:14px;display:flex;flex-direction:column;gap:6px;width:200px}
.ux-card .t{font-weight:600;color:var(--text-strong)}
.ux-card .d{font-size:12px;color:var(--text-2)}
.ux-img{height:72px;border-radius:6px;background:repeating-linear-gradient(45deg,var(--inset),var(--inset) 6px,var(--bg) 6px,var(--bg) 12px)}
.ux-logo{width:32px;height:32px;border-radius:8px;background:var(--inverse);color:var(--on-inverse);display:inline-flex;align-items:center;justify-content:center;font-weight:700;font-size:13px}
.ux-frame{display:flex;width:100%;min-width:340px;height:120px;border-radius:8px;border:1px solid var(--border-strong);overflow:hidden;background:var(--card)}
.ux-frame.col{flex-direction:column}
.ux-side{width:120px;flex:none;background:var(--inset);padding:10px 8px;display:flex;flex-direction:column;gap:4px;font-size:12px}
.ux-side.mini{width:40px;align-items:center}
.ux-ni{display:flex;align-items:center;gap:8px;padding:5px 8px;border-radius:6px;color:var(--text-2)}
.ux-ni.on{background:var(--card);color:var(--text-strong);font-weight:500;box-shadow:0 1px 2px var(--sh)}
.ux-main{flex:1;padding:12px;display:flex;flex-direction:column;gap:6px}
.ux-ln{height:8px;border-radius:4px;background:var(--inset)}
.ux-top{height:40px;flex:none;display:flex;align-items:center;gap:14px;padding:0 12px;border-bottom:1px solid var(--border);font-size:12px;color:var(--text-2)}
.ux-top .on{color:var(--text-strong);font-weight:600}
.ux-brand{font-weight:700;color:var(--text-strong);margin-right:8px}
.ux-float{align-self:center;margin-top:10px;display:flex;align-items:center;gap:14px;padding:6px 14px;border-radius:999px;background:var(--card);box-shadow:0 4px 14px var(--sh),inset 0 0 0 1px var(--border);font-size:12px;color:var(--text-2)}
.ux-ph{display:flex;align-items:center;justify-content:space-between;gap:12px;width:100%;min-width:340px}
.ux-ph h4{margin:0;font-size:18px;color:var(--text-strong)}
.ux-ph p{margin:2px 0 0;font-size:12px;color:var(--text-2)}
.ux-tabs{display:flex;gap:18px;border-bottom:1px solid var(--border);font-size:13px;color:var(--text-2)}
.ux-tabs span{padding:6px 0}
.ux-tabs .on{color:var(--text-strong);font-weight:600;box-shadow:inset 0 -2px 0 var(--text-strong)}
.ux-seg{display:inline-flex;padding:3px;border-radius:8px;background:var(--inset);gap:2px;font-size:12px}
.ux-seg span{display:inline-flex;align-items:center;gap:6px;padding:4px 10px;border-radius:6px;color:var(--text-2)}
.ux-seg .on{background:var(--card);color:var(--text-strong);box-shadow:0 1px 2px var(--sh)}
.ux-pills span{padding:5px 12px;border-radius:999px;font-size:12px;color:var(--text-2)}
.ux-pills .on{background:var(--inverse);color:var(--on-inverse)}
.ux-crumb{display:flex;align-items:center;gap:6px;font-size:12px;color:var(--text-2)}
.ux-crumb b{color:var(--text-strong);font-weight:500}
.ux-menu{background:var(--card);border-radius:10px;box-shadow:0 8px 24px var(--sh),inset 0 0 0 1px var(--border);padding:4px;width:170px;display:flex;flex-direction:column;font-size:13px}
.ux-menu span{display:flex;align-items:center;gap:8px;padding:6px 10px;border-radius:6px;color:var(--text)}
.ux-menu .hov{background:var(--inset)}
.ux-menu .del{color:var(--no-text)}
.ux-menu hr{border:0;border-top:1px solid var(--border);margin:4px 0}
.ux-tbl{border-collapse:collapse;font-size:12px;min-width:380px;width:100%}
.ux-tbl th{text-align:left;font-weight:500;color:var(--text-2);padding:8px 10px;border-bottom:1px solid var(--border);white-space:nowrap}
.ux-tbl td{padding:8px 10px;border-bottom:1px solid var(--border);color:var(--text)}
.ux-tbl tr.sel td{background:var(--selected)}
.ux-tbl .num{text-align:right;font-variant-numeric:tabular-nums}
.ux-stat{background:var(--card);border-radius:10px;box-shadow:inset 0 0 0 1px var(--border);padding:12px 14px;width:150px;display:flex;flex-direction:column;gap:2px}
.ux-stat small{font-size:11px;color:var(--text-2)}
.ux-stat b{font-size:22px;color:var(--text-strong);font-weight:600}
.ux-stat i{font-style:normal;font-size:11px;color:var(--ok-text)}
.ux-row{display:flex;align-items:center;gap:10px;padding:8px 10px;border-radius:8px;min-width:300px;box-shadow:inset 0 0 0 1px var(--border);background:var(--card)}
.ux-row .t{flex:1;display:flex;flex-direction:column}
.ux-row .t b{font-weight:500;color:var(--text-strong)}
.ux-row .t small{font-size:11px;color:var(--text-2)}
.ux-pg{display:flex;align-items:center;gap:4px;font-size:12px;color:var(--text-2)}
.ux-pg span{min-width:28px;height:28px;display:inline-flex;align-items:center;justify-content:center;border-radius:6px}
.ux-pg .on{background:var(--inverse);color:var(--on-inverse)}
.ux-empty{display:flex;flex-direction:column;align-items:center;gap:6px;text-align:center;padding:12px;width:100%;min-width:280px}
.ux-empty .ic{width:40px;height:40px;border-radius:10px;background:var(--inset);display:flex;align-items:center;justify-content:center;color:var(--text-2)}
.ux-empty b{color:var(--text-strong)}
.ux-empty small{font-size:12px;color:var(--text-2)}
.ux-sk{background:linear-gradient(90deg,var(--inset),var(--bg),var(--inset));border-radius:6px}
.ux-msg{display:flex;gap:10px;max-width:420px}
.ux-msg.me{margin-left:auto;justify-content:flex-end}
.ux-msg .bub{padding:8px 12px;border-radius:12px;background:var(--card);box-shadow:inset 0 0 0 1px var(--border);color:var(--text-strong);font-size:13px}
.ux-msg.ai .bub{background:transparent;box-shadow:none;padding:4px 0;color:var(--text)}
.ux-comp{width:100%;min-width:320px;border-radius:14px;background:var(--card);box-shadow:inset 0 0 0 1px var(--border-strong);padding:10px 10px 8px 14px;display:flex;flex-direction:column;gap:8px}
.ux-comp .ph{color:var(--text-3)}
.ux-comp .acts{display:flex;align-items:center;gap:6px}
.ux-comp .send{margin-left:auto;width:30px;height:30px;border-radius:50%;background:var(--inverse);color:var(--on-inverse);display:inline-flex;align-items:center;justify-content:center}
.ux-sug{display:inline-flex;align-items:center;padding:7px 12px;border-radius:10px;box-shadow:inset 0 0 0 1px var(--border);font-size:12px;color:var(--text);background:var(--card)}
.ux-hist{width:220px;display:flex;flex-direction:column;gap:2px;font-size:12px}
.ux-hist small{color:var(--text-3);font-size:11px;padding:6px 8px 2px}
.ux-hist span{padding:6px 8px;border-radius:6px;color:var(--text);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.ux-hist .on{background:var(--inset);color:var(--text-strong);font-weight:500}
.ux-scrim{width:100%;min-width:320px;padding:16px;border-radius:8px;background:rgba(0,0,0,.28);display:flex;justify-content:center}
.ux-dlg{background:var(--card);border-radius:12px;box-shadow:0 12px 32px rgba(0,0,0,.25);padding:16px;width:280px;display:flex;flex-direction:column;gap:8px}
.ux-dlg b{font-size:15px;color:var(--text-strong)}
.ux-dlg p{margin:0;font-size:12px;color:var(--text-2)}
.ux-dlg .acts{display:flex;justify-content:flex-end;gap:8px;margin-top:6px}
.ux-drw{display:flex;width:100%;min-width:340px;height:130px;border-radius:8px;overflow:hidden;box-shadow:inset 0 0 0 1px var(--border)}
.ux-drw .bgp{flex:1;background:rgba(0,0,0,.18);padding:12px;display:flex;flex-direction:column;gap:6px}
.ux-drw .pn{width:170px;background:var(--card);padding:12px;display:flex;flex-direction:column;gap:8px;box-shadow:-6px 0 18px rgba(0,0,0,.15)}
.ux-drw .pn .hd{display:flex;justify-content:space-between;align-items:center;font-weight:600;color:var(--text-strong)}
.ux-tip{display:flex;flex-direction:column;align-items:center;gap:6px}
.ux-tip span.t{background:var(--inverse);color:var(--on-inverse);font-size:11px;padding:5px 8px;border-radius:6px;position:relative}
.ux-tip span.t::after{content:"";position:absolute;left:50%;bottom:-4px;margin-left:-4px;border:4px solid transparent;border-bottom:0;border-top-color:var(--inverse)}
.ux-toast{display:flex;align-items:center;gap:10px;padding:10px 12px;border-radius:10px;background:var(--inverse);color:var(--on-inverse);font-size:13px;box-shadow:0 8px 24px var(--sh);min-width:280px}
.ux-toast .u{margin-left:auto;font-weight:600;text-decoration:underline}
.ux-note{font-size:11px;color:var(--text-3)}
"""


def build(questions, title, prefill=None, ask=False, eyebrow=None, sub=None):
    prefill = prefill or {}
    chrome = open(os.path.join(ASSETS, "review-chrome.css"), encoding="utf-8").read()
    total = sum(len(s["questions"]) for s in questions)
    css = """
.iq-sec{background:var(--card);border-radius:12px;box-shadow:0 4px 14px var(--sh);padding:22px 24px;display:flex;flex-direction:column;gap:20px}
.iq-sec+.iq-sec{margin-top:16px}
.iq-sec h2{margin:0;font-size:18px}
.iq-sec .intro{margin:-12px 0 0;font-size:13px;color:var(--text-2)}
.iq{display:flex;flex-direction:column;gap:8px}
.iq label.q{font-size:14px;font-weight:600;color:var(--text-strong)}
.iq .help{font-size:12px;color:var(--text-2);margin:0}
.iq input[type=text],.iq textarea{width:100%;border:1px solid var(--border);background:var(--control);border-radius:8px;padding:9px 12px;font:inherit;font-size:14px;color:var(--text)}
.iq textarea{min-height:76px;resize:vertical}
.iq input[type=text]:focus,.iq textarea:focus{outline:none;border-color:var(--border-strong);box-shadow:0 0 0 3px var(--selected)}
.opts{display:flex;flex-wrap:wrap;gap:8px}
.opt{border:0;border-radius:999px;padding:7px 14px;font:inherit;font-size:13px;font-weight:500;background:var(--inset);color:var(--text);cursor:pointer;box-shadow:inset 0 0 0 1px var(--border);text-align:left}
.opt:hover{box-shadow:inset 0 0 0 1px var(--border-strong)}
.opt[aria-pressed="true"]{background:var(--inverse);color:var(--on-inverse);box-shadow:none}
.iq.hidden{display:none}
.iq .done-mk{font-size:11px;font-weight:600;color:var(--ok-text);margin-left:6px;opacity:0;transition:opacity .2s}
.iq.answered .done-mk{opacity:1}
.bar{position:sticky;top:env(safe-area-inset-top,0px);z-index:5;background:var(--inverse);color:var(--on-inverse);border-radius:12px;padding:12px 16px;display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;box-shadow:0 8px 24px var(--sh)}
.bar .prog{display:flex;align-items:center;gap:12px;font-size:13px;flex-wrap:wrap}
.bar button.go{background:rgba(255,255,255,.12);color:var(--on-inverse);font-weight:500;padding:6px 12px;border-radius:999px;font-size:12px}
.bar button.go:hover{background:rgba(255,255,255,.2)}
.bar button.go:focus-visible{outline:2px solid var(--mark);outline-offset:2px}
.iq{scroll-margin-top:110px;border-radius:6px;outline:3px solid transparent;outline-offset:8px;transition:outline-color .3s}
.iq.flash{outline-color:var(--mark)}
.bar .track{width:160px;height:6px;border-radius:999px;background:rgba(255,255,255,.18);overflow:hidden}
.bar .track span{display:block;height:100%;background:var(--mark);width:0;transition:width .3s}
.bar button{border:0;border-radius:8px;padding:8px 14px;font:inherit;font-size:13px;font-weight:600;background:var(--mark);color:#06131C;cursor:pointer}
.bar button[disabled]{opacity:.5;cursor:default}
.pf-tag{display:none;font-size:11px;font-weight:600;border-radius:999px;padding:2px 8px;margin-left:8px;background:var(--info-bg);color:var(--info-text);vertical-align:1px}
.pf-tag.guess{background:var(--warn-bg);color:var(--warn-text)}
.pf-ok{display:none;margin-left:8px;border:0;border-radius:999px;padding:2px 10px;font:inherit;font-size:11px;font-weight:600;background:var(--inset);color:var(--text);box-shadow:inset 0 0 0 1px var(--border);cursor:pointer;vertical-align:1px}
.pf-ok:hover{box-shadow:inset 0 0 0 1px var(--border-strong)}
.pf-note{display:none;font-size:12px;color:var(--text-2);margin:0}
.iq.pre .pf-tag,.iq.pre .pf-ok{display:inline-block}
.iq.pre .pf-note{display:block}
.iq.pre .done-mk{display:none}
.fz{display:flex;flex-wrap:wrap;align-items:center;gap:8px}
.fz-list{display:contents}
.fz-add{position:relative;display:inline-flex;align-items:center;border-radius:999px;padding:6px 14px;font-size:13px;font-weight:500;background:var(--inset);color:var(--text);box-shadow:inset 0 0 0 1px var(--border);cursor:pointer}
.fz-add:hover{box-shadow:inset 0 0 0 1px var(--border-strong)}
.fz-add:focus-within{box-shadow:0 0 0 3px var(--selected),inset 0 0 0 1px var(--border-strong)}
.fz-add.off{display:none}
.fz-add input{position:absolute;inset:0;opacity:0;cursor:pointer;width:100%}
.fz-chip{display:inline-flex;align-items:center;gap:6px;border-radius:999px;padding:4px 6px 4px 12px;font-size:12px;background:var(--card);box-shadow:inset 0 0 0 1px var(--border)}
.fz-chip .fz-th{width:56px;height:40px;object-fit:cover;border-radius:4px;box-shadow:inset 0 0 0 1px var(--border)}
.fz-chip b{color:var(--text-strong);font-weight:600}
.fz-chip small{color:var(--text-2);font-size:11px}
.fz-x{border:0;background:var(--inset);color:var(--text-2);width:20px;height:20px;border-radius:999px;cursor:pointer;font:inherit;font-size:13px;line-height:1;padding:0}
.fz-x:hover{color:var(--text-strong)}
.fz-msg{font-size:12px;color:var(--text-2)}
.fz-msg.err{color:var(--no-text)}
.q-row{display:flex;align-items:flex-start;justify-content:space-between;gap:12px}
.sugg{margin:0;font-size:12px;color:var(--text);background:var(--inset);border-radius:8px;padding:8px 12px;box-shadow:inset 0 0 0 1px var(--border)}
.sugg b{color:var(--text-strong)}
.ask-btn{flex:none;display:inline-flex;align-items:center;gap:6px;border:0;border-radius:999px;padding:4px 10px;font:inherit;font-size:12px;font-weight:500;background:transparent;color:var(--text-2);box-shadow:inset 0 0 0 1px var(--border);cursor:pointer}
.ask-btn:hover{color:var(--text-strong);box-shadow:inset 0 0 0 1px var(--border-strong)}
.ask-btn svg{width:13px;height:13px}
.ask-box{display:flex;flex-direction:column;gap:8px;background:var(--info-bg);border-radius:10px;padding:12px}
.ask-box[hidden]{display:none}
.ask-box textarea{min-height:60px}
.ask-acts{display:flex;gap:8px;flex-wrap:wrap}
.ask-acts button{border:0;border-radius:8px;padding:6px 12px;font:inherit;font-size:12px;font-weight:600;cursor:pointer;background:var(--card);color:var(--text);box-shadow:inset 0 0 0 1px var(--border)}
.ask-acts button.pri{background:var(--inverse);color:var(--on-inverse);box-shadow:none}
.ask-thread{display:flex;flex-direction:column;gap:4px;border-left:3px solid var(--mark);padding:2px 0 2px 12px;font-size:13px}
.ask-thread p,.gen-item p{margin:0}
.ask-thread .wait,.gen-item .wait{font-size:12px;color:var(--warn-text)}
.ask-thread .cl,.gen-item .cl{color:var(--text-strong)}
.gen-item{display:flex;flex-direction:column;gap:6px;align-items:flex-start;border-top:1px solid var(--border);padding-top:12px;font-size:13px}
.gen-item:first-child{border-top:0;padding-top:0}
.sec-count{font-size:12px;font-weight:500;color:var(--text-2);margin-left:8px}
.iq-sec h2{display:flex;align-items:baseline;flex-wrap:wrap}
.iq-sec{scroll-margin-top:110px}
.secnav{display:flex;flex-wrap:wrap;gap:6px}
.secnav button{border:0;border-radius:999px;padding:5px 12px;font:inherit;font-size:12px;font-weight:500;background:var(--card);color:var(--text-2);box-shadow:inset 0 0 0 1px var(--border);cursor:pointer}
.secnav button:hover{color:var(--text-strong)}
.secnav button.on{background:var(--inverse);color:var(--on-inverse);box-shadow:none}
.secnav button.full::after{content:" ✓"}
.bar .waiting{font-size:12px;color:var(--warn-text-on-inv)}
.bar button.ghost{background:rgba(255,255,255,.12);color:var(--on-inverse)}
.bar button.ghost:hover{background:rgba(255,255,255,.2)}
.ex{border-radius:10px;background:var(--bg);box-shadow:inset 0 0 0 1px var(--border);padding:14px 16px;display:flex;flex-direction:column;gap:8px;overflow-x:auto}
.ex-lab{font-size:10px;font-weight:600;letter-spacing:.06em;text-transform:uppercase;color:var(--text-3)}
""" + EX_CSS + """
.pf-intro{margin:0;padding:12px 16px;border-radius:10px;background:var(--info-bg);color:var(--info-text);font-size:13px}
"""
    secs = []
    for s in questions:
        items = []
        for q in s["questions"]:
            qid = E(q["id"])
            show = f' data-show="{E(json.dumps(q["show_if"]))}"' if q.get("show_if") else ""
            help_ = f'<p class="help">{E(q["help"])}</p>' if q.get("help") else ""
            if q["type"] in ("choice", "multi"):
                ctrl = f'<div class="opts" role="group" aria-label="{E(q["label"])}" data-kind="{q["type"]}">' + "".join(
                    f'<button class="opt" data-q="{qid}" data-v="{E(o)}" aria-pressed="false">{E(o)}</button>' for o in q["options"]) + "</div>"
            elif q["type"] == "longtext":
                ctrl = f'<textarea id="q-{qid}" data-q="{qid}" placeholder="{E(q.get("placeholder", ""))}"></textarea>'
            else:
                ctrl = f'<input type="text" id="q-{qid}" data-q="{qid}" placeholder="{E(q.get("placeholder", ""))}">'
            pf = prefill.get(q["id"])
            pft = ""
            if pf:
                tag = "Claude&#39;s guess" if pf["guess"] else "Filled in by Claude"
                pft = (f'<span class="pf-tag{" guess" if pf["guess"] else ""}">{tag}</span>'
                       f'<button type="button" class="pf-ok" data-ok="{qid}">Looks right</button>')
            note = f'<p class="pf-note">{E(pf["note"])}</p>' if pf and pf["note"] else ""
            if q.get("files"):
                accept = E(q.get("accept", ACCEPT))
                ctrl += (f'<div class="fz" data-q="{qid}"><label class="fz-add off"><input type="file" data-fq="{qid}" multiple accept="{accept}">'
                         f'<span>+ Add a file</span></label><div class="fz-list"></div><span class="fz-msg" role="status"></span></div>')
            sugg = f'<p class="sugg"><b>My suggestion:</b> {E(q["suggest"])}</p>' if q.get("suggest") else ""
            if q.get("example"):
                sugg = f'<div class="ex" inert aria-label="Example of {E(q["label"])}"><span class="ex-lab">Example</span>{q["example"]}</div>' + sugg
            lab = f'<label class="q" for="q-{qid}">{E(q["label"])}<span class="done-mk">✓ saved</span>{pft}</label>'
            extra = ""
            if ask:
                lab = f'<div class="q-row">{lab}<button type="button" class="ask-btn" data-ask="q:{qid}">{CM_ICON}<span>Ask Claude</span></button></div>'
                extra = ('<div class="ask-thread" hidden></div>'
                         '<div class="ask-box" hidden><textarea aria-label="Your question for Claude" placeholder="Your question or note about this question"></textarea>'
                         '<div class="ask-acts"><button type="button" class="pri" data-ask-save>Save question</button>'
                         '<button type="button" data-ask-cancel>Cancel</button><button type="button" data-ask-del>Delete</button></div></div>')
            items.append(f'<div class="iq" id="w-{qid}"{show}>{lab}{help_}{sugg}{note}{ctrl}{extra}</div>')
        intro = f'<p class="intro">{E(s["intro"])}</p>' if s.get("intro") else ""
        si = len(secs)
        secs.append(f'<section class="iq-sec" id="sec-{si}" data-name="{E(s["section"])}"><h2>{E(s["section"])}<span class="sec-count"></span></h2>{intro}{"".join(items)}</section>')
    js = """
const TOTAL=%d,PREFILL=%s;let db=null,answers={},canWrite=true;
const $=s=>document.querySelector(s),$$=s=>[...document.querySelectorAll(s)];
let assets=null;
const TYPES={html:'text/plain',htm:'text/plain',txt:'text/plain',md:'text/markdown',csv:'text/csv',json:'application/json',css:'text/css',js:'text/javascript',pdf:'application/pdf',png:'image/png',jpg:'image/jpeg',jpeg:'image/jpeg',gif:'image/gif',webp:'image/webp',svg:'image/svg+xml',woff2:'font/woff2',woff:'font/woff',ttf:'font/ttf',otf:'font/otf'};
function isPre(id){return !answers[id]&&!!PREFILL[id]}
function val(id){return answers[id]?answers[id].value:(PREFILL[id]&&PREFILL[id].value)}
function files(id){return (answers[id]&&answers[id].files)||[]}
function has(v){return Array.isArray(v)?v.length>0:!!(v&&String(v).trim())}
function size(n){return n<1024?n+' B':n<1048576?Math.round(n/1024)+' KB':(n/1048576).toFixed(1)+' MB'}
function renderFiles(){$$('.fz').forEach(z=>{const id=z.dataset.q;z.querySelector('.fz-add').classList.toggle('off',!(assets&&canWrite));
  const list=z.querySelector('.fz-list');list.textContent='';
  files(id).forEach(f=>{const c=document.createElement('span');c.className='fz-chip';
    const a=document.createElement('b');a.textContent=f.name;
    const s=document.createElement('small');s.textContent=size(f.size||0);
    if(/^image\//.test(f.type||'')&&/^[A-Za-z0-9_-]+$/.test(f.id||'')){const im=document.createElement('img');im.className='fz-th';im.alt='';im.src='/_blob/'+f.id;c.append(im)}
    c.append(a,s);
    if(assets&&canWrite){const x=document.createElement('button');x.type='button';x.className='fz-x';x.dataset.q=id;x.dataset.id=f.id;x.textContent='×';x.setAttribute('aria-label','Remove '+f.name);c.append(x)}
    list.append(c)})})}
function render(){
  $$('.opt').forEach(b=>{const v=val(b.dataset.q);b.setAttribute('aria-pressed',Array.isArray(v)?v.includes(b.dataset.v):v===b.dataset.v)});
  $$('input[data-q],textarea[data-q]').forEach(i=>{if(document.activeElement!==i)i.value=val(i.dataset.q)||''});
  $$('.iq[data-show]').forEach(w=>{const [q,o]=JSON.parse(w.dataset.show);const v=val(q)||[];w.classList.toggle('hidden',!(Array.isArray(v)?v.includes(o):v===o))});
  renderFiles();
  let n=0,c=0,t=0;$$('.iq').forEach(w=>{const id=w.id.slice(2);const a=has(val(id))||files(id).length>0,p=isPre(id),vis=!w.classList.contains('hidden');
    w.classList.toggle('answered',a);w.classList.toggle('pre',p);if(vis){t++;if(a)n++;if(p)c++}});
  const u=t-n;$('#count').textContent=n+' of '+t+' answered';$('#trk').style.width=(t?n/t*100:0)+'%%';
  $('#go-open').hidden=!u;$('#go-open').textContent=u+' unanswered →';$('#go-check').hidden=!c;$('#go-check').textContent=c+' to check →';
  $$('.iq-sec[data-name]').forEach((sec,i)=>{const ws=[...sec.querySelectorAll('.iq')].filter(w=>!w.classList.contains('hidden'));const a=ws.filter(w=>w.classList.contains('answered')).length;
    sec.querySelector('.sec-count').textContent=a+' of '+ws.length;const nb=document.querySelector('.secnav [data-sec="'+i+'"]');if(nb)nb.classList.toggle('full',ws.length>0&&a===ws.length)});
  if(typeof renderAsk==='function')renderAsk();
  const st=answers._status;$('#done').textContent=st&&st.done?'Sent to Claude ✓':"I'm done";
}
function save(id,value){return put(id,{value})}
async function put(id,patch){const cur=answers[id]||{value:val(id)??''};answers[id]={...cur,...patch,updatedAt:new Date().toISOString()};delete answers[id].prefilled;render();
  if(!db){$('#sync').textContent='Open on claude.ai to save';return}
  try{await db.collection('answers').doc(id).set(answers[id]);$('#sync').textContent='Saved'}catch(e){$('#sync').textContent=e&&e.code==='invalid_argument'?'View only':'Could not save, try again'}}
document.addEventListener('click',e=>{const k=e.target.closest('.pf-ok');if(k&&canWrite){e.preventDefault();save(k.dataset.ok,val(k.dataset.ok));return}
  const b=e.target.closest('.opt');if(!b||!canWrite)return;const g=b.parentElement.dataset.kind,id=b.dataset.q;
  if(g==='multi'){let v=[...(val(id)||[])];v=v.includes(b.dataset.v)?v.filter(x=>x!==b.dataset.v):[...v,b.dataset.v];save(id,v)}else save(id,val(id)===b.dataset.v?'':b.dataset.v)});
document.addEventListener('click',async e=>{const x=e.target.closest('.fz-x');if(!x||!assets||!canWrite)return;const id=x.dataset.q,aid=x.dataset.id;
  await put(id,{files:files(id).filter(f=>f.id!==aid)});assets.delete(aid).catch(()=>{})});
async function upFiles(id,list,msg){msg.classList.remove('err');
  for(const f of list){const ext=(f.name.split('.').pop()||'').toLowerCase(),type=TYPES[ext];
    if(!type){msg.classList.add('err');msg.textContent=f.name+": this type can't be added. Use HTML, PDF, images, text, CSS, JS or JSON.";continue}
    msg.textContent='Uploading '+f.name+'…';
    try{const r=await assets.upload(f,{type});await put(id,{files:[...files(id),{id:r.id,name:f.name,size:r.sizeBytes,type:r.contentType}]});msg.textContent='Added '+f.name}
    catch(err){const c=err&&err.code;msg.classList.add('err');msg.textContent=f.name+': '+(c==='too_large'?'too big (20 MB max).':c==='invalid_request'?"couldn't be read. HTML and text files must be UTF-8.":c==='unsupported_type'?"this type can't be stored.":c==='quota_or_state'?'storage is full.':'upload failed, try again.')}}}
document.addEventListener('change',async e=>{const inp=e.target;if(!inp.matches('input[data-fq]')||!assets)return;
  await upFiles(inp.dataset.fq,[...inp.files],inp.closest('.fz').querySelector('.fz-msg'));inp.value=''});
document.addEventListener('paste',async e=>{const w=e.target.closest&&e.target.closest('.iq');const z=w&&w.querySelector('.fz');if(!z||!assets||!canWrite)return;
  const imgs=[...(e.clipboardData&&e.clipboardData.files||[])].filter(f=>/^image\//.test(f.type));if(!imgs.length)return;e.preventDefault();
  const named=imgs.map((f,i)=>new File([f],'screenshot-'+new Date().toISOString().slice(11,19).replace(/:/g,'')+(i?'-'+i:'')+'.'+(f.type.split('/')[1]||'png').replace('jpeg','jpg'),{type:f.type}));
  await upFiles(z.dataset.q,named,z.querySelector('.fz-msg'))});
let goAt={open:-1,check:-1};
function goNext(kind){const list=$$('.iq').filter(w=>!w.classList.contains('hidden')&&(kind==='open'?!w.classList.contains('answered'):w.classList.contains('pre')));
  if(!list.length)return;const all=$$('.iq');const cur=goAt[kind];
  const w=list.find(x=>all.indexOf(x)>cur)||list[0];goAt[kind]=all.indexOf(w);
  w.scrollIntoView({behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth',block:'start'});
  w.classList.add('flash');setTimeout(()=>w.classList.remove('flash'),1400);
  const f=w.querySelector('input[type=text],textarea,.opt');if(f)f.focus({preventScroll:true})}
$('#go-open').addEventListener('click',()=>goNext('open'));
$('#go-check').addEventListener('click',()=>goNext('check'));
document.addEventListener('focusout',e=>{const i=e.target;if(!i.matches('input[data-q],textarea[data-q]'))return;const v=i.value.trim();if(v!==(val(i.dataset.q)||''))save(i.dataset.q,v)});
$('#done').addEventListener('click',async()=>{if(!canWrite)return;const now=new Date().toISOString();
  const left=Object.keys(PREFILL).filter(isPre);
  for(const id of left){answers[id]={value:PREFILL[id].value,prefilled:true,updatedAt:now};if(db){try{await db.collection('answers').doc(id).set(answers[id])}catch(_){}}}
  answers._status={done:true,value:true};if(db)db.collection('answers').doc('_status').set({done:true,value:true,updatedAt:now}).catch(()=>{});render();
  if(typeof sendToClaude==='function')sendToClaude(true)});
$$('.secnav button').forEach(b=>b.addEventListener('click',()=>document.getElementById('sec-'+b.dataset.sec).scrollIntoView({behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth',block:'start'})));
if('IntersectionObserver' in window){const io=new IntersectionObserver(es=>{es.forEach(e=>{if(e.isIntersecting){const i=e.target.id.slice(4);$$('.secnav button').forEach(b=>b.classList.toggle('on',b.dataset.sec===i))}})},{rootMargin:'-120px 0px -60%% 0px'});$$('.iq-sec').forEach(x=>io.observe(x))}
render();
(async()=>{const t=setTimeout(()=>$('#sync').textContent="Can't reach saved answers yet",10000);
  db=window.claude?await window.claude.use('db'):null;if(!db){clearTimeout(t);$('#sync').textContent='Open on claude.ai to save';return}
  try{const u=await window.claude.use('user');const w=u&&await u.can('data.write');if(w===false){canWrite=false}}catch(_){}
  try{assets=await window.claude.use('assets')}catch(_){assets=null}render();
  if(typeof startAsk==='function')startAsk();
  db.collection('answers').onSnapshot(s=>{answers={};s.docs.forEach(d=>answers[d.id]=d.data());if(!s.metadata.fromCache){clearTimeout(t);$('#sync').textContent=canWrite?'Answers save automatically':'View only'}render()},()=>{clearTimeout(t);$('#sync').textContent='Saved answers unavailable right now'});
})();
""" % (total, json.dumps(prefill).replace("</", "<\\/"))
    secnav = '<nav class="secnav" aria-label="Sections">' + "".join(
        f'<button type="button" data-sec="{i}">{E(s["section"])}</button>' for i, s in enumerate(questions)) + '</nav>'
    bar_ask = gen_sec = ask_js = ""
    if ask:
        bar_ask = ('<span class="waiting" id="waiting" hidden></span>'
                   '<button type="button" class="ghost" data-ask-gen>Ask a general question</button>'
                   '<button type="button" class="ghost" id="send" hidden>Send to Claude</button>')
        gen_sec = ('<section class="iq-sec" id="gen"><h2>Your questions for Claude</h2>'
                   '<p class="intro">Anything that isn&#39;t about one question: the process, the scope, something I missed. '
                   'Claude&#39;s answers show here and on each question.</p><div id="gen-list"></div>'
                   '<div class="ask-box" id="gen-box" hidden><textarea aria-label="Your general question" placeholder="Your question or note"></textarea>'
                   '<div class="ask-acts"><button type="button" class="pri" data-ask-save>Save question</button>'
                   '<button type="button" data-ask-cancel>Cancel</button><button type="button" data-ask-del>Delete</button></div></div></section>')
        ask_js = "<script>" + ASK_JS + "</script>"
    n_pre = len(prefill)
    pf_intro = (f'<p class="pf-intro">Claude filled in {n_pre} answer{"s" if n_pre != 1 else ""} from what it already knows. '
                'Check each one: change it, or press <b>Looks right</b>. The ones marked <b>Claude&#39;s guess</b> need the closest look.</p>') if n_pre else ""
    return f"""<title>{E(title)}</title>
<meta name="claude:viewport-fit-sides" content="cover">
{font_face()}
<style>{chrome}</style>
<style>{css}</style>
<div class="wrap">
  <header>
    <div class="eyebrow"><i></i>{E(eyebrow or "Design system builder · step 0")}</div>
    <h1>{E(title)}</h1>
    <p class="sub">{E(sub or "A few questions before we start, so the project runs smoothly. Answers save as you go and Claude reads them from here. Skip anything you don't know yet; you can come back to it.")}</p>
  </header>
  {secnav}
  <div class="bar" role="region" aria-label="Progress"><div class="prog"><b>Your answers</b><span class="track"><span id="trk"></span></span><span id="count"></span><button type="button" class="go" id="go-open" hidden></button><button type="button" class="go" id="go-check" hidden></button></div><div style="display:flex;gap:12px;align-items:center;flex-wrap:wrap"><span id="sync" style="font-size:12px;opacity:.75">Connecting…</span>{bar_ask}<button id="done">I'm done</button></div></div>
  {pf_intro}
  {"".join(secs)}
  {gen_sec}
</div>
<script>{js}</script>
{ask_js}
"""


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    out = args[0]
    qpath = os.path.join(ASSETS, "intake-questions.json")
    title = "Design system intake"
    if "--questions" in args:
        qpath = args[args.index("--questions") + 1]
    if "--title" in args:
        title = args[args.index("--title") + 1]
    with open(qpath, encoding="utf-8") as f:
        qs = json.load(f)
    pre = load_prefill(args[args.index("--prefill") + 1], qs) if "--prefill" in args else None
    opt = lambda k: args[args.index(k) + 1] if k in args else None
    with open(out, "w", encoding="utf-8") as f:
        f.write(build(qs, title, pre, ask="--ask" in args, eyebrow=opt("--eyebrow"), sub=opt("--sub")))
    print(out)
