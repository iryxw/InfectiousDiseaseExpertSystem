/* SVG presentation only. NetworkX analyses and Prolog relations are served by API. */
'use strict';

const net = {
  data: null, types: null, relations: null, focus: new URLSearchParams(location.search).get('focus') || 'disease:influenza',
  patient: new URLSearchParams(location.search).get('patient_id'),
  encounter: new URLSearchParams(location.search).get('encounter_id'),
  selected: null, pathNodes: new Set(), pathEdges: new Set(), request: 0, detailRequest: 0,
  view: {x: -600, y: -600, w: 1200, h: 1200}, drag: null,
};
const netColors = {patient:'#3267b1', disease:'#147a70', symptom:'#668c49', disease_group:'#7966a3',
  pathogen:'#bd7447', lab_test:'#4586aa', chronic_condition:'#b49137', treatment:'#459887', contraindication:'#c05e60'};
const netEsc = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const netElement = id => document.getElementById(id);
const netSVG = netElement('network-svg');
const netLabels = {present:'присутствует',absent:'явно отсутствует',unknown:'неизвестно',
  recorded:'запись обследования / карточки',verified:'проверенное утверждение Prolog',
  structural:'структурный факт Prolog',synthetic_record:'запись обследования',prolog:'Prolog',
  mild:'слабая',moderate:'умеренная',severe:'выраженная'};

function netError(text) { const el=netElement('network-error');el.hidden=!text;el.textContent=text; }
async function netAPI(path, params={}) {
  const query = params instanceof URLSearchParams ? params : new URLSearchParams(params);
  const controller = new AbortController(), timer=setTimeout(()=>controller.abort(),45000);
  try {
    const response=await fetch('/api/'+path+(query.size?'?'+query:''),{signal:controller.signal});
    const result=await response.json();
    if(!response.ok) throw new Error(result.error?.message || 'Ошибка загрузки сети');
    return result;
  } catch(error) {
    if(error.name==='AbortError') throw new Error('Время ожидания сети истекло. Повторите загрузку.');
    throw error;
  } finally {clearTimeout(timer);}
}
function netParameters(includeFilters=true) {
  const query=new URLSearchParams();
  if(net.encounter) query.set('encounter_id',net.encounter);
  else if(net.patient) query.set('patient_id',net.patient);
  if(includeFilters && net.types!==null) query.set('types',net.types.join(','));
  if(includeFilters && net.relations!==null) query.set('relations',net.relations.join(','));
  return query;
}
function netShort(text, length=27) {return text.length>length?text.slice(0,length-1)+'…':text;}
function netWriteView() {const v=net.view;netSVG.setAttribute('viewBox',`${v.x} ${v.y} ${v.w} ${v.h}`);if(net.data)netGeometry();}
function netFit() {
  const positions=net.data?.nodes.map(n=>n.position) || [];
  if(!positions.length) {net.view={x:-600,y:-600,w:1200,h:1200};netWriteView();return;}
  const xs=positions.map(p=>p.x), ys=positions.map(p=>p.y);
  const box=netSVG.getBoundingClientRect(),width=Math.max(box.width,200),height=Math.max(box.height,200);
  const labelMargin=netElement('network-labels').checked?Math.min(145,width*.3):25;
  const scale=Math.min((width-2*labelMargin)/Math.max(100,Math.max(...xs)-Math.min(...xs)),
    (height-80)/Math.max(100,Math.max(...ys)-Math.min(...ys)));
  const w=width/scale,h=height/scale,cx=(Math.max(...xs)+Math.min(...xs))/2,cy=(Math.max(...ys)+Math.min(...ys))/2;
  net.view={x:cx-w/2,y:cy-h/2,w,h};
  netWriteView();
}
function netZoom(factor, point=null) {
  const v=net.view, w=Math.max(80,Math.min(12000,v.w*factor)), h=v.h*w/v.w;
  const center=point || {x:v.x+v.w/2,y:v.y+v.h/2};
  net.view={x:center.x-(center.x-v.x)*w/v.w,y:center.y-(center.y-v.y)*h/v.h,w,h};netWriteView();
}
function netPoint(event, matrix=netSVG.getScreenCTM().inverse()) {
  return new DOMPoint(event.clientX,event.clientY).matrixTransform(matrix);
}
function netGeometry() {
  const nodes=new Map(net.data.nodes.map(n=>[n.id,n]));
  const edges=new Map(net.data.edges.map(e=>[e.id,e])),unit=1/(netSVG.getScreenCTM()?.a || 1);
  const marker=netElement('network-arrow');
  marker.setAttribute('markerWidth',6*unit);marker.setAttribute('markerHeight',6*unit);
  const center=nodes.get(net.selected)?.position || {x:0,y:0};
  const radius=n=>(n.type==='disease'?11:8)*unit;
  netSVG.querySelectorAll('[data-node-id]').forEach(g=>{
    const node=nodes.get(g.dataset.nodeId),p=node.position,label=g.querySelector('text');
    g.setAttribute('transform',`translate(${p.x},${p.y})`);g.querySelector('circle').setAttribute('r',radius(node));
    label.style.fontSize=11*unit+'px';label.style.strokeWidth=3*unit+'px';
    if(node.id===net.selected){label.setAttribute('x','0');label.setAttribute('y',-19*unit);label.setAttribute('text-anchor','middle');}
    else {const right=p.x>=center.x;label.setAttribute('x',(right?13:-13)*unit);label.setAttribute('y',4*unit);label.setAttribute('text-anchor',right?'start':'end');}
  });
  netSVG.querySelectorAll('[data-edge-id]').forEach(g=>{
    const edge=edges.get(g.dataset.edgeId),a=nodes.get(edge.source).position,b=nodes.get(edge.target).position;
    const dx=b.x-a.x,dy=b.y-a.y,length=Math.hypot(dx,dy)||1;
    const from=radius(nodes.get(edge.source))+2*unit,to=radius(nodes.get(edge.target))+5*unit;
    const line=g.querySelector('line');line.setAttribute('x1',a.x+dx*from/length);line.setAttribute('y1',a.y+dy*from/length);
    line.setAttribute('x2',b.x-dx*to/length);line.setAttribute('y2',b.y-dy*to/length);
    const label=g.querySelector('text');label.setAttribute('x',(a.x+b.x)/2);label.setAttribute('y',(a.y+b.y)/2-7);
    label.style.fontSize=10*unit+'px';label.style.strokeWidth=3*unit+'px';
  });
}
function netHighlight() {
  if(!net.data)return;
  const connected=new Set([net.selected]);
  net.data.edges.forEach(e=>{if(e.source===net.selected) connected.add(e.target);if(e.target===net.selected) connected.add(e.source);});
  netSVG.querySelectorAll('[data-node-id]').forEach(g=>{
    const id=g.dataset.nodeId, node=net.data.nodes.find(n=>n.id===id);
    g.classList.toggle('selected',id===net.selected);g.classList.toggle('path-node',net.pathNodes.has(id));
    g.classList.toggle('dimmed',!!net.selected && !connected.has(id) && !net.pathNodes.has(id));
    g.querySelector('text').style.display=!netElement('network-labels').checked && id!==net.selected?'none':'';
    g.setAttribute('aria-label',`${node.label} · ${node.type_label}${id===net.selected?' · выбран':''}`);
  });
  netSVG.querySelectorAll('[data-edge-id]').forEach(g=>{
    const edge=net.data.edges.find(e=>e.id===g.dataset.edgeId),active=edge.source===net.selected || edge.target===net.selected;
    g.classList.toggle('highlight',active);g.classList.toggle('path-edge',net.pathEdges.has(edge.id));
    g.classList.toggle('dimmed',!!net.selected && !active && !net.pathEdges.has(edge.id));
    g.querySelector('text').style.display=!netElement('network-edge-labels').checked?'none':'';
  });
}
function netDraw(data, title) {
  net.data=data;
  netSVG.innerHTML=`<title>Интерактивная семантическая сеть</title><defs><marker id="network-arrow" markerUnits="userSpaceOnUse" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z" fill="#8aa7ac"/></marker></defs>
    <g class="network-edges">${data.edges.map(e=>`<g class="network-edge ${e.provenance==='synthetic_record'?'recorded':''}" data-edge-id="${e.id}"><title>${netEsc(e.label)}${e.attributes.state?' · '+netEsc(netLabels[e.attributes.state]):''}</title><line marker-end="url(#network-arrow)"></line><text text-anchor="middle">${netEsc(netShort(e.label,34))}</text></g>`).join('')}</g>
    <g class="network-nodes">${data.nodes.map(n=>`<g class="network-node" data-node-id="${netEsc(n.id)}" role="button" tabindex="0"><title>${netEsc(n.label)} · ${netEsc(n.type_label)}</title><circle r="${n.type==='disease'?18:14}" fill="${netColors[n.type]}"></circle><text y="-24" text-anchor="middle">${netEsc(netShort(n.label,20))}</text></g>`).join('')}</g>`;
  netElement('network-empty').hidden=!!data.nodes.length;
  netElement('network-stats').textContent=`Показано объектов: ${data.statistics.nodes} · связей: ${data.statistics.edges} · компонентов: ${data.statistics.components}`;
  netElement('network-view-title').textContent=title;
  netElement('network-legend').innerHTML=Object.entries(data.node_types).map(([k,label])=>`<span><i style="background:${netColors[k]}"></i>${netEsc(label)} · ${data.statistics.node_types[k]}</span>`).join('')+'<span>Пунктир — запись пациента</span>';
  netElement('network-notes').innerHTML=`<ul>${[...data.notes,...data.warnings].map(note=>`<li>${netEsc(note)}</li>`).join('')}</ul><p class="muted">База: ${netEsc(data.knowledge_version)}. Отпечаток: <code>${netEsc(data.knowledge_sha256)}</code></p>`;
  netGeometry();netHighlight();netFit();
}
function netFilters(data) {
  if(net.types===null) net.types=Object.keys(data.node_types);
  if(net.relations===null) net.relations=Object.keys(data.relation_types);
  for(const [id,items,chosen] of [['network-types',data.node_types,net.types],['network-relations',data.relation_types,net.relations]]) {
    netElement(id).innerHTML=Object.entries(items).map(([key,label])=>`<label><input type="checkbox" value="${key}" ${chosen.includes(key)?'checked':''}> ${netEsc(label)}</label>`).join('');
  }
}
async function netLoad(focus=net.focus) {
  const version=++net.request;net.detailRequest++;net.focus=focus;netError('');netElement('network-app').setAttribute('aria-busy','true');
  netElement('network-stats').textContent='Загрузка сети…';net.pathNodes.clear();net.pathEdges.clear();
  const query=netParameters();if(focus) {query.set('focus',focus);query.set('depth','1');}
  try {
    const data=await netAPI('network',query);if(version!==net.request)return;
    net.selected=data.nodes.some(n=>n.id===focus)?focus:null;
    netFilters(data);netDraw(data,focus?'Объект и его ближайшие связи':'Полная сеть выбранных типов');
    if(net.selected) await netSelect(net.selected);
    else netElement('network-detail').innerHTML='<h2>Выберите объект</h2><p class="muted">Выберите узел на графе или в поиске, чтобы посмотреть его связи и источники.</p>';
  } catch(error) {if(version===net.request){netError(error.message);netElement('network-stats').innerHTML='Сеть не загружена. <button id="network-retry" type="button" class="secondary">Повторить</button>';netElement('network-retry').onclick=()=>netLoad(net.focus);}}
  finally {if(version===net.request)netElement('network-app').setAttribute('aria-busy','false');}
}
function netSources(edge) {
  return `<p class="muted">${netEsc(netLabels[edge.status] || edge.status)}${edge.predicate?' · '+netEsc(edge.predicate):''}${edge.assertion_id?' · '+netEsc(edge.assertion_id):''}</p>`+
    edge.sources.map(s=>`<p class="network-source">${/^https?:\/\//i.test(s.url)?`<a href="${netEsc(s.url)}" target="_blank" rel="noopener noreferrer">${netEsc(s.title)}</a>`:netEsc(s.title)}<br><small>${netEsc(s.locator)}</small></p>`).join('');
}
function netDetail(data) {
  const node=data.node, names=new Map([[node.id,node],...data.nodes.map(n=>[n.id,n])]);
  const attrs=Object.entries(node.attributes).map(([k,v])=>`<li><strong>${netEsc(k)}</strong>: ${netEsc(typeof v==='object'?JSON.stringify(v):v)}</li>`).join('');
  netElement('network-detail').innerHTML=`<span class="tag">${netEsc(node.type_label)}</span><h2>${netEsc(node.label)}</h2><code>${netEsc(node.id)}</code>
    <p class="muted">${netEsc(netLabels[node.provenance])}</p><button id="network-focus" type="button" class="secondary">Объект и его связи</button>
    ${node.type==='disease'?`<p><a href="/diseases?id=${encodeURIComponent(node.local_id)}">Карточка заболевания</a></p>`:''}
    ${node.type==='patient'?'<p class="muted">Записи не устанавливают диагноз; наблюдения относятся к указанному обследованию.</p>':''}
    <details><summary>Атрибуты объекта</summary><ul>${attrs || '<li>Дополнительных атрибутов нет</li>'}</ul></details>
    <h3>Связанные объекты · ${data.nodes.length}</h3><p class="muted">Все связи объекта в выбранных типах, включая узлы за пределами текущего фрагмента.</p>
    ${data.edges.map(e=>{const other=e.source===node.id?e.target:e.source;return `<article class="network-relation"><strong>${e.source===node.id?'→':'←'} ${netEsc(e.label)}</strong><button type="button" class="network-object-button" data-related="${netEsc(other)}">${netEsc(names.get(other)?.label || other)}</button>
      ${e.attributes.state?`<p class="tag">Состояние: ${netEsc(netLabels[e.attributes.state] || e.attributes.state)}</p>`:''}${e.attributes.observed_at?`<p class="muted">Срез: ${netEsc(new Date(e.attributes.observed_at).toLocaleString('ru-RU'))}</p>`:''}
      ${netSources(e)}${Object.keys(e.attributes).length?`<details><summary>Контекст связи</summary><pre>${netEsc(JSON.stringify(e.attributes,null,2))}</pre></details>`:''}</article>`;}).join('') || '<p class="muted">Связей в выбранных типах нет. Это не медицинское отрицание.</p>'}`;
  netElement('network-focus').onclick=()=>netLoad(node.id);
  netElement('network-detail').querySelectorAll('[data-related]').forEach(button=>button.onclick=()=>netLoad(button.dataset.related));
}
async function netSelect(id) {
  const request=++net.detailRequest;net.selected=id;netHighlight();netGeometry();
  netElement('network-detail').setAttribute('aria-busy','true');
  try {const info=await netAPI('network/nodes/'+encodeURIComponent(id),netParameters());if(request===net.detailRequest)netDetail(info);}
  catch(error) {if(request===net.detailRequest)netError(error.message);}
  finally {if(request===net.detailRequest)netElement('network-detail').setAttribute('aria-busy','false');}
}

netSVG.addEventListener('pointerdown',event=>{
  if(event.button!==0 || !net.data)return;
  const node=event.target.closest('[data-node-id]'),inverse=netSVG.getScreenCTM().inverse();
  const position=node?{...net.data.nodes.find(n=>n.id===node.dataset.nodeId).position}:null;
  net.drag={id:node?.dataset.nodeId,start:netPoint(event,inverse),inverse,view:{...net.view},position,moved:false};
  netSVG.setPointerCapture(event.pointerId);
});
netSVG.addEventListener('pointermove',event=>{
  const drag=net.drag;if(!drag)return;const p=netPoint(event,drag.inverse),dx=p.x-drag.start.x,dy=p.y-drag.start.y;
  if(Math.abs(dx)+Math.abs(dy)>4)drag.moved=true;
  if(drag.id) {const node=net.data.nodes.find(n=>n.id===drag.id);node.position={x:drag.position.x+dx,y:drag.position.y+dy};netGeometry();}
  else {net.view={...drag.view,x:drag.view.x-dx,y:drag.view.y-dy};netWriteView();}
});
netSVG.addEventListener('pointerup',()=>{const drag=net.drag;net.drag=null;if(drag?.id && !drag.moved)netSelect(drag.id);});
netSVG.addEventListener('pointercancel',()=>{net.drag=null;});
netSVG.addEventListener('keydown',event=>{const id=event.target.closest('[data-node-id]')?.dataset.nodeId;if(id && ['Enter',' '].includes(event.key)){event.preventDefault();netSelect(id);}});
netSVG.addEventListener('wheel',event=>{event.preventDefault();netZoom(event.deltaY>0?1.15:1/1.15,netPoint(event));},{passive:false});
netElement('network-zoom-in').onclick=()=>netZoom(1/1.3);
netElement('network-zoom-out').onclick=()=>netZoom(1.3);
netElement('network-fit').onclick=netFit;
netElement('network-labels').onchange=()=>{netHighlight();netFit();};
netElement('network-edge-labels').onchange=netHighlight;
netElement('network-all').onclick=()=>{netElement('network-labels').checked=false;netLoad(null);};
netElement('network-apply').onclick=()=>{
  net.types=[...netElement('network-types').querySelectorAll('input:checked')].map(e=>e.value);
  net.relations=[...netElement('network-relations').querySelectorAll('input:checked')].map(e=>e.value);
  netLoad(null);
};
netElement('network-reset').onclick=()=>{net.types=null;net.relations=null;netElement('network-labels').checked=true;netLoad(null);};
netElement('network-search').onsubmit=async event=>{
  event.preventDefault();netError('');const query=netParameters();query.set('q',netElement('network-query').value);
  try {const result=await netAPI('network/search',query);netElement('network-search-results').innerHTML=result.items.length?result.items.map(n=>`<button type="button" class="secondary" data-search-node="${netEsc(n.id)}">${netEsc(n.label)} · ${netEsc(n.type_label)}</button>`).join(''):'<p class="muted">Объекты не найдены.</p>';
    netElement('network-search-results').querySelectorAll('button').forEach(button=>button.onclick=()=>{netElement('network-labels').checked=true;netLoad(button.dataset.searchNode);});
  }catch(error){netError(error.message);}
};
netElement('network-path').onsubmit=async event=>{
  event.preventDefault();netError('');const request=++net.request;netElement('network-app').setAttribute('aria-busy','true');
  const query=netParameters();query.set('source',netElement('network-path-from').value.trim());query.set('target',netElement('network-path-to').value.trim());query.set('direction',netElement('network-direction').value);
  try {const result=await netAPI('network/path',query);if(request!==net.request)return;
    netElement('network-path-result').textContent=result.found?`Длина пути: ${result.length}. ${result.note}`:result.note;
    if(result.found){net.focus=null;net.selected=null;net.pathNodes=new Set(result.node_ids);net.pathEdges=new Set(result.edges.map(e=>e.id));netElement('network-labels').checked=true;netDraw(result.graph,'Структурный путь между объектами');}
  }catch(error){if(request===net.request)netError(error.message);}
  finally{if(request===net.request)netElement('network-app').setAttribute('aria-busy','false');}
};
async function netAllPages(path) {let items=[],offset=0;while(true){const data=await netAPI(path,{limit:'100',offset:String(offset)});items.push(...data.items);offset+=data.items.length;if(offset>=data.total || !data.items.length)return items;}}
async function netPatients() {
  try {const patients=await netAllPages('patients');netElement('network-patient').innerHTML='<option value="">Без пациента</option>'+patients.map(p=>`<option value="${netEsc(p.id)}">${netEsc(p.full_name)}</option>`).join('');
    if(net.patient){netElement('network-patient').value=net.patient;await netEncounters(net.patient);}
    if(net.encounter)netElement('network-context').textContent='Показан снимок обследования '+net.encounter+'. Для сброса выберите «Без пациента».';
  } catch(error){netElement('network-context').textContent='Список пациентов недоступен. Справочная сеть остаётся доступной.';}
}
async function netEncounters(patient) {
  const selector=netElement('network-encounter');selector.disabled=!patient;
  selector.innerHTML='<option value="">Текущая карточка — только анамнез</option>';
  if(patient){const items=await netAllPages('patients/'+encodeURIComponent(patient)+'/encounters');selector.innerHTML+=items.map(e=>`<option value="${netEsc(e.id)}">${netEsc(new Date(e.observed_at).toLocaleString('ru-RU'))} · ${e.status==='completed'?'Завершено':'Черновик'}</option>`).join('');}
}
netElement('network-patient').onchange=async()=>{
  net.patient=netElement('network-patient').value || null;net.encounter=null;netElement('network-context').textContent='';
  try{await netEncounters(net.patient);netLoad(net.patient?'patient:'+net.patient:'disease:influenza');netOptions();}catch(error){netError(error.message);}
};
netElement('network-encounter').onchange=()=>{net.encounter=netElement('network-encounter').value || null;netLoad(net.patient?'patient:'+net.patient:null);};

async function netOptions() {
  try {const data=await netAPI('network',netParameters(false));netElement('network-options').innerHTML=data.nodes.map(n=>`<option value="${netEsc(n.id)}">${netEsc(n.label)} · ${netEsc(n.type_label)}</option>`).join('');}
  catch(error){/* Main loading control reports errors; optional suggestions may retry on reload. */}
}
if(matchMedia('(max-width: 650px)').matches)netElement('network-labels').checked=false;
netLoad();netPatients();netOptions();
