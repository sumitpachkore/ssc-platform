/* Forgot password (a link by email) and choosing a new password from that link. Loaded after the main script. */
Object.assign(U.en,{fgLink:"Forgot password?",fgH:"Forgot your password?",fgS:"Enter your account's email. We'll send you a link to choose a new password.",
 fgGo:"Send reset link",fgChk:"Check your email",fgSent:"If an account uses {e}, we've sent it a link to reset the password. The link works for 60 minutes.",
 fgSpam:"Didn't get it? Wait a minute and check your spam or promotions folder.",fgWait:"Resend link in {n}s",fgAgain:"Resend link",fgResent:"Link sent again",
 fgOther:"Use a different email",fgNoMail:"Password reset by email isn't switched on yet. Ask your teacher or the ConceptLab admin.",fgBack:"Back to sign in",
 rsH:"Create a new password",rsS:"Use at least 8 characters with letters and numbers.",rsNew:"New password",rsConfirm:"Confirm new password",rsGo:"Reset password",
 rsDoneH:"Password changed",rsDone:"Your password has been reset. Sign in with your new password.",rsNewLink:"Get a new link",
 rsBad:"This link has expired or was already used. Ask for a new one.",legalAgree:"By creating an account you agree to the {t} and the {p}.",
 terms:"Terms",privacy:"Privacy Policy",contact:"Contact"});
Object.assign(U.mr,{fgLink:"पासवर्ड विसरलात?",fgH:"पासवर्ड विसरलात?",fgS:"तुमच्या खात्याचा ईमेल टाका. नवीन पासवर्ड निवडण्यासाठी आम्ही लिंक पाठवू.",
 fgGo:"रीसेट लिंक पाठवा",fgChk:"तुमचा ईमेल तपासा",fgSent:"{e} वर खाते असेल तर पासवर्ड रीसेट करण्याची लिंक पाठवली आहे. ती 60 मिनिटे चालेल.",
 fgSpam:"ईमेल आला नाही? एक मिनिट थांबा आणि स्पॅम किंवा प्रमोशन्स फोल्डर तपासा.",fgWait:"{n} सेकंदांनी लिंक पुन्हा पाठवा",fgAgain:"लिंक पुन्हा पाठवा",fgResent:"लिंक पुन्हा पाठवली",
 fgOther:"दुसरा ईमेल वापरा",fgNoMail:"ईमेलने पासवर्ड रीसेट अजून सुरू नाही. तुमच्या शिक्षकांना किंवा ConceptLab ॲडमिनला सांगा.",fgBack:"साइन इनकडे परत",
 rsH:"नवीन पासवर्ड तयार करा",rsS:"किमान 8 अक्षरे, अक्षरे आणि अंक दोन्ही वापरा.",rsNew:"नवीन पासवर्ड",rsConfirm:"नवीन पासवर्डची खात्री करा",rsGo:"पासवर्ड रीसेट करा",
 rsDoneH:"पासवर्ड बदलला",rsDone:"तुमचा पासवर्ड रीसेट झाला आहे. नवीन पासवर्डने साइन इन करा.",rsNewLink:"नवीन लिंक मागवा",
 rsBad:"ही लिंक संपली आहे किंवा आधीच वापरली आहे. नवीन लिंक मागवा.",legalAgree:"खाते तयार करून तुम्ही {t} आणि {p} मान्य करता.",
 terms:"अटी",privacy:"गोपनीयता धोरण",contact:"संपर्क"});
const lgLinks=()=>`<p class="note" style="text-align:center;margin:10px 0 0"><a href="/legal.html#privacy">${t("privacy")}</a> · <a href="/legal.html#terms">${t("terms")}</a> · <a href="/legal.html#contact">${t("contact")}</a></p>`;
const lgAgree=()=>`<p class="note" style="margin:0">${t("legalAgree").replace("{t}",`<a href="/legal.html#terms" target="_blank" rel="noopener">${t("terms")}</a>`).replace("{p}",`<a href="/legal.html#privacy" target="_blank" rel="noopener">${t("privacy")}</a>`)}</p>`;
function acShell(inner){document.body.classList.remove("bare");document.title=BRAND;
 $("#root").innerHTML=`<div class="auth"><header class="hdr"><a class="logo" href="#/signin">${LOGO}</a><div class="r">${langSw()}${themeBtn()}</div></header>
 <div class="ab" style="grid-template-columns:1fr;max-width:480px;margin:0 auto"><div class="card acard">${inner}</div></div></div>`}
function forgotView(){acShell(`<div class="fgic">${ic("lock")}</div><h2>${t("fgH")}</h2><p class="meta">${t("fgS")}</p>
 <form class="form" onsubmit="return doForgot(event)"><label>${t("email")}<input id="fe" type="email" autocomplete="email" required placeholder="you@example.com" value="${esc(S.draft.email||"")}"></label>
 <div class="err" id="er" role="alert"></div><button class="btn wide" id="go">${t("fgGo")}</button></form>
 <p class="note" style="text-align:center;margin:12px 0 0"><a href="#/signin" style="color:var(--brand2);font-weight:600">${t("fgBack")}</a></p>`);$("#fe").focus()}
async function sendLink(em){const r=await api("/auth/forgot",{method:"POST",body:{email:em}});return r.mail}
async function doForgot(e){e.preventDefault();const em=$("#fe").value.trim(),b=$("#go");if(!em)return false;S.draft.email=em;b.disabled=true;$("#er").textContent="";
 try{if(await sendLink(em))checkMailView(em);else{$("#er").textContent=t("fgNoMail");b.disabled=false}}
 catch(x){$("#er").textContent=x.message;b.disabled=false}return false}
// "check your email", with a resend button that unlocks after a minute (like other apps)
function checkMailView(em){acShell(`<div class="fgic">${ic("check")}</div><h2>${t("fgChk")}</h2>
 <p class="meta">${t("fgSent").replace("{e}",`<b>${esc(em)}</b>`)}</p>
 <p class="note" style="margin:0">${t("fgSpam")}</p><div class="err" id="er" role="alert"></div>
 <button class="btn sec wide" id="rs" onclick="resend()"></button>
 <p class="note" style="text-align:center;margin:12px 0 0"><a href="#/forgot" onclick="S.draft.email=''" style="color:var(--brand2);font-weight:600">${t("fgOther")}</a> · <a href="#/signin" style="color:var(--brand2);font-weight:600">${t("fgBack")}</a></p>`);
 S.fgMail=em;resendTimer(60)}
function resendTimer(n){clearInterval(S.fgT);const b=$("#rs");const tick=()=>{if(!document.contains(b))return clearInterval(S.fgT);
 b.disabled=n>0;b.textContent=n>0?t("fgWait").replace("{n}",n):t("fgAgain");n--;if(n<0)clearInterval(S.fgT)};tick();S.fgT=setInterval(tick,1000)}
async function resend(){const b=$("#rs");b.disabled=true;$("#er").textContent="";try{await sendLink(S.fgMail);toast(t("fgResent"));resendTimer(60)}
 catch(x){$("#er").textContent=x.message;b.disabled=false}}
function resetView(){const k=location.hash.slice(8);if(k){sessionStorage.rtok=k;history.replaceState(null,"",location.pathname+"#/reset")}   // keep the link's secret out of history
 if(!sessionStorage.rtok){location.hash="#/forgot";return}
 acShell(`<div class="fgic">${ic("key")}</div><h2>${t("rsH")}</h2><p class="meta">${t("rsS")}</p><form class="form" onsubmit="return doReset(event)">${pwField("np",t("rsNew"),"new-password",t("pwHint"))}${pwField("np2",t("rsConfirm"),"new-password")}
 <div class="err" id="er" role="alert"></div><button class="btn wide" id="go">${t("rsGo")}</button></form>`);$("#np").focus()}
async function doReset(e){e.preventDefault();const p=$("#np").value,er=$("#er"),b=$("#go");
 if(!goodPw(p)){er.textContent=t("pwWeak");return false}if(p!==$("#np2").value){er.textContent=t("pwMismatch");return false}
 b.disabled=true;try{const r=await api("/auth/reset",{method:"POST",body:{token:sessionStorage.rtok,password:p}});sessionStorage.removeItem("rtok");
  if(S.user)signOut(true);S.draft={email:r.email};   // every device is signed out; sign in again with the new password
  acShell(`<div class="fgic">${ic("check")}</div><h2>${t("rsDoneH")}</h2><p class="meta">${t("rsDone")}</p><a class="btn wide" href="#/signin">${t("signGo")}</a>`)}
 catch(x){er.textContent=x.message;b.disabled=false;if(/expired|used/i.test(x.message)){sessionStorage.removeItem("rtok");
  er.insertAdjacentHTML("beforeend",` <a href="#/forgot" style="color:var(--brand2);font-weight:600">${t("rsNewLink")}</a>`)}}return false}
(()=>{const st=document.createElement("style");st.textContent=".fgic{width:56px;height:56px;border-radius:16px;display:grid;place-items:center;background:rgba(124,92,255,.15);color:var(--brand2);margin-bottom:12px}.fgic svg{width:28px;height:28px}";document.head.append(st)})();
