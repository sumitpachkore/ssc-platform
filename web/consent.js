/* Parental consent screen (shown until a parent agrees) and deleting an account. Loaded after the main script. */
Object.assign(U.en,{cnH:"Ask a parent to approve",cnS:"Students are under 18, so the law needs a parent's or guardian's consent before you can use ConceptLab.",
 cnHand:"Hand this phone to your mother, father or guardian. They read this and agree.",cnMail:"Enter your parent's email. They get a link to read this and approve.",
 cnWhatH:"What ConceptLab keeps about {n}",
 cnWhat:"Name, email, school and class; lessons watched, tests and scores; doubts and photos posted in the community; notification settings.",
 cnWhyH:"Why",cnWhy:"Only to teach, show progress and run the class community. No ads, no selling data, no tracking on other sites.",
 cnStopH:"You can stop any time",cnStop:"Deleting the account (Profile → Delete account) erases all of {n}'s data.",
 cnPName:"Parent's full name",cnRel:"Relation",rel_mother:"Mother",rel_father:"Father",rel_guardian:"Guardian",cnPhone:"Parent's mobile number",
 cnPMail:"Parent's email",cnTick:"I am {n}'s parent or guardian, I am 18 or older, and I agree to ConceptLab using {n}'s information as described above.",
 cnAgree:"I agree",cnSend:"Send email to my parent",cnWaitH:"Waiting for your parent",cnWait:"We emailed {e}. Ask your parent to open it and tap Read and approve. Check the spam folder too.",
 cnCheck:"My parent approved: continue",cnNot:"Not approved yet. Ask your parent to open the email.",cnAgain:"Send again or change email",
 cnDone:"Thank you! Your account is ready.",
 delH:"Delete account",delS:"This erases your account, progress, test results, doubts, answers and photos. It can't be undone.",
 delGo:"Delete my account",delPw:"Type your password to confirm",delSure:"Delete this account and all its data for good?",delDone:"Account deleted",delBack:"Keep my account"});
Object.assign(U.mr,{cnH:"पालकांची मान्यता घ्या",cnS:"विद्यार्थी १८ वर्षांखालील आहेत, म्हणून ConceptLab वापरण्यापूर्वी कायद्यानुसार पालक किंवा संरक्षकांची संमती आवश्यक आहे.",
 cnHand:"हा फोन तुमच्या आई, वडील किंवा संरक्षकांकडे द्या. ते ही माहिती वाचून संमती देतील.",cnMail:"पालकांचा ईमेल लिहा. त्यांना ही माहिती वाचून मान्यता देण्यासाठी लिंक मिळेल.",
 cnWhatH:"ConceptLab {n} बद्दल काय ठेवते",
 cnWhat:"नाव, ईमेल, शाळा आणि इयत्ता; पाहिलेले धडे, चाचण्या आणि गुण; समुदायात विचारलेल्या शंका व फोटो; सूचनांची सेटिंग्ज.",
 cnWhyH:"कशासाठी",cnWhy:"फक्त शिकवण्यासाठी, प्रगती दाखवण्यासाठी आणि वर्गाचा समुदाय चालवण्यासाठी. जाहिराती नाहीत, माहिती विकली जात नाही, इतर साइटवर मागोवा नाही.",
 cnStopH:"कधीही थांबवू शकता",cnStop:"खाते हटवल्यास (प्रोफाइल → खाते हटवा) {n} ची सर्व माहिती पुसली जाते.",
 cnPName:"पालकांचे पूर्ण नाव",cnRel:"नाते",rel_mother:"आई",rel_father:"वडील",rel_guardian:"संरक्षक",cnPhone:"पालकांचा मोबाइल नंबर",
 cnPMail:"पालकांचा ईमेल",cnTick:"मी {n} चा पालक किंवा संरक्षक आहे, माझे वय १८ किंवा अधिक आहे, आणि वर दिल्याप्रमाणे ConceptLab ने {n} ची माहिती वापरण्यास मी संमती देतो/देते.",
 cnAgree:"मी संमती देतो/देते",cnSend:"पालकांना ईमेल पाठवा",cnWaitH:"पालकांच्या मान्यतेची वाट",cnWait:"आम्ही {e} वर ईमेल पाठवला आहे. पालकांना तो उघडून 'Read and approve' वर टॅप करायला सांगा. स्पॅम फोल्डरही पहा.",
 cnCheck:"पालकांनी मान्यता दिली: पुढे चला",cnNot:"अजून मान्यता मिळाली नाही. पालकांना ईमेल उघडायला सांगा.",cnAgain:"पुन्हा पाठवा किंवा ईमेल बदला",
 cnDone:"धन्यवाद! तुमचे खाते तयार आहे.",
 delH:"खाते हटवा",delS:"यामुळे तुमचे खाते, प्रगती, चाचण्यांचे निकाल, शंका, उत्तरे आणि फोटो कायमचे पुसले जातात. हे परत आणता येत नाही.",
 delGo:"माझे खाते हटवा",delPw:"खात्रीसाठी तुमचा पासवर्ड लिहा",delSure:"हे खाते आणि त्याची सर्व माहिती कायमची हटवायची?",delDone:"खाते हटवले",delBack:"खाते ठेवा"});

function bareView(inner){clearTimeout(skT);document.title=BRAND;
 $("#root").innerHTML=`<div class="auth"><header class="hdr"><span class="logo">${LOGO}</span><div class="r">${langSw()}${themeBtn()}</div></header><div class="cwrap">${inner}</div></div>`}
const cnNotice=n=>`<div class="cnbox"><b>${tf("cnWhatH",{n:esc(n)})}</b><p>${t("cnWhat")}</p><b>${t("cnWhyH")}</b><p>${t("cnWhy")}</p><b>${t("cnStopH")}</b><p>${tf("cnStop",{n:esc(n)})}</p></div>`;
const cnRel=()=>`<label><span>${t("cnRel")}</span><select id="cr" required><option value="">—</option>${["mother","father","guardian"].map(k=>`<option value="${k}">${t("rel_"+k)}</option>`).join("")}</select></label>`;
const cnFoot=()=>`<p class="note cnfoot"><a href="#/delete">${t("delH")}</a> · <a href="javascript:signOut()">${t("out")}</a></p>`;

async function consentView(again){let st;showLoading();try{st=await api("/consent")}catch(x){return bareView(`<div class="card acard"><p class="err">${esc(x.message)}</p>${cnFoot()}</div>`)}
 if(st.done){S.user=await api("/me");return route()}
 const n=S.user.name;
 if(st.mode==="email"&&st.pending&&!again)return bareView(`<div class="card acard">${mascot("wave","cnm")}<h2>${t("cnWaitH")}</h2>
  <p class="meta">${tf("cnWait",{e:`<b>${esc(st.pending.to)}</b>`})}</p><div class="err" id="cer" role="alert"></div>
  <button class="btn wide" id="cgo" onclick="cnCheck()">${t("cnCheck")}</button><button class="btn sec wide" style="margin-top:10px" onclick="consentView(true)">${t("cnAgain")}</button>${cnFoot()}</div>`);
 const email=st.mode==="email";
 bareView(`<div class="card acard"><h2>${t("cnH")}</h2><p class="meta">${t("cnS")}</p><p><b>${email?t("cnMail"):t("cnHand")}</b></p>${cnNotice(n)}
  <form class="form" onsubmit="return cnSubmit(event,${email})" novalidate><div class="two">
  <label class="full"><span>${t("cnPName")}</span><input id="cn" autocomplete="off" maxlength="80" required></label>${cnRel()}
  ${email?`<label><span>${t("cnPMail")}</span><input id="ce" type="email" inputmode="email" autocomplete="off" required placeholder="parent@example.com"></label>`
   :`<label><span>${t("cnPhone")}</span><input id="cp" type="tel" inputmode="numeric" maxlength="14" autocomplete="off" required placeholder="98XXXXXXXX"></label>`}</div>
  ${email?"":`<label class="cntick"><input type="checkbox" id="ck"><span>${tf("cnTick",{n:esc(n)})}</span></label>`}
  <div class="err" id="cer" role="alert"></div><button class="btn wide" id="cgo">${email?t("cnSend"):t("cnAgree")}</button></form>${cnFoot()}</div>`)}
async function cnSubmit(e,email){e.preventDefault();const er=$("#cer"),b=$("#cgo");er.textContent="";b.disabled=true;
 const base={parent_name:$("#cn").value.trim(),relation:$("#cr").value};
 try{if(email){await api("/consent/email",{method:"POST",body:{...base,email:$("#ce").value.trim()}});consentView()}
  else{S.user=await api("/consent/screen",{method:"POST",body:{...base,phone:$("#cp").value,agree:$("#ck").checked}});localStorage.me=JSON.stringify(S.user);toast("✓ "+t("cnDone"));location.hash="#/home";route()}}
 catch(x){er.textContent=x.message;b.disabled=false}return false}
async function cnCheck(){const b=$("#cgo");b.disabled=true;try{S.user=await api("/me");if(S.user.consent){localStorage.me=JSON.stringify(S.user);toast("✓ "+t("cnDone"));location.hash="#/home";return route()}
 $("#cer").textContent=t("cnNot")}catch(x){$("#cer").textContent=x.message}b.disabled=false}

function deleteView(){bareView(`<div class="card acard"><h2>${t("delH")}</h2><p class="meta">${t("delS")}</p>
 <form class="form" onsubmit="return delAcct(event)"><label>${t("delPw")}<div class="pwrap"><input id="dp" type="password" autocomplete="current-password" required><button type="button" onclick="togglePw('dp',this)">${t("show")}</button></div></label>
 <div class="err" id="der" role="alert"></div><button class="btn wide dng" id="dgo">${t("delGo")}</button>
 <button type="button" class="btn sec wide" onclick="history.length>1?history.back():location.hash='#/profile'">${t("delBack")}</button></form></div>`)}
async function delAcct(e){e.preventDefault();if(!confirm(t("delSure")))return false;const b=$("#dgo");b.disabled=true;
 try{await api("/me/delete",{method:"POST",body:{password:$("#dp").value}});localStorage.removeItem("me");signOut(true);toast(t("delDone"))}
 catch(x){$("#der").textContent=x.message;b.disabled=false}return false}
