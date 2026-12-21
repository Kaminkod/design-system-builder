const TARGETS = /*TARGETS*/{};
const esc=s=>String(s??"").replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const key=t=>t.replace(/[^A-Za-z0-9_.~:@+-]/g,"-");
const ICON_ED='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M4 20h4L19 9l-4-4L4 16z"/></svg>';
const ICON_CM='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M5 5h14v10H9l-4 4z"/></svg>';
let db=null, canWrite=true, notes={}, decisions=[];
const N=t=>notes[key(t)]||null;
const isEdited=n=>!!(n&&n.value!==undefined&&n.value!==n.original);
const hasComment=n=>!!(n&&n.comment);
function decTarget(d){
  if(!d)return null;
  const byId=t=>t&&(document.getElementById(t)||document.querySelector('[data-t="'+String(t).replace(/"/g,'\\"')+'"]'));
  if(d.target){const el=byId(d.target);if(el)return el;}
  const norm=x=>String(x||"").toLowerCase().replace(/^question:\s*/,"").replace(/[^a-z0-9 ]+/g," ").replace(/\s+/g," ").trim();
  const t=norm(d.title);if(!t)return null;
  const secs=[...document.querySelectorAll("section[id]")].filter(s=>!["decisions","spec","general"].includes(s.id));
  const head=s=>norm((s.querySelector("h2")||{}).textContent);
  return secs.find(s=>head(s)===t)||secs.find(s=>{const h=head(s);return h&&(h.includes(t)||t.includes(h))})
    ||[...document.querySelectorAll("#spec [data-t]")].find(r=>{const l=norm(r.querySelector("th,td")&&r.querySelector("th,td").textContent);return l&&(t.includes(l)||l.includes(t))})||null;
}
function render(){
  const dl=document.getElementById("declist");
  if(decisions.length) dl.innerHTML=decisions.map(d=>{const t="dec:"+(d._id||d.order);TARGETS[t]={group:"Decisions",label:d.title,kind:"comment",value:null};const n=N(t);
    return `<div class="dec-item targ" data-t="${esc(t)}"><div><h3>${esc(d.title)}</h3><p>${esc(d.detail||"")}</p>${hasComment(n)?`<p class="dec-reply"><b>You:</b> ${esc(n.comment)}</p>`:""}</div><span class="st" data-s="${d.status==="done"?"new":d.status==="open"?"decide":"rename"}">${esc(d.statusLabel||d.status||"")}</span>`
      +`<div class="dec-acts"><button class="cm-btn" data-edit="${esc(t)}">${ICON_CM}<span>Comment</span></button><span class="mk-slot" data-for="${esc(t)}"></span></div></div>`}).join("");
  if(decisions.length) dl.querySelectorAll(".dec-item").forEach((el,i)=>{const tg=decTarget(decisions[i]);el._goto=tg;el.classList.toggle("goto",!!tg);if(tg)el.title="Show this on the page"});
  document.querySelectorAll(".mk-slot").forEach(el=>{const n=N(el.dataset.for);el.innerHTML=(isEdited(n)?`<span class="mk mk-ed">${ICON_ED}Edited</span>`:"")+(hasComment(n)?`<span class="mk mk-cm" title="${esc(n.comment)}">${ICON_CM}Comment</span>`:"")});
  document.querySelectorAll(".targ").forEach(el=>{const t=el.dataset.t||el.dataset.x;const n=N(t);el.classList.toggle("changed",isEdited(n)||hasComment(n))});
  document.querySelectorAll("[data-val]").forEach(el=>{const t=el.dataset.val,n=N(t),orig=TARGETS[t].value;el.innerHTML=isEdited(n)?`<b>${esc(n.value)}</b><span class="was">${esc(orig)}</span>`:esc(orig)});
  document.querySelectorAll("[data-edit]").forEach(b=>{const n=N(b.dataset.edit);if(b.classList.contains("ed-btn"))b.textContent=(isEdited(n)||hasComment(n))?"Change":"Edit";else b.querySelector("span").textContent=hasComment(n)?"Edit comment":"Comment"});
  const gl=document.getElementById("genlist");
  if(gl){const gen=Object.values(notes).filter(n=>n&&String(n.target||"").startsWith("gen:")&&hasComment(n)).sort((a,b)=>String(a.target).localeCompare(String(b.target)));
    gen.forEach(n=>{TARGETS[n.target]={group:"General comment",label:"General comment",kind:"comment",value:null}});
    if(gen.length) gl.innerHTML=gen.map(n=>`<div class="dec-item gen-item"><div><p class="dec-reply"><b>You:</b> ${esc(n.comment)}</p>${n.reply?`<p class="gen-reply"><b>Claude:</b> ${esc(n.reply)}</p>`:`<p class="gen-wait">Waiting for Claude's answer</p>`}</div>`
      +`<span class="st" data-s="${n.reply?"new":"decide"}">${n.reply?"Answered":"Open"}</span><div class="dec-acts"><button class="cm-btn" data-edit="${esc(n.target)}">${ICON_CM}<span>Edit comment</span></button></div></div>`).join("");
    else gl.innerHTML='<div class="empty-dec">No general comments yet. Use <b>Add a general comment</b> for anything that isn\'t about one element.</div>';}
  const ks=Object.keys(notes).filter(k=>notes[k]);const ne=ks.filter(k=>isEdited(notes[k])).length,nc=ks.filter(k=>hasComment(notes[k])).length;
  document.getElementById("cs-ed").innerHTML=ne?`<span class="mk mk-ed">${ICON_ED}${ne} edited</span>`:'<span class="dim">No edits yet</span>';
  document.getElementById("cs-cm").innerHTML=nc?`<span class="mk mk-cm">${ICON_CM}${nc} commented</span>`:"";
}
let drT=null,lastFocus=null;
function openDrawer(t){const tg=TARGETS[t];if(!tg)return;drT=t;lastFocus=document.activeElement;const n=N(t);
  document.getElementById("dr-group").textContent=tg.group;document.getElementById("dr-title").textContent=tg.label;
  document.getElementById("dr-fields").innerHTML=tg.kind==="value"?`<label class="fld"><span>Value <span class="orig">· was ${esc(tg.value)}</span></span><div class="fin"><input type="text" id="dr-value" value="${esc(n&&n.value!==undefined?n.value:tg.value)}"></div></label>`:"";
  document.getElementById("dr-comment").value=n&&n.comment||"";document.getElementById("dr-err").textContent="";document.getElementById("dr-reset").hidden=!n;
  document.querySelectorAll("#drawer input,#drawer textarea").forEach(x=>x.disabled=!canWrite);document.getElementById("dr-save").hidden=!canWrite;
  document.getElementById("drawer").hidden=false;document.getElementById("drawer-bg").hidden=false;
  setTimeout(()=>{const f=document.querySelector("#drawer input[type=text]")||document.getElementById("dr-comment");f.focus()},0)}
function closeDrawer(){document.getElementById("drawer").hidden=true;document.getElementById("drawer-bg").hidden=true;drT=null;lastFocus&&lastFocus.focus&&lastFocus.focus()}
const note=m=>document.getElementById("sync").textContent=m;
document.getElementById("dr-cancel").addEventListener("click",closeDrawer);
document.getElementById("drawer-bg").addEventListener("click",closeDrawer);
document.addEventListener("keydown",e=>{if(e.key==="Escape"&&drT)closeDrawer()});
document.getElementById("dr-save").addEventListener("click",async()=>{
  const t=drT,tg=TARGETS[t],comment=document.getElementById("dr-comment").value.trim();
  const body={target:t,label:tg.label,group:tg.group,kind:tg.kind,comment,updatedAt:new Date().toISOString()};
  if(tg.kind==="value"){body.value=document.getElementById("dr-value").value.trim();body.original=tg.value}
  const prev=N(t);if(prev&&prev.reply)body.reply=prev.reply;
  if(!isEdited(body)&&!comment){if(N(t))return reset();closeDrawer();return}
  notes[key(t)]=body;render();closeDrawer();
  if(!db){note("Not saved: open this page on claude.ai to save");return}
  try{await db.collection("notes").doc(key(t)).set(body)}catch(x){note(x&&x.code==="invalid_argument"?"View only":"Couldn't save. Try again.")}
});
async function reset(){const t=drT;delete notes[key(t)];render();closeDrawer();if(db){try{await db.collection("notes").doc(key(t)).delete()}catch(_){note("Couldn't undo. Try again.")}}}
document.getElementById("dr-reset").addEventListener("click",reset);
document.addEventListener("click",e=>{const g=e.target.closest("[data-gen-add]");if(g){const t="gen:"+Date.now();TARGETS[t]={group:"General comment",label:"Question or note about this page",kind:"comment",value:null};openDrawer(t);return}
  const b=e.target.closest("[data-edit]");if(b){openDrawer(b.dataset.edit);return}
  const th=e.target.closest("[data-th]");if(th){document.querySelectorAll("[data-th]").forEach(x=>x.setAttribute("aria-pressed",x===th));document.getElementById("scope").classList.toggle("dk",th.dataset.th==="dark")}});
render();
(async()=>{
  const timer=setTimeout(()=>note("Can't reach saved comments yet"),10000);
  db=window.claude?await window.claude.use("db"):null;
  if(!db){clearTimeout(timer);note("Open on claude.ai to save");return}
  try{const u=await window.claude.use("user");const w=u&&await u.can("data.write");if(w===false)canWrite=false}catch(_){}
  db.collection("notes").onSnapshot(s=>{notes={};s.docs.forEach(d=>notes[d.id]=d.data());if(!s.metadata.fromCache){clearTimeout(timer);note(canWrite?"Saves automatically":"View only")}render()},()=>{clearTimeout(timer);note("Saved comments unavailable right now")});
  db.collection("decisions").orderBy("order").onSnapshot(s=>{decisions=s.docs.map(d=>Object.assign({},d.data(),{_id:d.id}));render()},()=>{});
})();

/* "Review" button: tells Claude the comments are ready (sends a comment to the watching Claude session). */
(function(){
  const btn=document.getElementById("rv-send"); if(!btn) return;
  let cm=null, sending=false;
  const label=(t,dis)=>{btn.textContent=t;btn.disabled=!!dis};
  const counts=()=>{const ks=Object.keys(notes).filter(k=>notes[k]);return {e:ks.filter(k=>isEdited(notes[k])).length,c:ks.filter(k=>hasComment(notes[k])).length}};
  (async()=>{
    cm=window.claude?await window.claude.use("comments"):null;
    if(!cm){btn.title="Open this page on claude.ai to send it for review";return}
    let st="off"; try{st=await cm.canSendToClaude()}catch(_){}
    if(st==="writers_only"){btn.title="Only editors of this page can send it to Claude";return}
    label("Review",false);
  })();
  btn.addEventListener("click",async()=>{
    if(!cm||sending) return; sending=true; label("Sending…",true);
    try{
      const st=await cm.canSendToClaude();
      if(st!=="available"){throw {code:st==="no_session"?"no_session":"claude_unavailable"}}
      const {e,c}=counts();
      const page=(document.querySelector("h1")||{}).textContent||document.title;
      const g=Object.values(notes).filter(n=>n&&String(n.target||"").startsWith("gen:")&&!n.reply&&hasComment(n)).length;
      const text=`Review requested: ${page}. ${e} edit${e===1?"":"s"} and ${c} comment${c===1?"":"s"} saved on this page${g?` (${g} general question${g===1?"":"s"} to answer)`:""}. Please read them, write the decisions and update the page.`;
      const anchor=await cm.anchorFor(btn);
      await cm.sendToClaude({anchor,text});
      btn.classList.add("sent"); label("Sent to Claude ✓",true);
      setTimeout(()=>{btn.classList.remove("sent");label("Review",false)},20000);
    }catch(x){
      const code=x&&x.code;
      const msg=code==="consent_required"?"Allow commenting to send":code==="forbidden"?"Sending is off here":code==="no_session"?"Claude isn't connected: tell Claude in the chat":code==="rate_limited"?"Just sent, try again in a moment":"Couldn't send: tell Claude in the chat";
      label("Review",false); const s=document.getElementById("sync"); if(s) s.textContent=msg;
    }finally{sending=false}
  });
})();

document.addEventListener("click",e=>{const card=e.target.closest("#declist .dec-item.goto");if(!card||e.target.closest("button,a,input,textarea,select"))return;
  const el=card._goto;if(!el)return;el.scrollIntoView({behavior:"smooth",block:"start"});el.classList.remove("rv-flash","rv-flash-out");void el.offsetWidth;el.classList.add("rv-flash");
  setTimeout(()=>el.classList.add("rv-flash-out"),900);setTimeout(()=>el.classList.remove("rv-flash","rv-flash-out"),2200);});
