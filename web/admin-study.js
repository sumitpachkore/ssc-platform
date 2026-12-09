/* ConceptLab admin: board-pattern tests, past papers, exam dates and flashcards. Uses the helpers of admin.html. */
Object.assign(P,{test:"M9 3h6v3H9zM7 4.5H5V21h14V4.5h-2M8.5 12l2 2 4-4M8.5 17h7",cards:"M8 4h10a2 2 0 0 1 2 2v11M4 8h11a1 1 0 0 1 1 1v11H5a1 1 0 0 1-1-1z",
 cal:"M4 6h16v14H4zM4 10h16M8 3v5M16 3v5",file:"M6 3h9l4 4v14H6zM14 3v5h5"});
A.pg=sessionStorage.adminGrade||"10";

async function practice(g){if(typeof g==="string"){A.pg=g;sessionStorage.adminGrade=g}const sy=g===undefined?0:scrollY;
 const D=A.pr=await api("/admin/tests?grade="+A.pg),sn=id=>(D.subjects.find(s=>s.id===id)||{}).name_en||"",cn=id=>{for(const s of D.subjects){const c=s.chapters.find(c=>c.id===id);if(c)return `Chapter ${c.number}`}return ""};
 const ex=D.exam;
 shell("practice","Practice",`<span class="eyebrow">Exam practice</span><h1 class="big">Tests, papers and exam date</h1><p class="sub">Board-pattern tests with a timer, past board papers, and the countdown on students' home page. Each class has its own.</p>
 <div class="tabs" role="tablist" aria-label="Class">${GRADES.map(x=>`<button role="tab" aria-selected="${x===D.grade}" class="tab ${x===D.grade?"on":""}" onclick="practice('${x}')"><b>Std ${x}</b></button>`).join("")}</div>
 <form class="card form" style="margin-top:18px" onsubmit="return saveExam(event)"><h2 style="margin:0">${ic("cal")} Exam countdown</h2>
 <p class="sub" style="margin:0;font-size:14px">Std ${D.grade} students see "N days to go" on their home page, and reminders mention it in the last 120 days. Leave the date empty to hide it.</p>
 <div class="two"><label>Exam date<input id="exd" type="date" value="${esc(ex?.date||"")}"></label><label>Name shown to students<input id="exl" maxlength="80" value="${esc(ex?.label_en||"")}" placeholder="${D.grade==="10"?"SSC board exam":"Annual exam"}"></label></div>
 <label>Name in Marathi (optional)<input id="exm" maxlength="80" value="${esc(ex?.label_mr||"")}" placeholder="${D.grade==="10"?"SSC बोर्ड परीक्षा":"वार्षिक परीक्षा"}"></label>
 <div class="err" id="exer"></div><div><button class="btn" id="exgo">Save exam date</button></div></form>
 <div class="tools" style="justify-content:space-between;margin-top:26px"><h2 class="hd" style="margin:0;font-size:22px">Std ${D.grade} tests</h2><button class="btn" onclick="testForm()" ${D.subjects.length?"":"disabled"}>${ic("new")} Add test</button></div>
 ${D.tests.length?`<div class="card" style="padding:8px 0"><div class="tablewrap"><table><thead><tr><th>Test</th><th class="hide-m">Subject</th><th>Questions</th><th class="hide-m">Taken</th><th>Status</th><th></th></tr></thead><tbody>
 ${D.tests.map(x=>`<tr onclick="testForm(${x.id})" tabindex="0" onkeydown="if(event.key==='Enter')testForm(${x.id})"><td><b>${esc(x.title_en)}</b><small style="display:block;color:var(--muted)">${x.chapter_id?cn(x.chapter_id)+" test":"Full mock paper"} · ${x.minutes} min</small><small class="only-m" style="color:var(--muted)">${esc(sn(x.subject_id))}</small></td>
 <td class="hide-m">${esc(sn(x.subject_id))}</td><td class="nw">${x.questions.length} · ${x.questions.reduce((a,q)=>a+q.marks,0)} marks</td><td class="hide-m">${x.done}</td>
 <td class="nw">${x.published?`<span class="chip ok">Published</span>`:`<span class="chip mute">Draft</span>`}${x.free?` <span class="chip">Free</span>`:""}</td><td><button class="btn danger sm" onclick="event.stopPropagation();delTest(${x.id})" aria-label="Delete test">${ic("trash")}</button></td></tr>`).join("")}</tbody></table></div></div>`
 :`<div class="card empty">${D.subjects.length?"No tests yet. Add a chapter test or a full mock paper.":`Add Std ${D.grade} subjects in <a href="#/content" style="color:var(--brand)">Content</a> first.`}</div>`}
 <p class="hint" style="margin-top:10px">Chapter tests follow the chapter's lock: the first chapter of each subject is free, the rest need membership. Mock papers need membership unless you tick "Free for everyone".</p>
 <div class="tools" style="justify-content:space-between;margin-top:26px"><h2 class="hd" style="margin:0;font-size:22px">Past board papers</h2><button class="btn" onclick="paperForm()" ${D.subjects.length?"":"disabled"}>${ic("upload")} Upload paper</button></div>
 ${D.papers.length?`<div class="card" style="padding:8px 0"><div class="tablewrap"><table><thead><tr><th>Paper</th><th class="hide-m">Subject</th><th>Year</th><th>Files</th><th></th></tr></thead><tbody>
 ${D.papers.map(p=>`<tr><td><b>${esc(p.title_en)}</b>${p.free?` <span class="chip">Free</span>`:""}<small class="only-m" style="color:var(--muted)">${esc(sn(p.subject_id))}</small></td><td class="hide-m">${esc(sn(p.subject_id))}</td><td>${p.year}</td>
 <td class="nw"><a href="${esc(p.file_url)}" target="_blank" rel="noopener" style="color:var(--brand)">Paper</a>${p.solution_url?` · <a href="${esc(p.solution_url)}" target="_blank" rel="noopener" style="color:var(--brand)">Solutions</a>`:""}</td>
 <td><button class="btn danger sm" onclick="delPaper(${p.id})" aria-label="Delete paper">${ic("trash")}</button></td></tr>`).join("")}</tbody></table></div></div>`:`<div class="card empty">No past papers yet. Upload a PDF of a past board paper, with its solutions if you have them.</div>`}`);scrollTo(0,sy)}

async function saveExam(e){e.preventDefault();$("#exgo").disabled=true;$("#exer").textContent="";
 try{await api("/admin/exam",{method:"PUT",body:{grade:A.pg,date:$("#exd").value,label_en:$("#exl").value.trim(),label_mr:$("#exm").value.trim()}});toast($("#exd").value?"✓ Exam date saved":"Countdown hidden");await practice(A.pg)}
 catch(x){$("#exer").textContent=x.message;$("#exgo").disabled=false}return false}
async function delTest(id){const x=A.pr.tests.find(t=>t.id===id);if(!confirm(`Delete the test "${x.title_en}"?\n\nStudents' attempts and scores for it are deleted too. This can't be undone.`))return;
 try{await api("/admin/tests/"+id,{method:"DELETE"});toast("Test deleted");practice(A.pg)}catch(x){toast(x.message)}}
async function delPaper(id){if(!confirm("Delete this past paper and its files?"))return;try{await api("/admin/papers/"+id,{method:"DELETE"});toast("Paper deleted");practice(A.pg)}catch(x){toast(x.message)}}

/* the test editor */
const TSAMPLE=`[
  {"type": "mcq", "section": "Q.1 (A) Choose the correct option", "marks": 1,
   "q": {"en": "Which gas is given out in photosynthesis?", "mr": "प्रकाशसंश्लेषणात कोणता वायू बाहेर पडतो?"},
   "options": {"en": ["Oxygen", "Nitrogen", "Carbon dioxide", "Hydrogen"]}, "answer": 0},
  {"type": "written", "section": "Q.2 Answer in short", "marks": 2,
   "q": {"en": "Why does iron rust faster near the sea?"},
   "model": {"en": "Sea air has more moisture and salt.\\nSalt water conducts electricity, which speeds up rusting."}}
]`;
function testForm(id){const D=A.pr,x=id?D.tests.find(t=>t.id===id):null,s0=x?x.subject_id:D.subjects[0].id;
 A.tq=JSON.parse(JSON.stringify(x?x.questions:[]));
 drawer(x?"Edit test":"Add test",`<h2 class="hd" style="margin:0 0 8px;font-size:24px">${x?esc(x.title_en):`New Std ${D.grade} test`}</h2>
 <form class="card form" id="tform" onsubmit="return false">
 <div class="two"><label>Subject<select id="tsu" onchange="tChapters()">${D.subjects.map(s=>`<option value="${s.id}" ${s.id===s0?"selected":""}>${esc(s.name_en)}</option>`).join("")}</select></label>
 <label>Type<select id="tch"></select></label></div>
 <label>Test name in English<input id="tte" maxlength="160" required value="${esc(x?.title_en||"")}" placeholder="e.g. Chapter 3 test, or Mock paper 1"></label>
 <label>Test name in Marathi (optional)<input id="ttm" maxlength="160" value="${esc(x&&x.title_mr!==x.title_en?x.title_mr:"")}"></label>
 <div class="two"><label>Time allowed (minutes)<input id="tmin" type="number" min="5" max="240" value="${x?.minutes||30}"></label><div style="display:grid;gap:8px;align-content:end">
 <label class="switch"><input type="checkbox" id="tfree" ${x?.free?"checked":""}> Free for everyone</label><label class="switch"><input type="checkbox" id="tpub" ${x?.published?"checked":""}> Published (students can see it)</label></div></div></form>
 <h3 style="margin:18px 0 6px">Questions</h3><p class="sub" style="margin:0 0 12px;font-size:14px">MCQs are marked automatically. For written questions students see your model answer after submitting and give themselves marks. Use "Section" for headings like "Q.1 (A)".</p>
 <div id="tqz"></div><button class="btn ghost" style="width:100%;margin-bottom:10px" onclick="tqAdd('mcq')">${ic("new")} Add MCQ</button><button class="btn ghost" style="width:100%;margin-bottom:14px" onclick="tqAdd('written')">${ic("new")} Add written question</button>
 <details class="card" style="margin-bottom:14px"><summary style="cursor:pointer;font-weight:700">Paste many questions at once (JSON)</summary><p class="sub" style="font-size:14px">Paste a list in this format. It replaces the questions above.</p>
 <textarea id="tjson" rows="9" style="width:100%;font:13px ui-monospace,monospace" placeholder='${esc(TSAMPLE)}'></textarea><button class="btn ghost sm" style="margin-top:8px" onclick="tqImport()">Use these questions</button></details>
 <div class="err" id="fer"></div><button class="btn" id="fgo" style="width:100%" onclick="saveTest(${id||0})">${x?"Save test":"Add test"}</button>`);
 tChapters(x?x.chapter_id:null);tqDraw()}
function tChapters(sel){const s=A.pr.subjects.find(s=>s.id===+$("#tsu").value),cur=sel===undefined?+$("#tch").value||null:sel;
 $("#tch").innerHTML=`<option value="">Full mock paper (whole subject)</option>${s.chapters.map(c=>`<option value="${c.id}" ${c.id===cur?"selected":""}>Chapter ${c.number} test · ${esc(c.title_en)}</option>`).join("")}`}
function tqRead(){document.querySelectorAll("#tqz .qcard").forEach((el,i)=>{const v=k=>el.querySelector(`[data-k="${k}"]`)?.value??"",q=A.tq[i];
 q.section=v("sec");q.marks=+v("mk")||1;q.q={en:v("qen"),mr:v("qmr")};q.model={en:v("men"),mr:v("mmr")};
 if(q.type==="mcq"){const r=el.querySelector("input[type=radio]:checked");q.options={en:[0,1,2,3].map(j=>v("oen"+j)),mr:[0,1,2,3].map(j=>v("omr"+j))};q.answer=r?+r.value:-1}})}
function tqDraw(){$("#tqz").innerHTML=A.tq.length?A.tq.map((q,i)=>{const en=q.options?.en||[],mr=q.options?.mr||[],w=q.type==="written";
 return `<div class="card qcard form"><div style="display:flex;justify-content:space-between;align-items:center;gap:8px"><b>Question ${i+1} · ${w?"Written":"MCQ"}</b><span><button class="lnk" onclick="tqMove(${i},-1)" ${i?"":"disabled"} aria-label="Move up">↑</button> <button class="lnk" onclick="tqMove(${i},1)" ${i<A.tq.length-1?"":"disabled"} aria-label="Move down">↓</button> <button class="lnk bad" onclick="tqDel(${i})">Remove</button></span></div>
 <div class="two"><label>Section (optional)<input data-k="sec" maxlength="60" value="${esc(q.section||"")}" placeholder="Q.1 (A)"></label><label>Marks<input data-k="mk" type="number" min="0.5" max="10" step="0.5" value="${q.marks||1}"></label></div>
 <label>Question<textarea data-k="qen" rows="2" placeholder="Question in English">${esc(q.q?.en||"")}</textarea></label><textarea data-k="qmr" rows="2" placeholder="प्रश्न मराठीत (optional)" aria-label="Question in Marathi">${esc(q.q?.mr||"")}</textarea>
 ${w?`<label>Model answer<textarea data-k="men" rows="4" placeholder="The answer students compare theirs with. Write points on separate lines.">${esc(q.model?.en||"")}</textarea></label><textarea data-k="mmr" rows="3" placeholder="आदर्श उत्तर मराठीत (optional)" aria-label="Model answer in Marathi">${esc(q.model?.mr||"")}</textarea>`
 :`<div class="eyebrow">Options (tick the correct one)</div>${[0,1,2,3].map(j=>`<div class="opt"><input type="radio" name="tans${i}" value="${j}" ${q.answer===j?"checked":""} aria-label="Option ${j+1} is correct"><input data-k="oen${j}" placeholder="Option ${j+1}" value="${esc(en[j]||"")}"><input data-k="omr${j}" placeholder="मराठी (optional)" value="${esc(mr[j]||"")}"></div>`).join("")}
 <label>Explanation shown after the test (optional)<input data-k="men" value="${esc(q.model?.en||"")}"></label><input data-k="mmr" value="${esc(q.model?.mr||"")}" placeholder="स्पष्टीकरण मराठीत (optional)" aria-label="Explanation in Marathi">`}</div>`}).join(""):`<div class="card empty" style="margin-bottom:14px">No questions yet.</div>`}
function tqAdd(type){tqRead();A.tq.push(type==="mcq"?{type,marks:1,q:{},options:{en:["","","",""]},answer:-1}:{type,marks:2,q:{},model:{}});tqDraw();const l=[...document.querySelectorAll("#tqz .qcard")].pop();l.scrollIntoView({behavior:"smooth"});l.querySelector("textarea").focus({preventScroll:true})}
function tqDel(i){tqRead();A.tq.splice(i,1);tqDraw()}
function tqMove(i,d){tqRead();const [q]=A.tq.splice(i,1);A.tq.splice(i+d,0,q);tqDraw()}
function tqImport(){let L;try{L=JSON.parse($("#tjson").value);if(!Array.isArray(L))throw 0}catch{return toast("That isn't a valid list. Check the format.")}
 if(A.tq.length&&!confirm(`Replace the ${A.tq.length} questions with ${L.length} pasted ones?`))return;A.tq=L.map(q=>({type:q.type==="written"?"written":"mcq",...q}));$("#tjson").value="";tqDraw();toast(`${L.length} questions added. Check them, then save.`)}
async function saveTest(id){tqRead();const b={grade:A.pg,subject_id:+$("#tsu").value,chapter_id:+$("#tch").value||null,title_en:$("#tte").value.trim(),title_mr:$("#ttm").value.trim(),
 minutes:+$("#tmin").value||30,free:$("#tfree").checked,published:$("#tpub").checked,questions:A.tq};const g=$("#fgo");g.disabled=true;$("#fer").textContent="";
 try{await api(id?"/admin/tests/"+id:"/admin/tests",{method:id?"PUT":"POST",body:b});closeDrawer();toast(b.published?"✓ Test saved and published":"✓ Test saved as a draft");practice(A.pg)}
 catch(x){$("#fer").textContent=x.message;g.disabled=false}}

function paperForm(){const D=A.pr,y=new Date().getFullYear();
 drawer("Upload past paper",`<h2 class="hd" style="margin:0 0 8px;font-size:24px">Past board paper</h2>
 <form class="card form" onsubmit="return savePaper(event)"><label>Subject<select id="psu">${D.subjects.map(s=>`<option value="${s.id}">${esc(s.name_en)}</option>`).join("")}</select></label>
 <div class="two"><label>Year<input id="pyr" type="number" min="1990" max="2100" value="${y-1}" required></label><label class="switch" style="align-self:end"><input type="checkbox" id="pfree"> Free for everyone</label></div>
 <label>Name in English<input id="pte" maxlength="160" required placeholder="e.g. March ${y-1} board paper"></label><label>Name in Marathi (optional)<input id="ptm" maxlength="160"></label>
 <label>Question paper (.pdf or image)<input id="pf" type="file" accept=".pdf,.png,.jpg,.jpeg,.webp" required></label><label>Solutions (optional)<input id="ps" type="file" accept=".pdf,.png,.jpg,.jpeg,.webp"></label>
 <div class="err" id="fer"></div><button class="btn" id="fgo">${ic("upload")} Upload</button></form>`)}
async function savePaper(e){e.preventDefault();const f=new FormData(),F=id=>$(id).files[0];
 f.append("grade",A.pg);f.append("subject_id",$("#psu").value);f.append("year",$("#pyr").value);f.append("title_en",$("#pte").value.trim());f.append("title_mr",$("#ptm").value.trim());f.append("free",$("#pfree").checked);
 if(F("#pf"))f.append("file",F("#pf"));if(F("#ps"))f.append("solution",F("#ps"));const g=$("#fgo");g.disabled=true;g.textContent="Uploading…";
 try{await api("/admin/papers",{method:"POST",body:f});closeDrawer();toast("✓ Paper uploaded");practice(A.pg)}catch(x){$("#fer").textContent=x.message;g.disabled=false;g.textContent="Upload"}return false}

/* flashcards, per topic (from Content) */
function cardsForm(tid){const {s,c,t}=findCtx("t",tid);A.cards=JSON.parse(JSON.stringify(t.cards||[]));
 drawer("Flashcards",`<h2 class="hd" style="margin:0 0 8px;font-size:24px">Flashcards: ${esc(t.title_en)}</h2>${crumb(s.name_en,`Chapter ${c.number}`,t.title_en)}
 <p class="sub" style="margin:12px 0">Students revise these after watching the lesson: a question or term on the front, the answer on the back. Cards they know come back less often. Keep each card to one idea.</p><div id="cz"></div>
 <button class="btn ghost" style="width:100%;margin-bottom:14px" onclick="cAdd()">${ic("new")} Add card</button><div class="err" id="fer"></div><button class="btn" id="fgo" style="width:100%" onclick="cSave(${tid})">Save cards</button>`);cDraw()}
function cRead(){document.querySelectorAll("#cz .qcard").forEach((el,i)=>{const v=k=>el.querySelector(`[data-k="${k}"]`).value;Object.assign(A.cards[i],{f:{en:v("fen"),mr:v("fmr")},b:{en:v("ben"),mr:v("bmr")}})})}
function cDraw(){$("#cz").innerHTML=A.cards.length?A.cards.map((x,i)=>`<div class="card qcard form"><div style="display:flex;justify-content:space-between;align-items:center"><b>Card ${i+1}</b><button class="lnk bad" onclick="cDel(${i})">Remove</button></div>
 <label>Front<input data-k="fen" maxlength="300" value="${esc(x.f?.en||"")}" placeholder="e.g. What is rust?"></label><input data-k="fmr" maxlength="300" value="${esc(x.f?.mr||"")}" placeholder="मराठीत (optional)" aria-label="Front in Marathi">
 <label>Back<textarea data-k="ben" rows="2" maxlength="800" placeholder="e.g. Iron oxide, formed when iron reacts with oxygen and water.">${esc(x.b?.en||"")}</textarea></label><textarea data-k="bmr" rows="2" maxlength="800" placeholder="मराठीत (optional)" aria-label="Back in Marathi">${esc(x.b?.mr||"")}</textarea></div>`).join("")
 :`<div class="card empty" style="margin-bottom:14px">No cards yet. Add the first one.</div>`}
function cAdd(){cRead();A.cards.push({f:{},b:{}});cDraw();const l=[...document.querySelectorAll("#cz .qcard")].pop();l.scrollIntoView({behavior:"smooth"});l.querySelector("input").focus({preventScroll:true})}
function cDel(i){cRead();A.cards.splice(i,1);cDraw()}
function cSave(tid){cRead();send(null,`/admin/topics/${tid}/cards`,"PUT",{cards:A.cards},"Flashcards saved")}

/* ---- notifications: announcements to students ---- */
Object.assign(P,{bell:"M6 16V11a6 6 0 0 1 12 0v5l2 2H4zM10 20a2 2 0 0 0 4 0"});
const NLINKS=[["#/home","Home"],["#/tests","Tests"],["#/subjects","Subjects"],["#/cards","Flashcards"],["#/community","Community"],["#/progress","Progress"],["#/plans","Plans"],["#/refer","Refer & win"]];
A.ng=A.ng||"";
async function notifyPage(){const I=await api("/admin/announce?grade="+A.ng),aud=g=>g?"Std "+g:"All classes";
 shell("notify","Notifications",`<span class="eyebrow">Notifications</span><h1 class="big">Announcements</h1>
 <p class="sub">Your message goes to each student's notification bell, and to their phone if they turned notifications on (between 7 am and 10 pm). Doubt replies, daily study reminders, streak alerts, the Sunday summary, new lessons and tests (5 pm) and the exam countdown are sent automatically.</p>
 <form class="card form" style="margin-top:18px" onsubmit="return sendNote(event)"><h2 style="margin:0">${ic("bell")} New announcement</h2>
 <div class="two"><label>Send to<select id="ng" onchange="A.ng=this.value;notifyPage()"><option value="">All classes</option>${GRADES.map(g=>`<option value="${g}" ${A.ng===g?"selected":""}>Std ${g}</option>`).join("")}</select></label>
 <label>Opens<select id="nu">${NLINKS.map(([u,l])=>`<option value="${u}">${l}</option>`).join("")}</select></label></div>
 <label>Title<input id="ntt" maxlength="80" required placeholder="e.g. New mock papers are up" oninput="notePrev()"></label>
 <label>Message (optional)<textarea id="ntb" maxlength="300" rows="3" style="min-height:0;font:inherit;line-height:1.45" placeholder="e.g. Try one this weekend and check your rank." oninput="notePrev()"></textarea></label>
 <div><small style="color:var(--muted);display:block;margin-bottom:6px">Preview on a phone</small><div id="nprev" style="display:flex;gap:12px;align-items:flex-start;max-width:420px;padding:12px 14px;border-radius:16px;background:var(--bg);border:1px solid var(--line)"></div></div>
 <div class="err" id="nter"></div><div><button class="btn" id="ntgo">${ic("bell")} Send to ${I.count} ${I.count===1?"student":"students"}</button></div></form>
 <h2 class="hd" style="margin:26px 0 10px;font-size:22px">Sent</h2>
 ${I.history.length?`<div class="card" style="padding:8px 0"><div class="tablewrap"><table><thead><tr><th>Announcement</th><th>To</th><th class="hide-m">Students</th><th class="hide-m">Sent</th></tr></thead><tbody>
 ${I.history.map(h=>`<tr><td><b>${esc(h.title)}</b>${h.body?`<small style="display:block;color:var(--muted)">${esc(h.body)}</small>`:""}</td><td class="nw">${aud(h.grade)}</td><td class="hide-m">${h.sent}</td><td class="hide-m nw">${when(h.created)}</td></tr>`).join("")}</tbody></table></div></div>`
 :`<p class="sub">Nothing sent yet.</p>`}`);notePrev()}
function notePrev(){const t=$("#ntt")?.value.trim(),b=$("#ntb")?.value.trim(),e=$("#nprev");if(!e)return;
 e.innerHTML=`<img src="/icons/icon-192.png" alt="" width="36" height="36" style="border-radius:8px;flex:none"><div style="min-width:0"><small style="color:var(--muted)">ConceptLab · now</small><b style="display:block">${esc(t||"Your title")}</b>${b?`<span style="display:block;font-size:14px;color:var(--ink2)">${esc(b)}</span>`:""}</div>`}
async function sendNote(e){e.preventDefault();const b={title:$("#ntt").value.trim(),body:$("#ntb").value.trim(),grade:A.ng,url:$("#nu").value};$("#nter").textContent="";
 if(b.title.length<3){$("#nter").textContent="Write a title of at least 3 characters";return false}
 const n=$("#ntgo").textContent.match(/\d+/)?.[0];if(!confirm(`Send "${b.title}" to ${n} students (${A.ng?"Std "+A.ng:"all classes"})?\n\nThis can't be undone.`))return false;
 $("#ntgo").disabled=true;try{const r=await api("/admin/announce",{method:"POST",body:b});toast(`Sent to ${r.sent} students`+(r.quiet?" (phones get it after 7 am)":""));await notifyPage()}
 catch(x){$("#nter").textContent=x.message;$("#ntgo").disabled=false}return false}
