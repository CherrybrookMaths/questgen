/* ===================== Worksheets (owner 26 Nov) =====================
   Owner 19 Nov: "isn't it a bit awkward to have a worksheet builder integrated into the exam one? maybe we should split it?" -> "yes" (its own
   top-bar item, greyed until built); worksheet use counts as used before: "they should see that its been used for now yes".
   Owner 26 Nov, agreed behaviour (a clickable mockup was made; its styling does not carry over):
   - "of course follow similar design style of the exam builder"; "it should be manage din a similar way to exams where there's a lsit, same
     for teh settings logic": My worksheets is My exams' list (25_mine.js renderMine('worksheet')); the settings form is Exam setup's.
   - "when choosing the topics, it has to allow for more specific choosing, going to the skill depth such as missing angle in cosine rule.
     Can't just be cosine rule": topic › row (the Bank's rows) › skill; ticking a row takes its skills, ticking a skill targets it.
   - "Used before is also important": Skip questions already in my saved exams and worksheets, on by default (as Exam setup).
   - "This worksheet should follow the rule order, it should only appear in one like before remember? Like can't do bearings without having
     the earlier skills and so forth": a question's home is the LAST skill it needs in the signed-off skill order (QG.skillOrder; earlier
     skills are assumed), so it is in one skill's worksheets only. Basic skills count only when a question needs nothing else.
   - Hand-picking: "a bit too overkill": the button builds the sheet and opens it; Swap / Remove / + Add on the sheet. (Owner 7 Dec, "Add as
     an option": Pick from the bank on the sheet, WS.pk below; Make worksheet is unchanged.)
   - "we should avoid live generation of anything": every question comes from the bank.
   - "1 is the best so far but not sure if ti will work for wider questions, also should be lines and not boxes for working"; "the
     worksheet should really conserve space": A4, no cover, no sections, no time, a one-line header, two columns, ruled lines (about one a
     mark, plus one); a question with three or more parts, a table, or anything wider than a column spans both columns (WS.widen).
   - "Give options to print worksheet (with no answer), worked solutions, and worksheet with answers (this is where they can choose single
     number, worked or both)"; "NO I ALSO MEANT a version where the answers are attched after all the questions, for students to self check,
     just the two pdfs stacked one after anotrher": the exam documents exam / guide / answers / stack, each as HTML, PDF and Word.
   Storage: a worksheet is a document of the page database's `exams` collection with kind 'worksheet' (and its settings in ws), so saving,
   autosave, used-before (EXAS.used, xaSavedIds) and the stored database rules are the exams' own; My exams leaves worksheets out.
   One page-wide name (CODE_HEALTH rule 1). */
const WS={view:(load('ws_view')||'mine'),setupFor:null,open:new Set(),m:null,
  DEF:()=>({skills:[],n:10,level:'mixed',avoid:true,name:'',seed:0,last:null,order:'fit'}),
  // an empty worksheet (EX while on Worksheets; xKind in 20_exam.js)
  blank:()=>({kind:'worksheet',course:QG.course,title:QG.courseData.name,sub:'Worksheet',school:'CMC Education',time:'',timeAuto:false,mpm:1.8,reading:'',items:[],lines:{},figscale:{},ws:WS.DEF()}),
  S(){if(!EX.ws||typeof EX.ws!=='object')EX.ws=WS.DEF();const d=WS.DEF();for(const k in d)if(EX.ws[k]===undefined)EX.ws[k]=d[k];return EX.ws},
  reset(){WS.m=null},
  /* ---------- skills: order, rows, one home per question ---------- */
  // each skill: its place in the order (i), its row (the Bank's row of its first dot point: DOTS sub-levels, SUB_SPLIT), basic
  model(){const M=WS.m;if(M&&M.so===QG.skillOrder&&M.b===B)return M;
    const list=(QG.skillOrder||[]).map(([name,key,dp,basic],i)=>{const d=DM[dp];return {i,name,basic:!!basic,row:d?'sub:'+d.yl+'|'+d.fa+'|'+(d.sub||''):key?QG.topicKeys([key])[0]:null}});
    const rows=new Map();list.forEach(s=>{if(!s.row)return;if(!rows.has(s.row))rows.set(s.row,[]);rows.get(s.row).push(s)});
    return WS.m={so:QG.skillOrder,b:B,list,by:new Map(list.map(s=>[s.name,s])),rows,hc:new Map()}},
  home(q){const M=WS.model();if(M.hc.has(q.id))return M.hc.get(q.id);
    const sk=qSkills(q).map(n=>M.by.get(n)).filter(Boolean),nb=sk.filter(s=>!s.basic),c=nb.length?nb:sk,h=c.length?c.reduce((a,b)=>b.i>a.i?b:a).name:null;
    M.hc.set(q.id,h);return h},
  // the questions a worksheet may use: the exam builder's own (a topic home, not old syllabus, not a duplicate), approved, not reported
  base:()=>{const homes=xaHomes();return B.questions.filter(q=>homes.has(q.id)&&qState(q)==='approved'&&!repHidden(q)&&WS.home(q))},
  // the worksheet's own topics for the skill gates (XG): the rows of its skills
  extra:S=>[...new Set(S.skills.map(n=>WS.model().by.get(n)?.row).filter(Boolean))],
  pool(S){const want=new Set(S.skills),all=WS.base().filter(q=>want.has(WS.home(q))),av=S.avoid?xaSavedIds():null,fresh=av?all.filter(q=>!av.has(q.id)):all;
    const g=XG.learnt(WS.extra(S)),sp=XG.split(fresh,g.L);return {all,used:all.length-fresh.length,keep:sp.keep,out:sp.out,top:sp.top,g}},
  // per skill: questions it holds (all), and what ticking it would bring in (n: its own row counts as learnt), as Exam setup counts subtopics
  counts(S){const M=WS.model(),av=S.avoid?xaSavedIds():null,ex=WS.extra(S),Ls=new Map(),L=r=>{if(!Ls.has(r))Ls.set(r,XG.learnt([...ex,r]).L);return Ls.get(r)},c={};
    WS.base().forEach(q=>{const h=WS.home(q),e=c[h]=c[h]||{all:0,n:0,used:0,gate:0};e.all++;if(av&&av.has(q.id)){e.used++;return}if(XG.ok(q,L(M.by.get(h).row)))e.n++;else e.gate++});return c},
  // level: the exam builder's bands (qDifOK: Easier = band 3 and below, Harder = band 5 and above) first, then the nearest; Mixed = any
  pick(cands,n,S,R,have){const lv=S.level,M=WS.model(),g=new Map();
    const key=q=>{if(lv!=='easier'&&lv!=='harder')return R();const d=qDiff(q);if(!d)return 9+R();
      return qDifOK(q,{band:lv==='easier'?'lo':'hi'})?R()*.5:1+(lv==='easier'?Math.max(0,d.raw-3):Math.max(0,5-d.raw))+R()*.5};
    cands.forEach(q=>{const h=WS.home(q);if(!g.has(h))g.set(h,[]);g.get(h).push([key(q),q])});g.forEach(a=>a.sort((x,y)=>x[0]-y[0]));
    // the chosen skills share the sheet: the next question comes from the skill with the fewest on it so far (earlier skills first)
    const order=[...g.keys()].sort((a,b)=>M.by.get(a).i-M.by.get(b).i),out=[];
    while(out.length<n){let best=null;for(const h of order)if(g.get(h).length&&(best==null||(have.get(h)||0)<(have.get(best)||0)))best=h;
      if(best==null)break;out.push(g.get(best).shift()[1]);have.set(best,(have.get(best)||0)+1)}
    return out},
  // on the sheet: skills in their order, each easiest first (the exam builder's order, EXSEC.ord)
  sort(qs){const M=WS.model(),i=q=>M.by.get(WS.home(q))?.i??1e4;return qs.slice().sort((a,b)=>i(a)-i(b)||EXSEC.ord(a,b))},
  autoName(S){const M=WS.model(),sk=S.skills.map(n=>M.by.get(n)).filter(Boolean);if(!sk.length)return 'Worksheet';if(sk.length===1)return sk[0].name;
    const rows=[...new Set(sk.map(s=>s.row))];if(rows.length===1)return subName(rows[0]);
    const fas=[...new Set(sk.map(s=>XG.fa(s.row)))];return fas.length===1?fas[0]:fas.length===2?fas[0]+' and '+fas[1].charAt(0).toLowerCase()+fas[1].slice(1):'Mixed skills'},
  // owner 26 Nov (mockup): "If the chosen skills hold fewer questions than asked, make a shorter sheet and say so plainly"
  short(L){if(!L||L.n>=L.asked)return '';const n=L.n,s=n===1?'':'s';
    if(!L.used&&!L.gate)return `Only ${n} question${s} exist${n===1?'s':''} for these skills, so the worksheet has ${n} instead of ${L.asked}.`;
    return `Only ${n} question${s} ${n===1?'is':'are'} left for these skills (${[L.used?`${L.used} already in your saved exams and worksheets`:'',L.gate?`${L.gate} need topics not yet learnt`:''].filter(Boolean).join(', ')}), so the worksheet has ${n} instead of ${L.asked}.`},
  generate(){const S=WS.S();if(!S.skills.length)return null;const P=WS.pool(S);S.seed=(Math.random()*2**31)>>>0;
    const qs=WS.pick(P.keep,Math.max(1,+S.n||10),S,xaRng(S.seed),new Map());
    EX.items=WS.sort(qs).map(q=>q.id);EX.sub=S.name||WS.autoName(S);XA_SWAPPED.clear();S.order='fit';WS._fit=null;
    S.last={n:qs.length,asked:+S.n||10,all:P.all.length,used:P.used,gate:P.out.length};xsave();return S.last},
  // + Add a question / + Add 5: more from the chosen skills (same rules), skills with the fewest on the sheet first
  // My order: new ones go at the end; Fit the page places them
  add(k){const S=WS.S(),on=new Set(EX.items),have=new Map();EX.items.forEach(i=>{const q=xq(i),h=q&&WS.home(q);if(h)have.set(h,(have.get(h)||0)+1)});
    const qs=WS.pick(WS.pool(S).keep.filter(q=>!on.has(q.id)&&!XA_SWAPPED.has(q.id)),k,S,xaRng((Math.random()*2**31)>>>0),have);
    if(!qs.length){toast('No more questions for these skills'+(S.avoid?' that are not in your saved exams and worksheets':''));return}
    WS.put(qs);toast(`Added ${qs.length} question${qs.length===1?'':'s'}`)},
  // questions onto the sheet (+ Add, Pick from the bank): at the end in My order; in Fit the page in the skill order, then packed (WS.fit)
  put(qs){const S=WS.S();EX.items=S.order==='mine'?[...EX.items,...qs.map(q=>q.id)]:WS.sort([...EX.items.map(xq).filter(Boolean),...qs]).map(q=>q.id);xsave();exRelayout()},
  // Swap: another question with the same home skill, not on the sheet, not swapped out before, not used before (when skipping)
  swap(id){const q=xq(id),h=q&&WS.home(q);if(!h)return;const S=WS.S(),on=new Set(EX.items);
    const c=WS.pick(WS.pool({...S,skills:[h]}).keep.filter(x=>!on.has(x.id)&&!XA_SWAPPED.has(x.id)),1,S,xaRng((Math.random()*2**31)>>>0),new Map());
    if(!c.length){toast(`No other question for “${h}”`);return}xaSwap(id,c[0].id)},
  remove(id){const i=EX.items.indexOf(id);if(i<0)return;EX.items.splice(i,1);xsave();exRelayout();toast(`Removed Q${i+1}`)},
  async another(){if(!EX.items.length)return;clearTimeout(EXAS.t);if(db&&exmState()!=='saved')await xSaveDb(true);
    const old=EX,S={...JSON.parse(JSON.stringify(WS.S())),avoid:true,last:null},vn=EXAS.vname();
    EX={...WS.blank(),school:old.school,ws:S,sub:vn};const r=WS.generate();
    if(!r||!r.n){EX=old;toast('Not enough unused questions for these skills for another worksheet');return}
    EX.sub=vn;S.name=vn;try{EXC.clear()}catch(_){}xsave();WS.go('mine');xPreview('exam');toast(`Made “${vn}”: ${r.n} questions, none from your saved exams and worksheets`)},
  fresh(stay){clearTimeout(EXAS.t);EX={...WS.blank(),school:EX.school||'CMC Education'};try{EXC.clear()}catch(_){}xsave();if(stay)return;WS.view='setup';WS.setupFor=null;save('ws_view','setup');location.hash='#worksheets';if(view==='worksheets')WS.render();window.scrollTo({top:0})},
  go(v){WS.view=v;WS.setupFor=null;save('ws_view',v);location.hash='#worksheets';if(view==='worksheets')WS.render()},
  /* ---------- the view: My worksheets | the settings form ---------- */
  render(){const box=$('#wsView');if(!box||!B)return;xKind('worksheet');exmSub();XG.load();
    if(!['mine','setup'].includes(WS.view)||WS.view==='setup'&&WS.setupFor==null&&EX.items.length)WS.view='mine';
    if(!box.dataset.built){box.dataset.built=1;box.innerHTML='<div class="exhead"><div class="exttl" id="wsTtl"></div><span class="sp"></span></div><div id="wsSetup"></div><div class="exmine" id="wsMine"></div>'}
    box.dataset.wsview=WS.view;WS.head();if(WS.view==='setup')WS.setup();else renderMine('worksheet')},
  refresh(){if(view!=='worksheets'||!$('#wsView')?.dataset.built)return;EXAS.bar();if(WS.view==='mine')renderMine('worksheet');else{WS.tree();WS.avail()}WS.head()},
  head(){const t=$('#wsTtl');if(t)t.innerHTML=WS.view!=='setup'?'':WS.setupFor!=null?`<b>Settings for “${esc(EXAS.name())}”</b><button type="button" class="linkbtn" data-wsback>Back to the sheet</button>`:'<b>New worksheet</b><button type="button" class="linkbtn" data-wsback>Cancel</button>'},
  setup(){const S=WS.S();
    $('#wsSetup').innerHTML=`<div class="exsetup">
      <section class="extopics"><div class="pagehead"><div class="eyebrow">HSC ${esc(QG.courseData.name)}</div><h2>Set up your worksheet</h2>
</div>
        <div id="wsTopics"></div></section>
      <aside class="exsettings" aria-label="Worksheet settings">
        <div class="exgo"><button type="button" class="exgen" id="wsGo">Make worksheet</button><span class="exgohint" id="wsGoHint" hidden>Choose at least one skill to make a worksheet.</span><div id="wsResult"></div></div>
        <div class="group"><h3>Worksheet</h3>
          <div class="ctl"><div class="lab"><label for="wsName">Worksheet name</label><span class="val">optional</span></div><input type="text" id="wsName" value="${esc(S.name)}"></div>
          <div class="ctl"><div class="lab"><span id="wsNL">Questions</span><span class="val" id="wsNV"></span></div>
            <div class="ws-n" role="group" aria-labelledby="wsNL"><button type="button" class="act" data-wsn="-1" aria-label="One question fewer">−</button><input type="number" id="wsN" min="1" max="60" value="${+S.n||10}" aria-label="Number of questions"><button type="button" class="act" data-wsn="1" aria-label="One more question">+</button>
              <span class="srcseg ws-pre">${[5,10,15,20].map(n=>`<button type="button" data-wsnp="${n}" aria-pressed="${+S.n===n}">${n}</button>`).join('')}</span></div></div>
          <div class="ctl"><div class="lab"><span id="wsLvL">Level</span></div><div class="srcseg" role="group" aria-labelledby="wsLvL">${[['easier','Easier'],['mixed','Mixed'],['harder','Harder']].map(([k,l])=>`<button type="button" data-wslv="${k}" aria-pressed="${S.level===k}">${l}</button>`).join('')}</div>
            <div class="hint">Easier takes band 2–3 questions first, Harder band 5–6 first (the bands of Exams); Mixed takes any.</div></div>
          <label class="exck"><input type="checkbox" id="wsAvoid"${S.avoid?' checked':''}> Skip questions already in my saved exams and worksheets</label>
        </div>
        <div class="group xl-g" id="wsLearnt"></div>
        <div class="group"><h3>What these skills hold</h3><div id="wsAvail"></div></div>
      </aside></div>`;
    WS.tree();WS.avail()},
  // topic tiles (Exam setup's) opening to the rows, each row's skills as pills with their counts
  tree(){const el=$('#wsTopics');if(!el)return;const S=WS.S(),M=WS.model(),tr=xaTree(),C=WS.counts(S),sel=new Set(S.skills);
    const st=sks=>{const on=sks.filter(s=>sel.has(s.name)).length;return on&&on===sks.length?'on':on?'part':''},box=(attr,k,s,lab)=>`<button type="button" class="tbox" ${attr}="${esc(k)}" role="checkbox" aria-checked="${s==='on'?'true':s==='part'?'mixed':'false'}" aria-label="${esc(lab)}">${s==='on'?'✓':''}</button>`;
    const why=c=>[c.gate?`${c.gate} need topics not yet learnt`:'',c.used?`${c.used} in saved exams or worksheets`:''].filter(Boolean).join(' · ');
    const nk=WS.pool(S).keep.length;let h=`<div class="selbar"><span><b>${S.skills.length}</b> skill${S.skills.length===1?'':'s'} chosen · <b>${nk}</b> question${nk===1?'':'s'} to draw from</span><span class="sp"></span><button type="button" class="linkbtn" data-wsnone>Clear all</button></div>
      <p class="ex-cntnote">Each skill counts the approved questions whose last skill it is${S.avoid?', less those in your saved exams and worksheets':''}.</p>`;
    [12,11].forEach(y=>{const fas=[...tr[y]].map(([fa,ks])=>[fa,ks.filter(k=>M.rows.has(k))]).filter(([,ks])=>ks.length);if(!fas.length)return;
      h+=`<section class="strand"><div class="strand-h"><h3>Year ${y}</h3></div><div class="extiles">`;
      fas.forEach(([fa,ks])=>{const key=y+'|'+fa,sks=ks.flatMap(k=>M.rows.get(k)),s=st(sks),open=WS.open.has(key),q=sks.reduce((t,x)=>t+(C[x.name]?.n||0),0),on=sks.filter(x=>sel.has(x.name));
        h+=`<div class="extile ${s==='part'?'ex-part':s}${open?' open':''}"><div class="extile-h">${box('data-wsfa',key,s,'Choose every skill in '+fa)}
          <button type="button" class="extile-t" data-wsexp="${esc(key)}" aria-expanded="${open}"><span class="tt"><b>${esc(fa)}</b><small>${q} question${q===1?'':'s'} · ${on.length?`${on.length} of ${sks.length} skills chosen`:`${sks.length} skill${sks.length===1?'':'s'}`}</small>${on.length&&!open&&s!=='on'?`<small class="expicked">${esc(on.map(x=>x.name).join(', '))}</small>`:''}</span><span class="exchev" aria-hidden="true">▾</span></button></div>
          <div class="ws-rows"${open?'':' hidden'}>${ks.map(k=>{const rs=M.rows.get(k),rq=rs.reduce((t,x)=>t+(C[x.name]?.n||0),0);
            return `<div class="ws-row"><div class="ws-rowh">${box('data-wsrow',k,st(rs),'Choose every skill in '+subName(k))}<span class="ws-rown">${esc(subName(k))}</span><small>${rq}</small></div>
              <div class="pills">${rs.map(x=>{const c=C[x.name]||{all:0,n:0},w=why(c);return `<button type="button" class="pill" data-wssk="${esc(x.name)}" aria-pressed="${sel.has(x.name)}"${c.all?w?` title="${c.n} can be used: ${w}"`:'':' title="No questions have this as their last skill yet"'}><span class="ex-pnm">${esc(x.name)}${w?`<small class="ex-pwhy">${w}</small>`:''}</span><span class="n">${c.n}</span></button>`}).join('')}</div></div>`}).join('')}</div></div>`});
      h+='</div></section>'});
    el.innerHTML=h;const nm=$('#wsName');if(nm)nm.placeholder=S.skills.length?WS.autoName(S):'Named from the skills you pick';
    const lt=$('#wsLearnt');if(lt){const g=XG.learnt(WS.extra(S)),P=WS.pool({...S,avoid:false});lt.innerHTML=XG.html('ws',g,XG.split(P.all,g.L))}},
  avail(){const el=$('#wsAvail');if(!el)return;const S=WS.S(),P=WS.pool(S),n=+S.n||10,b=[0,0,0,0,0,0,0];let un=0;
    P.keep.forEach(q=>{const d=qDiff(q);if(d)b[Math.max(2,Math.min(6,Math.round(d.raw)))]++;else un++});const mx=Math.max(1,...b);
    const w=!S.skills.length?'Choose at least one skill.':P.keep.length<n?WS.short({n:P.keep.length,asked:n,used:P.used,gate:P.out.length}):'';
    el.innerHTML=`<div class="poolline"><b>${P.keep.length}</b> question${P.keep.length===1?'':'s'} for the chosen skills${P.used?` · <b>${P.used}</b> already in saved exams and worksheets`:''}${P.out.length?` · <b>${P.out.length}</b> need topics not yet learnt`:''}</div>
      <table class="avail ws-bands"><thead><tr>${[2,3,4,5,6].map(x=>`<th scope="col" title="Band ${x}">B${x}</th>`).join('')}</tr></thead><tbody><tr>${[2,3,4,5,6].map(x=>`<td class="${b[x]?'':'z'}" style="--a:${Math.round(b[x]/mx*28)}">${b[x]||'–'}</td>`).join('')}</tr></tbody></table>
      <div class="availcap"><span>Questions at each band${un?` (${un} not rated yet)`:''}</span></div>${w?`<div class="warnbox"><p>${esc(w)}</p></div>`:''}`;
    const NV=$('#wsNV');if(NV)NV.textContent=n+' question'+(n===1?'':'s');$$('[data-wsnp]').forEach(x=>x.setAttribute('aria-pressed',String(+x.dataset.wsnp===n)));
    const go=$('#wsGo');if(go){go.disabled=!S.skills.length;go.textContent=WS.setupFor!=null?'Make it again with these settings':'Make worksheet'}const gh=$('#wsGoHint');if(gh)gh.hidden=!!S.skills.length;
    const r=$('#wsResult');if(r){const L=S.last,m=WS.short(L);r.innerHTML=L&&EX.items.length?`<div class="result">Last worksheet: <b>${L.n}</b> question${L.n===1?'':'s'}.${m?` ${esc(m)}`:''}</div>`:''}},
  setSkills(list){const S=WS.S();S.skills=[...new Set(list)];xaSave();WS.tree();WS.avail()},
  /* ---------- the sheet (xPreview, 24_exams.js, draws it; these are the worksheet's own parts) ---------- */
  bar(doc){const D=[['exam','Worksheet'],['guide','Worked solutions'],['answers','With answers',"The worksheet with each question's answer under it, in place of the lines"],['stack','Solutions at the back','The worksheet, then the worked solutions from a new page, in one file: for students to check their own work']];
    return `<div class="xtool"><div class="xseg">${D.map(([k,t,ti])=>`<button data-xdoc="${k}" aria-pressed="${doc===k}"${ti?` title="${esc(ti)}"`:''}>${t}</button>`).join('')}</div>${doc==='answers'?EXSEC.ansSeg():''}
      <span class="xinfo" id="xInfo">Laying out pages…</span><span class="sp"></span><span class="xpvsave" id="xPvSave"></span>
      <span class="xmenu"><button class="act" data-xmenu aria-expanded="false">Worksheet</button><span class="xmenu-pop" hidden><button class="act" id="wsPvSet" title="Change the skills, number of questions or level and make the worksheet again">Settings…</button><button class="act" data-wsadd="1">+ Add a question</button><button class="act" data-wsadd="5">+ Add 5</button><button class="act" data-wspk title="Choose questions yourself from the bank list, by topic, skill, band, type or search">Pick from the bank…</button><span class="ws-ordl">Order of the questions</span>${[['fit','Fit the page','Questions placed to fill both columns and use as few pages as possible'],['mine','My order','Your own order: move questions with ↑ ↓ on the sheet']].map(([k,t,ti])=>`<button class="act" data-wsord="${k}" aria-pressed="${WS.S().order===k}" title="${ti}">${t}</button>`).join('')}</span></span>
      <button class="act" id="wsPvAnother" title="A new worksheet with the same settings and none of the questions in your saved exams and worksheets">Make another like this</button>
      <span class="xmenu"><button class="act ok" data-xmenu aria-expanded="false">Download</button><span class="xmenu-pop" hidden><button class="act" id="xDl" disabled>HTML</button></span></span><button class="act ghost" id="xPvClose">Close</button></div>
      <div class="expvbody"><div class="xpages" id="xPages"></div><aside class="expvside" id="exGSide" aria-label="Questions"></aside></div>`},
  qctl:(q,n)=>`<span class="scr-only ws-qctl"><button type="button" data-wsmv="-1" data-id="${q.id}" title="Move Q${n} up (My order)" aria-label="Move Q${n} up">↑</button><button type="button" data-wsmv="1" data-id="${q.id}" title="Move Q${n} down (My order)" aria-label="Move Q${n} down">↓</button><button type="button" data-wsswap="${q.id}" title="Another question on the same skill">Swap</button><button type="button" data-wsrm="${q.id}" title="Take Q${n} off the worksheet">Remove</button></span>`,
  // one line at the top: the name, N questions · M marks, Name and Date (no cover, sections or time)
  blocks(doc){const qs=EX.items.map(xq).filter(Boolean),m=xMarks(qs),bl=[],t={guide:'Worked solutions',answers:'With answers'}[doc];if(doc==='answers')EXV.fb=0;
    bl.push({wide:true,html:`<div class="ws-head"><b class="ws-ht">${esc(EX.sub)}${t?` <span>· ${t}</span>`:''}</b><span class="ws-hm">${qs.length} question${qs.length===1?'':'s'} · ${m} mark${m===1?'':'s'}</span>${doc==='guide'?'':'<span class="ws-who">Name ________________ Date ____________</span>'}</div>`});
    qs.forEach((q,i)=>bl.push({html:xQ(q,i+1,doc),q}));
    if(doc!=='guide'&&qs.some(needsZ))bl.push({newpage:true,wide:true,html:zTableHTML()});   // owner 17 Nov: the z-score table at the back, as in exams
    bl.forEach(b=>{b.part=doc});return bl},
  // "wide": three or more labelled parts, a table in the question, or anything wider than a column at its own size (a diagram at its
  // print size, a long line of maths) spans both columns. Judged on the measuring copy, before diagrams are capped to their column
  widen(bl,meas){const kids=meas.children;bl.forEach((b,i)=>{if(b.wide||!b.q)return;const el=kids[i],q=b.q,W=el.getBoundingClientRect().width;if(!el||!W)return;
    const parts=q.parts.filter(p=>p.label&&leaf(q,p)).length>=3,tab=[...el.querySelectorAll('.xqb table')].some(t=>!t.closest('.xsol'));
    const fig=[...el.querySelectorAll('img.fig')].some(im=>{const w=parseFloat(im.style.width)||im.getBoundingClientRect().width,s=+(im.closest('[data-figw]')?.style.getPropertyValue('--fs'))||1;return w*s>W+1});
    if(parts||tab||fig||el.scrollWidth>el.clientWidth+2){b.wide=true;el.classList.add('ws-wide')}})},
  // pages of two columns: a run of narrow questions fills a band, left column then right, balanced; a wide one closes the band and spans both
  /* ---------- order: Fit the page (default) or My order ----------
     owner 26 Nov, to "may worksheets reorder questions to save paper?": "yes but option for user to order as well"; to "publish now or after
     the packing fix?": "after the packing fix". Fit the page orders the questions before the sheet is numbered (so every version, with or
     without answers, solutions alone or at the back, has the same numbers): starting from the skill order, it fills both columns of a
     band with the earliest question that fits before anything else (a wide question waits until no narrow one fits beside the band), then
     the next question in order that fits the page, else a new page; three starting orders are tried and the one with the fewest pages
     kept. Measured on the worksheet version, deterministic. My order (the tutor
     moved a question) is kept as it is, saved with the worksheet, until Fit the page is chosen again. */
  split(hs){const tot=hs.reduce((a,x)=>a+x,0);let l=0,best={k:hs.length,h:tot};for(let k=0;k<=hs.length;k++){const h=Math.max(l,tot-l);if(h<best.h)best={k,h};if(k<hs.length)l+=hs[k]}return best},
  order(items,H,h0){const rest=items.slice(),out=[];let used=h0,band=null;out.pages=1;
    const inBand=x=>!x.wide&&(band?used+WS.split([...band.hs,x.h]).h<=H:used+x.h<=H),below=x=>used+(band?band.h:0)+x.h<=H;
    while(rest.length){let p=band?rest.find(inBand):null;   // a band is filled first: a column is never left empty while a later question fits it
      if(!p)p=below(rest[0])?rest[0]:rest.find(below);
      if(!p){if(!used&&!band)p=rest[0];else{used=0;band=null;out.pages++;continue}}   // nothing fits: a new page (one taller than a page goes on its own and is cut)
      if(p.wide){if(band){used+=band.h;band=null}used+=p.h}else if(band){band.hs.push(p.h);band.h=WS.split(band.hs).h}else band={hs:[p.h],h:p.h};
      out.push(p);rest.splice(rest.indexOf(p),1)}
    return out},
  _fit:null,
  async fit(){const S=WS.S();if(S.order==='mine'||EX.items.length<2)return;const base=WS.sort(EX.items.map(xq).filter(Boolean)).map(q=>q.id),sig=JSON.stringify([base,EX.lines,EX.figscale]);
    if(WS._fit===sig)return;const was=EX.items.join();EX.items=base;
    const bl=xBlocks('exam'),{meas,H}=await exMeasure(bl,true),hOf=el=>el.getBoundingClientRect().height+parseFloat(getComputedStyle(el).marginBottom||0);
    const it=bl.map((b,i)=>({id:b.q?.id,wide:!!b.wide,h:hOf(meas.children[i])})),qs=it.filter(x=>x.id);meas.remove();
    // three starting orders (the skill order, tallest first, wide ones first then tallest), each packed the same way: the fewest pages
    // wins, the skill order on a tie
    const h0=it[0].id?0:it[0].h,by=(a,b)=>b.h-a.h,tries=[qs,qs.slice().sort(by),qs.slice().sort((a,b)=>b.wide-a.wide||by(a,b))].map(o=>WS.order(o,H,h0));
    EX.items=tries.reduce((a,b)=>b.pages<a.pages?b:a).map(x=>x.id);WS._fit=sig;if(EX.items.join()!==was)xsave()},
  move(id,d){const i=EX.items.indexOf(id),j=i+d;if(i<0||j<0||j>=EX.items.length)return;const ord=EX.items.slice();[ord[i],ord[j]]=[ord[j],ord[i]];WS.S().order='mine';exOrder(ord,id)},
  setOrder(k){const S=WS.S();if(S.order===k)return;S.order=k;WS._fit=null;xsave();exRelayout();toast(k==='fit'?'Fit the page: questions placed to use as few pages as possible':'My order: move questions with ↑ ↓ beside each one')},
  pack(els,bl,H){const sheets=[];let cur=null,used=0,band=null;
    const hOf=el=>el.getBoundingClientRect().height+parseFloat(getComputedStyle(el).marginBottom||0);
    const start=part=>{cur=[];cur.part=part;sheets.push(cur);used=0;band=null};
    const split=WS.split;
    const close=()=>{if(band){used+=band.h;band=null}};
    els.forEach((el,i)=>{const b=bl[i],h=hOf(el);if(!cur||b.newpage||cur.part!==b.part)start(b.part);
      if(b.wide||b.cover){close();if(used+h>H&&cur.length)start(b.part);cur.push(el);used+=h;return}
      if(band){const hs=[...band.hs,h],s=split(hs);if(used+s.h<=H){band.hs=hs;band.els.push(el);band.k=s.k;band.h=s.h;return}close();start(b.part)}
      if(used+h>H&&cur.length)start(b.part);band={els:[el],hs:[h],k:1,h};cur.push(band)});
    return sheets.map(s=>{const o=s.map(x=>{if(!x.els)return x;const d=document.createElement('div');d.className='ws-band';const c=[0,1].map(()=>{const e=document.createElement('div');e.className='ws-col';d.appendChild(e);return e});
      x.els.forEach((e,j)=>c[j<x.k?0:1].appendChild(e));return d});o.part=s.part;return o})},
  /* ---------- Pick from the bank (owner 7 Dec) ----------
     Asked: "The prototype's core is hand-picking from a filtered bank list (topic/skill/band/type/search, tick or drag onto the sheet). On 26
     Nov you ruled hand-picking for worksheets 'a bit too overkill' ... What do you want?", he chose "Add as an option": Make worksheet stays
     as it is, and the sheet's Worksheet menu gets "Pick from the bank…" (lifts the 26 Nov ruling for this panel only; UI_SPEC "Pick from
     the bank (7 Dec)"). A panel in the grading panel's place (#exGSide) lists the worksheet pool (WS.base) as Bank cards; used-before and
     gated questions are listed and marked, not hidden (the pick is the tutor's); Add at random skips them. Picks go where + Add puts them. */
  pk:{on:false,sel:new Set(),limit:20,n:5,all:[],F:{fa:'',sk:'',band:'all',type:'all',q:'',ans:false,hide:false},
    // a skill's topic: its row's focus area, 'year|focus area' as xaTree keys it
    fa(name){const r=WS.model().by.get(name)?.row;return r?r.slice(4).split('|').slice(0,2).join('|'):''},
    // learnt (skill gates): the worksheet's own rows and the rows of the questions on it
    L(){const M=WS.model();return XG.learnt([...WS.extra(WS.S()),...EX.items.map(i=>{const q=xq(i);return q&&M.by.get(WS.home(q))?.row})]).L},
    list(){const F=WS.pk.F,on=new Set(EX.items),s=F.q.toLowerCase();
      return WS.sort(WS.base().filter(q=>{const h=WS.home(q);return (!F.fa||WS.pk.fa(h)===F.fa)&&(!F.sk||h===F.sk)&&(F.band==='all'||qDifOK(q,{band:F.band}))
        &&(F.type==='all'||(F.type==='mcq')===(q.type==='mcq'))&&(!s||QG.hayOf(q).includes(s))&&!(F.hide&&on.has(q.id))}))},
    // what Add at random may take: shown by the filters, not on the sheet, not swapped out, not used before (Skip on), learnt topics only
    rpool(){const on=new Set(EX.items),av=WS.S().avoid?xaSavedIds():null,L=WS.pk.L();return WS.pk.all.filter(q=>!on.has(q.id)&&!XA_SWAPPED.has(q.id)&&!(av&&av.has(q.id))&&XG.ok(q,L))},
    // Topic and Skill lists, with the questions each holds (skills under their topic, or under their rows once a topic is chosen)
    opts(){const F=WS.pk.F,M=WS.model(),tr=xaTree(),base=WS.base(),c=new Map();base.forEach(q=>{const h=WS.home(q);c.set(h,(c.get(h)||0)+1)});
      const n=ss=>ss.reduce((t,s)=>t+(c.get(s.name)||0),0),o=(v,t,k,cur)=>`<option value="${esc(v)}"${v===cur?' selected':''}>${esc(t)} (${k})</option>`;
      if(F.sk&&(!c.get(F.sk)||F.fa&&WS.pk.fa(F.sk)!==F.fa))F.sk='';
      let fa='',sk='',nf=0;
      [12,11].forEach(y=>{const g=[...tr[y]].map(([f,ks])=>[f,ks,ks.flatMap(k=>M.rows.get(k)||[])]).filter(([,,ss])=>n(ss));if(!g.length)return;
        fa+=`<optgroup label="Year ${y}">${g.map(([f,,ss])=>o(y+'|'+f,f,n(ss),F.fa)).join('')}</optgroup>`;
        g.forEach(([f,ks,ss])=>{if(F.fa&&F.fa!==y+'|'+f)return;nf+=n(ss);
          (F.fa?ks.map(k=>[subName(k),M.rows.get(k)||[]]):[[f,ss]]).forEach(([lab,xs])=>{const live=xs.filter(x=>c.get(x.name));
            if(live.length)sk+=`<optgroup label="${esc(lab)}">${live.map(x=>o(x.name,x.name,c.get(x.name),F.sk)).join('')}</optgroup>`})})});
      const a=$('#wsPkFa'),b=$('#wsPkSk');if(a)a.innerHTML=`<option value="">All topics (${base.length})</option>`+fa;if(b)b.innerHTML=`<option value="">All skills (${nf})</option>`+sk},
    render(){const el=$('#exGSide');if(!el)return;const F=WS.pk.F,sel=(id,lab,v,os)=>`<label>${lab}<select id="${id}">${os.map(([k,t])=>`<option value="${k}"${v===k?' selected':''}>${t}</option>`).join('')}</select></label>`;
      el.classList.add('ws-pk');el.setAttribute('aria-label','Pick from the bank');
      el.innerHTML=`<div class="gtop"><h3>Pick from the bank</h3><button type="button" class="linkbtn" data-wspkx>Close</button></div>
        <div class="wspk-f"><label>Topic<select id="wsPkFa"></select></label><label>Skill<select id="wsPkSk"></select></label>
          ${sel('wsPkBand','Band',F.band,[['all','Any band'],['lo','Band 2–3'],['mid','Band 4'],['hi','Band 5–6']])}${sel('wsPkType','Type',F.type,[['all','Any type'],['mcq','Multiple choice'],['written','Written']])}
          <input type="search" id="wsPkQ" placeholder="Search words or a QID" aria-label="Search the bank" value="${esc(F.q)}">
          <div class="wspk-ck"><label class="exck"><input type="checkbox" id="wsPkAns"${F.ans?' checked':''}> Show answers</label><label class="exck"><input type="checkbox" id="wsPkHide"${F.hide?' checked':''}> Hide ones on the sheet</label><button type="button" class="linkbtn" data-wspkclr>Clear filters</button></div></div>
        <div class="wspk-rand"><input type="number" id="wsPkN" min="1" max="40" value="${WS.pk.n}" aria-label="How many questions at random"><button type="button" class="act" data-wspkrand>Add at random</button><span id="wsPkRn"></span></div>
        <label class="exck wspk-av"><input type="checkbox" id="wsPkAvoid"${WS.S().avoid?' checked':''}> Skip questions already in my saved exams and worksheets</label>
        <div class="wspk-bar"><span id="wsPkSel"></span><button type="button" class="act ok" data-wspkadds>Add selected to sheet</button><button type="button" class="linkbtn" data-wspknone>Clear selection</button></div>
        <div class="wspk-lh"><span id="wsPkCount"></span><button type="button" class="linkbtn" data-wspkall>Select all shown</button></div>
        <div class="wspk-cards" id="wsPkCards"></div><button type="button" class="act exmore" id="wsPkMore" hidden>Show more</button>`;
      WS.pk.opts();WS.pk.cards(true)},
    // the cards, 20 at a time; their topic files load first, and a search reads the Bank's search file (as exList and the Bank do)
    cards(reset){const box=$('#wsPkCards');if(!box)return;const P=WS.pk,F=P.F;if(reset)P.limit=20;
      const g=P._g=(P._g||0)+1,again=()=>{if(P._g===g&&P.on)P.cards(reset)};
      if(F.q&&(!QG.srch||!QG.detOK)){if(QG.srchFail||QG.detFail){box.innerHTML='<div class="exempty">The search did not load. <button type="button" class="act" data-wspkretry>Try again</button></div>';return}
        box.innerHTML='<div class="exempty">Searching…</div>';Promise.all([QG.search(),QG.det()]).then(again);return}
      P.all=P.list();const show=P.all.slice(0,P.limit);
      if(show.some(q=>!QG.has(q)&&!QG.failed.has(q.h))){if(reset)box.innerHTML='<div class="exempty">Loading questions…</div>';QG.need(show).then(again);return}
      const have=new Set($$('#wsPkCards > .card').map(c=>+c.dataset.q));if(reset){box.innerHTML='';have.clear()}
      const L=P.L(),tmp=document.createElement('div');tmp.innerHTML=show.filter(q=>!have.has(q.id)).map(q=>cardHTML(q,F.ans?{open:true}:null)).join('');
      [...tmp.children].forEach(c=>{box.appendChild(c);P.deck(c,L)});
      if(!P.all.length)box.innerHTML='<div class="exempty">No questions match. Clear a filter.</div>';
      const m=$('#wsPkMore');m.hidden=P.all.length<=P.limit;m.textContent=`Show more (${P.all.length-P.limit} left)`;P.marks()},
    // one card: a tick and + Add in its header, its skill and where it was used before above, what it needs under the header
    deck(c,L){const q=xq(+c.dataset.q),hd=c.querySelector('.hd');hydrate(c,q,'bank');TSIO.observe(c);XG.note(c,q,L,true);
      hd.insertAdjacentHTML('afterbegin',`<input type="checkbox" class="wspk-tk" data-wspkq="${q.id}" aria-label="Select ${qid(q)}">`);
      hd.insertAdjacentHTML('beforeend',`<button type="button" class="act ok wspk-add" data-wspkadd="${q.id}">+ Add</button>`);
      c.insertAdjacentHTML('afterbegin',`<div class="wspk-sk">Skill: <b>${esc(WS.home(q))}</b>${EXAS.usedTag(q)}</div>`)},
    // on the sheet / selected, the selection and the counts (after every change to the sheet)
    marks(){const P=WS.pk,on=new Set(EX.items);P.sel.forEach(i=>{if(on.has(i))P.sel.delete(i)});
      $$('#wsPkCards > .card').forEach(c=>{const id=+c.dataset.q,o=on.has(id),tk=c.querySelector('.wspk-tk'),b=c.querySelector('.wspk-add');c.classList.toggle('wspk-on',o);c.classList.toggle('wspk-picked',P.sel.has(id));
        if(tk){tk.checked=P.sel.has(id);tk.disabled=o;tk.title=o?'Already on the sheet':''}if(b){b.disabled=o;b.textContent=o?'✓ On the sheet':'+ Add'}});
      const n=P.sel.size,nOn=P.all.filter(q=>on.has(q.id)).length,r=P.rpool().length,s=$('#wsPkSel'),a=$('[data-wspkadds]'),c=$('#wsPkCount'),rn=$('#wsPkRn');
      if(s)s.innerHTML=`<b>${n}</b> selected`;if(a)a.disabled=!n;$('[data-wspknone]')?.toggleAttribute('disabled',!n);
      if(c)c.textContent=`${P.all.length} question${P.all.length===1?'':'s'}${nOn?` · ${nOn} on the sheet`:''}`;
      if(rn){rn.textContent=`${r} can come in`;rn.title=`Of the ${P.all.length} questions these filters show: not on the sheet${WS.S().avoid?', not in your saved exams and worksheets':''}, and needing only topics learnt`}},
    add(qs,msg){const on=new Set(EX.items);qs=qs.filter(q=>q&&!on.has(q.id));if(!qs.length){toast('Already on the sheet');return}
      qs.forEach(q=>WS.pk.sel.delete(q.id));WS.put(qs);WS.pk.marks();toast(msg||(qs.length===1?`Added ${qid(qs[0])}`:`Added ${qs.length} questions`))},
    random(){const n=WS.pk.n,R=xaRng((Math.random()*2**31)>>>0),p=WS.pk.rpool().map(q=>[R(),q]).sort((a,b)=>a[0]-b[0]).slice(0,n).map(x=>x[1]);
      if(!p.length){toast('No question left to add from these filters'+(WS.S().avoid?' (Skip leaves out those in your saved exams and worksheets)':''));return}
      WS.pk.add(p,`Added ${p.length} question${p.length===1?'':'s'} at random${p.length<n?` (only ${p.length} could come in)`:''}`)},
    open(){WS.pk.on=true;$('#xPv')?.classList.remove('grade-off');WS.pk.render();exZoom()},
    close(){WS.pk.on=false;$('#xPv')?.classList.add('grade-off');WS.pk.sync();exZoom()},
    // after the sheet is laid out (xPreview): the panel drawn once, then only its marks (or its list, while on-sheet ones are hidden)
    sync(){const el=$('#exGSide');if(!el)return;if(!WS.pk.on){el.classList.remove('ws-pk');el.innerHTML='';return}
      if(!$('#wsPkCards'))WS.pk.render();else if(WS.pk.F.hide)WS.pk.cards(true);else WS.pk.marks()}},
  info(n,doc){const qs=EX.items.map(xq).filter(Boolean),m=xMarks(qs),L=EX.ws?.last,sh=L&&L.n===qs.length?WS.short(L):'';
    return `${n} page${n===1?'':'s'} · ${qs.length} question${qs.length===1?'':'s'} · ${m} mark${m===1?'':'s'} · ${WS.S().order==='mine'?'My order':'Fit the page'}${doc==='answers'&&EXV.ans!=='worked'&&EXV.fb?` · ${EXV.fb} written part${EXV.fb===1?' has':'s have'} no short answer recorded, so ${EXV.fb===1?'it shows its':'they show their'} worked solution`:''}${sh?' · '+sh:''}`}};

/* ---------- events ---------- */
document.addEventListener('click',e=>{const t=e.target;if(!t.closest)return;
  if(t.closest('[data-ws-fresh]')){e.preventDefault();WS.fresh();return}
  if(!t.closest('#wsView'))return;const S=WS.S(),M=WS.model();
  if(t.closest('[data-wsback]')){const back=WS.setupFor!=null;WS.go('mine');if(back&&EX.items.length)xPreview('exam');return}
  if(t.id==='wsGo'&&!t.disabled&&!t.dataset.ok){EXAS.guard(t,'Making it again',()=>{t.dataset.ok=1;t.click();delete t.dataset.ok});return}
  if(t.id==='wsGo'&&!t.disabled){const r=WS.generate();if(!r)return;if(!r.n){toast('No questions to use for these skills. Choose more skills, or untick Skip.');WS.avail();return}
    try{EXC.clear()}catch(_){}WS.go('mine');xPreview('exam');const m=WS.short(r);toast(m||`Worksheet made · ${r.n} questions`);return}
  const ex=t.closest('[data-wsexp]');if(ex){const k=ex.dataset.wsexp;WS.open.has(k)?WS.open.delete(k):WS.open.add(k);WS.tree();return}
  const fa=t.closest('[data-wsfa]');if(fa){const [y,...r]=fa.dataset.wsfa.split('|'),ns=(xaTree()[y]?.get(r.join('|'))||[]).flatMap(k=>(M.rows.get(k)||[]).map(s=>s.name)),all=ns.every(n=>S.skills.includes(n));
    WS.setSkills(all?S.skills.filter(n=>!ns.includes(n)):[...S.skills,...ns]);return}
  const rw=t.closest('[data-wsrow]');if(rw){const ns=(M.rows.get(rw.dataset.wsrow)||[]).map(s=>s.name),all=ns.every(n=>S.skills.includes(n));WS.setSkills(all?S.skills.filter(n=>!ns.includes(n)):[...S.skills,...ns]);return}
  const sk=t.closest('[data-wssk]');if(sk){const n=sk.dataset.wssk;WS.setSkills(S.skills.includes(n)?S.skills.filter(x=>x!==n):[...S.skills,n]);return}
  if(t.closest('[data-wsnone]')){WS.setSkills([]);return}
  const nb=t.closest('[data-wsn]'),np=t.closest('[data-wsnp]');if(nb||np){S.n=Math.max(1,Math.min(60,np?+np.dataset.wsnp:(+S.n||10)+ +nb.dataset.wsn));const i=$('#wsN');if(i)i.value=S.n;xaSave();WS.avail();return}
  const lv=t.closest('[data-wslv]');if(lv){S.level=lv.dataset.wslv;xaSave();$$('[data-wslv]').forEach(b=>b.setAttribute('aria-pressed',String(b===lv)));return}
  // owner 17 Nov skill gates, as in Exam setup: Already learnt ticks (the worksheet's own rows always count)
  const xg=t.closest('[data-xlk],[data-xly11]');if(xg&&!xg.disabled){const g=XG.learnt(WS.extra(S));if(xg.dataset.xlk)XG.toggle(xg.dataset.xlk,g);else XG.allY11(g);WS.tree();WS.avail();return}});
document.addEventListener('input',e=>{const t=e.target;if(!t.closest||!t.closest('#wsView'))return;const S=WS.S();
  if(t.id==='wsName'){S.name=t.value.trim();xaSave();return}
  if(t.id==='wsN'){const v=Math.round(+t.value);if(v>=1&&v<=60){S.n=v;xaSave();clearTimeout(t._h);t._h=setTimeout(WS.avail,120)}}});
document.addEventListener('change',e=>{const t=e.target;if(!t.closest||!t.closest('#wsView'))return;const S=WS.S();
  if(t.id==='wsN'){S.n=Math.max(1,Math.min(60,Math.round(+t.value)||10));t.value=S.n;xaSave();WS.avail();return}
  if(t.id==='wsAvoid'){S.avoid=t.checked;xaSave();WS.tree();WS.avail();return}
  if(t.matches('[data-xlshow]')){XG.show=t.checked;WS.tree();WS.avail()}});
// on the sheet: Swap / Remove on each question, + Add, Settings, Make another like this (before the exam paper's own click handler)
document.addEventListener('click',e=>{const t=e.target;if(!t.closest||!t.closest('#xPv')||EX.kind!=='worksheet')return;
  const b=t.closest('[data-wsswap],[data-wsrm],[data-wsadd],[data-wsmv],[data-wsord],#wsPvSet,#wsPvAnother');if(!b)return;e.stopImmediatePropagation();
  if(b.dataset.wsmv)WS.move(+b.dataset.id,+b.dataset.wsmv);else if(b.dataset.wsord)WS.setOrder(b.dataset.wsord);else if(b.dataset.wsswap)WS.swap(+b.dataset.wsswap);else if(b.dataset.wsrm)WS.remove(+b.dataset.wsrm);else if(b.dataset.wsadd)WS.add(+b.dataset.wsadd);
  else if(b.id==='wsPvAnother')WS.another();
  else{exClosePv();WS.view='setup';WS.setupFor=EX.id||'open';save('ws_view','setup');WS.render();window.scrollTo({top:0})}},true);
// Pick from the bank (owner 7 Dec: "Add as an option"): the menu item, the panel's buttons and its cards' Show answer
document.addEventListener('click',e=>{const t=e.target;if(!t.closest||!t.closest('#xPv')||EX.kind!=='worksheet')return;const P=WS.pk;
  const b=t.closest('[data-wspk],[data-wspkx],[data-wspkadd],[data-wspkadds],[data-wspknone],[data-wspkall],[data-wspkclr],[data-wspkrand],[data-wspkretry],#wsPkMore,#exGSide [data-reveal]');if(!b)return;e.stopImmediatePropagation();if(b.disabled)return;
  if(b.matches('[data-wspk]'))P.open();else if(b.matches('[data-wspkx]'))P.close();
  else if(b.dataset.wspkadd)P.add([xq(+b.dataset.wspkadd)]);
  else if(b.matches('[data-wspkadds]'))P.add([...P.sel].map(xq));
  else if(b.matches('[data-wspknone]')){P.sel.clear();P.marks()}
  else if(b.matches('[data-wspkall]')){const on=new Set(EX.items),add=P.all.filter(q=>!on.has(q.id)&&!P.sel.has(q.id));if(!add.length){toast('Everything shown is already selected or on the sheet');return}add.forEach(q=>P.sel.add(q.id));P.marks()}
  else if(b.matches('[data-wspkclr]')){Object.assign(P.F,{fa:'',sk:'',band:'all',type:'all',q:''});P.render()}
  else if(b.matches('[data-wspkrand]'))P.random();
  else if(b.matches('[data-wspkretry]')){QG.srchFail=false;QG.detFail=false;P.cards(true)}
  else if(b.id==='wsPkMore'){P.limit+=20;P.cards(false)}
  else{const id=+b.dataset.reveal,c=b.closest('.card'),q=xq(id);revealed.has(id)?revealed.delete(id):revealed.add(id);const tmp=document.createElement('div');tmp.innerHTML=cardHTML(q,P.F.ans?{open:true}:null);
    const nc=tmp.firstElementChild;c.replaceWith(nc);P.deck(nc,P.L());P.marks()}},true);
document.addEventListener('change',e=>{const t=e.target;if(!t.closest||!t.closest('#exGSide.ws-pk'))return;const P=WS.pk,F=P.F;
  if(t.matches('.wspk-tk')){const id=+t.dataset.wspkq;t.checked?P.sel.add(id):P.sel.delete(id);P.marks();return}
  if(t.id==='wsPkAvoid'){WS.S().avoid=t.checked;xaSave();P.marks();return}
  if(t.id==='wsPkN'){P.n=Math.max(1,Math.min(40,Math.round(+t.value)||5));t.value=P.n;return}
  if(t.id==='wsPkFa'){F.fa=t.value;F.sk='';P.opts()}else if(t.id==='wsPkSk')F.sk=t.value;else if(t.id==='wsPkBand')F.band=t.value;else if(t.id==='wsPkType')F.type=t.value;
  else if(t.id==='wsPkAns')F.ans=t.checked;else if(t.id==='wsPkHide')F.hide=t.checked;else return;
  P.cards(true)});
document.addEventListener('input',e=>{const t=e.target;if(t.id!=='wsPkQ')return;clearTimeout(t._h);t._h=setTimeout(()=>{WS.pk.F.q=t.value.trim();WS.pk.cards(true)},250)});
