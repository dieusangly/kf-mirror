"use strict";

const rfKinds = {new_source:"Nouvelle source", revised_source:"Édition révisée", domain:"Domaine", topic:"Sujet",
  category:"Catégorie de raisonnement", problem:"Problème professionnel", case:"Dossier anonymisé",
  knowledge_correction:"Correction de connaissance", case_correction:"Correction du cas ou de sa réponse",
  trajectory_correction:"Correction de trajectoire", positive_review:"Avis favorable", negative_review:"Avis contesté",
  no_action:"Doublon ou sans impact"};
const rfDepositFields = {
  new_source:{title:"Apport de la source", kinds:[], document:true},
  revised_source:{title:"Changement apporté par la nouvelle édition", kinds:["source"], document:true, single:true},
  domain:{title:"Domaine proposé", kinds:[]},
  topic:{title:"Sujet proposé", kinds:[]},
  category:{title:"Catégorie de raisonnement proposée", kinds:[]},
  problem:{title:"Problème professionnel à traiter", kinds:[]},
  case:{title:"Description du dossier anonymisé", kinds:[]},
  knowledge_correction:{title:"Correction proposée", kinds:["knowledge","model","vocabulary"]},
  case_correction:{title:"Correction proposée", kinds:["case","reference"]},
  trajectory_correction:{title:"Correction proposée", kinds:["trajectory"]},
  positive_review:{title:"Avis favorable"},
  negative_review:{title:"Point contesté"},
  no_action:{title:"Doublon ou absence d’impact"}
};
const rfStates = {recorded:"Enregistré · traitement non lancé", submitted:"Soumis · à qualifier", admitted:"Admis",
  rejected:"Rejeté", withdrawn:"Retiré", needs_clarification:"À préciser", no_action:"Clos sans traitement",
  authorized:"Autorisé", running:"Exécution manuelle déclarée", result_received:"Résultat en revue", released:"Version interne validée"};
const rfRecordTypes = {source:"Source",passage:"Passage",typology:"Typologie",vocabulary:"Vocabulaire",
  model:"Modèle",knowledge:"Connaissance",opportunity:"Tâche",case:"Cas pratique",reference:"Référence",
  trajectory:"Trajectoire",judgment:"Jugement",capability:"Capacité de vérification",review:"Revue",
  result:"Résultat de la demande",release:"Version interne"};
const rfLevels = {facile:"Facile",moyen:"Moyen",difficile:"Difficile",missing:"Non renseigné"};
const rfPageSize = 50;
const rfMode = mode => mode === "production" ? "Production" : "Démonstration";
const rfOpt = (v, label=v) => `<option value="${escape(v)}">${escape(label)}</option>`;
const rfJSON = data => `<pre>${escape(JSON.stringify(data, null, 2))}</pre>`;
const rfLink = (pin, label=pin) => `<button type="button" class="rf-link" data-rf-pin="${escape(pin)}"
  title="${escape(pin)}">${escape(label)}</button>`;
const rfKey = row => `${row.id}@${row.version}`;
// Only this boundary speaks the vocabulary of stored rf-2 records and receipts.
const rfCaseKind = kind => kind==="scenario" ? "case" : kind;
const rfDomainDimension = dimension => dimension==="family" ? "domain" : dimension;
const rfCasePin = row => row.case_pin ?? row.scenario;
const rfCategory = value => ({family:"domain",scenario_correction:"case_correction"})[value] || value;
const rfStoredCategory = value => ({domain:"family",case_correction:"scenario_correction"})[value] || value;
const rfContributionLabel = value => rfKinds[rfCategory(value)] || value;
const rfRead = pin => jsonRequest("/api/foundry/records/"+encodeURIComponent(pin).replace("%40","@"));
const rfShort = (value, limit=58) => {
  const words = String(value).trim().split(/\s+/);
  let title = words.shift() || "";
  for (const word of words) {
    if (title.length + word.length + 1 > limit) return title.slice(0,limit-1) + "…";
    title += " " + word;
  }
  return title.length > limit ? title.slice(0,limit-1) + "…" : title;
};
const rfTaxGroups = {domain:"Domaines",topic:"Sujets",category:"Catégories de raisonnement",problem:"Problèmes professionnels"};
const rfTaxName = row => {
  if (row.dimension !== "domain") return row.label;
  const id = row.pin.split("@")[0];
  if (id === "ty-liaison") return "KYC + BO (Articulation des deux)";
  if (id === "fiscal/ty-droit-fiscal") return "DF (Droit fiscal)";
  const acronym = {"ty-kyc":"KYC","ty-be":"BO"}[id];
  return acronym ? `${acronym} (${row.label})` : row.label;
};
const rfCaseTopics = {"ty-s-identite@1":"Identité avant signature","ty-s-objet@1":"Usage prévu du compte",
  "ty-s-qualites@1":"Rôles des parties","ty-s-droits@1":"Capital et droits de vote","ty-s-repli@1":"BE en dernier ressort",
  "ty-s-coherence@1":"Cohérence d’un flux","ty-s-mutation@1":"Changement de bénéficiaire effectif",
  "ty-s-ppe@1":"BE politiquement exposé"};
const rfCaseSubtitles = {"d-773ef9c92aad@1":"Identité déclarée","d-6ee7c3f70393@1":"Original et dates",
  "d-9a9bcf90b00d@1":"Identité et mandat","d-9a7c79710f77@1":"Parties et flux futurs",
  "d-6ebac317b948@1":"Montants et contreparties","d-bd75596d5957@1":"Décision et suivi du versement",
  "d-74706e21829e@1":"Patrimoine et chaîne de paiement","d-612bea55a4ce@1":"Propriété et paiement",
  "d-873aa3236535@1":"Débit et clauses économiques","d-94d9c5b1f0e6@1":"Destination des recettes inconnue",
  "d-69cbf3c26a42@1":"Seuil de 25 %","d-3ed091dcd21b@1":"Deux séries de titres","d-f5d044a3e14c@1":"Pouvoir d’un minoritaire",
  "d-2f865381a8b1@1":"Conditions du repli","d-3c135e991239@1":"Recherche encore ouverte",
  "d-81ba1b1b59d3@1":"Recherche achevée","d-4b8d1cbce20d@1":"Ressources de l’associée",
  "d-20b0cb151e5d@1":"Capacité de financement","d-ca901c359947@1":"Cession et vérification d’identité",
  "d-c4aaca6478d7@1":"Deux fondements successifs","d-2cfb12176129@1":"Revue sans changement de BE"};
const rfFiscalCaseTitles = {
  "df-01a@1": "Vérifier l’habilitation du teneur de compte",
  "df-01b@1": "Identifier le teneur de compte derrière le bordereau",
  "df-02a@1": "Rapprocher les montants de l’article 216 du CGI",
  "df-02b@1": "Distinguer le net reçu du total des participations",
  "df-03a@1": "Préparer le versement en cas de défaut de conservation",
  "df-06a@1": "Classer les rémunérations sur le bulletin de septembre",
  "df-06b@1": "Distinguer rémunération et frais de déplacement",
  "df-07a@1": "Ventiler le décompte de congés de novembre",
  "df-07b@1": "Identifier les justificatifs de congés de décembre",
  "df-08a@1": "Examiner les coûts d’un salarié détaché",
  "df-11a@1": "Identifier le montant et le titulaire de la créance fiscale",
  "df-11b@1": "Vérifier le montant repris dans le champ « créance »",
  "df-12a@1": "Dater les événements qui affectent l’option de report",
  "df-12b@1": "Rattacher un jugement à l’exercice du déficit",
  "df-13a@1": "Suivre l’utilisation et le remboursement de la créance",
  "df-16a@1": "Rattacher un avoir fournisseur à une déclaration de TVA",
  "df-16b@1": "Vérifier le mois de prise de connaissance d’un avoir",
  "df-17a@1": "Classer les anomalies d’inventaire pour l’imputation globale",
  "df-17b@1": "Vérifier le titulaire de l’autorisation d’imputation globale",
  "df-18a@1": "Préparer l’examen d’une demande de remboursement de TVA",
  "df-21a@1": "Qualifier un courrier de l’administration fiscale",
  "df-21b@1": "Vérifier l’origine d’une notification fiscale",
  "df-22a@1": "Identifier les destinataires d’une demande de prorogation",
};
const rfUnprefixed = row => row.pin.slice(row.catalog_prefix?.length ?? 0);
const rfEditionLabel = label => label.replace(/ · LEGIARTI\d+$/, "");
const rfTaskTopics = {"ty-s-identite@1":"Identité du client et du représentant"};
const rfSourceTitles = {"src-a":"Lignes directrices ACPR–Tracfin","src-t":"Rapport Tracfin · tome 3",
  "src-l1":"Code monétaire et financier · L. 561-5","src-l2":"Code monétaire et financier · L. 561-6",
  "src-p":"Lignes directrices ACPR · PPE","src-basel20":"Comité de Bâle · gestion des risques",
  "src-nra23":"Analyse nationale des risques","src-r24en":"Règlement (UE) 2024/1624 · EN",
  "src-r24fr":"Règlement (UE) 2024/1624 · FR","src-tfr23en":"Règlement (UE) 2023/1113 · EN",
  "src-kyc21":"KYC21 · lignes directrices ACPR","src-gel26":"Lignes directrices · gel des avoirs",
  "src-pann24":"Fiche ACPR · PPE"};
const rfKnowledgeTitles = {"k-identite":"Vérification de l’identité","k-extrait":"Extrait du registre des BE",
  "k-objet":"Objet et nature de la relation","k-corroboration":"Corroboration des déclarations",
  "k-be-controle":"Contrôle ultime du client","k-be-operation":"Opération pour le compte d’une personne"};
const rfDimensions = {localisation:"Localisation des passages",dependances:"Dépendances",calcul:"Calcul",chronologie:"Chronologie",
  lecture:"Lecture documentaire",synthese:"Synthèse",expertise:"Expertise humaine","inference-locale":"Inférence locale",
  portee:"Portée",pertinence:"Pertinence","reponse-finale":"Réponse finale",completude:"Complétude","coherence-globale":"Cohérence globale"};
const rfDimension = key => rfDimensions[key] || key.replace(/^(calcul|chronologie)-(\d+)$/, (_, name, n)=>rfDimensions[name]+" "+n);
const rfOutcomes = {valid:"Validé",invalid:"Invalide",requires_review:"À revoir",insufficient_support:"Preuve insuffisante",
  unsupported_by_verifier:"Non couvert par le vérificateur",not_applicable:"Non applicable",
  accepted:"Accepté",revise:"À réviser",rejected:"Rejeté",pending:"En attente"};

function rfCatalog(data) {
  const proposed = new Set((data.typology_candidates || []).map(rfKey));
  // A proposal can share an intended rf-2 pin with a result still in review.
  const browsePin = pin => proposed.has(pin) ? "candidate/"+pin : pin;
  const candidates = (data.typology_candidates || []).map(record=>({pin:browsePin(rfKey(record)),kind:record.kind,
    label:record.label,dimension:rfDomainDimension(record.dimension),typology:record.related.map(browsePin),candidate:record}));
  const released = data.records.map(row=>({...row,kind:rfCaseKind(row.kind),dimension:rfDomainDimension(row.dimension)}));
  const records = [...released,...candidates];
  const index = new Map(records.map(row=>[row.pin,row]));
  const linkedCases = new Map();
  for (const d of data.dispositions) {
    for (const pin of [d.trajectoire,d.reference,d.revue,...Object.keys(d.jugements)]) linkedCases.set(pin,d.scenario);
  }
  for (const row of released) if (rfCasePin(row)) linkedCases.set(row.pin,rfCasePin(row));
  const catalogCases = new Map((data.case_catalog?.cases || []).map(row=>[row.pin,row]));
  const topic = row => row.typology.find(pin=>index.get(pin)?.dimension==="topic");
  const caseTitles = new Map(), caseTopics = new Map(), fiscalTopics = new Map();
  for (const row of released.filter(row=>row.kind==="case")) {
    const key = topic(row);
    const topicEntry = index.get(key);
    if (topicEntry) caseTopics.set(row.pin,topicEntry.label);
    if (topicEntry && rfUnprefixed(topicEntry).startsWith("ty-fisc-s-")) {
      fiscalTopics.set(row.pin,topicEntry.label);
      caseTitles.set(row.pin,rfFiscalCaseTitles[rfUnprefixed(row)] || rfShort(row.label,88));
    } else {
      const descriptiveTitle = catalogCases.get(row.pin)?.variant_of ? rfCaseSubtitles[row.pin] : null;
      caseTitles.set(row.pin,descriptiveTitle || rfCaseTopics[key] || rfShort(row.label));
    }
  }
  const title = (row,casePin,caseTitle) => {
    const id = row.pin.split("@")[0], key = topic(row);
    const pin = rfUnprefixed(row);
    const descriptor = rfCaseSubtitles[casePin];
    const caseSuffix = descriptor && descriptor!==caseTitle ? " · "+descriptor : "";
    switch (row.kind) {
      case "case": return caseTitles.get(row.pin);
      case "opportunity": return rfTaskTopics[key] || rfCaseTopics[key] || rfShort(row.label);
      case "knowledge": return rfKnowledgeTitles[id] || rfShort(row.label);
      case "typology": return rfTaxName(row);
      case "source": return rfSourceTitles[id] || (row.label===pin?"Édition documentaire":rfShort(rfEditionLabel(row.label)));
      case "reference": case "trajectory": return caseTitle ? caseTitle+caseSuffix : rfRecordTypes[row.kind];
      case "review": {
        if (caseTitle) return "Avis de référence · "+caseTitle+caseSuffix;
        const target = id.startsWith("revue-") && index.get(id.slice(6)+"@1");
        return target ? "Avis · "+rfShort(target.label,48) : "Avis de relecture";
      }
      case "judgment": {
        const step = id.match(/-(E\d+)-/);
        return rfDimension(row.dimension || "Contrôle")+ (step ? " · Étape "+step[1] : "");
      }
      case "capability": return pin==="cap-t4-documentaire@1" ? "Contrôle documentaire des réponses" : rfDimension(id.replace(/^cap-verif-/,""));
      case "model": return id==="mod-vigilance-fr"?"Vigilance en France":
        pin.startsWith("mod-fiscal-documentaire@") ? "Modèle documentaire de droit fiscal" : rfRecordTypes.model;
      case "vocabulary": case "passage": return row.label===pin ? rfRecordTypes[row.kind] : rfShort(row.label);
      default: return row.label===pin ? (rfRecordTypes[row.kind] || "Fiche") : rfShort(row.label);
    }
  };
  const entries = records.map(row=>{
    const casePin = linkedCases.get(row.pin);
    const caseTitle = caseTitles.get(casePin);
    const display = title(row,casePin,caseTitle);
    const fiscalTopic = fiscalTopics.get(casePin || row.pin);
    const descriptor = rfCaseSubtitles[row.pin];
    const secondary = [row.candidate && "Typologie candidate",row.kind==="case" ? caseTopics.get(row.pin) : fiscalTopic,
      row.kind!=="case" && descriptor!==display && descriptor,
      row.kind==="source" && row.label!==row.pin && !row.catalog_prefix && row.label,
      row.kind==="judgment" && !fiscalTopic && caseTitle].filter(Boolean).join(" · ");
    const tags = row.typology.map(pin=>index.get(pin)).filter(Boolean);
    const search = normalize([row.pin,row.label,display,secondary,descriptor,...tags.flatMap(tag=>[tag.label,rfTaxName(tag)])].join(" "));
    return {...row,display,secondary,search,fiscalTopic,variant_of:catalogCases.get(row.pin)?.variant_of || null};
  });
  return new Map(entries.map(row=>[row.pin,row]));
}

const rfSection = (title, body) => body ? `<section class="rf-reading"><h4>${escape(title)}</h4>${body}</section>` : "";
const rfText = value => value ? `<p class="rf-copy">${escape(value)}</p>` : "";
const rfList = values => values?.length ? `<ul class="rf-copy-list">${values.map(value=>`<li>${escape(value)}</li>`).join("")}</ul>` : "";
const rfDetails = (title, body, open=false) => `<details${open?" open":""}><summary>${escape(title)}</summary><div class="rf-disclosure">${body}</div></details>`;
const rfSetting = (label, value) => value ? `<div><dt>${escape(label)}</dt><dd>${escape(value)}</dd></div>` : "";
const rfSettings = fields => `<dl class="rf-meta">${fields.map(([label,value])=>rfSetting(label,value)).join("")}</dl>`;
const rfRoleName = role => ({author:"Auteur",machine:"Vérification outillée",expert:"Expert",
  independent_reviewer:"Relecteur indépendant",owner:"Responsable"})[role] || role;

function rfAnswer(value) {
  const inline = line => line.split(/(\*\*[^*]+\*\*)/).map(piece=>piece.startsWith("**") && piece.endsWith("**") &&
    piece.length>4 ? `<strong>${escape(piece.slice(2,-2))}</strong>` : escape(piece)).join("");
  return value.trim().split(/\n\s*\n/).map(block=>{
    const lines = block.split("\n");
    const cells = line=>line.trim().slice(1,-1).split("|").map(cell=>inline(cell.trim()));
    const renderRow = (line, header=false)=>`<tr>${cells(line).map(cell=>header?
      `<th scope="col">${cell}</th>`:`<td>${cell}</td>`).join("")}</tr>`;
    if (lines.length>2 && lines.every(line=>/^\s*\|.*\|\s*$/.test(line)) && /^[\s|:-]+$/.test(lines[1])) {
      return `<div class="rf-answer-table" role="region" aria-label="Tableau de la réponse" tabindex="0"><table>
        <thead>${renderRow(lines[0],true)}</thead><tbody>${lines.slice(2).map(line=>renderRow(line)).join("")}</tbody></table></div>`;
    }
    if (lines.every(line=>/^[-*] \S/.test(line))) return `<ul>${lines.map(line=>`<li>${inline(line.slice(2))}</li>`).join("")}</ul>`;
    return `<p class="rf-copy">${inline(block)}</p>`;
  }).join("");
}

function rfReference(row, links) {
  return rfSection("Décisions",rfList(row.decisions))
    +rfSection("Constats",rfList(row.findings))
    +rfSection("Informations manquantes",rfList(row.missing_facts))
    +rfSection("Autres options",rfList(row.alternatives))
    +rfSection("Passages de référence",links(row.passages));
}

function rfReview(row, links) {
  return rfSettings([["Décision",rfOutcomes[row.decision] || row.decision],["Objet",row.purpose],
    ["Rôle",rfRoleName(row.role)],["Date",formattedDate(row.timestamp)]])
    +rfSection("Motif",rfText(row.reason))+links([row.target]);
}

function rfJudgment(j) {
  return `<li><strong>${escape(rfDimension(j.dimension))} · ${escape(rfOutcomes[j.outcome] || j.outcome)}</strong>
    ${rfText(j.reason)}</li>`;
}

function rfSteps(trace, item, links) {
  const byStep = new Map(trace.steps.map(step=>[step.id,[]]));
  const stepNumbers = new Map(trace.steps.map((step,i)=>[step.id,i+1]));
  const overall = [];
  for (const j of item.findings) {
    const judgmentList = j.dimension==="Réponse documentaire complète" ? overall : byStep.get(j.step_id) || overall;
    judgmentList.push(j);
  }
  const stepCount = `${trace.steps.length} étape${trace.steps.length===1?"":"s"}`;
  const judgmentCount = item.findings.length === 1 ? "1 jugement" :
    item.findings.length ? `${item.findings.length} jugements` : "jugements en attente";
  const steps = trace.steps.map(step=>{
    const judgments = byStep.get(step.id);
    return `<section class="rf-step" data-rf-step-anchor="${escape(step.id)}">
      <h5 tabindex="-1">${stepNumbers.get(step.id)}. ${escape(step.action)}</h5>${rfText(step.output)}
      ${step.depends_on.length ? `<div class="rf-step-links"><strong>Étapes précédentes</strong>
        ${step.depends_on.map(id=>`<button type="button" class="rf-link" data-rf-step="${escape(id)}">Étape ${stepNumbers.get(id)}</button>`).join(" ")}</div>` : ""}
      ${step.passages.length ? `<div class="rf-step-links"><strong>Passages cités</strong>${links(step.passages,"passage")}</div>` : ""}
      ${step.tool_observation ? rfDetails("Observation de l’outil",rfJSON(step.tool_observation)) : ""}
      ${judgments.length ? rfDetails(`Jugements de cette étape (${judgments.length})`,`<ul class="rf-judgments">${judgments.map(rfJudgment).join("")}</ul>`) : ""}
    </section>`;
  }).join("");
  return rfDetails(`Raisonnement · ${stepCount} · ${judgmentCount}`,steps+
    (overall.length ? rfSection(overall.length===1 ? "Jugement sur la réponse" : "Jugements sur la réponse",
      `<ul class="rf-judgments">${overall.map(rfJudgment).join("")}</ul>`) : ""))
    +(item.observations_recorded && item.observations.length ?
      rfDetails(`Observations des outils (${item.observations.length})`,rfJSON(item.observations)) : "");
}

function rfTraceBody(item, links, fiscalTopic) {
  const trace = item.trajectory;
  return (trace.final_answer ? rfDetails("Réponse proposée",
    rfAnswer(trace.final_answer), Boolean(fiscalTopic)) : "") + rfSteps(trace,item,links);
}

function rfRecordBody(item, links, fiscalTopic) {
  const {record:row} = item;
  switch (rfCaseKind(row.kind)) {
    case "case": {
      const input = row.input;
      const facts = input.facts.map(fact=>`<li><strong>${escape(fact.id)}</strong> ${escape(fact.text)}</li>`).join("");
      const ref = item.answer;
      return rfSection("Question",rfText(input.task))
        +rfSettings([["Niveau",rfLevels[row.difficulty_level || "missing"]],["Complexité",row.complexity],
          ["Date d’évaluation",input.assessment_date],["Juridiction",input.jurisdiction]])
        +rfSection("Faits",rfText(input.scope)+`<ul class="rf-copy-list">${facts}</ul>`)
        +rfSection("Sources",links(input.sources))
        +(item.reviewer_access_required ? rfText("Relu par un agent · validation experte en attente")
          +rfText("La lecture de la réponse fiscale requiert une habilitation expert ou relecteur indépendant.") : "")
        +(ref ? rfSection("Réponse",rfList(ref.decisions))
          +rfSection("Raisonnement",rfList(ref.findings)
            +rfSection("Informations manquantes",rfList(ref.missing_facts))
            +rfSection("Autres options",rfList(ref.alternatives))
            +rfSection("Passages cités",links(ref.passages,"passage")))
          +rfText(item.expert_validation ? "Validation experte enregistrée · "+formattedDate(item.expert_validation.timestamp)
            : "Relu par un agent · validation experte en attente")
          +rfDetails("Provenance et relecture",rfSettings([["Lot",item.answer_lot],["Version de la réponse",rfKey(ref)],
            ["Relecture",rfKey(item.answer_review)],["Date",formattedDate(item.answer_review.timestamp)]])
            +rfText(item.answer_review.reason)) : "");
    }
    case "trajectory": return links([rfCasePin(row)])+rfTraceBody(item,links,fiscalTopic);
    case "reference": return links([rfCasePin(row)])+rfReference(row,links);
    case "review": return rfReview(row,links);
    case "judgment": return rfSettings([["Étape",row.step_id],["Contrôle",rfDimension(row.dimension)],
      ["Résultat",rfOutcomes[row.outcome]],["Vérificateur",row.verifier]])
      +rfSection("Motif",rfText(row.reason))+links([row.trajectory,...row.passages]);
    case "knowledge": return rfSection("Connaissance",rfText(row.statement))+rfSection("Périmètre",rfText(row.scope))
      +rfSection("Applicabilité",rfText(row.applicability))+rfSection("Ambiguïtés",rfList(row.ambiguities))
      +rfSection("Passages",links(row.passages));
    case "opportunity": return rfSection("Tâche",rfText(row.question))
      +rfSection("Raisonnement attendu",rfText(row.complexity)+rfList(row.operations))
      +rfSection("Vérification envisagée",rfText(row.verification))+rfSection("Sources",links(row.sources));
    case "passage": return rfSection("Extrait",`<blockquote class="rf-copy">${escape(row.excerpt)}</blockquote>`)
      +rfSettings([["Page physique",row.locator.page],["Repère HTML",row.locator.element_id],["Élément XML",row.locator.xml_element],
        ["Positions du texte",`${row.locator.start}–${row.locator.end}`]])+links([row.source]);
    case "source": return rfSettings([["Édition",rfEditionLabel(row.edition)],["Éditeur",row.publisher],["Juridiction",row.jurisdiction],
      ["Autorité",row.authority]])+externalLink(row.uri,"Ouvrir la source");
    case "vocabulary": return rfSection("Signification",rfText(row.meaning))+rfSection("Distinctions",rfList(row.distinctions))
      +rfSection("Passages",links(row.passages));
    case "typology": return rfSettings([["Dimension",rfTaxGroups[rfDomainDimension(row.dimension)]]])+rfSection("Définition",rfText(row.definition))
      +rfSection("Périmètre",rfText(row.scope))+rfSection("Fiches associées",links([...row.parents,...row.related]));
    case "capability": return rfSection("Contrôle",rfText(row.semantics))+rfSection("Limites",rfText(row.applicability))
      +rfSettings([["Méthode",row.backend],["Version",row.backend_version]]);
    case "model": return rfSection("Sources du modèle",links(row.sources))+rfSection("Lacunes",rfList(row.gaps));
    case "result": return rfSection("Versions proposées",links(Object.keys(row.changes)))
      +Object.entries(row.impact).map(([k,v])=>rfDetails(
        `${({direct:"Impact direct",transitive:"Impact transitif",possible:"Impact possible",unchanged:"Versions inchangées"})[k] || k} (${v.length})`,links(v))).join("")
      +rfSection("Décisions consignées",item.decisions.length ?
        rfList(item.decisions.map(r=>`${r.target} · ${rfOutcomes[r.decision] || r.decision} (${rfRoleName(r.role)})`)) : "<p>En attente.</p>");
    case "release": return rfSettings([["Motif",row.rights_decision],["Date",formattedDate(row.timestamp)]]);
    default: return "";
  }
}

async function renderFoundry(sequence, page, state) {
  const el = document.querySelector(page === "foundry" ? "#rf-content" : "#rf-history");
  el.innerHTML = "<p>Chargement de l’inventaire…</p>";
  try {
    const data = await jsonRequest("/api/foundry");
    if (sequence !== renderSequence) return;
    if (page === "history") rfHistory(el, data, sequence);
    else rfWorkspace(el, data, sequence, state);
  } catch (error) {
    if (sequence === renderSequence) el.textContent = error.message;
  }
}

function rfHistory(el, data, seq) {
  const actionLabels = {recorded:"Dépôt enregistré", submitted:"Dépôt soumis", admitted:"Dépôt admis",
    rejected:"Dépôt rejeté", withdrawn:"Dépôt retiré", needs_clarification:"Précision demandée", no_action:"Clôture sans traitement"};
  const actionLabel = status => actionLabels[status] || rfStates[status] || status;
  const eventTypes = data.demonstration_only ? ["recorded","withdrawn"] : Object.keys(rfStates);
  el.innerHTML = `<p>Journal des actions datées. Un dépôt apparaît ici à chaque événement, par exemple à son enregistrement puis à son retrait.</p>
    <div class="rf-fields">
    ${data.demonstration_only?"":`<label>Mode d’origine<select name="origin">${rfOpt("", "Tous les modes")}${rfOpt("demonstration","Démonstration")}${rfOpt("production","Production")}</select></label>`}
    <label>Type d’événement<select name="status">${rfOpt("", "Tous les événements")}${eventTypes.map(k=>rfOpt(k,actionLabel(k))).join("")}</select></label></div>
    <div class="rf-events"></div><div class="rf-operations"></div>`;
  const update = () => {
    const mode = el.querySelector("[name=origin]")?.value, status = el.querySelector("[name=status]").value;
    const rows = data.receipts.filter(r => (!mode || r.metadata.original_mode === mode) && (!status || r.status === status));
    const ops = data.events.map(e => ({date:e.timestamp,actor:e.actor,subject:e.subject,mode:e.original_mode,status:e.status}))
      .concat(data.releases.map(r=>({date:r.occurred_at,actor:r.actor,subject:r.pin,mode:"production",status:"released"})))
      .filter(e=>(!mode||e.mode===mode)&&(!status||e.status===status)).sort((a,b)=>b.date.localeCompare(a.date));
    el.querySelector(".rf-operations").innerHTML = ops.length ? `<details><summary>Décisions et demandes manuelles (${ops.length})</summary>
      ${ops.map(e=>`<p>${escape(formattedDate(e.date))} · compte ${escape(e.actor)} · ${escape(e.subject)} · ${escape(rfStates[e.status]||e.status)}</p>`).join("")}</details>` : "";
    el.querySelector(".rf-events").innerHTML = rows.map(r => `<details><summary>${escape(formattedDate(r.occurred_at))} ·
      ${escape(actionLabel(r.status))} · #${r.id} · ${escape(rfContributionLabel(r.metadata.category))}</summary>
      <p>${escape(r.actor)} · Version du reçu ${r.version}${data.demonstration_only?"":" · "+rfMode(r.metadata.original_mode)}</p>
      <p>${escape(r.metadata.requested_change)}</p>
      ${data.queue.filter(q=>q.contributions.includes("admission-"+r.id+"@1")).map(q=>`<p>${escape(q.pin)} · ${escape(rfStates[q.state]||q.state)} ${escape(q.result||"")}</p>`).join("")}
      <p>${escape(r.reason)}</p>${r.metadata.source?.filename?`<a href="/api/foundry/documents/${r.id}" download>Pièce jointe · ${escape(r.metadata.source.filename)}</a>`:""}
      ${rfDetails("Détails techniques du dépôt",rfJSON(r.metadata))}</details>`).join("") || "<p>Aucun événement pour cette sélection.</p>";
  };
  if (seq === renderSequence) { el.onchange = update; update(); }
}

function rfWorkspace(el, data, seq, state) {
  const production = data.mode === "production";
  const can = role => data.roles.includes(role);
  const demo = data.demonstration_only;
  const canTarget = row => row && !row.candidate &&
    (row.kind!=="reference" || !demo || data.answer_feedback!==false) &&
    (!row.catalog_prefix || (demo && data.answer_feedback && ["case","reference"].includes(row.kind)));
  const latest = data.receipts.filter((r,i,rows)=> rows.findIndex(other=>other.id===r.id)===i);
  const index = rfCatalog(data);
  const entries = [...index.values()];
  const variantsByBase = new Map();
  for (const row of entries) {
    if (row.kind!=="case" || index.get(row.variant_of)?.kind!=="case") continue;
    if (!variantsByBase.has(row.variant_of)) variantsByBase.set(row.variant_of,[]);
    variantsByBase.get(row.variant_of).push(row);
  }
  const caseRole = row => row?.kind==="case" ?
    (index.has(row.variant_of) ? "Variante" : variantsByBase.has(row.pin) ? "Cas de base" : "") : "";
  const variantsLabel = n => n===1 ? "Voir la variante" : `Voir les ${n} variantes`;
  const registry = entries.filter(r=>r.kind==="typology");
  const kinds = [...new Set(entries.map(r=>r.kind))].sort((a,b)=>
    (rfRecordTypes[a] || a).localeCompare(rfRecordTypes[b] || b,"fr"));
  const sections = {explore:"Explorer",contribute:"Contribuer",follow:"Suivre les demandes"};
  const initial = index.get(state.pin);
  if (state.domain===undefined && initial?.catalog_prefix) {
    state.domain=initial.typology.find(key=>index.get(key)?.dimension==="domain") || "";
  }
  const shortName = row => [row.display,row.secondary].filter(Boolean).join(" · ");
  const options = rows => rows.map(r=>rfOpt(r.pin,rfShort(shortName(r),66)+" — "+r.pin)).join("");
  const matchesTaxonomy=(row,pin)=>row.pin===pin || row.typology.includes(pin);
  const matchesDomain=row=>!state.domain || matchesTaxonomy(row,state.domain);
  const typologyOptions = kind => {
    const available = kind ? new Set(entries.filter(row=>row.kind===kind && matchesDomain(row))
      .flatMap(row=>[row.pin,...row.typology])) : null;
    return Object.entries(rfTaxGroups).filter(([dimension])=>!available || dimension!=="domain").map(([dimension,label])=>{
      const choices = registry.filter(r=>r.dimension===dimension &&
        (available ? available.has(r.pin) : !r.candidate && (demo || !r.catalog_prefix)));
      return choices.length ? `<optgroup label="${escape(label)}">${choices.map(r=>rfOpt(r.pin,r.display)).join("")}</optgroup>` : "";
    }).join("");
  };
  const requests = data.queue.map(q=>rfOpt(q.pin,q.pin+" · "+(q.stale?"Base périmée":(rfStates[q.state]||q.state)))).join("");
  const proposalKinds = demo ? ["new_source","domain","topic","category","problem"] : data.categories.map(rfCategory);
  const natureOptions = (values) => values.map(k=>rfOpt(k,demo && k==="new_source" ? "Source" : rfKinds[k])).join("");
  const proposalOptions = demo ? natureOptions(proposalKinds.slice(0,3)) +
    `<optgroup label="Autres typologies">${natureOptions(proposalKinds.slice(3))}</optgroup>` : natureOptions(proposalKinds);
  el.innerHTML = `<div class="rf-toolbar">
    <p class="rf-mode"><strong>${rfMode(data.mode)}</strong> · ${demo?"Aucun traitement ni entraînement lancé":data.fixture?"Jeu synthétique · circuit de test":"Expertise humaine en attente"}</p></div>
    <section id="rf-explore" class="rf-explorer" aria-label="Explorer l’inventaire">
      <aside class="rf-browser" aria-label="Recherche et liste de fiches">
        <div class="rf-filters">
          <label>Rechercher<input name="search" type="search" placeholder="Titre, contenu ou identifiant"></label>
          <label><span id="rf-domain-label">Domaine</span><select name="domain" aria-labelledby="rf-domain-label"></select></label>
          <label>Affiner par typologie<select name="taxonomy" aria-describedby="rf-tax-hint"></select></label>
          <label id="rf-level-filter">Niveau<select name="level">${rfOpt("","Tous")}${Object.entries(rfLevels).map(([v,label])=>rfOpt(v,label)).join("")}</select></label>
          <p id="rf-tax-hint" class="muted">Sujet, catégorie ou problème</p>
          <details id="rf-type-filter">
            <summary>Choisir un type de fiche</summary>
            <label>Type de fiche<select name="kind">${kinds.map(k=>rfOpt(k,rfRecordTypes[k]||k)).join("")}</select></label>
          </details>
        </div>
        <p id="rf-result-count" class="rf-count" role="status"></p><ul id="rf-record-list" aria-label="Fiches"></ul>
        <button type="button" data-rf-more hidden>Afficher plus de fiches</button>
      </aside>
      <article class="rf-inspector" aria-label="Détail de la fiche">
        <button type="button" data-rf-back class="rf-link" hidden></button>
        <div id="rf-detail" aria-live="polite"></div>
      </article>
    </section>
    <section id="rf-contribute" class="rf-panel" hidden><h2>Déposer une contribution</h2>
    <p id="rf-contribution-target" class="rf-notice" hidden></p>
    <form id="rf-submit">
    <label>Nature<select name="category">${proposalOptions}</select></label>
    <p id="rf-no-target" class="muted" hidden>Aucune version à viser pour cette proposition.</p>
    <div id="rf-target-fields" class="rf-fields" hidden>
      <label>Rechercher une version<input id="rf-target-search" type="search" placeholder="Titre ou identifiant"></label>
      <label><span id="rf-target-label">Versions visées</span><select name="targets" multiple></select></label>
    </div>
    <p id="rf-target-note" class="muted" role="status" hidden></p>
    <div id="rf-source" hidden>
      <label>Titre de la source<input name="title" required maxlength="200"></label>
      <label>Éditeur<input name="issuer" required maxlength="120"></label>
      <label>Édition<input name="edition" required maxlength="100"></label>
      <label>Fournir la source<select name="source_mode">${rfOpt("file",demo?"Joindre un PDF":"Joindre un PDF, un HTML ou un XML")}${rfOpt("url","Indiquer une URL")}</select></label>
      <label id="rf-source-file">${demo?"PDF":"Original PDF, HTML ou XML"}<input name="file" type="file" accept="${demo?".pdf":".pdf,.html,.htm,.xml"}" required></label>
      <label id="rf-source-url" hidden>Référence URL<input name="url" type="url" required maxlength="2048"></label>
    </div>
    <details><summary>Associer une typologie (facultatif)</summary>
    <label>Liens de typologie<select name="typology" multiple>${typologyOptions()}</select></label></details>
    <label><span id="rf-change-label">Changement ou avis</span><textarea name="requested_change" required maxlength="4000"></textarea></label>
    <label>Justification<textarea name="rationale" required maxlength="4000"></textarea></label>
    <label>Confidentialité<select name="sensitivity">${rfOpt("synthetic","Synthétique")}${rfOpt("cleared","Anonymisée et autorisée")}${rfOpt("restricted","Restreinte · traitement bloqué")}</select></label>
    <label>Droits<select name="rights_status">${rfOpt("unresolved","À établir")}${rfOpt("restricted","Ingénierie et revue internes autorisées")}</select></label>
    <label id="rf-rights-basis" hidden>Fondement des droits<input name="rights_basis" maxlength="1000" disabled></label>
    <p id="rf-rights-pending" class="muted">Vous pouvez enregistrer le dépôt. Les droits restent à établir avant son traitement.</p>
    <p class="muted">${production?"Le dépôt est soumis à qualification.":"Le dépôt ne modifie pas l’inventaire."}</p>
    <div class="form-actions"><button type="button" data-rf-return hidden>Revenir à la fiche</button>
    <button class="primary" type="submit">Enregistrer le dépôt</button></div></form></section>
    <section id="rf-follow" class="rf-panel" hidden><h2>Suivre les demandes</h2>
    ${demo?"":`<p>Version courante ${rfLink(data.base,"Ouvrir "+data.base)} · ingénierie et revue internes</p>`}
    ${data.releases.some(r=>r.pin!==data.base) ? rfDetails("Versions antérieures",
      data.releases.filter(r=>r.pin!==data.base).map(r=>rfLink(r.pin)).join(" ")) : ""}
    <p>Dernier état de chaque dépôt et actions disponibles. Pour retrouver les étapes passées,
    <a href="/?page=history">voir le journal des événements</a>.</p>
    ${data.queue.length?`<section class="rf-request-panel"><h3>Demandes manuelles</h3>
      <label>Demande<select id="rf-request">${requests}</select></label><div id="rf-queue"></div></section>`:""}
    <details${latest.length&&!data.queue.length?" open":""}><summary>État actuel des dépôts (${latest.length})</summary>
    ${!latest.length ? "<p>Aucune proposition visible pour ce compte.</p>" : ""}
    <form id="rf-qualify"><label>Proposition<select name="receipt">${latest.map(r=>rfOpt(r.id,`#${r.id} v${r.version} · ${rfContributionLabel(r.metadata.category)} · ${rfStates[r.status]}`)).join("")}</select></label>
    <div id="rf-receipt-detail"></div>
    <label>Motif du retrait ou de la décision<input name="reason" required></label>
    ${production && can("admission")?`<label>Autorité documentaire<input name="authority"></label><label>Juridiction<input name="jurisdiction"></label>
    <label>Copie locale de l’édition référencée<input type="file" name="capture" accept=".pdf,.html,.htm,.xml"></label>
    <button value="promote">Promouvoir ce dépôt</button>
    ${["admitted","needs_clarification","rejected","no_action"].map(k=>`<button value="${k}">${rfStates[k]}</button>`).join(" ")}`:""}
    <button value="withdraw">Retirer ce dépôt</button></form></details>
    ${!demo&&user.admin?`<form id="rf-mode"><button>Passer en ${production?"Démonstration":"Production"}</button></form>`:""}
    ${production&&can("authorize")?rfDetails("Autoriser une demande manuelle",latest.some(r=>r.status==="admitted")?`<form id="rf-auth">
    <label>Contribution admise<select name="admitted">${latest.filter(r=>r.status==="admitted").map(r=>rfOpt(r.id,"#"+r.id+" · "+rfContributionLabel(r.metadata.category))).join("")}</select></label>
    <label>Contrat de travail · entrées, opérations, sorties, limites et revue<textarea name="contract" rows="16" required></textarea></label>
    <button>Autoriser la demande</button></form>`:"<p>Il faut d’abord admettre une contribution.</p>"):""}
    ${demo||data.queue.length?"":"<p>Aucune demande manuelle visible pour ce compte.</p>"}</section>`;
  const $ = selector => el.querySelector(selector);
  const action = async (name, fields, refresh=true) => {
    const response = await jsonRequest("/api/foundry/"+name,fields);
    if (seq !== renderSequence) return;
    if (refresh) {
      announce(response.status ? rfStates[response.status] :
        "Enregistré · "+(response.release||response.review||response.request||rfMode(response.mode||data.mode)));
      if (name==="submit") {
        state.view="follow";
        state.receipt=String(response.id || "");
        history.replaceState(null,"",route({page:"follow",depot:state.receipt}));
      } else if (name==="promote" && response.id) state.receipt=String(response.id);
      else if (name==="authorize" && response.request) state.request=response.request;
      renderFoundry(seq,"foundry",state);
    }
    return response;
  };
  const handle = (form, callback) => {
    if (form) form.onsubmit = async event => {
      event.preventDefault();
      const button = event.submitter;
      const returnButton = form.querySelector("[data-rf-return]");
      button.disabled=true;
      if (returnButton) returnButton.disabled=true;
      try { await callback(new FormData(form),button.value); }
      catch (error) { if (seq===renderSequence) announce(error.message); }
      finally {
        button.disabled=false;
        if (returnButton) returnButton.disabled=false;
      }
    };
  };
  const explorer=$("#rf-explore"), detail=$("#rf-detail"), list=$("#rf-record-list");
  const narrow=()=>window.matchMedia("(max-width: 720px)").matches;
  const focusHeading=()=>detail.querySelector("h3")?.focus({preventScroll:true});
  const setView=(view, focus=false)=>{
    state.view=view;
    for (const key of Object.keys(sections)) $("#rf-"+key).hidden=key!==view;
    updateFoundryNav(view);
    if (focus) {
      const heading = $("#rf-"+view).querySelector("h2") || $("[name=search]");
      if (heading.tagName==="H2") heading.tabIndex=-1;
      heading.focus();
    }
  };
  const showPosition=()=>{
    const back=$("[data-rf-back]");
    back.hidden=!state.trail.length && !state.mobileDetail;
    back.classList.toggle("rf-mobile-only",!state.trail.length);
    back.textContent=state.trail.length ?
      (state.trail.at(-1).view==="follow" ? "← Retour aux demandes" : "← Retour à la fiche précédente") : "← Retour à la liste";
    explorer.classList.toggle("rf-show-detail",state.mobileDetail);
    list.querySelectorAll("[data-rf-record]").forEach(button=>{
      if (button.dataset.rfRecord===state.pin) {
        button.setAttribute("aria-current","true");
        const group=button.closest(".rf-case-variants");
        if (group) group.open=true;
      }
      else button.removeAttribute("aria-current");
    });
  };
  const links=(pins,kind)=>pins.length ? `<div class="rf-links">${pins.map((pin,i)=>{
    const row=index.get(pin);
    let label = row ? `${rfRecordTypes[row.kind] || "Fiche"} · ${shortName(row)}` : pin;
    if (kind==="passage") label = `Passage ${i+1}${row ? " · "+rfShort(row.label,42) : ""}`;
    return rfLink(pin,label);
  }).join("")}</div>` : "";
  const caseLineage = entry => {
    if (!entry || entry.kind!=="case") return "";
    const base=index.get(entry.variant_of);
    if (base) return `<div class="rf-notice"><p>Variante de « ${escape(base.display)} »</p>
      ${rfLink(base.pin,"Voir le cas de base")}</div>`;
    const variants=variantsByBase.get(entry.pin);
    return variants ? rfDetails(variantsLabel(variants.length),
      `<ul class="rf-copy-list">${variants.map(row=>`<li>${rfLink(row.pin,row.display)}</li>`).join("")}</ul>`) : "";
  };
  const active=()=>seq===renderSequence && el.contains(detail);
  const scopedLinks = entry => (pins,kind) => {
    const prefix=entry?.candidate ? "candidate/" : entry?.catalog_prefix;
    return links(prefix ? pins.map(pin=>prefix+pin).filter(pin=>index.has(pin)) : pins,kind);
  };
  const contributeButton = (entry, label) => canTarget(entry) ?
    `<button type="button" class="primary" data-rf-contribute="${escape(entry.pin)}">${label}</button>` : "";
  let detailSeq=0, renderedPin;
  async function inspect(pin, focus=false, scroll=focus, restore=null) {
    showPosition();
    if (renderedPin===pin) {
      if (focus) focusHeading();
      if (scroll) explorer.scrollIntoView({block:"start"});
      return;
    }
    renderedPin=pin;
    const n=++detailSeq;
    detail.innerHTML=pin ? '<p role="status">Chargement de la fiche…</p>'
      : '<p>Aucune fiche ne correspond à la recherche et aux filtres.</p>';
    if (!pin) return;
    try {
      const entry=index.get(pin);
      const item=entry?.candidate ? {record:entry.candidate,links:[]} : await rfRead(pin);
      if (!active() || n!==detailSeq) return;
      const {record:row,disposition:d}=item;
      const kind=rfCaseKind(row.kind);
      const type=rfRecordTypes[kind] || "Fiche";
      const title=entry?.display || type;
      const subtitle=[caseRole(entry),entry?.secondary,kind!=="case" && !entry?.catalog_prefix && rfKey(row),
        d?.affectation==="evaluation" && "Réservé à l’évaluation"].filter(Boolean).join(" · ");
      const bodyLinks = scopedLinks(entry);
      const answerEntry=item.answer && index.get((entry?.catalog_prefix || "")+rfKey(item.answer));
      const status=rfCaseKind(row.kind)!=="case" && d?.reserves.length ? '<span class="rf-status">Revue ciblée</span>' : "";
      detail.innerHTML=`<header class="rf-record-header">
        <div>${title!==type ? `<p class="rf-record-type">${escape(type)}</p>` : ""}<h3 tabindex="-1">${escape(title)}</h3>
        <p class="muted rf-record-id">${escape(subtitle)} ${status}</p></div>
        ${answerEntry || item.reviewer_access_required ? "" : contributeButton(entry,"Contribuer à cette fiche")}</header>
        ${caseLineage(entry)}
        ${rfRecordBody(item,bodyLinks,entry?.fiscalTopic)}
        ${answerEntry ? contributeButton(answerEntry,"Donner un avis sur cette réponse") : ""}
        ${item.links.length ? rfDetails(`Versions liées (${item.links.length})`,links(item.links)) : ""}
        ${rfDetails("Données techniques et droits",
          (kind==="case" ? rfSettings([["Identifiant de version",rfKey(row)]]) : "")+rfJSON(row))}`;
      if (restore) {
        [...detail.querySelectorAll("details")].forEach((panel,index)=>{ panel.open=restore.open.includes(index); });
      }
      if (scroll) explorer.scrollIntoView({block:"start"});
      const returnLink=restore && [...detail.querySelectorAll("[data-rf-pin]")].find(link=>link.dataset.rfPin===restore.link && link.offsetHeight);
      if (returnLink) returnLink.focus();
      else if (focus) focusHeading();
    } catch(error) {
      if (active() && n===detailSeq) {
        renderedPin=undefined;
        detail.textContent=error.message;
      }
    }
  }
  const searchTerms=query=>normalize(query.trim()).split(/\s+/);
  const matchesSearch=(row,terms)=>terms.every(term=>row.search.includes(term));
  function rowsMatching() {
    const terms=searchTerms(state.search);
    return entries.filter(row=>row.kind===state.kind &&
      matchesDomain(row) &&
      (!state.tax || matchesTaxonomy(row,state.tax)) &&
      (row.kind!=="case" || !state.level || (row.difficulty_level || "missing")===state.level) && matchesSearch(row,terms));
  }
  function drawList(rows) {
    const unit=state.kind==="case" ? "cas pratique" : "fiche";
    const countLabel=rows.length===1 ? unit : state.kind==="case" ? "cas pratiques" : "fiches";
    $("#rf-result-count").textContent=`${rows.length} ${countLabel}`;
    const expanded=new Set([...list.querySelectorAll("details[open]")].map(panel=>panel.dataset.rfCaseBase));
    const pageRows=rows.slice(0,state.limit);
    const pagePins=new Set(pageRows.map(row=>row.pin));
    const choice=row=>{
      const meta=[caseRole(row),row.secondary,row.kind!=="case" && !row.catalog_prefix &&
        (row.candidate ? rfKey(row.candidate) : row.pin)].filter(Boolean).join(" · ");
      return `<button type="button" class="rf-record-choice" data-rf-record="${escape(row.pin)}">
        <strong>${escape(row.display)}</strong>
        ${meta ? `<span class="rf-list-meta">${escape(meta)}</span>` : ""}</button>`;
    };
    list.innerHTML=pageRows.filter(row=>!pagePins.has(row.variant_of)).map(row=>{
      const variants=(variantsByBase.get(row.pin) || []).filter(child=>pagePins.has(child.pin));
      if (!variants.length) return `<li>${choice(row)}</li>`;
      const open=expanded.has(row.pin) || Boolean(state.search.trim()) ||
        variants.some(child=>child.pin===state.pin);
      return `<li>${choice(row)}<details class="rf-case-variants" data-rf-case-base="${escape(row.pin)}"${open?" open":""}>
        <summary>${variantsLabel(variants.length)}</summary>
        <ul>${variants.map(child=>`<li>${choice(child)}</li>`).join("")}</ul>
      </details></li>`;
    }).join("");
    $("[data-rf-more]").hidden=rows.length<=state.limit;
    showPosition();
  }
  function filter(reset=false) {
    if (reset) {
      state.trail=[];
      state.mobileDetail=false;
      state.limit=rfPageSize;
    }
    const rows=rowsMatching();
    const pins=new Set(rows.map(row=>row.pin));
    if (!pins.has(state.selected)) state.selected=rows.find(row=>!pins.has(row.variant_of))?.pin || "";
    if (reset || !state.pin || (!state.trail.length && !rows.some(row=>row.pin===state.pin))) state.pin=state.selected;
    drawList(rows);
    if (!narrow() || state.mobileDetail) inspect(state.pin);
  }
  const kindInput=$("[name=kind]"), taxInput=$("[name=taxonomy]"), searchInput=$("[name=search]");
  const kindFilter=$("#rf-type-filter");
  function showKindFilter() {
    const type=kindInput.value;
    kindFilter.querySelector("summary").textContent="Choisir un type de fiche" +
      (type && type!=="case" ? " · "+(rfRecordTypes[type]||type) : "");
  }
  const domainInput=$("[name=domain]");
  domainInput.innerHTML=rfOpt("","Toutes")+registry.filter(row=>row.dimension==="domain"&&!row.candidate &&
    entries.some(entry=>entry.kind==="case" && matchesTaxonomy(entry,row.pin)))
    .map(row=>rfOpt(row.pin,row.display)).join("");
  domainInput.value=state.domain || "";
  function refreshTaxonomy(selected) {
    taxInput.innerHTML=rfOpt("","Tous")+typologyOptions(state.kind);
    taxInput.value=selected;
    if (taxInput.selectedIndex===-1) taxInput.value="";
  }
  kindInput.value=kinds.includes(state.kind)?state.kind:kinds[0];
  kindFilter.open=Boolean(kindInput.value && kindInput.value!=="case");
  showKindFilter();
  const levelInput=$("[name=level]");
  levelInput.value=state.level || "";
  $("#rf-level-filter").hidden=kindInput.value!=="case";
  state.kind=kindInput.value;
  state.domain=domainInput.value;
  refreshTaxonomy(state.tax);
  state.tax=taxInput.value;
  searchInput.value=state.search;
  function updateFilters() {
    const scopeChanged=state.kind!==kindInput.value || state.domain!==domainInput.value;
    state.kind=kindInput.value;
    showKindFilter();
    state.domain=domainInput.value;
    if (scopeChanged) refreshTaxonomy(taxInput.value);
    state.tax=taxInput.value;
    state.search=searchInput.value;
    state.level=levelInput.value;
    $("#rf-level-filter").hidden=state.kind!=="case";
    filter(true);
  }
  kindInput.onchange=domainInput.onchange=taxInput.onchange=levelInput.onchange=searchInput.oninput=updateFilters;
  const sourceForm=$("#rf-submit"), fields=sourceForm.elements;
  const targets=fields.targets, targetSearch=$("#rf-target-search"), targetNote=$("#rf-target-note");
  const depositFields=()=>rfDepositFields[fields.category.value] || {};
  const returnButton=$("[data-rf-return]");
  let contributionOrigin=null;
  let contextTarget = "";
  const acceptsTarget=(spec,row)=>canTarget(row) && (!demo || !contextTarget || row.pin===contextTarget) &&
    (!spec.kinds || spec.kinds.includes(row.kind));
  const selectedTargets=()=>[...targets.selectedOptions].map(option=>option.value).filter(Boolean);
  function showTargets(pins) {
    const box=$("#rf-contribution-target");
    box.hidden=!pins.length;
    box.textContent=pins.length===1 ?
      `${rfRecordTypes[index.get(pins[0]).kind] || "Fiche"} · ${shortName(index.get(pins[0]))} — ${pins[0]}` :
      `${pins.length} versions visées`;
  }
  function updateTargets(pins) {
    const spec=depositFields();
    const selected=new Set(pins);
    const terms=searchTerms(targetSearch.value);
    const available=entries.filter(row=>acceptsTarget(spec,row) && (selected.has(row.pin) || matchesSearch(row,terms)));
    targets.innerHTML=(spec.single ? rfOpt("","Choisir une édition") : "")+options(available);
    if (spec.single) targets.value=pins[0] || "";
    else for (const option of targets.options) option.selected=selected.has(option.value);
    showTargets(pins);
  }
  function showDocumentFields() {
    const documentRequired=Boolean(depositFields().document);
    const asFile=fields.source_mode.value==="file";
    $("#rf-source").hidden=!documentRequired;
    for (const name of ["title","issuer","edition","source_mode"]) fields[name].disabled=!documentRequired;
    $("#rf-source-file").hidden=!asFile;
    $("#rf-source-url").hidden=asFile;
    fields.file.disabled=!documentRequired || !asFile;
    fields.url.disabled=!documentRequired || asFile;
  }
  function updateDeposit(previous, report=false) {
    const spec=depositFields();
    const hasTargets=spec.kinds?.length!==0;
    $("#rf-no-target").hidden=hasTargets;
    $("#rf-target-fields").hidden=!hasTargets || Boolean(demo && contextTarget);
    $("#rf-target-label").textContent=spec.single ? "Édition à remplacer" : "Versions visées";
    $("#rf-change-label").textContent=spec.title || "Changement ou avis";
    targetSearch.value="";
    targetSearch.disabled=targets.disabled=!hasTargets;
    targets.required=hasTargets;
    targets.multiple=!spec.single;
    let pins=previous.filter(pin=>acceptsTarget(spec,index.get(pin)));
    let note="";
    const removed=previous.length-pins.length;
    if (report && removed) note=removed===1 ? "1 cible incompatible a été retirée." :
      `${removed} cibles incompatibles ont été retirées.`;
    if (spec.single && pins.length>1) {
      note=[note,"Plusieurs éditions étaient sélectionnées. Choisissez une seule édition à remplacer."].filter(Boolean).join(" ");
      pins=[];
    }
    targetNote.hidden=!note;
    targetNote.textContent=note;
    updateTargets(pins);
    showDocumentFields();
  }
  targetSearch.oninput=()=>updateTargets(selectedTargets());
  targets.onchange=()=>{
    showTargets(selectedTargets());
    targetNote.hidden=true;
    targetNote.textContent="";
  };
  fields.category.onchange=()=>updateDeposit(selectedTargets(),true);
  fields.source_mode.onchange=showDocumentFields;
  const updateRights=()=>{
    const needsBasis=fields.rights_status.value==="restricted";
    $("#rf-rights-basis").hidden=!needsBasis;
    $("#rf-rights-pending").hidden=needsBasis;
    fields.rights_basis.disabled=!needsBasis;
    fields.rights_basis.required=needsBasis;
  };
  fields.rights_status.onchange=updateRights;
  updateRights();
  updateDeposit([]);
  el.onclick=event=>{
    const button=event.target.closest("button");
    if (!button) return;
    if (button.hasAttribute("data-rf-record")) {
      state.pin=state.selected=button.dataset.rfRecord;
      state.trail=[];
      state.mobileDetail=true;
      inspect(state.pin,true,narrow() || explorer.getBoundingClientRect().top<0);
    } else if (button.hasAttribute("data-rf-pin")) {
      const pin=button.dataset.rfPin;
      if (state.view==="explore" && pin===state.pin) return;
      const open=[...detail.querySelectorAll("details")].flatMap((panel,index)=>panel.open?[index]:[]);
      state.trail.push({pin:state.pin,view:state.view,mobile:state.mobileDetail,open,link:pin});
      state.pin=pin;
      state.mobileDetail=true;
      setView("explore");
      inspect(pin,true);
    } else if (button.hasAttribute("data-rf-back")) {
      const parent=state.trail.pop();
      if (parent) {
        state.pin=parent.pin;
        state.mobileDetail=parent.mobile;
        setView(parent.view,parent.view!=="explore");
        inspect(state.pin,parent.view==="explore",parent.view==="explore",parent.view==="explore"?parent:null);
      } else {
        state.mobileDetail=false;
        showPosition();
        [...list.querySelectorAll("[data-rf-record]")].find(row=>row.dataset.rfRecord===state.selected)?.focus();
      }
    } else if (button.hasAttribute("data-rf-more")) {
      const rows=rowsMatching();
      const next=rows[state.limit]?.pin;
      state.limit+=rfPageSize;
      drawList(rows);
      const choice=[...list.querySelectorAll("[data-rf-record]")].find(entry=>entry.dataset.rfRecord===next);
      const group=choice?.closest(".rf-case-variants");
      if (group) group.open=true;
      choice?.focus();
    } else if (button.hasAttribute("data-rf-step")) {
      const anchor=[...detail.querySelectorAll("[data-rf-step-anchor]")].find(step=>step.dataset.rfStepAnchor===button.dataset.rfStep);
      anchor?.querySelector("h5")?.focus();
    } else if (button===returnButton && contributionOrigin) {
      const {trigger, scroll}=contributionOrigin;
      contributionOrigin=null;
      contextTarget="";
      fields.category.innerHTML=proposalOptions;
      sourceForm.reset();
      updateRights();
      updateDeposit([]);
      returnButton.hidden=true;
      announce();
      setView("explore");
      window.scrollTo(0,scroll);
      trigger.focus({preventScroll:true});
    } else if (button.hasAttribute("data-rf-contribute")) {
      const row=index.get(button.dataset.rfContribute);
      if (!canTarget(row)) return;
      contributionOrigin={trigger:button,scroll:window.scrollY};
      returnButton.hidden=false;
      const category=({case:"case_correction",reference:"case_correction",trajectory:"trajectory_correction",
        model:"knowledge_correction",knowledge:"knowledge_correction",vocabulary:"knowledge_correction",source:"revised_source"})[row.kind] || "positive_review";
      if (demo) {
        contextTarget=row.pin;
        fields.category.innerHTML=row.kind==="source" ? rfOpt(category,rfKinds[category]) :
          rfOpt("positive_review","Avis favorable")+rfOpt(row.kind==="reference" || category==="positive_review"?"negative_review":category,"Signaler un point à corriger");
      }
      fields.category.value=demo && row.kind!=="source" ? "positive_review" : category;
      updateDeposit([row.pin]);
      setView("contribute",true);
    }
  };
  setView(state.view);
  if (state.pin && state.mobileDetail && !initial) {
    drawList(rowsMatching());
    detail.textContent="Version introuvable.";
  } else filter();
  async function fileData(file, source) {
    if (!file.size||file.size>15*1024*1024) throw new Error("Taille de fichier invalide.");
    const encoded=await new Promise((resolve,reject)=>{const r=new FileReader();r.onload=()=>resolve(r.result.split(",")[1]);r.onerror=reject;r.readAsDataURL(file);});
    return {...source,mode:"file",filename:file.name,content:encoded};
  }
  handle(sourceForm, async f=>{
    const payload=Object.fromEntries(["category","requested_change","rationale","sensitivity","rights_status"].map(k=>[k,f.get(k)]));
    payload.category=rfStoredCategory(payload.category);
    if (f.has("rights_basis")) payload.rights_basis=f.get("rights_basis");
    payload.targets=f.getAll("targets"); payload.typology=f.getAll("typology");
    if (depositFields().document) {
      const source={title:f.get("title"),issuer:f.get("issuer"),version:f.get("edition"),language:"fr"};
      payload.source=f.get("source_mode")==="file" ? await fileData(f.get("file"),source) : {...source,mode:"url",url:f.get("url")};
    }
    await action("submit",payload);
  });
  handle($("#rf-mode"),()=>action("mode",{mode:production?"demonstration":"production"}));
  const qualifier=$("#rf-qualify");
  const eligibleActions=()=>{
    const r=latest.find(r=>r.id===Number(qualifier.elements.receipt.value));
    state.receipt=r ? String(r.id) : "";
    $("#rf-receipt-detail").innerHTML=r ? `<div class="rf-notice" id="depot-${r.id}">
      <strong>${escape(rfStates[r.status]||r.status)}</strong>
      <p>${escape(r.metadata.requested_change)}</p>
      ${r.metadata.targets?.length ? `<p>Version visée · ${escape(r.metadata.targets.map(pin=>rfUnprefixed(index.get(pin) || {pin})).join(" · "))}</p>` : ""}
      ${Object.values({...r.metadata.answer_versions,...r.metadata.published_links}).map(link=>
        rfSettings([["Lot",link.lot],["SHA-256",link.sha256]])).join("")}
      ${r.metadata.source?.title ? `<p>Source · ${escape(r.metadata.source.title)}</p>` : ""}
      ${r.metadata.source?.filename ? `<a href="/api/foundry/documents/${r.id}" download>Pièce jointe · ${escape(r.metadata.source.filename)}</a>` : ""}
      </div>` : "";
    for (const button of qualifier.querySelectorAll("button")) {
      const open=r&&!["no_action","withdrawn","rejected"].includes(r.status);
      if (button.value==="withdraw") button.disabled=!open||!(user.admin||r.user_id===user.id);
      else if (button.value==="promote") button.disabled=!open||r.status!=="recorded"||
        latest.some(p=>p.metadata.promotion_of?.id===r.id);
      else button.disabled=!open||!["submitted","needs_clarification"].includes(r.status);
    }
  };
  if (latest.some(r=>String(r.id)===state.receipt)) qualifier.elements.receipt.value=state.receipt;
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
    if (data.queue.some(q=>q.pin===state.request)) $("#rf-request").value=state.request;
    const show=()=>{
      const q=data.queue.find(q=>q.pin===$("#rf-request").value);
      state.request=q.pin;
      const status=q.stale?"Base périmée · réconciliation requise":(rfStates[q.state]||q.state);
      $("#rf-queue").innerHTML=`<div class="rf-notice"><strong>${escape(status)}</strong>
        <p>Base de la demande ${rfLink(q.base)}</p>
        ${q.result?rfLink(q.result,"Examiner le résultat et l’impact"):""}</div>
        ${production&&q.needs_recheck&&can("authorize")?'<form id="rf-check"><button>Revérifier l’autorisation</button></form>':""}
        ${production&&!q.stale&&!q.needs_recheck&&can("operator")&&q.state==="authorized"?'<form id="rf-run"><button value="bundle">Télécharger la demande et ses entrées</button> <button value="execution">Déclarer le lancement manuel</button></form>':""}
        ${production&&!q.stale&&!q.needs_recheck&&can("operator")&&q.state==="running"?'<form id="rf-import"><label>Résultat et versions · JSON<input type="file" name="bundle" accept=".json" required></label><button>Importer pour revue</button></form>':""}
        ${production&&!q.stale&&!q.needs_recheck&&q.state==="result_received"?`<form id="rf-review"><h4>Consigner la revue</h4>
        <label>Version examinée<input name="target" required></label>
        <label>Habilitation<select name="role">${data.roles.filter(r=>["owner","expert","independent_reviewer"].includes(r)).map(r=>rfOpt(r,rfRoleName(r))).join("")}</select></label>
        <label>Objet de la revue<input name="purpose" value="review" required></label><label>Décision<select name="decision">${["accepted","revise","rejected","pending"].map(v=>rfOpt(v,rfOutcomes[v])).join("")}</select></label>
        <label>Motif<input name="reason" required></label><label>Décision à corriger (facultatif)<input name="previous"></label><button class="primary">Consigner la revue</button></form>
        ${can("release")?`<form id="rf-release"><h4>Validation interne</h4><label>Décisions à retenir (versions séparées par des espaces)<textarea name="reviews">${escape(q.reviews.join(" "))}</textarea></label>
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

function updateFoundryNav(view) {
  for (const link of document.querySelectorAll("[data-page]")) {
    if (link.dataset.page===view) link.setAttribute("aria-current","page");
    else link.removeAttribute("aria-current");
  }
}

function resetWorkspace() {
  for (const id of ["foundry","history","faq"]) document.getElementById(id).hidden=true;
  for (const id of ["rf-content","rf-history"]) document.getElementById(id).replaceChildren();
}

function loadWorkspace() {}

function render() {
  if (!user) return;
  const params=new URLSearchParams(location.search);
  const page=params.get("page");
  const view=["contribute","follow","history","faq"].includes(page) ? page : "explore";
  document.querySelector("#foundry").hidden=["history","faq"].includes(view);
  document.querySelector("#history").hidden=view!=="history";
  document.querySelector("#faq").hidden=view!=="faq";
  updateFoundryNav(view);
  const seq=++renderSequence;
  if (view==="faq") return;
  if (view==="history") return renderFoundry(seq,"history");
  const caseKey=params.get("case") || params.get("scenario");
  const pin=caseKey && /^df-\d+[a-z]@\d+$/.test(caseKey) ? "fiscal/"+caseKey : caseKey || "";
  renderFoundry(seq,"foundry",{
    view,kind:"case",search:"",tax:"",selected:pin,pin,mobileDetail:Boolean(pin),
    limit:rfPageSize,trail:[],request:"",receipt:params.get("depot") || ""
  });
}

start();
