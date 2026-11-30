"use strict";

const rfKinds = {new_source:"Nouvelle source", revised_source:"Édition révisée", family:"Famille", topic:"Sujet",
  category:"Catégorie de raisonnement", problem:"Problème professionnel", case:"Dossier anonymisé",
  knowledge_correction:"Correction de connaissance", scenario_correction:"Correction de scénario ou référence",
  trajectory_correction:"Correction de trajectoire", positive_review:"Avis favorable", negative_review:"Avis contesté",
  no_action:"Doublon ou sans impact"};
const rfStates = {recorded:"Enregistré · traitement non lancé", submitted:"Soumis · à qualifier", admitted:"Admis",
  rejected:"Rejeté", withdrawn:"Retiré", needs_clarification:"À préciser", no_action:"Clos sans traitement",
  authorized:"Autorisé", running:"Exécution manuelle déclarée", result_received:"Résultat en revue", released:"Version interne validée"};
const rfRecordTypes = {source:"Source",passage:"Passage",typology:"Typologie",vocabulary:"Vocabulaire",
  model:"Modèle",knowledge:"Connaissance",opportunity:"Opportunité",scenario:"Scénario",reference:"Référence",
  trajectory:"Trajectoire",judgment:"Jugement",capability:"Capacité de vérification",review:"Revue"};
const rfMode = mode => mode === "production" ? "Production" : "Démonstration";
const rfOpt = (v, label=v) => `<option value="${escape(v)}">${escape(label)}</option>`;
const rfJSON = data => `<pre>${escape(JSON.stringify(data, null, 2))}</pre>`;
const rfLink = pin => `<button type="button" class="rf-link" data-rf-pin="${escape(pin)}">${escape(pin)}</button>`;

async function renderFoundry(sequence, page) {
  const el = document.querySelector(page === "foundry" ? "#rf-content" : "#rf-history");
  el.innerHTML = "<p>Chargement de l’inventaire…</p>";
  try {
    const data = await jsonRequest("/api/foundry");
    if (sequence !== renderSequence) return;
    if (page === "history") rfHistory(el, data, sequence);
    else rfWorkspace(el, data, sequence);
  } catch (error) {
    if (sequence === renderSequence) el.textContent = error.message;
  }
}

function rfHistory(el, data, seq) {
  el.innerHTML = `<h2>Contributions Reasoning Foundry</h2><div class="rf-fields">
    <label>Mode d’origine<select name="origin">${rfOpt("", "Tous les modes")}${rfOpt("demonstration","Démonstration")}${rfOpt("production","Production")}</select></label>
    <label>État du dépôt<select name="status">${rfOpt("", "Tous les états")}${Object.entries(rfStates).map(([k,v])=>rfOpt(k,v)).join("")}</select></label></div>
    <div class="rf-events"></div><div class="rf-operations"></div><h2>Contributions au catalogue historique</h2>`;
  const update = () => {
    const rows = data.receipts.filter(r => (!el.querySelector("[name=origin]").value || r.metadata.original_mode === el.querySelector("[name=origin]").value)
      && (!el.querySelector("[name=status]").value || r.status === el.querySelector("[name=status]").value));
    const mode = el.querySelector("[name=origin]").value, status = el.querySelector("[name=status]").value;
    const ops = data.events.map(e => ({date:e.timestamp,actor:e.actor,subject:e.subject,mode:e.original_mode,status:e.status}))
      .concat(data.releases.map(r=>({date:r.occurred_at,actor:r.actor,subject:r.pin,mode:"production",status:"released"})))
      .filter(e=>(!mode||e.mode===mode)&&(!status||e.status===status)).sort((a,b)=>b.date.localeCompare(a.date));
    el.querySelector(".rf-operations").innerHTML = ops.length ? `<details><summary>Décisions et demandes manuelles (${ops.length})</summary>
      ${ops.map(e=>`<p>${escape(formattedDate(e.date))} · compte ${escape(e.actor)} · ${escape(e.subject)} · ${escape(rfStates[e.status]||e.status)}</p>`).join("")}</details>` : "";
    el.querySelector(".rf-events").innerHTML = rows.map(r => `<details><summary>#${r.id} v${r.version} · ${escape(rfKinds[r.metadata.category])} ·
      ${escape(rfStates[r.status])} · ${rfMode(r.metadata.original_mode)}</summary><p>${escape(r.actor)} · ${escape(formattedDate(r.occurred_at))}</p>
      <p>${escape(r.metadata.requested_change)}</p>
      ${data.queue.filter(q=>q.contributions.includes("admission-"+r.id+"@1")).map(q=>`<p>${escape(q.pin)} · ${escape(rfStates[q.state]||q.state)} ${escape(q.result||"")}</p>`).join("")}<p>${escape(r.reason)}</p>${r.metadata.source?.filename?`<a href="/api/foundry/documents/${r.id}" download>Pièce jointe · ${escape(r.metadata.source.filename)}</a>`:""}${rfJSON(r.metadata)}</details>`).join("") || "<p>Aucun dépôt pour cette sélection.</p>";
  };
  if (seq === renderSequence) { el.onchange = update; update(); }
}

function rfWorkspace(el, data, seq) {
  const production = data.mode === "production";
  const can = role => data.roles.includes(role);
  const latest = data.receipts.filter((r,i,rows)=> rows.findIndex(other=>other.id===r.id)===i);
  const registry = data.records.filter(r=>r.kind==="typology");
  const options = rows => rows.map(r=>rfOpt(r.pin,r.pin===r.label?r.pin:r.pin+" · "+r.label.slice(0,95))).join("");
  const requests = data.queue.map(q=>rfOpt(q.pin,q.pin+" · "+(q.stale?"Base périmée":(rfStates[q.state]||q.state)))).join("");
  el.innerHTML = `<p class="rf-mode"><strong>Mode ${rfMode(data.mode)}</strong> · ${data.fixture?"Jeu synthétique · circuit de test":"Vérification documentaire · expertise humaine en attente"} · ingénierie et revue internes</p>
    <p>Version courante ${rfLink(data.base)} ${data.releases.filter(r=>r.pin!==data.base).map(r=>rfLink(r.pin)).join(" ")}</p>
    <section><h2>Inventaire versionné</h2><div class="rf-fields">
    <label>Type de fiche<select name="kind">${[...new Set(data.records.map(r=>r.kind))].sort().map(k=>rfOpt(k,rfRecordTypes[k]||k)).join("")}</select></label>
    <label>Famille, sujet, catégorie ou problème<select name="taxonomy">${rfOpt("","Tous")}${options(registry)}</select></label>
    <label>Rechercher<input name="search" type="search"></label></div>
    <label>Fiche<select name="record"></select></label><div id="rf-detail" aria-live="polite"></div></section>
    <details><summary>Déposer une contribution</summary><form id="rf-submit">
    <label>Nature<select name="category">${data.categories.map(k=>rfOpt(k,rfKinds[k])).join("")}</select></label>
    <label>Versions visées<select name="targets" multiple>${options(data.records)}</select></label>
    <label>Liens de typologie<select name="typology" multiple>${options(registry)}</select></label>
    <label>Changement ou avis<textarea name="requested_change" required maxlength="4000"></textarea></label>
    <label>Justification<textarea name="rationale" required maxlength="4000"></textarea></label>
    <div id="rf-source"><label>Titre de la source<input name="title"></label><label>Éditeur<input name="issuer"></label>
    <label>Édition<input name="edition"></label><label>Original PDF ou HTML<input name="file" type="file" accept=".pdf,.html,.htm"></label>
    <label>Référence URL (pour un dépôt sans fichier)<input name="url" type="url"></label></div>
    <label>Confidentialité<select name="sensitivity">${rfOpt("synthetic","Synthétique")}${rfOpt("cleared","Anonymisée et autorisée")}${rfOpt("restricted","Restreinte · traitement bloqué")}</select></label>
    <label>Droits<select name="rights_status">${rfOpt("unresolved","À établir")}${rfOpt("restricted","Ingénierie et revue internes autorisées")}</select></label>
    <label>Fondement des droits<input name="rights_basis" required></label><button>Enregistrer le dépôt</button></form></details>
    <details><summary>Suivi des propositions (${latest.length})</summary>
    <form id="rf-qualify"><label>Proposition<select name="receipt">${latest.map(r=>rfOpt(r.id,`#${r.id} v${r.version} · ${rfKinds[r.metadata.category]} · ${rfStates[r.status]}`)).join("")}</select></label>
    <label>Motif de la décision<input name="reason" required></label>
    ${production && can("admission")?`<label>Autorité documentaire<input name="authority"></label><label>Juridiction<input name="jurisdiction"></label>
    <label>Copie locale de l’édition référencée<input type="file" name="capture" accept=".pdf,.html,.htm"></label>
    <button value="promote">Promouvoir ce dépôt</button>
    ${["admitted","needs_clarification","rejected","no_action"].map(k=>`<button value="${k}">${rfStates[k]}</button>`).join(" ")}`:""}
    <button value="withdraw">Retirer ce dépôt</button></form></details>
    ${user.admin?`<form id="rf-mode"><button>Passer en ${production?"Démonstration":"Production"}</button></form>`:""}
    ${production&&can("authorize")?`<details><summary>Autoriser une demande manuelle</summary><form id="rf-auth">
    <label>Contribution admise<select name="admitted">${latest.filter(r=>r.status==="admitted").map(r=>rfOpt(r.id,"#"+r.id+" · "+rfKinds[r.metadata.category])).join("")}</select></label>
    <label>Contrat de travail · entrées, opérations, sorties, limites et revue<textarea name="contract" rows="16" required></textarea></label>
    <button>Autoriser la demande</button></form></details>`:""}
    ${data.queue.length?`<h2>Demandes manuelles</h2><label>Demande<select id="rf-request">${requests}</select></label>
      <div id="rf-queue"></div>`:""}<p id="rf-response" role="status"></p>`;
  const $ = selector => el.querySelector(selector);
  const action = async (name, fields, refresh=true) => {
    const response = await jsonRequest("/api/foundry/"+name,fields);
    if (seq !== renderSequence) return;
    if (refresh) {
      announce("Enregistré · "+(response.release||response.review||response.request||rfStates[response.status]||rfMode(response.mode||data.mode)));
      render();
    }
    return response;
  };
  const handle = (form, callback) => {
    if (form) form.onsubmit = async event => {
      event.preventDefault();
      const button = event.submitter;
      button.disabled=true;
      try { await callback(new FormData(form),button.value); }
      catch (error) { if (seq===renderSequence) announce(error.message); }
      finally { button.disabled=false; }
    };
  };
  let detailSeq=0;
  async function inspect(pin) {
    const n=++detailSeq;
    if (!pin) { $("#rf-detail").textContent="Aucune fiche."; return; }
    try {
      const item=await jsonRequest("/api/foundry/records/"+encodeURIComponent(pin).replace("%40","@"));
      if (seq!==renderSequence||n!==detailSeq) return;
      const d=item.disposition, t=item.trajectory;
      const row=item.record;
      const judgment=j=>`<p><strong>${escape(j.dimension)} · ${escape(j.outcome)}</strong> ${escape(j.reason)}</p>`;
      const impact=row.kind==="result"?`<h4>Résultat soumis à revue</h4><p>Demande · ${escape(row.request)}</p>
        <p>Versions proposées · ${Object.keys(row.changes).map(rfLink).join(" ")}</p>
        ${Object.entries(row.impact).map(([k,v])=>`<details><summary>${escape(({direct:"Impact direct",transitive:"Impact transitif",possible:"Impact possible",unchanged:"Versions inchangées"})[k])} (${v.length})</summary>${v.map(rfLink).join(" ")}</details>`).join("")}
        <p>Décisions consignées · ${item.decisions.map(r=>escape(r.target)+" · "+escape(r.decision)+" ("+escape(r.role)+")").join(", ")||"en attente"}</p>`:"";
      $("#rf-detail").innerHTML=`<h3>${escape(pin)}</h3>${row.input?.task?`<p>${escape(row.input.task)}</p>`:""}${impact}${d?`<p>${d.affectation==="evaluation"?"Réservé à l’évaluation":"Développement"} · expertise humaine en attente · ${escape(d.reserves.length?"Revue ciblée":"Lecture documentaire interne")}</p>
        <p>${escape(d.avis_final.reason)}</p><p>Référence indépendante ${rfLink(d.reference)} · ${rfLink(d.revue)}</p>`:""}
        ${t?`<details><summary>Trajectoire · ${t.steps.length} étapes · ${item.findings.length ? item.findings.length+" jugements" : "jugements en attente"}</summary>
        ${t.steps.map(step=>`<h4>${escape(step.id)} · ${escape(step.action)}</h4><p>${escape(step.output)}</p>
        <p>Dépendances · ${escape(step.depends_on.join(", ")||"aucune")} · ${step.passages.map(rfLink).join(" ")}</p>
        ${step.tool_observation?rfJSON(step.tool_observation):""}
        ${item.findings.filter(j=>j.step_id===step.id).map(judgment).join("")}`).join("")}
        ${item.findings.filter(j=>!t.steps.some(step=>step.id===j.step_id)).map(judgment).join("")}</details>
        ${item.observations_recorded?`<details><summary>Observations des outils (${item.observations.length})</summary>${rfJSON(item.observations)}</details>`:"<p>Journal des observations des outils en attente pour cette version.</p>"}`:""}
        <details><summary>Contenu, origine et droits</summary>${rfJSON(item.record)}</details>
        <details><summary>Versions liées (${item.links.length})</summary>${item.links.map(rfLink).join(" ")}</details>`;
      $("#rf-submit [name=targets]").value=pin;
    } catch(error) { if(seq===renderSequence) announce(error.message); }
  }
  el.onclick=event=>{const pin=event.target.closest("[data-rf-pin]"); if(pin) inspect(pin.dataset.rfPin);};
  const choose=()=>{
    const term=normalize($("[name=search]").value), kind=$("[name=kind]").value, tax=$("[name=taxonomy]").value;
    $("[name=record]").innerHTML=options(data.records.filter(r=>r.kind===kind&&(!tax||r.typology.includes(tax)||r.pin===tax)&&normalize(r.pin+" "+r.label).includes(term)));
    inspect($("[name=record]").value);
  };
  $("[name=kind]").value="scenario"; $("[name=kind]").onchange=choose; $("[name=taxonomy]").onchange=choose;
  $("[name=search]").oninput=choose; $("[name=record]").onchange=e=>inspect(e.target.value); choose();
  const sourceForm=$("#rf-submit"), sourceType=()=>{ $("#rf-source").hidden=!["new_source","revised_source"].includes(sourceForm.elements.category.value); };
  sourceForm.elements.category.onchange=sourceType; sourceType();
  async function fileData(file, source) {
    if (!file.size||file.size>15*1024*1024) throw new Error("Taille de fichier invalide.");
    const encoded=await new Promise((resolve,reject)=>{const r=new FileReader();r.onload=()=>resolve(r.result.split(",")[1]);r.onerror=reject;r.readAsDataURL(file);});
    return {...source,mode:"file",filename:file.name,content:encoded};
  }
  handle(sourceForm, async f=>{
    const payload=Object.fromEntries(["category","requested_change","rationale","sensitivity","rights_status","rights_basis"].map(k=>[k,f.get(k)]));
    payload.targets=f.getAll("targets"); payload.typology=f.getAll("typology");
    if(!$("#rf-source").hidden) {
      const source={title:f.get("title"),issuer:f.get("issuer"),version:f.get("edition"),language:"fr"};
      payload.source=f.get("file").size?await fileData(f.get("file"),source):{...source,mode:"url",url:f.get("url")};
    }
    await action("submit",payload);
  });
  handle($("#rf-mode"),()=>action("mode",{mode:production?"demonstration":"production"}));
  const qualifier=$("#rf-qualify");
  const eligibleActions=()=>{
    const r=latest.find(r=>r.id===Number(qualifier.elements.receipt.value));
    for (const button of qualifier.querySelectorAll("button")) {
      const open=r&&!["no_action","withdrawn","rejected"].includes(r.status);
      if (button.value==="withdraw") button.disabled=!open||!(user.admin||r.user_id===user.id);
      else if (button.value==="promote") button.disabled=!open||r.status!=="recorded"||
        latest.some(p=>p.metadata.promotion_of?.id===r.id);
      else button.disabled=!open||!["submitted","needs_clarification"].includes(r.status);
    }
  };
  qualifier.elements.receipt.onchange=eligibleActions; eligibleActions();
  handle(qualifier,async(f,decision)=>{
    const r=latest.find(r=>r.id===Number(f.get("receipt"))); if(!r) throw new Error("Sélectionnez un dépôt.");
    const payload={id:r.id,version:r.version,reason:f.get("reason"),decision,authority:f.get("authority"),jurisdiction:f.get("jurisdiction")};
    if(f.get("capture")?.size) payload.capture=await fileData(f.get("capture"),r.metadata.source);
    await action(["promote","withdraw"].includes(decision)?decision:"qualify",payload);
  });
  const auth=$("#rf-auth");
  if(auth) {
    const fill=()=>{const r=latest.find(r=>r.id===Number(auth.elements.admitted.value)); if(!r)return;
      const m=r.metadata, inputs=[...new Set([...m.targets,...m.inputs,...m.typology])];
      if(m.source) inputs.push(m.category==="revised_source"?m.targets[0].replace(/@(\d+)$/,(_,v)=>"@"+(Number(v)+1)):"edition-"+r.id+"@1");
      auth.elements.contract.value=JSON.stringify({base:data.base,contributions:["admission-"+r.id+"@1"],inputs,outputs:{},
        operations:data.routes[m.category],scope:{jurisdiction:"",authority:"",topics:[]},rationale:m.rationale,exclusions:[],gaps:[],
        budget:{max_calls:0,max_cost_usd:0},access:"Entrées listées uniquement",required_review:["review"]},null,2);};
    auth.elements.admitted.onchange=fill; fill(); handle(auth,f=>action("authorize",JSON.parse(f.get("contract"))));
  }
  if($("#rf-request")) {
    const show=()=>{
      const q=data.queue.find(q=>q.pin===$("#rf-request").value);
      const status=q.stale?"Base périmée · réconciliation requise":(rfStates[q.state]||q.state);
      $("#rf-queue").innerHTML=`<p>${escape(status)} · base ${rfLink(q.base)} ${q.result?rfLink(q.result):""}</p>
        ${production&&q.needs_recheck&&can("authorize")?'<form id="rf-check"><button>Revérifier l’autorisation</button></form>':""}
        ${production&&!q.stale&&!q.needs_recheck&&can("operator")&&q.state==="authorized"?'<form id="rf-run"><button value="bundle">Télécharger la demande et ses entrées</button> <button value="execution">Déclarer le lancement manuel</button></form>':""}
        ${production&&!q.stale&&!q.needs_recheck&&can("operator")&&q.state==="running"?'<form id="rf-import"><label>Résultat et versions · JSON<input type="file" name="bundle" accept=".json" required></label><button>Importer pour revue</button></form>':""}
        ${production&&!q.stale&&!q.needs_recheck&&q.state==="result_received"?`<form id="rf-review"><label>Version examinée<input name="target" required></label>
        <label>Habilitation<select name="role">${data.roles.filter(r=>["owner","expert","independent_reviewer"].includes(r)).map(r=>rfOpt(r)).join("")}</select></label>
        <label>Objet<input name="purpose" value="review" required></label><label>Décision<select name="decision">${["accepted","revise","rejected","pending"].map(v=>rfOpt(v)).join("")}</select></label>
        <label>Motif<input name="reason" required></label><label>Décision à corriger (facultatif)<input name="previous"></label><button>Consigner la revue</button></form>
        ${can("release")?`<form id="rf-release"><label>Décisions à retenir (versions séparées par des espaces)<textarea name="reviews">${escape(q.reviews.join(" "))}</textarea></label>
        <label>Motif de validation interne<input name="reason" required></label><button>Valider une nouvelle version interne</button></form>`:""}`:""}`;
      if ($("#rf-review") && !data.roles.some(r=>["expert","owner","independent_reviewer"].includes(r))) $("#rf-review").hidden=true;
      handle($("#rf-check"),()=>action("recheck",{request:q.pin}));
      handle($("#rf-run"),async(_,op)=>{
        if(op==="execution")return action("execution",{request:q.pin,state:"running"});
        const bundle=await action("bundle",{request:q.pin},false); if(!bundle)return;
        const url=URL.createObjectURL(new Blob([JSON.stringify(bundle,null,2)],{type:"application/json"}));
        const a=document.createElement("a"); a.href=url; a.download=q.pin+".json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
      });
      handle($("#rf-import"),async f=>action("receive",{...JSON.parse(await f.get("bundle").text()),request:q.pin}));
      handle($("#rf-review"),f=>action("review",{...Object.fromEntries(f),request:q.pin}));
      handle($("#rf-release"),f=>action("release",{request:q.pin,reason:f.get("reason"),reviews:f.get("reviews").trim().split(/\s+/).filter(Boolean)}));
    };
    $("#rf-request").onchange=show; show();
  }
}
