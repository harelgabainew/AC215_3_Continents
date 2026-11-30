const DATA = JSON.parse(document.getElementById('preview-data').textContent);
const $ = id => document.getElementById(id);
const esc = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const readable = value => String(value ?? '').replaceAll('_', ' ');
const badge = (text, tone='neutral') => `<span class="badge ${tone}">${esc(text)}</span>`;
const button = (label, action, id='', cls='quiet') => `<button class="${cls}" data-action="${action}" data-id="${esc(id)}">${label}</button>`;
const technical = (value, label) => `<details><summary>${esc(label)}</summary><pre>${esc(JSON.stringify(value, null, 2))}</pre></details>`;
let screen='claim', mode='after', scenario='claim', phone=false, observer;
const stanceNames={supports:'Supports main post', refutes:'Opposes main post', mixed:'Mixed position', neutral:'Neutral position', unclear:'Position unclear'};
const contentNames={argument:'Argument', factual_assertion:'Factual statement', opinion:'Opinion', question:'Question', reaction:'Reaction'};
// Assigned examples only. These are never used as recorded Jev output or verified facts.
const demoRecords=[
  {source:{id:'demo-post',author:'Post author',text:'The central bank should cut interest rates.',reply_to:null},classification:{status:'complete',stance:'supports',content_types:['opinion'],inflammatory_present:false,uncertainties:[]}},
  {source:{id:'demo-a',author:'Alex',text:'I support a cut. Borrowing costs are high, and I think relief would help households.',reply_to:'demo-post'},classification:{status:'complete',stance:'supports',content_types:['argument','factual_assertion','opinion'],inflammatory_present:false,uncertainties:[]}},
  {source:{id:'demo-b',author:'Sam',text:'I oppose that policy. You are an idiot. Prices rose last year.',reply_to:'demo-post'},classification:{status:'complete',stance:'refutes',content_types:['opinion','factual_assertion','reaction'],inflammatory_present:true,uncertainties:[]}},
  {source:{id:'demo-c',author:'Jordan',text:'It could help borrowers, but I think it would be unfair to savers.',reply_to:'demo-post'},classification:{status:'complete',stance:'mixed',content_types:['opinion','factual_assertion'],inflammatory_present:false,uncertainties:[]}},
  {source:{id:'demo-d',author:'Taylor',text:'Sure, that worked beautifully last time…',reply_to:'demo-post'},classification:{status:'partial',stance:'unclear',content_types:['reaction'],inflammatory_present:null,uncertainties:['stance: model_selected_unclear','inflammatory_present: model_selected_unclear']}},
  {source:{id:'demo-e',author:'Casey',text:'What period are we talking about?',reply_to:'demo-post'},classification:{status:'unavailable',stance:'unclear',content_types:[],inflammatory_present:null,uncertainties:['classification not available']}},
];
const findRecord = id => [...DATA.job.result.sources,...demoRecords].find(r=>r.source.id===id);
function sourceName(id) {
  const records=id.startsWith('demo-')?demoRecords:DATA.job.result.sources;
  const i=records.findIndex(r=>r.source.id===id);
  return i<0?'Contribution':`${records[i].source.author} · ${i===0?'Main post':`Comment ${i}`}`;
}
function facts(analysis,source) {
  return (analysis?.argument?.statements??[]).map((statement,index)=>{
    const execution=analysis.executions?.find(e=>e.statement_id===statement.id);
    const fact=analysis.claim_results?.find(f=>f.claim.claim_id===execution?.result_id);
    const bound=!source||source.mentions?.some(m=>m.statement_id===statement.id&&m.binding_status==='bound');
    return {statement,execution,fact,bound,index};
  });
}
function status(row) {
  if(!row.bound) return ['Attribution unresolved','warn'];
  if(row.fact) return row.fact.verdict==='SUPPORTED'?['Supported','ok']:row.fact.verdict==='REFUTED'?['Refuted','bad']:['No conclusion','warn'];
  const s=row.execution?.status;
  return s==='needs_clarification'?['Needs clarification','warn']:s==='skipped'?['Outside numerical scope','neutral']:s==='provider_error'?['Service unavailable','warn']:[readable(s||'Not checked'),'warn'];
}
function totals(rows) {
  return {total:rows.length,done:rows.filter(r=>r.bound&&r.fact).length,supported:rows.filter(r=>r.bound&&r.fact?.verdict==='SUPPORTED').length,refuted:rows.filter(r=>r.bound&&r.fact?.verdict==='REFUTED').length,clarify:rows.filter(r=>r.execution?.status==='needs_clarification').length,skipped:rows.filter(r=>r.execution?.status==='skipped').length};
}
function hasFieldIssue(c,field) {return c.status==='unavailable'||(c.uncertainties??[]).some(s=>s.startsWith(`classification:${field}:`)||s.startsWith(`${field}:`))}
function classificationTags(c,main=false) {
  if(c.status==='unavailable') return badge('Classification unavailable','warn');
  const stance=hasFieldIssue(c,'stance')?'unclear':c.stance;
  const language=hasFieldIssue(c,'inflammatory')||hasFieldIssue(c,'inflammatory_present')?null:c.inflammatory_present;
  return `${main?'':badge(stanceNames[stance]??'Position unclear')}${c.content_types.map(key=>badge(`${contentNames[key]??readable(key)}${hasFieldIssue(c,`type_${key}`)?' · uncertain':''}`)).join('')}${language===true?badge('Inflammatory language','warn'):language===null?badge('Language flag unknown','warn'):''}${c.status!=='complete'?badge('Classification needs review','warn'):''}`;
}
function factRow(row,context,sourceId='') {
  const [label,tone]=status(row);
  return `<div class="fact-row"><div class="card-header"><div class="fact-title"><span class="number">${esc(row.statement.id)}</span><h3>${esc(row.statement.text)}</h3></div>${badge(label,tone)}</div>${row.fact?`<p>${row.fact.observations.map(o=>`${esc(o.date)}: <strong>${esc(o.value)}</strong>`).join(' → ')} · ${esc(row.fact.observations[0]?.units)}</p>`:''}<div class="actions">${button(row.fact?'View evidence →':'Inspect unresolved check →','fact',`${context}|${sourceId}|${row.statement.id}`)}</div></div>`;
}
function openDrawer(title,body) {
  $('drawer-title').textContent=title;
  $('drawer-body').innerHTML=body;
  if(!$('drawer').open) $('drawer').showModal();
  $('drawer').scrollTop=0;
  $('close-drawer').focus();
}
function openFact(context,sourceId,statementId) {
  const record=context==='discussion'?findRecord(sourceId):null;
  const row=facts(record?.analysis??DATA[context],record).find(r=>r.statement.id===statementId);
  if(!row) return;
  const [label,tone]=status(row), fact=row.fact;
  openDrawer(`${record?sourceName(sourceId):'Claim'} · ${statementId}`,`${record?button('← Original comment & details','source',sourceId,'quiet drawer-back'):''}<p class="section-label">Statement being checked</p><blockquote>${esc(row.statement.text)}</blockquote>${badge(label,tone)}${fact?`
    <section class="card"><p class="section-label">What the data shows</p><h3>${esc(fact.claim.metric)}</h3><div class="table-scroll"><table><thead><tr><th>Observation date</th><th>Value</th><th>Units</th></tr></thead><tbody>${fact.observations.map(o=>`<tr><td>${esc(o.date)}</td><td>${esc(o.value)}</td><td>${esc(o.units)}</td></tr>`).join('')}</tbody></table></div><p style="margin-top:16px"><strong>${esc(fact.calculation.result)}</strong> ${esc(fact.calculation.unit)}</p></section>
    <details><summary>How it was checked</summary><p>${esc(fact.calculation.expression)}</p><p>${esc(fact.explanation)}</p></details>
    <details><summary>Source details</summary><ul>${fact.observations.map(o=>`<li>${esc(o.provider)} · ${esc(o.series_id)} · acquired ${esc(o.acquired_at)}<br>${/^https?:\/\//.test(o.source_url)?`<a href="${esc(o.source_url)}" target="_blank" rel="noopener noreferrer">Open published source ↗</a>`:esc(o.source_url)}</li>`).join('')}</ul><p class="fine">These are the values in the saved response. Observations may subsequently be revised.</p></details>
    ${technical(fact,'Complete factual receipt')}`:`<p class="notice">${esc(row.execution?.reason??'No completed factual result is available.')}</p><p class="fine">No factual verdict is implied by an unresolved check. Clarification chat belongs to Phase 3.</p>${technical(row.execution,'Execution details')}`}`);
}
function sourceDrawer(id) {
  const record=findRecord(id); if(!record) return;
  const rows=facts(record.analysis,record), main=record.source.reply_to===null;
  openDrawer(sourceName(id),`<p class="section-label">${main?'Original main post':'Original comment'}</p><blockquote>${esc(record.source.text)}</blockquote>${record.source.reply_to?`<p class="fine">Replies to ${esc(sourceName(record.source.reply_to))}</p>`:''}
    <h3>How the comment was classified</h3><div class="pill-row">${classificationTags(record.classification,main)}</div><p class="fine">Position describes its relationship to the main post. Content labels can overlap; they are not factual verdicts. A language flag can also refer to quoted words.</p>
    <h3>Factual checks</h3>${id.startsWith('demo-')?'<p class="notice">Illustrative labels only. No extraction or factual verification was run for this example.</p>':rows.length?rows.map(r=>factRow(r,'discussion',id)).join(''):'<p class="subtle">No factual assertion was extracted from this contribution.</p>'}
    ${technical(record.classification,'Classification and uncertainties')}
    ${record.analysis?.relationships?.length?technical(record.analysis.relationships,'Relationships and statistical context'):''}
    ${record.mentions?technical(record.mentions,'Attribution and original spans'):''}
    ${record.analysis?technical(record.analysis.argument,'Extraction and interpretation notes'):''}
    ${technical(record,'Complete contribution record')}`);
}
function citationLabel(c) {return `${sourceName(c.source_id)} · ${c.kind==='source'?'Original statement':c.kind==='relationship'?'Relationship':'Check '+(c.statement_id?.replace(/^C/,'')||'')}`}
function citation(id) {
  const c=DATA.job.result.citations.find(c=>c.id===id); if(!c) return;
  if(c.kind==='claim') openFact('discussion',c.source_id,c.statement_id);
  else sourceDrawer(c.source_id);
}
const frameCSS=`
html,body,.app-shell,.workspace{min-height:0!important}body{overflow-x:hidden}button:disabled{cursor:default}
.preview-coverage{border:1px solid #e0e5ec;background:#fafbfc;border-radius:12px;padding:22px 24px;margin:0 0 18px}
.preview-coverage .overline{font-size:11px;letter-spacing:1px;text-transform:uppercase;color:#7b8795;margin:0 0 8px}
.preview-coverage h2{font-size:21px;font-weight:550;letter-spacing:-.4px;line-height:1.4;margin:0 0 8px}
.preview-coverage p{font-size:13px;color:#6c7d91;line-height:1.7;margin:0 0 8px}.preview-coverage p:last-child{margin-bottom:0}
.preview-metrics{display:flex;flex-wrap:wrap;gap:20px;margin-top:15px;font-size:12px;color:#65778e}.preview-metrics b{font-size:21px;font-weight:550;margin-right:5px;color:#354c61}
.preview-tags{display:flex;flex-wrap:wrap;gap:6px;margin:12px 0 16px}.preview-tags .badge{padding:3px 9px;border:1px solid #dfe5ed;border-radius:99px;font-size:11px;background:#f6f8fb;color:#526c86;line-height:1.6}
.preview-tags .warn{background:#fff8ec;border-color:#e8d7b8;color:#826122}.preview-inline-note{font-size:12px;color:#728299;line-height:1.7;margin:0 0 15px}.preview-illustration{background:#fffaf0;border:1px solid #e7d5b0;padding:15px 18px;border-radius:10px;margin:0 0 20px;color:#765d27;font-size:13px}.preview-status-copy{font-size:13px;color:#758599;margin:0 0 18px}.preview-status-copy strong{font-weight:500;color:#816226}
@media(max-width:600px){.preview-coverage{padding:18px}.preview-coverage h2{font-size:19px}.preview-metrics{gap:13px}}
`;
function coverage(kind) {
  const rows=kind==='discussion'?DATA.job.result.sources.flatMap(r=>facts(r.analysis,r)):facts(DATA[scenario]);
  const t=totals(rows);
  const heading=kind==='discussion'?`${t.done} of ${t.total} extracted statements has a completed numerical check.`:t.done===t.total&&t.supported===t.total?'Both factual claims are supported.':'Some claims still need clarification.';
  const copy=kind==='discussion'?'Five contributions: the main post and four comments. One statement is refuted, two need clarification, and one is outside the numerical verifier. The remaining comment is a reaction.':`${t.done} of ${t.total} extracted statements ${t.done===1?'has':'have'} a completed numerical check. This does not establish the asserted relationship.`;
  return `<section class="preview-coverage" aria-label="${kind==='discussion'?'Evidence coverage':'At a glance'}"><p class="overline">${kind==='discussion'?'Evidence coverage':'At a glance'}</p><h2>${heading}</h2><p>${copy}</p><div class="preview-metrics">${t.supported?`<span><b>${t.supported}</b>supported</span>`:''}${t.refuted?`<span><b>${t.refuted}</b>refuted</span>`:''}${t.clarify?`<span><b>${t.clarify}</b>need clarification</span>`:''}${t.skipped?`<span><b>${t.skipped}</b>outside scope</span>`:''}</div></section>`;
}
function demoCard(record,index) {
  return `<article class="claim-review discussion-contribution source-card${index===0?' is-main':''}" id="discussion-source-${record.source.id}"><div class="source-card-head"><span class="source-avatar${index===0?' is-main':''}">${esc(record.source.author[0])}</span><div class="source-card-who"><span class="source-card-label">${index===0?'Main post':`Comment ${index} · replies to Main post`}</span><span class="source-card-author">${esc(record.source.author)}</span></div>${index===0?'<span class="fact-pill">Discussion target</span>':''}</div><h3 class="discussion-original">${esc(record.source.text)}</h3><div class="preview-tags" aria-label="Comment classification">${classificationTags(record.classification,index===0)}</div><p class="contribution-empty">Illustrative example · no factual verification run</p><div class="source-card-foot"><button class="text-button" data-action="source" data-id="${record.source.id}">Original comment &amp; details →</button></div></article>`;
}
function configureFrame(doc) {
  if(screen==='claim') doc.querySelector('.argument-parent').insertAdjacentHTML('beforebegin',coverage('claim'));
  if(screen==='discussion'&&scenario==='recorded') {
    const section=doc.querySelector('[aria-label="All contributions"]');
    section.insertAdjacentHTML('beforebegin',coverage('discussion'));
    section.querySelector('.contribution-heading').insertAdjacentHTML('afterend','<p class="preview-inline-note">Tags describe each comment’s position and content. Factual verdicts are shown separately.</p>');
    DATA.job.result.sources.forEach((record,i)=>{
      const card=doc.getElementById(`discussion-source-${record.source.id}`);
      card.querySelector('.discussion-original').insertAdjacentHTML('afterend',`<div class="preview-tags" aria-label="Comment classification">${classificationTags(record.classification,i===0)}</div>`);
      // Same card and evidence data. Avoid interpreting a missing result as "no factual claim".
      const empty=card.querySelector('.contribution-empty'), rows=facts(record.analysis,record);
      if(empty) {
        empty.className='preview-status-copy';
        empty.textContent=rows.length?rows.map(r=>status(r)[0]).join(' · '):'No factual assertion extracted';
      }
      const review=card.querySelector('.contribution-review');
      review.textContent='Original comment & details →';
      review.setAttribute('aria-label',`Original comment and details for ${record.source.author}`);
      review.dataset.action='source'; review.dataset.id=record.source.id;
    });
  }
  if(screen==='discussion'&&scenario==='tags') {
    const container=doc.querySelector('.discussion-live');
    container.innerHTML=`<div class="page-heading"><h1>What does the evidence say?</h1></div><p class="preview-illustration"><strong>Tag placement example only.</strong> These labels are assigned for design review. No Jev call or factual verification was run. This uses the same Discussion evidence page; it is not a new product page.</p><div class="discussion-results"><section aria-label="All contributions"><div class="section-heading contribution-heading"><h2>Every contribution</h2></div><p class="preview-inline-note">Tags describe the comment, not the person. Position is relative to the main post; content labels can overlap.</p><div class="contribution-list">${demoCard(demoRecords[0],0)}<div class="contribution-thread">${demoRecords.slice(1).map((r,i)=>demoCard(r,i+1)).join('')}</div></div></section></div>`;
  }
  // Preserve native disclosure controls, attach only preview inspection/navigation behavior.
  doc.querySelectorAll('button').forEach(b=>{
    const label=b.getAttribute('aria-label')??'', text=b.textContent.trim();
    if(label.startsWith('View evidence for ')) {
      b.dataset.action='fact';b.dataset.id=`${scenario}||${label.replace('View evidence for ','')}`;
    } else if(label.startsWith('Inspect ')&&label.endsWith(' evidence')) {
      const [sourceId,claimId]=label.slice(8,-9).split(' / ');
      const record=findRecord(sourceId);
      const statementId=record.analysis.executions.find(e=>e.result_id===claimId)?.statement_id??claimId;
      b.dataset.action='fact';b.dataset.id=`discussion|${sourceId}|${statementId}`;
    } else if(screen==='perspectives'&&label.startsWith('View ')) {
      const c=DATA.job.result.citations.find(c=>`View ${citationLabel(c)}`===label);
      if(c) {b.dataset.action='citation';b.dataset.id=c.id;}
    }
    if(b.dataset.action) b.addEventListener('click',()=>action(b.dataset.action,b.dataset.id));
    else if(text==='Perspectives'||text.startsWith('Compare the cases')) b.addEventListener('click',()=>{
      const wasClaim=screen==='claim';screen='perspectives';scenario=wasClaim?'claim-perspectives':'recorded';render();window.scrollTo({top:0,behavior:'smooth'});
    });
    else if(text.includes('Claims & evidence')||text.includes('Back to claims & evidence')) b.addEventListener('click',()=>{
      screen=scenario==='claim-perspectives'?'claim':'discussion';scenario=screen==='claim'?'claim':'recorded';render();
    });
    else if(text==='Download my discussion receipt') b.addEventListener('click',()=>openDrawer('Saved discussion receipt',`<p class="fine">Recorded November 21 response. No new job was submitted.</p>${technical(DATA.job,'Complete saved receipt')}`));
    else if(text.includes('Edit ')||text.includes('New argument')||text==='Your input') {
      b.addEventListener('click',()=>openDrawer('Preview only','<p>The input page is outside this review. This file replays saved results and does not submit or edit an analysis.</p>'));
    }
  });
  // The production document and its role text remain untouched on Perspectives.
  const fit=()=>{const h=Math.ceil(doc.querySelector('.app-shell').getBoundingClientRect().height)+1;if(Math.abs((parseFloat($('app-frame').style.height)||0)-h)>1)$('app-frame').style.height=`${h}px`;};
  observer?.disconnect();
  observer=new ResizeObserver(fit);observer.observe(doc.querySelector('.app-shell'));
  doc.fonts.ready.then(fit);fit();
}
const scopes={
  claim:'<strong>Same Claim evidence page.</strong> Add “At a glance” above the original argument. Keep the original argument, claim cards and relationship assessment expanded as they are. Open “View evidence” to inspect the organized drawer.',
  discussion:'<strong>Same Discussion evidence page.</strong> Add evidence coverage above “Every contribution,” put labels directly beneath each original comment, and open “Original comment & details” for the organized inspection panel. There is no separate overview page.',
  perspectives:'<strong>Unchanged current page.</strong> The arbiter, cases, summaries, conclusions, disclosures and citations keep their current presentation. Agent output and Perspectives design will be reviewed together in Phase 5.'
};
function notes() {
  if(screen==='claim') return '<h2>Selected additions only</h2><ul><li>At a glance summarizes existing numerical checks. It does not turn supported facts into a supported causal argument.</li><li>The original argument, claim cards and relationship panel retain the current app’s markup and styling.</li><li>The drawer separates observations, calculation, source details and the complete receipt. The partial example keeps unresolved statements visible.</li></ul>';
  if(screen==='discussion') return '<h2>Where the tags and details live</h2><ul><li>Each comment keeps its author, full original wording and current card structure. Tags appear on that card; there are no overview counts, filters or extra product pages.</li><li>Opinion, factual statement, argument, question and reaction can overlap. Stance is relative to the main post; it is separate from factual support. Unavailable classifications stay unavailable.</li><li>Evidence coverage counts extracted statements. It does not count a whole comment as true or false.</li><li>One proposed copy correction: a missing result says “Needs clarification” or “Outside numerical scope” when that is the recorded execution status, instead of “No factual claim to check.” No engine result changes.</li><li>The existing processing block, source cards, full-source classification disclosure and provenance remain in place. No additional cleanup is bundled into this revision.</li></ul>';
  return '<h2>Deferred to Phase 5</h2><p>No report text is shortened, hidden or reordered in this revision. This is the current app’s rendered page with the saved response. Citations open the evidence inspector for review. The single-claim example also retains its current unsupported Perspectives message; a single-claim agent has not been added.</p>';
}
function render() {
  const choices=screen==='claim'?[['claim','PCE → industrial production · two supported claims'],['partial','Partial grounding · supported and unresolved claims']]:screen==='discussion'?[['recorded','Recorded unemployment discussion · partial evidence'],['tags','Tag placement example · illustrative labels only']]:[['recorded','Discussion · current Perspectives'],['claim-perspectives','Single claim · current Perspectives']];
  if(!choices.some(([key])=>key===scenario)) scenario=choices[0][0];
  if(scenario==='tags') mode='after';
  document.querySelectorAll('[data-screen]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.screen===screen)));
  document.querySelectorAll('[data-mode]').forEach(b=>{b.setAttribute('aria-pressed',String(b.dataset.mode===mode));b.disabled=screen==='discussion'&&scenario==='tags'&&b.dataset.mode!=='after';});
  $('device').setAttribute('aria-pressed',String(phone));
  $('scenario').innerHTML=choices.map(([key,label])=>`<option value="${key}"${key===scenario?' selected':''}>${esc(label)}</option>`).join('');
  $('scenario-note').textContent=scenario==='tags'?'Assigned labels · no model run':screen==='claim'?(scenario==='claim'?'Saved local response · November 30':'Existing ARG-019 recording'):scenario==='claim-perspectives'?'Current Claim page · saved response':'Saved discussion response · November 21';
  $('scope').innerHTML=scopes[screen];$('design-notes').innerHTML=notes();
  $('frames').classList.toggle('compare',mode==='compare');$('before-pane').hidden=mode==='after';$('after-pane').hidden=mode==='before';
  for(const id of ['before-surface','after-surface'])$(id).classList.toggle('phone',phone);
  const key=screen==='claim'?scenario:scenario==='claim-perspectives'?'claim-perspectives':screen;
  const narrow=phone||window.innerWidth<650;
  $('before-image').src=DATA.captures[`${key}-${narrow?'mobile':'desktop'}`];
  $('after-title').textContent=screen==='perspectives'?'Current Perspectives · unchanged':scenario==='tags'?'Same discussion layout · illustrative tags':'Current layout + selected additions';
  $('after-kind').textContent=screen==='perspectives'?'No proposed changes':'Interactive preview';
  const snapshot=DATA.snapshots[key];
  const frame=$('app-frame');
  frame.onload=()=>configureFrame(frame.contentDocument);
  frame.srcdoc=`<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><style>${DATA.css}\n${frameCSS}</style></head><body class="${esc(snapshot.bodyClass)}">${snapshot.html}</body></html>`;
}
function action(kind,id) {
  if(kind==='fact') openFact(...id.split('|'));
  else if(kind==='source') sourceDrawer(id);
  else if(kind==='citation') citation(id);
}
document.addEventListener('click',event=>{
  const b=event.target.closest('button');if(!b)return;
  if(b.dataset.screen){screen=b.dataset.screen;scenario=screen==='claim'?'claim':'recorded';render();}
  else if(b.dataset.mode){mode=b.dataset.mode;render();}
  else if(b.id==='device'){phone=!phone;render();}
  else if(b.dataset.action) action(b.dataset.action,b.dataset.id);
});
$('close-drawer').addEventListener('click',()=>$('drawer').close());
$('drawer').addEventListener('click',e=>{if(e.target===$('drawer')){const r=$('drawer').getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right)$('drawer').close();}});
$('scenario').addEventListener('change',e=>{scenario=e.target.value;render();});
render();
