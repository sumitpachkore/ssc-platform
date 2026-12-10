/* Forgot password (a link by email) and choosing a new password from that link. Loaded after the main script. */
Object.assign(U.en,{fgLink:"Forgot password?",fgH:"Forgot your password?",fgS:"Enter your account's email. We'll send you a link to choose a new password.",
 fgGo:"Send link",fgSent:"If an account uses {e}, a link is on its way. It works for 60 minutes. Check the spam folder too.",
 fgNoMail:"Ask your teacher or the ConceptLab admin to reset your password.",fgBack:"Back to sign in",
 rsH:"Choose a new password",rsS:"You'll be signed in here, and signed out on every other device.",rsNew:"New password",rsGo:"Save and sign in",
 rsBad:"This link has expired or was already used. Ask for a new one.",legalAgree:"By creating an account you agree to the {t} and the {p}.",
 terms:"Terms",privacy:"Privacy Policy",contact:"Contact"});
Object.assign(U.mr,{fgLink:"पासवर्ड विसरलात?",fgH:"पासवर्ड विसरलात?",fgS:"तुमच्या खात्याचा ईमेल टाका. नवीन पासवर्ड निवडण्यासाठी आम्ही लिंक पाठवू.",
 fgGo:"लिंक पाठवा",fgSent:"{e} वर खाते असेल तर लिंक पाठवली आहे. ती 60 मिनिटे चालेल. स्पॅम फोल्डरही तपासा.",
 fgNoMail:"पासवर्ड रीसेट करण्यासाठी तुमच्या शिक्षकांना किंवा ConceptLab ॲडमिनला सांगा.",fgBack:"साइन इनकडे परत",
 rsH:"नवीन पासवर्ड निवडा",rsS:"तुम्ही इथे साइन इन व्हाल आणि इतर सर्व डिव्हाइसवरून साइन आउट व्हाल.",rsNew:"नवीन पासवर्ड",rsGo:"सेव्ह करून साइन इन करा",
 rsBad:"ही लिंक संपली आहे किंवा आधीच वापरली आहे. नवीन लिंक मागवा.",legalAgree:"खाते तयार करून तुम्ही {t} आणि {p} मान्य करता.",
 terms:"अटी",privacy:"गोपनीयता धोरण",contact:"संपर्क"});
const lgLinks=()=>`<p class="note" style="text-align:center;margin:10px 0 0"><a href="/legal.html#privacy">${t("privacy")}</a> · <a href="/legal.html#terms">${t("terms")}</a> · <a href="/legal.html#contact">${t("contact")}</a></p>`;
const lgAgree=()=>`<p class="note" style="margin:0">${t("legalAgree").replace("{t}",`<a href="/legal.html#terms" target="_blank" rel="noopener">${t("terms")}</a>`).replace("{p}",`<a href="/legal.html#privacy" target="_blank" rel="noopener">${t("privacy")}</a>`)}</p>`;
function acShell(inner){document.body.classList.remove("bare");document.title=BRAND;
 $("#root").innerHTML=`<div class="auth"><header class="hdr"><a class="logo" href="#/signin">${LOGO}</a><div class="r">${langSw()}${themeBtn()}</div></header>
 <div class="ab" style="grid-template-columns:1fr;max-width:480px;margin:0 auto"><div class="card acard">${inner}</div></div></div>`}
function forgotView(){acShell(`<h2>${t("fgH")}</h2><p class="meta">${t("fgS")}</p>
 <form class="form" id="fgf" onsubmit="return doForgot(event)"><label>${t("email")}<input id="fe" type="email" autocomplete="email" required placeholder="you@example.com" value="${esc(S.draft.email||"")}"></label>
 <div class="err" id="er" role="alert"></div><button class="btn wide" id="go">${t("fgGo")}</button></form>
 <p class="note" style="text-align:center;margin:12px 0 0"><a href="#/signin" style="color:var(--brand2);font-weight:600">${t("fgBack")}</a></p>`);$("#fe").focus()}
async function doForgot(e){e.preventDefault();const em=$("#fe").value.trim(),b=$("#go");if(!em)return false;S.draft.email=em;b.disabled=true;$("#er").textContent="";
 try{const r=await api("/auth/forgot",{method:"POST",body:{email:em}});
  $("#fgf").outerHTML=`<div class="cnok" role="status" style="padding:14px;border-radius:12px;background:var(--soft,rgba(91,63,217,.08))">${r.mail?esc(t("fgSent").replace("{e}",em)):t("fgNoMail")}</div>`}
 catch(x){$("#er").textContent=x.message;b.disabled=false}return false}
function resetView(){const k=location.hash.slice(8);if(k){sessionStorage.rtok=k;history.replaceState(null,"",location.pathname+"#/reset")}   // keep the link's secret out of history
 if(!sessionStorage.rtok){location.hash="#/forgot";return}
 acShell(`<h2>${t("rsH")}</h2><p class="meta">${t("rsS")}</p><form class="form" onsubmit="return doReset(event)">${pwField("np",t("rsNew"),"new-password",t("pwHint"))}${pwField("np2",t("pw2"),"new-password")}
 <div class="err" id="er" role="alert"></div><button class="btn wide" id="go">${t("rsGo")}</button></form>`);$("#np").focus()}
async function doReset(e){e.preventDefault();const p=$("#np").value,er=$("#er"),b=$("#go");
 if(!goodPw(p)){er.textContent=t("pwWeak");return false}if(p!==$("#np2").value){er.textContent=t("pwMismatch");return false}
 b.disabled=true;try{const r=await api("/auth/reset",{method:"POST",body:{token:sessionStorage.rtok,password:p}});sessionStorage.removeItem("rtok");await enter(r)}
 catch(x){er.textContent=x.message;b.disabled=false}return false}
