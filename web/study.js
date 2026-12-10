/* ConceptLab study features: board-pattern tests and past papers, flashcards, the exam countdown,
   refer and win, study reminders and lessons saved for offline. Loaded after the main app script and uses
   its helpers (shell, api, t, tf, pick, esc, ic, mascot…). */
Object.assign(P,{dl:"M12 4v11M7 10l5 5 5-5M5 20h14",gift:"M4 11h16v10H4zM3 7h18v4H3zM12 7v14M12 7C10 3 6 3 6 5.5S12 7 12 7zm0 0c2-4 6-4 6-1.5S12 7 12 7",
 cards:"M8 4h10a2 2 0 0 1 2 2v11M4 8h11a1 1 0 0 1 1 1v11H5a1 1 0 0 1-1-1z",clock:"M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM12 7v5l3 3",
 test:"M9 3h6v3H9zM7 4.5H5V21h14V4.5h-2M8.5 12l2 2 4-4M8.5 17h7",copy:"M9 9h11v11H9zM5 15H4V4h11v1"});

Object.assign(U.en,{tests:"Tests",cards:"Flashcards",offline:"Downloads",refer:"Refer & win",
 testsH:"Tests and past papers",testsS:"Practise in the board exam pattern. MCQs are marked for you. For written answers, compare with the model answer and give yourself marks.",
 tChapter:"Chapter tests",tMock:"Full mock papers",tPapers:"Past board papers",allSubj:"All subjects",tNone:"No tests yet. Your teachers are adding them soon.",
 qN:"{n} questions",marksN:"{n} marks",mark1:"1 mark",minN:"{n} min",bestN:"Best {n}%",startT:"Start test",retake:"Take again",viewRes:"Results",paperQ:"Question paper",paperA:"Solutions",
 timeLeft:"Time left",submitT:"Submit test",submitQ:"Submit now? You answered {a} of {b} questions.",answered:"{a} of {b} answered",timeUp:"Time's up! Your answers were submitted.",
 writeAns:"Write your answer",writeHint:"Write your answer as you would in the exam.",yourAns:"Your answer",modelAns:"Model answer",noAns:"Not answered",
 checkH:"Check your written answers",checkS:"Compare each answer with the model answer and give yourself honest marks. Your score and rank appear when you save.",
 giveMarks:"Your marks",saveMarks:"Save marks and see my rank",rankOf:"Rank {a} of {b} in your class",rankMcq:"Rank {a} of {b} in your class on the multiple-choice questions",scoreOf:"{a} / {b} marks",review:"Answer review",backTests:"Back to tests",tAvail:"{n} tests to practise",
 cardsH:"Flashcards",cardsS:"Quick visual revision. Cards you know come back less often, and cards you miss come back soon.",dueN:"{n} cards to revise",revNow:"Revise now",
 cardsHint:"Unlock cards by watching lessons",cardsNone:"No cards to revise right now. Watch a lesson to unlock its flashcards.",cardsDone:"All done for now! 🎉",cardsDoneS:"You got {a} of {b} right. Come back tomorrow for the next round.",
 tapFlip:"Tap the card to see the answer",knew:"I knew it",again:"Still learning",nCards:"{n} cards",
 daysW:"days",daysTo:"{n} days to go",examToday:"Exam day! All the best 🍀",examPlan:"Revise daily with flashcards and take one test a week.",
 referT:"Invite friends, get {r} days free",referS:"When a friend you invited takes a membership, you get {r} days of membership free and they get {f} extra days.",referShort:"Invite friends and get free membership",
 yourCode:"Your invite code",copy:"Copy link",copied:"Link copied",share:"Share",rJoined:"Friends joined",rPaid:"Became members",rDays:"Free days earned",howH:"How it works",
 how1:"Share your link or invite code with classmates.",how2:"Your friend creates an account with it.",how3:"When they take a membership, you both get free days.",
 shareMsg:"I study with ConceptLab: short visual lessons for Std 8 to 10 in English and Marathi. Sign up with my invite code {c} and get {f} extra days with your membership: {u}",
 refCode:"Invite code (optional)",refCodeH:"Got a code from a friend? You get extra days with your first membership.",
 remH:"Notifications on this device",remS:"Get replies to your doubts, your daily study reminder, streak alerts and news from your teachers, even when the app is closed. Nothing is sent between 10 pm and 7 am.",remOn:"Turn on notifications",remOff:"Turn off",remAt:"Daily study reminder at",
 remOnT:"Notifications are on for this device",remDenied:"Notifications are blocked. Allow them for this site in your browser settings, then try again.",
 remIos:"On iPhone, first add ConceptLab to your Home Screen (Share, then Add to Home Screen). Open it from there and turn reminders on.",remNo:"This browser can't show reminders. Try Chrome on Android.",
 offH:"Downloads",offS:"Lessons saved for watching without internet. They play only inside ConceptLab, are locked to your account and can't be copied or opened in any other app.",
 offNone:"No saved lessons yet. Open a lesson and tap “Save offline”.",saveOff:"Save offline",offWhy:"Watch without internet",savingN:"Saving… {n}%",savedOff:"Saved offline",
 offUntil:"Plays offline until {d}",offExpired:"Go online to keep watching this saved lesson.",offDel:"Delete",offDelQ:"Delete this saved lesson from this device?",offLimit:"You can save up to {n} lessons. Delete one in Downloads first.",
 offSpace:"Not enough space on this device.",offFail:"Saving stopped. Check your internet and try again.",offMode:"You're offline. Saved lessons still play.",offNot:"You're offline and this lesson isn't saved on this device.",
 offUsed:"{a} used on this device",offMember:"Lessons from membership chapters play offline while your membership is active. Signing out deletes all saved lessons.",offOpen:"See downloads"});
Object.assign(U.mr,{tests:"चाचण्या",cards:"फ्लॅशकार्ड",offline:"डाउनलोड",refer:"मित्रांना बोलवा",
 testsH:"चाचण्या आणि जुन्या प्रश्नपत्रिका",testsS:"बोर्ड परीक्षेच्या पद्धतीने सराव करा. बहुपर्यायी प्रश्न आपोआप तपासले जातात. लेखी उत्तरे आदर्श उत्तराशी जुळवून स्वतः गुण द्या.",
 tChapter:"प्रकरण चाचण्या",tMock:"पूर्ण सराव प्रश्नपत्रिका",tPapers:"मागील बोर्ड प्रश्नपत्रिका",allSubj:"सर्व विषय",tNone:"अजून चाचण्या नाहीत. शिक्षक लवकरच जोडतील.",
 qN:"{n} प्रश्न",marksN:"{n} गुण",mark1:"1 गुण",minN:"{n} मिनिटे",bestN:"सर्वोत्तम {n}%",startT:"चाचणी सुरू करा",retake:"पुन्हा द्या",viewRes:"निकाल",paperQ:"प्रश्नपत्रिका",paperA:"उत्तरे",
 timeLeft:"उरलेला वेळ",submitT:"चाचणी सबमिट करा",submitQ:"आता सबमिट करायचे? तुम्ही {b} पैकी {a} प्रश्न सोडवले.",answered:"{b} पैकी {a} सोडवले",timeUp:"वेळ संपली! तुमची उत्तरे सबमिट झाली.",
 writeAns:"तुमचे उत्तर लिहा",writeHint:"परीक्षेत लिहिता तसे उत्तर लिहा.",yourAns:"तुमचे उत्तर",modelAns:"आदर्श उत्तर",noAns:"उत्तर दिले नाही",
 checkH:"तुमची लेखी उत्तरे तपासा",checkS:"प्रत्येक उत्तर आदर्श उत्तराशी जुळवा आणि प्रामाणिकपणे गुण द्या. जतन केल्यावर गुण आणि क्रमांक दिसतील.",
 giveMarks:"तुमचे गुण",saveMarks:"गुण जतन करा आणि क्रमांक पहा",rankOf:"वर्गात {b} पैकी {a} वा क्रमांक",rankMcq:"बहुपर्यायी प्रश्नांमध्ये वर्गात {b} पैकी {a} वा क्रमांक",scoreOf:"{b} पैकी {a} गुण",review:"उत्तरांचा आढावा",backTests:"चाचण्यांकडे परत",tAvail:"सरावासाठी {n} चाचण्या",
 cardsH:"फ्लॅशकार्ड",cardsS:"झटपट उजळणी. माहीत असलेली कार्डे उशिरा परत येतात आणि चुकलेली कार्डे लवकर येतात.",dueN:"उजळणीसाठी {n} कार्डे",revNow:"आता उजळणी करा",
 cardsHint:"धडे पाहिल्यावर कार्डे मिळतात",cardsNone:"आत्ता उजळणीसाठी कार्डे नाहीत. धडा पाहिल्यावर त्याची फ्लॅशकार्डे मिळतील.",cardsDone:"आत्तासाठी सर्व झाले! 🎉",cardsDoneS:"{b} पैकी {a} बरोबर. पुढच्या फेरीसाठी उद्या परत या.",
 tapFlip:"उत्तर पाहण्यासाठी कार्डवर टॅप करा",knew:"मला माहीत होते",again:"अजून शिकतोय",nCards:"{n} कार्डे",
 daysW:"दिवस",daysTo:"{n} दिवस बाकी",examToday:"परीक्षेचा दिवस! शुभेच्छा 🍀",examPlan:"दररोज फ्लॅशकार्डने उजळणी करा आणि आठवड्याला एक चाचणी द्या.",
 referT:"मित्रांना बोलवा, {r} दिवस मोफत मिळवा",referS:"तुम्ही बोलावलेल्या मित्राने सदस्यत्व घेतले की तुम्हाला {r} दिवसांचे सदस्यत्व मोफत आणि मित्राला {f} जास्त दिवस मिळतात.",referShort:"मित्रांना बोलवा आणि मोफत सदस्यत्व मिळवा",
 yourCode:"तुमचा आमंत्रण कोड",copy:"लिंक कॉपी करा",copied:"लिंक कॉपी झाली",share:"शेअर करा",rJoined:"सामील झालेले मित्र",rPaid:"सदस्य झाले",rDays:"मिळालेले मोफत दिवस",howH:"हे कसे चालते",
 how1:"तुमची लिंक किंवा आमंत्रण कोड वर्गमित्रांना पाठवा.",how2:"मित्र त्याने खाते उघडतो.",how3:"त्याने सदस्यत्व घेतले की दोघांनाही मोफत दिवस मिळतात.",
 shareMsg:"मी ConceptLab वर अभ्यास करतो: इयत्ता ८ ते १० साठी इंग्रजी आणि मराठीत छोटे दृश्य धडे. माझ्या आमंत्रण कोड {c} ने खाते उघडा आणि सदस्यत्वासोबत {f} जास्त दिवस मिळवा: {u}",
 refCode:"आमंत्रण कोड (ऐच्छिक)",refCodeH:"मित्राकडून कोड मिळाला? पहिल्या सदस्यत्वासोबत जास्त दिवस मिळतील.",
 remH:"या डिव्हाइसवर सूचना",remS:"शंकांची उत्तरे, रोजची अभ्यासाची आठवण, सलग अभ्यासाच्या सूचना आणि शिक्षकांच्या बातम्या, अ‍ॅप बंद असतानाही मिळवा. रात्री १० ते सकाळी ७ या वेळेत काहीही पाठवले जात नाही.",remOn:"सूचना चालू करा",remOff:"बंद करा",remAt:"रोजची अभ्यासाची आठवण या वेळी",
 remOnT:"या डिव्हाइसवर सूचना चालू आहेत",remDenied:"सूचना बंद आहेत. ब्राउझर सेटिंगमध्ये या साइटसाठी परवानगी द्या आणि पुन्हा प्रयत्न करा.",
 remIos:"iPhone वर आधी ConceptLab होम स्क्रीनवर जोडा (Share, नंतर Add to Home Screen). तिथून ॲप उघडा आणि आठवण चालू करा.",remNo:"या ब्राउझरमध्ये आठवण दाखवता येत नाही. Android वर Chrome वापरून पहा.",
 offH:"डाउनलोड",offS:"इंटरनेटशिवाय पाहण्यासाठी जतन केलेले धडे. ते फक्त ConceptLab मध्येच चालतात, तुमच्या खात्याशी जोडलेले असतात आणि कॉपी करता येत नाहीत किंवा दुसऱ्या ॲपमध्ये उघडत नाहीत.",
 offNone:"अजून जतन केलेले धडे नाहीत. धडा उघडा आणि “ऑफलाइन जतन करा” दाबा.",saveOff:"ऑफलाइन जतन करा",offWhy:"इंटरनेटशिवाय पहा",savingN:"जतन होत आहे… {n}%",savedOff:"ऑफलाइन जतन झाले",
 offUntil:"{d} पर्यंत ऑफलाइन चालेल",offExpired:"हा जतन केलेला धडा पाहत राहण्यासाठी ऑनलाइन या.",offDel:"हटवा",offDelQ:"हा जतन केलेला धडा या डिव्हाइसवरून हटवायचा?",offLimit:"तुम्ही जास्तीत जास्त {n} धडे जतन करू शकता. आधी डाउनलोडमधून एक हटवा.",
 offSpace:"या डिव्हाइसवर पुरेशी जागा नाही.",offFail:"जतन थांबले. इंटरनेट तपासा आणि पुन्हा प्रयत्न करा.",offMode:"तुम्ही ऑफलाइन आहात. जतन केलेले धडे चालतील.",offNot:"तुम्ही ऑफलाइन आहात आणि हा धडा या डिव्हाइसवर जतन केलेला नाही.",
 offUsed:"या डिव्हाइसवर {a} वापरले",offMember:"सदस्यत्वाच्या प्रकरणांचे धडे सदस्यत्व चालू असेपर्यंत ऑफलाइन चालतात. साइन आउट केल्यावर सर्व जतन केलेले धडे हटतात.",offOpen:"डाउनलोड पहा"});

// an invite link (…/#/signup/CODE) fills in the code on the sign-up form
{const m=/^#\/signup\/([A-Za-z0-9]{4,12})$/.exec(location.hash);if(m){localStorage.ref=m[1].toUpperCase();history.replaceState(null,"","#/signup")}}

const fmtN=n=>String(Math.round((n||0)*2)/2),mk=n=>n==1?t("mark1"):tf("marksN",{n:fmtN(n)});
const mb=b=>b>=1e9?(b/1e9).toFixed(1)+" GB":Math.max(1,Math.round((b||0)/1e6))+" MB";
const dday=iso=>new Date(iso+"T00:00:00").toLocaleDateString(S.lang==="mr"?"mr-IN":"en-IN",{day:"numeric",month:"short",year:"numeric"});

/* ================= tests and past papers ================= */
async function testsPage(){let L;try{L=await api("/tests")}catch(e){return toast(e.message)}S.TL=L;S.tf=S.tf||"all";drawTests()}
function drawTests(){const L=S.TL,f=String(S.tf),subs=[...new Map([...L.tests,...L.papers].map(x=>[x.subject_id,x])).values()],ok=x=>f==="all"||String(x.subject_id)===f;
 const T=L.tests.filter(ok),ch=T.filter(x=>x.kind==="chapter"),mk=T.filter(x=>x.kind==="mock"),pp=L.papers.filter(ok);
 const sec=(k,items)=>items.length?`<h2 class="sec-h">${t(k)}</h2><div class="tlist">${items.join("")}</div>`:"";
 shell(t("tests"),`<h1 class="h1">${t("testsH")}</h1><p class="meta">${t("testsS")}</p>
 ${subs.length>1?`<div class="fchips" role="group" aria-label="${t("subjects")}">${[["all",t("allSubj")],...subs.map(s=>[String(s.subject_id),pick(s,"subject")])].map(([k,l])=>`<button class="${f===k?"on":""}" aria-pressed="${f===k}" onclick="S.tf='${k}';drawTests()">${esc(l)}</button>`).join("")}</div>`:""}
 ${!T.length&&!pp.length?`<div class="card empty">${mascot("think","om")}<p>${t("tNone")}</p></div>`:""}
 ${sec("tMock",mk.map(testCard))}${sec("tChapter",ch.map(testCard))}${sec("tPapers",pp.map(paperCard))}`,"tests")}
function testCard(x){const me=x.me,lock=`<a class="btn sm sec" href="#/plans">${ic("lock")} ${t("unlock")}</a>`;
 return `<div class="tcard ${x.locked?"lk":""}"><span class="tci" style="--c:${tone(x.subject_id)}">${ic(x.kind==="mock"?"note":"test")}</span><div class="grow"><small>${esc(pick(x,"subject"))}${x.chapter?` · ${t("chapter")} ${x.chapter}`:""}</small><b>${esc(pick(x,"title"))}</b>
 <span class="tmeta">${tf("qN",{n:x.n})} · ${mk(x.marks)} · ${ic("clock")} ${tf("minN",{n:x.minutes})}${me&&me.best!=null?` <span class="chip ok">${tf("bestN",{n:me.best})}</span>`:""}</span></div>
 <div class="tca">${x.locked?lock:`${me&&me.last?`<a class="btn sm sec" href="#/result/${me.last}">${t("viewRes")}</a>`:""}<a class="btn sm" href="#/test/${x.id}">${me&&me.n?t("retake"):t("startT")}</a>`}</div></div>`}
function paperCard(p){return `<div class="tcard ${p.locked?"lk":""}"><span class="tci" style="--c:#ff7a2f">${ic("book")}</span><div class="grow"><small>${esc(pick(p,"subject"))} · ${p.year}</small><b>${esc(pick(p,"title"))}</b></div>
 <div class="tca">${p.locked?`<a class="btn sm sec" href="#/plans">${ic("lock")} ${t("unlock")}</a>`:`${p.solution_url?`<a class="btn sm sec" href="${esc(p.solution_url)}" target="_blank" rel="noopener">${t("paperA")}</a>`:""}<a class="btn sm" href="${esc(p.file_url)}" target="_blank" rel="noopener">${t("paperQ")}</a>`}</div></div>`}

async function testRun(id){let d;try{d=await api(`/tests/${id}/start`,{method:"POST"})}catch(e){toast(e.message);location.hash="#/tests";return}
 S.T={id:+id,aid:d.attempt,test:d.test,ans:d.test.questions.map((q,i)=>d.answers[i]??null),end:d.deadline+(Date.now()/1000-d.now),dirty:false};drawTest()}
function drawTest(){const T=S.T,qs=T.test.questions,L=o=>o&&(o[S.lang]||o.en)||"";let sec=null;
 shell(pick(T.test,"title"),`<div class="ex trun"><div class="ttop"><a class="cbtn" href="#/tests" aria-label="${t("close")}">${ic("x")}</a><div class="grow"><b>${esc(pick(T.test,"title"))}</b><small id="tans"></small></div><span class="tclock" id="tclk" role="timer" aria-label="${t("timeLeft")}">--:--</span></div>
 ${qs.map((q,i)=>{const h=q.section&&q.section!==sec?(sec=q.section,`<h2 class="tsec">${esc(q.section)}</h2>`):"",o=q.options&&(q.options[S.lang]||q.options.en);
  return h+`<div class="card tq" id="tq${i}"><div class="tqh"><span class="qpill">${i+1}</span><span class="grow"></span><span class="chip">${mk(q.marks)}</span></div><p class="tqt" id="tqt${i}">${esc(L(q.q))}</p>
  ${q.type==="mcq"?`<div role="radiogroup" aria-labelledby="tqt${i}">${o.map((x,k)=>`<button class="opt ${T.ans[i]===k?"sel":""}" role="radio" aria-checked="${T.ans[i]===k}" onclick="tPick(${i},${k})"><span class="ltr" aria-hidden="true">${"ABCD"[k]}</span><span class="grow">${esc(x)}</span></button>`).join("")}</div>`
  :`<textarea class="twr" rows="6" maxlength="4000" placeholder="${t("writeHint")}" aria-labelledby="tqt${i}" oninput="tWrite(${i},this.value)">${esc(T.ans[i]||"")}</textarea>`}</div>`}).join("")}
 <button class="btn big wide" id="tsub" onclick="tSubmit()">${t("submitT")} ${ic("arrow")}</button></div>`,"tests",null,true);
 tCount();tTick()}
function tTick(){clearInterval(S.tT);const here=location.hash;
 const f=()=>{const T=S.T;if(!T||location.hash!==here){clearInterval(S.tT);tSave();return}const s=Math.max(0,Math.round(T.end-Date.now()/1000)),e=$("#tclk");
  if(e){e.textContent=`${Math.floor(s/60)}:${String(s%60).padStart(2,"0")}`;e.classList.toggle("low",s<=300)}if(!s){clearInterval(S.tT);tSubmit(true)}else if(Date.now()-(T.saved||0)>20000)tSave()};
 f();S.tT=setInterval(f,1000)}
function tSave(){const T=S.T;if(!T||!T.dirty||T.busy)return;T.dirty=false;T.saved=Date.now();api(`/attempts/${T.aid}/submit`,{method:"POST",body:{answers:T.ans,final:false}}).catch(()=>{T.dirty=true})}
function tPick(i,k){const T=S.T;T.ans[i]=T.ans[i]===k?null:k;document.querySelectorAll(`#tq${i} .opt`).forEach((b,j)=>{const on=T.ans[i]===j;b.classList.toggle("sel",on);b.setAttribute("aria-checked",on)});T.dirty=true;tCount()}
function tWrite(i,v){S.T.ans[i]=v.trim()?v:null;S.T.dirty=true;tCount()}
function tCount(){const T=S.T,e=$("#tans");if(e)e.textContent=tf("answered",{a:T.ans.filter(x=>x!=null).length,b:T.ans.length})}
async function tSubmit(auto){const T=S.T;if(!T||T.busy)return;
 if(!auto&&!confirm(tf("submitQ",{a:T.ans.filter(x=>x!=null).length,b:T.ans.length})))return;
 T.busy=true;clearInterval(S.tT);const b=$("#tsub");if(b)b.disabled=true;
 try{const r=await api(`/attempts/${T.aid}/submit`,{method:"POST",body:{answers:T.ans}});S.T=null;if(auto)toast(t("timeUp"));S.R=r;location.hash="#/result/"+r.id}
 catch(e){T.busy=false;if(b)b.disabled=false;toast(e.message);if(!auto)tTick()}}

async function testResult(aid){let r=S.R&&S.R.id==aid?S.R:null;S.R=null;if(!r)try{r=await api("/attempts/"+aid)}catch(e){toast(e.message);location.hash="#/tests";return}S.RR=r;drawResult()}
function drawResult(){const r=S.RR,rev=r.status==="review",pc=Math.round(100*r.score/(r.max||1));
 const head=rev?`<div class="card rhead"><div><h1 class="h1">${t("checkH")}</h1><p class="meta" style="margin:0">${t("checkS")}</p></div></div>`
 :`<div class="card rhead">${mascot(pc>=70?"cheer":"wave","rm")}<div><h1 class="h1">${tf("scoreOf",{a:fmtN(r.score),b:fmtN(r.max)})}</h1><p class="meta" style="margin:0"><b>${pc}%</b>${r.rank?` · ${tf(r.rank.mcq?"rankMcq":"rankOf",{a:r.rank.rank,b:r.rank.of})}`:""}</p></div></div>`;
 shell(t("viewRes"),`<div class="ltop">${back("#/tests",t("backTests"))}<div class="ttl"><b>${esc(pick(r,"title"))}</b><small>${t("viewRes")}</small></div></div>${head}
 <h2 class="sec-h">${t("review")}</h2>${r.items.map((q,i)=>resItem(q,i,rev)).join("")}
 ${rev?`<button class="btn big wide" id="msave" onclick="saveMarks()">${t("saveMarks")}</button>`:`<div class="rbtns2"><a class="btn big" href="#/test/${r.test_id}">${t("retake")}</a><a class="btn sec big" href="#/tests">${t("backTests")}</a></div>`}`,"tests");
 if(!rev&&pc>=90)confetti()}
function resItem(q,i,rev){const L=o=>o&&(o[S.lang]||o.en)||"",steps=[];for(let v=0;v<=q.marks;v+=.5)steps.push(v);let body;
 if(q.type==="mcq"){const o=q.options[S.lang]||q.options.en;
  body=`${o.map((x,k)=>`<div class="opt ${k===q.answer?"ok":k===q.given?"bad":""}"><span class="ltr" aria-hidden="true">${"ABCD"[k]}</span><span class="grow">${esc(x)}</span>${k===q.answer?ic("check"):k===q.given?ic("x"):""}</div>`).join("")}${q.given==null?`<p class="note">${t("noAns")}</p>`:""}${L(q.model)?`<p class="tmodel">${esc(L(q.model))}</p>`:""}`}
 else body=`<div class="tans"><small>${t("yourAns")}</small><p>${q.given?esc(q.given):`<i>${t("noAns")}</i>`}</p></div><div class="tans model"><small>${t("modelAns")}</small><p>${esc(L(q.model))}</p></div>
  ${rev&&q.given?`<label class="tgive">${t("giveMarks")}<select data-i="${i}">${steps.map(v=>`<option value="${v}">${fmtN(v)} / ${fmtN(q.marks)}</option>`).join("")}</select></label>`:""}`;
 const got=q.got==null?`<span class="chip">${mk(q.marks)}</span>`:`<span class="chip ${q.got>=q.marks?"ok":q.got>0?"w":"bad"}">${fmtN(q.got)} / ${fmtN(q.marks)}</span>`;
 return `<div class="card tq"><div class="tqh"><span class="qpill">${i+1}</span>${q.section?`<small class="tsx">${esc(q.section)}</small>`:""}<span class="grow"></span>${got}</div><p class="tqt">${esc(L(q.q))}</p>${body}</div>`}
async function saveMarks(){const m={};document.querySelectorAll(".tgive select").forEach(s=>m[s.dataset.i]=+s.value);$("#msave").disabled=true;
 try{S.RR=await api(`/attempts/${S.RR.id}/marks`,{method:"POST",body:{marks:m}});drawResult()}catch(e){toast(e.message);$("#msave").disabled=false}}

/* ================= flashcards ================= */
async function cardsPage(tid){let items;
 try{if(tid){const d=await api("/cards/topic/"+tid);items=d.cards.map(c=>({topic_id:d.id,title_en:d.title_en,title_mr:d.title_mr,card:c}))}else items=(await api("/cards/due")).items}catch(e){return toast(e.message)}
 S.C={tid,items,i:0,flip:false,ok:0,n:items.length};drawCard()}
function drawCard(){const C=S.C,n=C.items.length,x=C.items[C.i],L=o=>o&&(o[S.lang]||o.en)||"",close=C.tid?"#/lesson/"+C.tid:"#/home";
 if(!n||C.i>=n)return shell(t("cards"),`<div class="ex"><div class="qtop2"><a class="cbtn" href="${close}" aria-label="${t("close")}">${ic("x")}</a><div class="grow"></div></div>
  <div class="card empty fcend">${mascot(n?"trophy":"think","om")}<h1 class="h1">${n?t("cardsDone"):t("cardsH")}</h1><p>${n?tf("cardsDoneS",{a:C.ok,b:C.n}):t("cardsNone")}</p><a class="btn" href="${n?close:"#/subjects"}">${n?t("close"):t("subjects")}</a></div></div>`,"cards",null,true);
 shell(t("cards"),`<div class="ex fc"><div class="qtop2"><a class="cbtn" href="${close}" aria-label="${t("close")}">${ic("x")}</a><div class="grow"><div class="qlab"><span>${tf("slideN",{a:C.i+1,b:n})}</span><span>${esc(pick(x,"title"))}</span></div>
 <div class="qprog" role="progressbar" aria-valuemin="0" aria-valuemax="${n}" aria-valuenow="${C.i}" aria-label="${tf("slideN",{a:C.i+1,b:n})}"><i style="width:${C.i/n*100}%"></i></div></div></div>
 <button class="fcard ${C.flip?"flip":""}" id="fcard" onclick="fcFlip()" aria-label="${t("tapFlip")}"><span class="fin"><span class="ff" aria-hidden="${C.flip}"><small>${t("tapFlip")}</small><b>${esc(L(x.card.f))}</b></span><span class="fb" aria-hidden="${!C.flip}" aria-live="polite"><small>${esc(L(x.card.f))}</small><b>${esc(L(x.card.b))}</b></span></span></button>
 <div class="fcbtns" id="fcb" ${C.flip?"":"hidden"}><button class="btn sec big" onclick="fcAns(false)">${t("again")}</button><button class="btn big" onclick="fcAns(true)">${t("knew")}</button></div></div>`,"cards",null,true)}
function fcFlip(){const C=S.C;C.flip=!C.flip;$("#fcard").classList.toggle("flip",C.flip);$("#fcb").hidden=!C.flip;
 document.querySelectorAll("#fcard .ff,#fcard .fb").forEach((e,i)=>e.setAttribute("aria-hidden",String(i?!C.flip:C.flip)));if(C.flip)$("#fcb .btn:last-child").focus({preventScroll:true})}
function fcAns(ok){const C=S.C,x=C.items[C.i];api("/cards/review",{method:"POST",body:{topic_id:x.topic_id,card:x.card.id,ok}}).catch(()=>{});
 if(ok){if(!x.again)C.ok++}else if(!x.again)C.items.push({...x,again:true});C.i++;C.flip=false;drawCard()}
addEventListener("keydown",e=>{if(!location.hash.startsWith("#/cards")||!S.C||!$("#fcard")||e.target.closest("input,textarea,select"))return;
 if(e.key===" "||e.key==="Enter"){if(e.target.id!=="fcard"&&e.target.tagName==="BUTTON")return;e.preventDefault();fcFlip()}
 else if(S.C.flip&&(e.key==="1"||e.key==="ArrowLeft"))fcAns(false);else if(S.C.flip&&(e.key==="2"||e.key==="ArrowRight"))fcAns(true)});

/* ================= home: exam countdown, flashcards, tests ================= */
const _home=home;home=function(){_home();homeX()};
async function homeX(){const h=$(".hh");if(!h)return;h.insertAdjacentHTML("afterend",`<div class="hx" id="hx">${S.off?offBanner():S.sum?hxHtml(S.sum):""}</div>`);if(S.off)return;
 try{S.sum=await api("/study/summary");const e=$("#hx");if(e)e.innerHTML=hxHtml(S.sum)}catch{}}
const offBanner=()=>`<a class="hxc" href="#/offline" style="--c:#2f80ed">${ic("dl")}<span class="grow"><b>${t("offMode")}</b><small>${t("offOpen")}</small></span>${ic("arrow")}</a>`;
function hxHtml(s){const ex=s.exam,c=s.cards_due+s.cards_new;return [
 ex?`<div class="hxc cd" role="timer"><span class="cdn"><b>${ex.days}</b><small>${t("daysW")}</small></span><span class="grow"><small>${esc(pick(ex,"label"))} · ${dday(ex.date)}</small><b>${ex.days?tf("daysTo",{n:ex.days}):t("examToday")}</b><small>${t("examPlan")}</small></span></div>`:"",
 `<a class="hxc" href="#/cards" style="--c:#7a3ee6">${ic("cards")}<span class="grow"><b>${c?tf("dueN",{n:c}):t("cardsH")}</b><small>${c?t("revNow"):t("cardsHint")}</small></span>${ic("arrow")}</a>`,
 s.tests?`<a class="hxc" href="#/tests" style="--c:#ff7a2f">${ic("test")}<span class="grow"><b>${t("testsH")}</b><small>${tf("tAvail",{n:s.tests})}</small></span>${ic("arrow")}</a>`:""].join("")}

/* ================= refer and win ================= */
async function referPage(){let r;try{r=await api("/refer")}catch(e){return toast(e.message)}
 const link=`${location.origin}/#/signup/${r.code}`,msg=tf("shareMsg",{c:r.code,f:r.friend_days,u:link});S.ref={link,msg};
 shell(t("refer"),`<div class="refhero"><div class="grow"><span class="chip b">🎁 ${t("refer")}</span><h1 class="h1">${tf("referT",{r:r.reward_days})}</h1><p>${tf("referS",{r:r.reward_days,f:r.friend_days})}</p></div>${mascot("trophy","rfm")}</div>
 <div class="card refc"><small>${t("yourCode")}</small><div class="rcode">${esc(r.code)}</div><div class="refb"><button class="btn" onclick="refShare()">${ic("send")} ${t("share")}</button><a class="btn wa" href="https://wa.me/?text=${encodeURIComponent(msg)}" target="_blank" rel="noopener">WhatsApp</a><button class="btn sec" onclick="refCopy()">${ic("copy")} ${t("copy")}</button></div></div>
 <div class="rst"><div style="--c:#2f80ed"><b>${r.joined}</b><span>${t("rJoined")}</span></div><div style="--c:#1f9d62"><b>${r.paid}</b><span>${t("rPaid")}</span></div><div style="--c:#ff7a2f"><b>${r.days}</b><span>${t("rDays")}</span></div></div>
 <h2 class="sec-h">${t("howH")}</h2><ol class="kp">${["how1","how2","how3"].map((k,j)=>`<li style="--c:${tone(j)}"><span aria-hidden="true">${j+1}</span>${t(k)}</li>`).join("")}</ol>`,"refer")}
async function refShare(){if(navigator.share)try{await navigator.share({title:BRAND,text:S.ref.msg});return}catch(e){if(e.name==="AbortError")return}refCopy()}
async function refCopy(){try{await navigator.clipboard.writeText(S.ref.link);toast("✓ "+t("copied"))}catch{prompt(t("copy"),S.ref.link)}}

/* ================= reminders (web push) ================= */
const isIOS=/iphone|ipad|ipod/i.test(navigator.userAgent)||(navigator.platform==="MacIntel"&&navigator.maxTouchPoints>1);
const pushOk=()=>"serviceWorker" in navigator&&"PushManager" in window&&"Notification" in window;
const swReady=()=>Promise.race([navigator.serviceWorker.ready,new Promise((_,j)=>setTimeout(()=>j(new Error(t("remNo"))),8000))]);
const b64u=s=>{const r=atob((s+"=".repeat((4-s.length%4)%4)).replace(/-/g,"+").replace(/_/g,"/"));return Uint8Array.from(r,c=>c.charCodeAt(0))};
async function remState(){if(!pushOk())return isIOS?"ios":"no";if(Notification.permission==="denied")return "denied";
 const sub=await (await swReady()).pushManager.getSubscription();return sub&&Notification.permission==="granted"&&S.user.remind?"on":"off"}
async function remDraw(){const el=$("#remc");if(!el)return;const st=await remState().catch(()=>"no"),h=S.user.remind_hour||19;if(!$("#remc"))return;
 const hrs=[];for(let x=5;x<=22;x++)hrs.push(x);
 el.innerHTML=`<h2 style="font-size:18px;margin:0 0 6px">${t("remH")}</h2><p class="note" style="margin:0 0 12px">${t("remS")}</p>
 ${st==="ios"?`<p class="hint">${t("remIos")}</p>`:st==="no"?`<p class="hint">${t("remNo")}</p>`:`${st==="denied"?`<p class="hint">${t("remDenied")}</p>`:""}
 <label class="remat">${t("remAt")}<select id="remh" onchange="remHour(this.value)">${hrs.map(x=>`<option value="${x}" ${x===h?"selected":""}>${new Date(2000,0,1,x).toLocaleTimeString(S.lang==="mr"?"mr-IN":"en-IN",{hour:"numeric"})}</option>`).join("")}</select></label>
 ${st==="on"?`<p class="remok">${ic("check")} ${t("remOnT")}</p><button class="btn sec" onclick="remOff()">${t("remOff")}</button>`:st==="denied"?"":`<button class="btn" onclick="remOn()">${ic("bell")} ${t("remOn")}</button>`}`}`}
async function remOn(){try{const p=await Notification.requestPermission();if(p!=="granted"){toast(t("remDenied"));return remDraw()}
 const reg=await swReady(),{key}=await api("/push/key"),sub=await reg.pushManager.getSubscription()||await reg.pushManager.subscribe({userVisibleOnly:true,applicationServerKey:b64u(key)}),j=sub.toJSON();
 await api("/push/subscribe",{method:"POST",body:{endpoint:j.endpoint,keys:j.keys}});
 S.user=await api("/me/reminders",{method:"PUT",body:{remind:true,hour:+($("#remh")?.value||S.user.remind_hour||19)}});toast("✓ "+t("remOnT"))}catch(e){toast(e.message||t("remNo"))}remDraw()}
async function remOff(){try{const sub=await (await swReady()).pushManager.getSubscription();if(sub){await api("/push/unsubscribe",{method:"POST",body:{endpoint:sub.endpoint}}).catch(()=>{});await sub.unsubscribe()}
 S.user=await api("/me/reminders",{method:"PUT",body:{remind:false,hour:S.user.remind_hour||19}})}catch(e){toast(e.message)}remDraw()}
async function remHour(h){try{S.user=await api("/me/reminders",{method:"PUT",body:{remind:S.user.remind,hour:+h}});toast("✓ "+t("remAt")+" "+$("#remh").selectedOptions[0].text)}catch(e){toast(e.message)}}
const _profile=profile;profile=function(){_profile();const c=document.querySelector(".pgrid>div");if(!c)return;
 c.insertAdjacentHTML("afterbegin",`<div class="card" id="remc"></div><a class="card refl" href="#/refer">${ic("gift")}<span class="grow"><b>${t("refer")}</b><small>${t("referShort")}</small></span>${ic("arrow")}</a><a class="card refl" href="#/offline" style="--c:#2f80ed">${ic("dl")}<span class="grow"><b>${t("offH")}</b><small>${t("offWhy")}</small></span>${ic("arrow")}</a>`);remDraw()};

/* ================= offline lessons ================= */
const OFF_MAX=20,swOn=()=>!!(navigator.serviceWorker&&navigator.serviceWorker.controller);   // saved copies play through the service worker
// The lesson page asks here: a saved, still-licensed copy plays from the encrypted store (online too, which saves data).
function lessonFail(e){if(!S.off)return toast(e.message);
 shell(t("offline"),`<div class="card empty">${mascot("think","om")}<p>${esc(e.message)}</p><a class="btn" href="#/offline">${ic("dl")} ${t("offOpen")}</a></div>`,"subjects")}
async function topicData(id){let d;
 try{d=await api("/topics/"+id)}catch(e){if(!e.net)throw e;const m=swOn()&&await VAULT.info(id).catch(()=>null);
  if(m&&m.done&&await VAULT.usable(id))return {...m.topic,offline:true};throw new Error(t(m&&m.done?"offExpired":"offNot"))}
 if(!d.locked&&swOn()&&await VAULT.usable(id).catch(()=>false)){const m=await VAULT.info(id);return {...d,lessons:m.topic.lessons,offline:true}}
 return d}
function lessonX(id,d){const vp=$("#vp");if(vp)vp.oncontextmenu=()=>false;const lc=$(".lcards");if(!lc||d.locked)return;
 if(d.n_cards)lc.insertAdjacentHTML("beforeend",`<a class="lc" style="--c:#1f9d62" href="#/cards/${id}">${ic("cards")}<span><b>${t("cardsH")}</b><small>${tf("nCards",{n:d.n_cards})}</small></span></a>`);
 if(d.lessons&&d.lessons.some(l=>l.video_url)&&!d.lessons.some(l=>(l.video_url||"").startsWith("vdo:"))&&swOn()&&"indexedDB" in window&&crypto.subtle){lc.insertAdjacentHTML("beforeend",`<button class="lc" style="--c:#2f80ed" id="offc" onclick="offSave(${id})"></button>`);offBtn(id)}}
async function offBtn(id){const b=$("#offc");if(!b)return;const m=await VAULT.info(id).catch(()=>null),ok=m&&m.done&&await VAULT.usable(id).catch(()=>false);if(!$("#offc"))return;
 if(S.saving===+id)return;
 b.innerHTML=ok?`${ic("check")}<span><b>${t("savedOff")}</b><small>${tf("offUntil",{d:day(m.exp)})}</small></span>`:`${ic("dl")}<span><b>${t("saveOff")}</b><small>${t("offWhy")}</small></span>`;
 b.onclick=ok?()=>{location.hash="#/offline"}:()=>offSave(id)}
async function offSave(id){if(S.saving)return;if(S.off)return toast(t("offMode"));
 const list=await VAULT.list().catch(()=>[]);if(list.length>=OFF_MAX&&!list.some(m=>m.id==id))return toast(tf("offLimit",{n:OFF_MAX}));
 let lic,d;try{[lic,d]=await Promise.all([api("/offline/"+id),api("/topics/"+id)])}catch(e){return toast(e.message)}
 navigator.storage?.persist?.().catch(()=>{});S.saving=+id;
 const lab=()=>$("#offc small"),b=$("#offc");if(b)b.innerHTML=`${ic("dl")}<span><b>${t("saveOff")}</b><small>${tf("savingN",{n:0})}</small></span>`;
 try{await VAULT.setUser(S.user.id);await VAULT.save(lic,d,(a,n)=>{const e=lab();if(e)e.textContent=tf("savingN",{n:Math.min(99,Math.floor(a/n*100))})});toast("✓ "+t("savedOff"))}
 catch(e){toast(e&&e.name==="QuotaExceededError"?t("offSpace"):t("offFail"))}
 S.saving=null;offBtn(id)}
async function offlinePage(){const list=(await VAULT.list().catch(()=>[])).sort((a,b)=>b.saved-a.saved),est=await navigator.storage?.estimate?.().catch(()=>null),now=Date.now()/1000;
 shell(t("offline"),`<h1 class="h1">${t("offH")}</h1><p class="meta">${t("offS")}</p>
 ${list.length?`<div class="card upn">${list.map(m=>{const ok=m.exp>now&&m.uid===S.user.id,f=findTp(m.id);return `<div class="nx"><span class="sico" style="--c:${f?col(f.si):"var(--brand)"}">${ic(ok?"play":"lock")}</span><div class="grow"><b>${esc(pick(m.topic,"title"))}</b><small>${f?esc(pick(f.c,"title"))+" · ":""}${mb(m.bytes)} · ${ok?tf("offUntil",{d:day(m.exp)}):t("offExpired")}</small></div>${ok?`<a class="btn sm" href="#/lesson/${m.id}">${t("watch")}</a>`:""}<button class="btn sm sec" onclick="offDel(${m.id})" aria-label="${t("offDel")}: ${esc(pick(m.topic,"title"))}">${ic("trash")}</button></div>`}).join("")}</div>`
 :`<div class="card empty">${mascot("think","om")}<p>${t("offNone")}</p></div>`}
 <p class="note" style="margin-top:14px">${est&&list.length?tf("offUsed",{a:mb(list.reduce((a,m)=>a+m.bytes,0))})+". ":""}${t("offMember")}</p>`,"offline")}
async function offDel(id){if(!confirm(t("offDelQ")))return;await VAULT.remove(id).catch(()=>{});offlinePage()}
// when online: renew the licences of saved lessons, and delete what the student can no longer open
async function offRenew(){if(typeof VAULT==="undefined"||!S.user)return;try{await VAULT.setUser(S.user.id);const L=await VAULT.list();if(!L.length)return;
 const r=await api("/offline/check",{method:"POST",body:{ids:L.map(m=>+m.id)}});await VAULT.renew(r.ok);for(const id of r.gone)await VAULT.remove(id)}catch{}}
// signing out removes everything this student left on the device: saved lessons (and their key), cached pages, reminders
function studySignOut(){const tok=S.tok;localStorage.removeItem("cache");localStorage.removeItem("me");S.sum=null;
 if(typeof VAULT!=="undefined")VAULT.wipe().catch(()=>{});
 if(tok&&pushOk())navigator.serviceWorker.getRegistration().then(r=>r&&r.pushManager.getSubscription()).then(sub=>{if(!sub)return;
  fetch("/api/push/unsubscribe",{method:"POST",headers:{"Content-Type":"application/json",Authorization:"Bearer "+tok},body:JSON.stringify({endpoint:sub.endpoint})}).catch(()=>{}).finally(()=>sub.unsubscribe())}).catch(()=>{})}

/* ---- notifications: the bell, its unread count and the inbox ---- */
Object.assign(U.en,{notif:"Notifications",notifs:"Notifications",ntToday:"Today",ntYest:"Yesterday",ntEarlier:"Earlier",ntAll:"Mark all as read",ntNew:"New",
 ntNone:"You're all caught up",ntNoneS:"Replies to your doubts, reminders and news from your teachers will show up here.",ntUnread:"Notifications, {n} new"});
Object.assign(U.mr,{notif:"सूचना",notifs:"सूचना",ntToday:"आज",ntYest:"काल",ntEarlier:"आधीच्या",ntAll:"सर्व वाचले म्हणून खूण करा",ntNew:"नवीन",
 ntNone:"सर्व सूचना पाहिल्या",ntNoneS:"तुमच्या शंकांची उत्तरे, आठवणी आणि शिक्षकांच्या बातम्या येथे दिसतील.",ntUnread:"सूचना, {n} नवीन"});
S.unread=0;let ntAt=0;
function noteSet(n){S.unread=n;document.querySelectorAll(".nb").forEach(b=>{b.hidden=!n;b.textContent=n>9?"9+":n});
 document.querySelectorAll(".hbell,.bell").forEach(a=>a.setAttribute("aria-label",n?tf("ntUnread",{n}):t("notif")));
 try{n?navigator.setAppBadge?.(n):navigator.clearAppBadge?.()}catch{}}
async function noteBadge(force){if(!S.user)return;if(!force&&Date.now()-ntAt<30000)return noteSet(S.unread);ntAt=Date.now();
 try{noteSet((await api("/notes/count")).unread)}catch{}}
const _shellN=shell;shell=function(...a){_shellN(...a);noteBadge()};
document.addEventListener("visibilitychange",()=>{if(!document.hidden)noteBadge(true)});
navigator.serviceWorker?.addEventListener("message",e=>{if(e.data?.type==="note"){noteBadge(true);if(location.hash==="#/notes")notesPage()}});
// opened from a phone notification: /?n=<id>#/somewhere marks that one as read
(()=>{const n=+new URLSearchParams(location.search).get("n");if(!n)return;history.replaceState(null,"",location.pathname+location.hash);
 if(localStorage.tok)fetch("/api/notes/read",{method:"POST",headers:{"Content-Type":"application/json",Authorization:"Bearer "+localStorage.tok},body:JSON.stringify({ids:[n]})}).catch(()=>{})})();
const NTK={reply:["chat","#2f80ed"],study:["fire","#f2711c"],content:["spark","#7a3ee6"],news:["bell","#0f9d6b"]};
async function notesPage(){let L;try{L=await api("/notes")}catch(e){return toast(e.message)}
 ntAt=Date.now();S.unread=0;const d0=new Date();d0.setHours(0,0,0,0);const t0=d0/1000,G=[[t("ntToday"),[]],[t("ntYest"),[]],[t("ntEarlier"),[]]];
 L.rows.forEach(n=>G[n.created>=t0?0:n.created>=t0-86400?1:2][1].push(n));
 const row=n=>{const[i,c]=NTK[n.kind]||NTK.news;return `<a class="ntrow ${n.read?"":"new"}" href="${esc(n.url)}" onclick="noteOpen(${n.id})" style="--c:${c}"><span class="sico">${ic(i)}</span><span class="grow"><b>${esc(n.title)}</b>${n.body?`<small>${esc(n.body)}</small>`:""}<time>${rel(n.created)}</time></span>${n.read?"":`<i class="ntdot" role="img" aria-label="${t("ntNew")}"></i>`}</a>`};
 shell(t("notifs"),`<div class="nthead"><h1 class="h1">${t("notifs")}</h1>${L.rows.some(n=>!n.read)?`<button class="btn sec sm" onclick="notesAllRead()">${ic("check")} ${t("ntAll")}</button>`:""}</div>
 ${L.rows.length?G.filter(g=>g[1].length).map(([h,r])=>`<h2 class="sec-h">${h}</h2><div class="ntlist">${r.map(row).join("")}</div>`).join("")
 :`<div class="card empty">${mascot("wave")}<h2 style="font-size:19px;margin:8px 0 4px">${t("ntNone")}</h2><p style="margin:0">${t("ntNoneS")}</p></div>`}
 <div class="card" id="remc" style="margin-top:24px"></div>`,"notes");remDraw()}
function noteOpen(id){api("/notes/read",{method:"POST",body:{ids:[id]}}).catch(()=>{})}
async function notesAllRead(){try{await api("/notes/read",{method:"POST",body:{ids:null}});notesPage()}catch(e){toast(e.message)}}
