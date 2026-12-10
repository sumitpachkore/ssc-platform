/* Protected (DRM) lesson videos: VdoCipher's player in an iframe. Screen recording and sharing show black on phones.
   The voice recording for the chosen language and our subtitles follow the video through VdoCipher's player API. */
Object.assign(U.en,{drmLoad:"Loading the protected video…",drmNet:"The video couldn't load. Check your internet and try again.",drmRetry:"Try again",drmVoice:"Voice",drmTitle:"Lesson video"});
Object.assign(U.mr,{drmLoad:"सुरक्षित व्हिडिओ लोड होत आहे…",drmNet:"व्हिडिओ लोड झाला नाही. इंटरनेट तपासून पुन्हा प्रयत्न करा.",drmRetry:"पुन्हा प्रयत्न करा",drmVoice:"आवाज",drmTitle:"धड्याचा व्हिडिओ"});
/* the student's name and email drift around our own player, so a screen recording shows whose account made it
   (protected videos get the same from VdoCipher) */
function vWm(){const w=$("#vwm");if(!w)return;clearInterval(S.wmT);
 const move=()=>{const p=w.parentElement;if(!document.contains(w))return clearInterval(S.wmT);const W=p.clientWidth-w.offsetWidth,H=p.clientHeight-w.offsetHeight-60;
  w.style.left=Math.max(4,Math.random()*W)+"px";w.style.top=Math.max(4,Math.random()*Math.max(H,10))+"px"};move();S.wmT=setInterval(move,7000)}
const VDO_JS="https://player.vdocipher.com/v2/api.js";let vdoP;
const vdoApi=()=>vdoP||(vdoP=new Promise((r,j)=>{if(window.VdoPlayer)return r();const s=document.createElement("script");s.src=VDO_JS;s.onload=()=>r();s.onerror=()=>{vdoP=null;j(new Error("api"))};document.head.append(s)}));
const isDrm=vid=>!!vid&&(vid.video_url||"").startsWith("vdo:");

function drmHtml(vid,vo,subl,sub){const chip=(on,fn,l,lab)=>`<button class="dchip ${on?"on":""}" aria-pressed="${on}" onclick="${fn}('${l}')">${lab}</button>`;
 return `<div class="player vp vdo" id="vp"><iframe id="vdo" title="${t("drmTitle")}" allow="encrypted-media; fullscreen; autoplay" allowfullscreen referrerpolicy="origin"></iframe>
  ${vid.audio_url?`<audio id="va" preload="auto" src="${esc(vid.audio_url)}"></audio>`:""}<div class="vcap" id="vcap"></div><div class="vload" id="vload"><span class="spin"></span>${t("drmLoad")}</div></div>
  ${vo.length>1||subl.length?`<div class="drow">${vo.length>1?`<span class="dl">${ic("mic")} ${t("drmVoice")}</span>${vo.map(l=>chip(l===vid.lang,"drmVoice",l,LNAME[l])).join("")}`:""}
   ${subl.length?`<span class="dl">${ic("cc")} ${t("subsL")}</span>${["off",...subl].map(l=>chip(l===sub,"drmSubs",l,l==="off"?t("subsOff"):LNAME[l])).join("")}`:""}</div>`:""}`}

async function drmMount(id,vid){const f=$("#vdo");if(!f)return;const L=S.L,lid=+vid.video_url.slice(4);let o;
 try{o=await api(`/lessons/${lid}/play`,{method:"POST"})}catch(x){return drmFail(x.message,id)}
 if(!document.contains(f))return;
 f.onload=()=>$("#vload")?.remove();
 f.src=`https://player.vdocipher.com/v2/?otp=${encodeURIComponent(o.otp)}&playbackInfo=${encodeURIComponent(o.playbackInfo)}&primaryColor=5b3fd9`;
 drmSubs(L.sub,true);
 try{await vdoApi()}catch{return}            // the video still plays; voice, subtitles and progress need the API
 if(!document.contains(f))return;
 const P=VdoPlayer.getInstance(f),v=P.video,get=async k=>{try{return await v[k]}catch{return null}};L.vdo=v;
 const a=()=>$("#va"),sync=async()=>{const x=a(),ct=await get("currentTime");if(x&&ct!=null&&Math.abs(x.currentTime-ct)>.3)x.currentTime=ct};
 v.addEventListener("play",async()=>{tick=Date.now();await sync();a()?.play().catch(()=>{})});
 ["pause","ended","waiting"].forEach(k=>v.addEventListener(k,()=>a()?.pause()));
 v.addEventListener("seeked",sync);
 v.addEventListener("ratechange",async()=>{const r=await get("playbackRate"),x=a();if(r&&x)x.playbackRate=r});
 v.addEventListener("volumechange",async()=>{const x=a();if(!x)return;const vol=await get("volume"),m=await get("muted");if(vol!=null)x.volume=vol;if(m!=null)x.muted=m});
 clearInterval(S.vsT);S.vsT=setInterval(async()=>{const x=a();if(!document.contains(f)){x?.pause();clearInterval(S.vsT);return}if(x&&!(await get("paused")))sync()},2000);
 let last=0;v.addEventListener("timeupdate",async()=>{const ct=await get("currentTime");if(ct==null)return;drmCue(ct);
  if(Date.now()-last>5000){last=Date.now();const d=await get("duration");if(d)api("/progress",{method:"POST",body:{topic_id:id,watched:ct/d,secs:spent(12)}}).catch(()=>{})}});
 v.addEventListener("ended",()=>api("/progress",{method:"POST",body:{topic_id:id,watched:1,secs:spent(12)}}).catch(()=>{}))}
function drmFail(msg,id){const b=$("#vload");if(b)b.innerHTML=`<p>${esc(msg||t("drmNet"))}</p><button class="btn sm" onclick="lesson(${+id})">${t("drmRetry")}</button>`}

/* voice: a different language's recording over the same video, or that language's own video */
async function drmVoice(l){const L=S.L;if(!L||L.vl===l)return;const nv=pickLesson(L.ls,l);if(!nv||nv.lang!==l)return;S.voice=l;const x=$("#va");
 if(nv.video_url!==L.vurl||!x||!nv.audio_url)return lesson(L.id);       // that language has its own video
 const v=L.vdo,val=async(k,d)=>{try{return v?await v[k]:d}catch{return d}};
 x.pause();x.src=nv.audio_url;x.addEventListener("loadedmetadata",async()=>{x.currentTime=await val("currentTime",0);if(!(await val("paused",true)))x.play().catch(()=>{})},{once:true});x.load();
 L.vl=l;document.querySelectorAll(".drow .dchip[onclick^=drmVoice]").forEach(b=>{const on=b.getAttribute("onclick")===`drmVoice('${l}')`;b.classList.toggle("on",on);b.setAttribute("aria-pressed",on)})}
/* subtitles: our .vtt files, drawn over the video */
async function drmSubs(l,quiet){const L=S.L;if(!L)return;L.sub=l;if(!quiet)S.subs=l;L.cues=[];drmCue(-1);
 document.querySelectorAll(".drow .dchip[onclick^=drmSubs]").forEach(b=>{const on=b.getAttribute("onclick")===`drmSubs('${l}')`;b.classList.toggle("on",on);b.setAttribute("aria-pressed",on)});
 const r=l!=="off"&&L.ls.find(x=>x.lang===l&&x.subs_url);if(!r)return;
 try{const txt=await (await fetch(r.subs_url)).text();if(S.L!==L||L.sub!==l)return;L.cues=vttParse(txt)}catch{}}
function vttParse(s){const ts=x=>{const p=x.trim().replace(",",".").split(":").map(Number);return p.length===3?p[0]*3600+p[1]*60+p[2]:p[0]*60+p[1]};
 return s.replace(/\r/g,"").split(/\n\n+/).map(b=>{const ln=b.split("\n"),i=ln.findIndex(x=>x.includes("-->"));if(i<0)return null;const [a,z]=ln[i].split("-->");
  return {a:ts(a),z:ts(z.trim().split(/\s+/)[0]),t:ln.slice(i+1).join("\n").replace(/<[^>]+>/g,"")}}).filter(Boolean)}
function drmCue(ct){const c=$("#vcap");if(!c)return;const q=(S.L?.cues||[]).filter(x=>ct>=x.a&&ct<=x.z);
 c.replaceChildren(...q.map(x=>{const e=document.createElement("span");e.textContent=x.t;return e}))}
