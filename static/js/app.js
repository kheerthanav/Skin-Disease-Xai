const $ = (s) => document.querySelector(s);
const page = document.body?.dataset.page || '';
const show = (el) => el?.classList.remove('hidden');
const hide = (el) => el?.classList.add('hidden');

document.addEventListener('DOMContentLoaded', () => {
  if (page === 'home') initUpload();
  if (page === 'result') initResult();
  if (page === 'monitoring') initMonitoring();
  if (page === 'dashboard') initDashboard();
  if (page === 'library') initLibrary();
  if (page === 'reports') initReports();
});

function initUpload() {
  const input=$('#imageInput'), btn=$('#analyzeBtn'), preview=$('#preview'), wrap=$('#previewWrap'), err=$('#uploadError'), dz=$('#dropzone');
  if (!input || !btn || !preview || !wrap || !err || !dz) return;
  const selectFile = (f) => {
    if (!f) return;
    if (!['image/jpeg','image/png','image/jpg'].includes(f.type)) { err.textContent='Please select a JPG, JPEG or PNG image.'; show(err); btn.disabled=true; return; }
    hide(err); btn.disabled=false; preview.src=URL.createObjectURL(f); show(wrap);
  };
  input.addEventListener('change', () => selectFile(input.files[0]));
  ['dragenter','dragover'].forEach(e => dz.addEventListener(e, ev => { ev.preventDefault(); dz.classList.add('dragging'); }));
  ['dragleave','drop'].forEach(e => dz.addEventListener(e, ev => { ev.preventDefault(); dz.classList.remove('dragging'); }));
  dz.addEventListener('drop', ev => { if (ev.dataTransfer.files[0]) { input.files=ev.dataTransfer.files; selectFile(input.files[0]); }});
  btn.addEventListener('click', async () => {
    const f=input.files[0]; if(!f) return; btn.disabled=true; btn.innerHTML='Analyzing… <span>↗</span>'; hide(err);
    const fd=new FormData(); fd.append('image',f);
    try { const r=await fetch('/api/predict',{method:'POST',body:fd}); const data=await r.json(); if(!r.ok) throw new Error(data.error||'Analysis failed'); sessionStorage.setItem('dermaxaiResult',JSON.stringify(data)); location.href='/result'; }
    catch(e){ err.textContent=e.message; show(err); btn.disabled=false; btn.innerHTML='Analyze image <span>→</span>'; }
  });
}

function initResult(){
 const data=JSON.parse(sessionStorage.getItem('dermaxaiResult')||'null'); if(!data){location.href='/';return;}
 $('#originalImg').src=data.image_url; $('#gradcamImg').src=data.gradcam_url; $('#predictionLabel').textContent=data.predicted_class; $('#confidenceValue').textContent=(data.confidence*100).toFixed(1)+'%'; $('#confidenceBar').style.width=(data.confidence*100)+'%'; $('#guidanceTitle').textContent=data.guidance.category_description; $('#guidanceAction').textContent=data.guidance.next_step; if(data.guidance.low_confidence) show($('#lowWarning'));
 const reportBtn=$('#reportBtn'); if(reportBtn) reportBtn.onclick=async()=>{reportBtn.disabled=true;reportBtn.querySelector('strong').textContent='Generating…';const r=await fetch('/api/reports/'+data.id,{method:'POST'});const d=await r.json();if(r.ok)window.open(d.report_url,'_blank');else alert(d.error||'Report generation failed');reportBtn.disabled=false;reportBtn.querySelector('strong').textContent='Generate PDF report';};
 const box=$('#probabilities'); Object.entries(data.probabilities).sort((a,b)=>b[1]-a[1]).forEach(([k,v])=>box.insertAdjacentHTML('beforeend',`<div class="prob-row"><strong>${k}</strong><div class="prob-track"><i style="width:${v*100}%"></i></div><span>${(v*100).toFixed(1)}%</span></div>`));
}

async function initMonitoring(){
 async function loadHistory(){const root=$('#timeline'); try{const r=await fetch('/api/history'); const rows=await r.json(); if(!rows.length){root.innerHTML='<div class="loading">No analyses yet. Start with a new image.</div>';return;} root.innerHTML=rows.map(x=>`<div class="timeline-item"><div class="timeline-dot"></div><div class="timeline-content"><img src="${x.image_url}" alt="Analysis image"><div class="timeline-meta"><strong>${x.prediction}</strong><small>${new Date(x.created_at.replace(' ','T')+'Z').toLocaleString()} · Confidence ${(x.confidence*100).toFixed(1)}%</small></div><button class="delete" data-id="${x.id}" title="Delete record">×</button></div></div>`).join(''); root.querySelectorAll('.delete').forEach(b=>b.onclick=async()=>{if(confirm('Delete this monitoring record and its stored images?')){await fetch('/api/history/'+b.dataset.id,{method:'DELETE'});loadHistory();}});}catch(e){root.innerHTML='<div class="error">Could not load history.</div>';}}
 loadHistory();
 const careBtn=$('#careBtn'); if(careBtn) careBtn.addEventListener('click',()=>{const status=$('#careStatus'); status.textContent='Requesting location permission…'; if(!navigator.geolocation){status.textContent='Geolocation is not supported by this browser.';return;} navigator.geolocation.getCurrentPosition(async pos=>{status.textContent='Searching nearby care…';try{const radius=$('#radius').value;const r=await fetch(`/api/care?lat=${pos.coords.latitude}&lon=${pos.coords.longitude}&radius=${radius}`);const d=await r.json();if(!r.ok)throw new Error(d.error);status.textContent=`Found ${d.results.length} nearby results.`;$('#careResults').innerHTML=d.results.length?d.results.map(x=>`<div class="care-result"><strong>${x.name}</strong><small>${x.type} · ${x.distance_km} km</small><br><a href="${x.map_url}" target="_blank" rel="noopener">Open location →</a></div>`).join(''):'<p class="muted">No mapped facilities found in this radius.</p>';}catch(e){status.textContent=e.message;}},err=>{status.textContent=err.code===1?'Location permission was not granted.':'Could not determine your location.';},{enableHighAccuracy:true,timeout:10000,maximumAge:60000});});
}

async function initDashboard(){
 try{const [s,h]=await Promise.all([fetch('/api/stats').then(r=>r.json()),fetch('/api/health').then(r=>r.json())]);$('#totalAnalyses').textContent=s.total_analyses;$('#avgConfidence').textContent=(s.average_confidence*100).toFixed(1)+'%';$('#topPrediction').textContent=s.top_prediction||'—';$('#backendStatus').textContent=h.status==='ok'?'Online':'Check';$('#modelStatus').textContent=h.model_ready?'Ready':'Missing';$('#mappingStatus').textContent=h.class_mapping_ready?'Ready':'Missing';}catch(e){console.error(e);}}

function initLibrary(){
 const data=[
 ['Acne','Blocked or inflamed pores that can cause pimples, blackheads or whiteheads.','Gentle cleansing, avoid picking, and seek professional advice for persistent or severe symptoms.','https://www.aad.org/public/diseases/acne'],
 ['Eczema','Conditions that can cause dry, itchy, inflamed skin.','Use gentle skin care and avoid known irritants; persistent or severe symptoms deserve clinical assessment.','https://www.aad.org/public/diseases/eczema'],
 ['Psoriasis','An inflammatory condition that can cause thick, scaly patches.','Track symptoms and discuss persistent or extensive symptoms with a healthcare professional.','https://www.aad.org/public/diseases/psoriasis'],
 ['Ringworm','A fungal skin infection; it is not caused by worms.','Keep affected areas clean and dry, avoid sharing personal items, and seek appropriate evaluation.','https://www.aad.org/public/diseases/a-z/ringworm-overview'],
 ['Hives','Raised, itchy welts that can have many triggers.','Identify possible triggers; breathing difficulty or mouth/throat swelling needs urgent medical attention.','https://www.aad.org/public/diseases/a-z/hives'],
 ['Contact dermatitis','Inflammation after contact with an irritant or allergen.','Avoid the suspected trigger when known and seek advice if symptoms persist.','https://www.aad.org/public/diseases/eczema/contact-dermatitis'],
 ['Dry skin','Skin that may feel tight, rough or itchy because it lacks moisture.','Use gentle bathing and regular moisturizer to support the skin barrier.','https://www.aad.org/public/everyday-care/skin-care-basics/dry'],
 ['Warts','Common growths associated with certain human papillomaviruses.','Avoid picking and seek advice for persistent, painful or uncertain lesions.','https://www.aad.org/public/diseases/a-z/warts-overview'],
 ['Dandruff','Flaking and scalp irritation that commonly affects the scalp.','Gentle scalp care and appropriate dandruff-care products may help; persistent symptoms merit evaluation.','https://www.aad.org/public/diseases/a-z/dandruff'],
 ['Rosacea','A condition that can cause facial redness, flushing and bumps.','Notice triggers such as heat or certain products and discuss persistent symptoms with a clinician.','https://www.aad.org/public/diseases/rosacea'],
 ['Folliculitis','Inflammation around hair follicles that can resemble small pimples.','Reduce friction and avoid picking; persistent or spreading symptoms should be evaluated.','https://www.aad.org/public/diseases/a-z/folliculitis'],
 ['Athlete’s foot','A common fungal infection affecting the feet.','Keep feet clean and dry and avoid sharing towels or footwear; seek care if persistent.','https://www.aad.org/public/diseases/a-z/athletes-foot'],
 ['Heat rash','Small itchy or prickly bumps that can occur with heat and sweating.','Cool the skin, reduce heat and friction, and seek advice if symptoms are severe or persistent.','https://www.aad.org/public/diseases/a-z/heat-rash'],
 ['Ingrown hairs','Hair growing back into the skin can cause small bumps and irritation.','Avoid picking and reduce close shaving or friction when possible.','https://www.aad.org/public/diseases/a-z/ingrown-hairs'],
 ['Melasma','Darkened patches of skin, often on the face.','Sun protection is important; persistent pigmentation can be assessed by a professional.','https://www.aad.org/public/diseases/a-z/melasma'],
 ['Keratosis pilaris','Small rough bumps often found on the arms or thighs.','Gentle skin care and regular moisturization may improve roughness.','https://www.aad.org/public/diseases/a-z/keratosis-pilaris'],
 ['Scabies','An itchy infestation caused by mites that can spread through close contact.','Prompt professional evaluation is important, especially when household contacts are also itchy.','https://www.aad.org/public/diseases/a-z/scabies'],
 ['Impetigo','A contagious bacterial skin infection that can cause sores or crusted areas.','Avoid sharing towels and seek professional assessment for suspected infection.','https://www.aad.org/public/diseases/a-z/impetigo'],
 ['Sunburn','Skin injury caused by excessive ultraviolet exposure.','Cool the skin, stay hydrated, protect from further sun exposure, and seek care for severe symptoms.','https://www.aad.org/public/everyday-care/injured-skin/burns/treat-sunburn'],
 ['Cold sores','Clusters of blisters commonly caused by herpes simplex virus.','Avoid touching or sharing personal items during outbreaks and seek medical advice when needed.','https://www.aad.org/public/diseases/a-z/cold-sores']
 ];
 const root=$('#libraryGrid'); root.innerHTML=data.map((x,i)=>`<article class="library-card"><div class="library-num">${String(i+1).padStart(2,'0')}</div><h2>${x[0]}</h2><p>${x[1]}</p><div class="selfcare"><strong>General care</strong><span>${x[2]}</span></div><a href="${x[3]}" target="_blank" rel="noopener">Learn more →</a></article>`).join('');
}

async function initReports(){
 const root=$('#reportsList'); if(!root)return; const r=await fetch('/api/reports'); const rows=await r.json(); if(!rows.length){root.innerHTML='<div class="loading">No analyses yet. Run an analysis first.</div>';return;} root.innerHTML=rows.map(x=>`<div class="report-row"><div><strong>${x.prediction}</strong><small>${new Date(x.created_at.replace(' ','T')+'Z').toLocaleString()} · ${(x.confidence*100).toFixed(1)}% confidence</small></div><button class="primary compact" data-id="${x.id}">Generate / View PDF</button></div>`).join(''); root.querySelectorAll('button').forEach(b=>b.onclick=async()=>{b.disabled=true;b.textContent='Generating…';const rr=await fetch('/api/reports/'+b.dataset.id,{method:'POST'});const d=await rr.json();if(rr.ok)window.open(d.report_url,'_blank');else alert(d.error||'Could not generate report');b.disabled=false;b.textContent='Generate / View PDF';});
}
