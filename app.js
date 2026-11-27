'use strict';

const el = id => document.getElementById(id);
const number = new Intl.NumberFormat('en-US');
const prettyDate = day => new Intl.DateTimeFormat('en-US', {
  month: 'short', day: 'numeric', year: 'numeric', timeZone: 'UTC'
}).format(new Date(day + 'T00:00:00Z'));
const dayText = date => date.toISOString().slice(0, 10);
const make = (tag, text, cls) => {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (cls) node.className = cls;
  return node;
};
function externalLink(label, url) {
  const link = make('a', label, 'source-link');
  const dest = new URL(url, document.baseURI);
  if (dest.protocol === 'https:' || dest.protocol === 'http:') link.href = dest.href;
  return link;
}
const model = {
  manifest: null, records: [], mapped: 0, categories: new Set(), filter: null,
  page: 0, group: null, view: 'map', phase: 'loading', dirty: false, version: 0
};
const chunkCache = new Map();
const perPage = 25;
const roadLayers = new Map();
let roadReferences = {};
let map, dots, frame, lastTileSucceeded = false, tilesProblem = false;
const count = n => number.format(n);
const labelType = value => String(value || 'Unclassified');
const recordUrl = rec => typeof window.recordSourceUrl==='function' ? window.recordSourceUrl(rec.city,rec.row) || rec.city.url : rec.city.url;
const selectedIds = () => Array.from(document.querySelectorAll('#cities input:checked'), input => input.value);

function announce(message) { el('status').textContent = message; }
function errorMessage(message) {
  el('validation').textContent = message;
  el('validation').hidden = !message;
}
function mapMessage(message) {
  el('map-message').textContent = message;
  el('map-message').hidden = !message;
}
function updateMapMessage() {
  if (model.phase === 'loading') mapMessage('Loading reports…');
  else if (model.phase === 'error') mapMessage('The reports could not be loaded.');
  else if (!model.records.length) mapMessage('No reports match these filters.');
  else if (!model.mapped) mapMessage('These reports have no usable coordinates. Open Records to see them.');
  else if (tilesProblem && !lastTileSucceeded) mapMessage('Street tiles are unavailable. The reference map and report locations are still shown.');
  else mapMessage('');
}

function initMap() {
  const motion=!window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  map = L.map('map', {maxZoom:19,minZoom:2,preferCanvas:true,scrollWheelZoom:false,zoomControl:false,zoomAnimation:motion,fadeAnimation:motion,markerZoomAnimation:motion});
  map.setView([39.8, -97.5], 4);
  L.control.zoom({position: 'topleft'}).addTo(map);
  L.control.scale({position: 'bottomleft', imperial: false}).addTo(map);
  map.createPane('regional');
  map.getPane('regional').style.zIndex = '190';
  fetch('vendor/regional-boundaries.json').then(res => res.ok ? res.json() : null).then(data => {
    if (data) L.geoJSON(data, {pane:'regional', interactive:false, renderer: L.svg({pane:'regional'}),
      style: {fillColor:'#f0efdf', fillOpacity:1, color:'#a9b8a4', weight:1}}).addTo(map);
  }).catch(() => {});
  map.createPane('city-reference');
  map.getPane('city-reference').style.zIndex='195';
  fetch('vendor/city-reference.json').then(response=>response.ok?response.json():{}).then(data=>{
    roadReferences=data; drawReferences();
  }).catch(()=>{});
  const tiles = L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom: 19, keepBuffer: 1,
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a> · <a href="https://www.naturalearthdata.com/">Natural Earth</a> · <a href="https://tigerweb.geo.census.gov/tigerweb/">U.S. Census Bureau</a>'
  });
  tiles.on('tileload', () => {
    if (!lastTileSucceeded) { lastTileSucceeded = true; updateMapMessage(); }
  });
  tiles.on('tileerror', () => {
    if (!tilesProblem) { tilesProblem = true; updateMapMessage(); }
  });
  tiles.addTo(map);
  dots = L.layerGroup().addTo(map);
  map.on('moveend zoomend', queueDraw);
}

function drawReferences(){
  if(!map)return;
  const bounds=map.getBounds(),zoom=map.getZoom();
  const selected=new Set((model.filter?.cities||[]).map(city=>city.id));
  for(const [id,info] of Object.entries(roadReferences)){
    const show=zoom>=8&&selected.has(id)&&bounds.intersects(info.bounds);
    if(show&&!roadLayers.has(id)) {
      const layer=L.layerGroup();
      L.imageOverlay(info.file,info.bounds,{pane:'city-reference',className:'local-city-reference',interactive:false,opacity:.83}).addTo(layer);
      L.marker(info.center,{pane:'city-reference',interactive:false,keyboard:false,icon:L.divIcon({
        className:'reference-city-label',html:make('span',info.name),iconSize:[140,18],iconAnchor:[70,9]
      })}).addTo(layer);
      layer.addTo(map);roadLayers.set(id,layer);
    } else if(!show&&roadLayers.has(id)){
      roadLayers.get(id).remove();roadLayers.delete(id);
    }
  }
}

function recordPopup(group) {
  const wrap = make('div');
  if (group.items.length === 1) {
    const rec = group.items[0];
    wrap.append(make('strong', labelType(rec.row[5])), make('p', rec.city.name + ' · ' + prettyDate(rec.row[1])),
      make('p', String(rec.row[4] || 'Category unavailable')), make('p', 'Record ' + rec.row[0]), externalLink('Open source ↗',recordUrl(rec)));
  } else {
    wrap.append(make('strong', count(group.items.length) + ' reports'), make('p', 'Grouped at this map scale.'));
    if (map.getZoom() < map.getMaxZoom()) {
      const zoom = make('button', 'Zoom in', 'text-button'); zoom.type = 'button';
      zoom.addEventListener('click', () => { map.closePopup(); map.setView(group.position, Math.min(map.getZoom()+2, map.getMaxZoom())); });
      wrap.append(zoom, document.createTextNode(' · '));
    }
    const records = make('button', 'View these records', 'text-button'); records.type = 'button';
    records.addEventListener('click', () => { map.closePopup(); model.group = group.items; selectView('list'); el('list-title').focus(); });
    wrap.append(records);
  }
  return wrap;
}
function queueDraw() {
  cancelAnimationFrame(frame);
  if (model.view === 'map') frame = requestAnimationFrame(drawPoints);
}
function drawPoints() {
  if (!map || !dots) return;
  drawReferences();
  dots.clearLayers();
  if (!model.mapped || model.phase !== 'ready') return;
  const zoom = map.getZoom();
  const scale = 256 * 2 ** zoom;
  const bounds = map.getPixelBounds();
  const cell = zoom >= 17 ? 27 : zoom >= 13 ? 47 : 59;
  const groups = new Map();
  for (const record of model.records) {
    if (record.worldX === null) continue;
    const x = record.worldX * scale, y = record.worldY * scale;
    if (x < bounds.min.x-cell || x > bounds.max.x+cell || y < bounds.min.y-cell || y > bounds.max.y+cell) continue;
    const key = Math.floor(x/cell) + '/' + Math.floor(y/cell);
    let g = groups.get(key);
    if (!g) {g = {items:[], latitude:0, longitude:0}; groups.set(key,g);}
    g.items.push(record); g.latitude += record.row[2]; g.longitude += record.row[3];
  }
  for (const g of groups.values()) {
    const n = g.items.length;
    g.position = [g.latitude/n, g.longitude/n];
    const size = n === 1 ? 11 : Math.min(49, Math.round(22+Math.log2(n)*2.5));
    const text = n === 1 ? '' : n < 1000 ? String(n) : (Math.round(n/100)/10)+'k';
    const title = n === 1 ? labelType(g.items[0].row[5]) + ', ' + prettyDate(g.items[0].row[1]) : count(n)+' reports. Explore group';
    const marker = L.marker(g.position, {
      icon: L.divIcon({className:'atlas-marker ' + (n===1?'single':n>=40?'large':''),html:text,iconSize:[size,size],iconAnchor:[size/2,size/2]}),
      title, alt:title, keyboard:true, riseOnHover:true
    }).bindPopup(() => recordPopup(g), {maxWidth:270});
    marker.addTo(dots);
    marker.getElement()?.setAttribute('aria-label',title);
  }
}

function renderSources() {
  const list = el('source-list');
  list.replaceChildren();
  for (const city of model.manifest.cities) {
    const detail = make('details', undefined, 'source-entry');
    const summary = make('summary');
    summary.append(make('span',city.name + ', ' + city.state,'source-name'),make('span',count(city.total)+' reports','source-coverage'));
    detail.append(summary);
    detail.append(make('p',prettyDate(city.minDate)+' – '+prettyDate(city.maxDate)+' · '+count(city.mapped)+' with coordinates.'));
    if (city.notes) detail.append(make('p',Array.isArray(city.notes)?city.notes.join(' '):String(city.notes)));
    detail.append(externalLink(city.source + ' ↗',city.url));
    list.append(detail);
  }
}
function setDefaults() {
  const cities = model.manifest.cities;
  const newest = cities.filter(c=>c.mapped>0).sort((a,b)=>b.maxDate.localeCompare(a.maxDate)||b.mapped-a.mapped)[0] || cities[0];
  const latest = new Date(newest.maxDate+'T00:00:00Z');
  const start = new Date(latest);
  start.setUTCDate(start.getUTCDate()-29);
  document.querySelectorAll('#cities input').forEach(input => {input.checked=input.value===newest.id;});
  updateCitySummary();
  el('city-picker').open=false;
  el('through').value = newest.maxDate;
  el('from').value = dayText(start) < newest.minDate ? newest.minDate : dayText(start);
  el('report-type').value = '';
}
function updateCitySummary() {
  const ids=selectedIds(),cities=model.manifest.cities.filter(c=>ids.includes(c.id));
  el('city-summary').textContent=!cities.length?'Choose cities':cities.length===1?cities[0].name:cities.length===model.manifest.cities.length?'All '+cities.length+' cities':cities.length+' cities selected';
  el('toggle-cities').textContent=cities.length===model.manifest.cities.length?'Clear selection':'Select all';
}
function renderCities() {
  const list=el('cities'); list.replaceChildren();
  for (const c of model.manifest.cities) {
    const label=make('label',undefined,'city'); const input=document.createElement('input');
    input.type='checkbox';input.value=c.id;input.name='city';
    const name=make('span',c.name);label.append(input,name);list.append(label);
  }
}
function renderCategories(value) {
  const select=el('report-type');const options=[new Option('All categories','')];
  const labels=new Set(model.categories);if(value)labels.add(value);
  for(const type of [...labels].sort((a,b)=>a.localeCompare(b)))options.push(new Option(type,type));
  select.replaceChildren(...options);select.value=value;
}

async function loadChunk(path) {
  let entry=chunkCache.get(path);
  if (entry) { chunkCache.delete(path);chunkCache.set(path,entry);return entry; }
  const request=(async()=>{
    const res=await fetch(path);
    if(!res.ok)throw new Error('HTTP '+res.status);
    const bytes=new Uint8Array(await res.arrayBuffer());
    let json;
    if(bytes[0]===0x1f&&bytes[1]===0x8b) {
      if(typeof DecompressionStream==='undefined')throw new Error('This browser cannot open compressed data. Try a recent browser.');
      const stream=new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'));
      json=await new Response(stream).json();
    } else json=JSON.parse(new TextDecoder().decode(bytes));
    if(!Array.isArray(json))throw new Error('Invalid data chunk');
    return json;
  })();
  chunkCache.set(path,request);
  if(chunkCache.size>6)chunkCache.delete(chunkCache.keys().next().value);
  try{return await request;}catch(e){if(chunkCache.get(path)===request)chunkCache.delete(path);throw e;}
}
function fitCities() {
  if(!map||!model.filter)return;
  const cities=model.filter.cities;
  const centers=cities.map(c=>c.center).filter(c=>Array.isArray(c)&&c.length===2);
  if(!centers.length)return;
  if(centers.length===1) {
    const center=centers[0];
    const locs=L.latLngBounds(center,center);
    let found=0;
    for(const rec of model.records){
      if(rec.worldX!==null&&Math.abs(rec.row[2]-center[0])<1.6&&Math.abs(rec.row[3]-center[1])<1.9) {
        locs.extend([rec.row[2],rec.row[3]]);found++;
      }
    }
    if(found>0) map.fitBounds(locs,{padding:[24,24],maxZoom:12,animate:false});
    else map.setView(center,11,{animate:false});
  } else {
    map.fitBounds(L.latLngBounds(centers).pad(.1),{padding:[39,38],maxZoom:11,animate:false});
  }
}
function position(row) {
  let lat=row[2],lon=row[3];
  if(!Number.isFinite(lat)||!Number.isFinite(lon)||Math.abs(lat)>85.05113||Math.abs(lon)>180)return [null,null];
  const sine=Math.sin(lat*Math.PI/180);
  return [(lon+180)/360,(1-Math.log((1+sine)/(1-sine))/(2*Math.PI))/2];
}
async function applyFilters() {
  if(!model.manifest)return;
  const ids=selectedIds();const cities=model.manifest.cities.filter(c=>ids.includes(c.id));
  const from=el('from').value, through=el('through').value, type=el('report-type').value;
  if(!cities.length||!from||!through||from>through) {
    errorMessage(!cities.length?'Choose at least one city.':!from||!through?'Enter both dates.':'The end date must be on or after the start date.');
    return;
  }
  errorMessage('');
  const revision=++model.version;
  model.phase='loading';model.dirty=false;model.group=null;model.page=0;
  el('apply').disabled=true;el('download').disabled=true;el('total').textContent='…';el('location-count').textContent='Loading matching records…';
  el('place-title').textContent=cities.length===1?cities[0].name:'Selected cities';
  el('list-title').textContent='Matching records';el('list-count').textContent='Loading…';el('records').replaceChildren();el('page-no').textContent='';el('previous').disabled=true;el('next').disabled=true;el('clear-group').hidden=true;
  dots.clearLayers();updateMapMessage();announce('Loading reports.');
  const types=new Set(),records=[];
  const work=cities.flatMap(city=>city.chunks.filter(c=>String(c.year)>=from.slice(0,4)&&String(c.year)<=through.slice(0,4)).map(c=>({city,path:c.path})));
  let cursor=0,mapped=0;
  async function nextChunk() {
    while(cursor<work.length&&revision===model.version){
      const {city,path}=work[cursor++];
      const rows=await loadChunk(path);
      if(revision!==model.version)return;
      for(const row of rows){
        if(row[1]<from||row[1]>through)continue;
        const cat=labelType(row[5]);types.add(cat);
        if(type&&cat!==type)continue;
        const [worldX,worldY]=position(row);
        if(worldX!==null)mapped++;
        records.push({city,row,worldX,worldY});
      }
    }
  }
  try{
    await Promise.all(Array.from({length:Math.min(3,work.length)},nextChunk));
    if(revision!==model.version)return;
    records.sort((a,b)=>b.row[1].localeCompare(a.row[1])||a.city.name.localeCompare(b.city.name)||String(a.row[0]).localeCompare(String(b.row[0])));
    model.records=records;model.mapped=mapped;model.categories=types;
    model.filter={cities,from,through,type};model.phase='ready';
    renderCategories(type);el('total').textContent=count(records.length);
    el('location-count').textContent=count(mapped)+' mapped · '+count(records.length-mapped)+' without map coordinates';
    el('download').disabled=records.length===0;el('apply').disabled=false;
    renderList();fitCities();queueDraw();updateMapMessage();
    announce(count(records.length)+' matching reports, '+count(mapped)+' mapped.');
  }catch(e){
    if(revision!==model.version)return;
    model.phase='error';model.records=[];model.mapped=0;model.filter=null;el('total').textContent='–';el('location-count').textContent='Results unavailable.';
    el('apply').disabled=false;el('download').disabled=true;renderList();updateMapMessage();
    errorMessage(e.message.includes('compressed data')?e.message:'Some source files could not be loaded. Apply filters again to retry.');
  }
}

function renderList(){
  const group=model.group;
  const results=group||model.records;
  const pages=Math.max(1,Math.ceil(results.length/perPage));
  model.page=Math.min(Math.max(0,model.page),pages-1);
  const start=model.page*perPage,end=Math.min(start+perPage,results.length);
  el('clear-group').hidden=!group;
  el('list-title').textContent=group?'Reports in this group':'Matching records';
  el('list-title').tabIndex=-1;
  el('list-count').textContent=results.length?count(start+1)+'–'+count(end)+' of '+count(results.length):'No records to display.';
  el('page-no').textContent=results.length?'Page '+count(model.page+1)+' of '+count(pages):'';
  el('previous').disabled=model.page===0;el('next').disabled=model.page+1>=pages;
  const lines=document.createDocumentFragment();
  for(const rec of results.slice(start,end)) {
    const r=rec.row, tr=make('tr');
    const description=make('td',labelType(r[5]));
    if(r[4]&&r[4]!==r[5])description.append(make('span',String(r[4]),'record-id'));
    description.append(make('span',String(r[0]),'record-id'));
    const sourceLink=externalLink('Open source ↗',recordUrl(rec));sourceLink.classList.add('record-link');description.append(sourceLink);
    const loc=make('td',rec.worldX===null?'Unavailable':'');
    if(rec.worldX!==null) {
      const locate=make('button','Show on map','text-button');locate.type='button';
      locate.addEventListener('click',()=>{
        selectView('map');map.invalidateSize({pan:false});map.setView([r[2],r[3]],17,{animate:false});
        L.popup().setLatLng([r[2],r[3]]).setContent(recordPopup({items:[rec]})).openOn(map);
      });loc.append(locate);
    }
    tr.append(make('td',r[1]),make('td',rec.city.name),description,loc);lines.append(tr);
  }
  el('records').replaceChildren(lines);
}
function selectView(view) {
  model.view=view;
  el('map-tab').setAttribute('aria-pressed',String(view==='map'));
  el('list-tab').setAttribute('aria-pressed',String(view==='list'));
  el('map-panel').hidden=view!=='map';el('list-panel').hidden=view!=='list';
  document.querySelector('.map-key').hidden=view!=='map';
  if(view==='map'){map?.invalidateSize({pan:false});queueDraw();}
  else if(model.phase==='ready')renderList();
}
function csvValue(value){
  let text=value===null||value===undefined?'':String(value);
  if(typeof value==='string'&&/^[=+\-@\t\r]/.test(text))text="'"+text;
  return '"'+text.replaceAll('"','""')+'"';
}
async function exportRecords() {
  if(model.phase!=='ready'||model.dirty||!model.filter||!model.records.length)return;
  const rows=model.records,filter=model.filter;
  const filename='rat-reports_'+filter.from+'_'+filter.through+'.csv';
  const header=['record_id','reported_date','city','state','latitude','longitude','original_type','standard_type','source_name','dataset_url','source_url'];
  const parts=[];let writer;
  try {
    if(rows.length>100000 && typeof window.showSaveFilePicker==='function') {
      try {
        const file=await window.showSaveFilePicker({suggestedName:filename,types:[{description:'CSV records',accept:{'text/csv':['.csv']}}]});
        writer=await file.createWritable();
      } catch(error) {
        if(error.name==='AbortError')return;
        if(error.name!=='SecurityError'&&error.name!=='NotAllowedError')throw error;
      }
    }
    const button=el('download');button.disabled=true;button.textContent='Preparing CSV…';
    const write=async text=>{if(writer)await writer.write(text);else parts.push(new TextEncoder().encode(text));};
    await write('\uFEFF'+header.join(',')+'\r\n');
    for(let start=0;start<rows.length;start+=1800){
      const lines=[];
      for(const rec of rows.slice(start,start+1800)){
        const r=rec.row,c=rec.city;
        lines.push([r[0],r[1],c.name,c.state,r[2],r[3],r[4],r[5],c.source,c.url,recordUrl(rec)].map(csvValue).join(',')+'\r\n');
      }
      await write(lines.join(''));
      if(start%9000===0&&rows.length>9000)await new Promise(done=>setTimeout(done,0));
    }
    if(writer)await writer.close();
    else {
      const url=URL.createObjectURL(new Blob(parts,{type:'text/csv;charset=utf-8'}));
      const a=make('a');a.href=url;a.download=filename;document.body.append(a);a.click();a.remove();
      setTimeout(()=>URL.revokeObjectURL(url),30000);
    }
    announce('Downloaded '+count(rows.length)+' matching records.');
  } catch(error) {
    if(writer)await writer.abort().catch(()=>{});
    errorMessage('The CSV could not be saved. Try the download again.');
  } finally {
    el('download').innerHTML='<span aria-hidden="true">↓</span> Download CSV';
    el('download').disabled=model.phase!=='ready'||model.dirty||!model.records.length;
  }
}
function bindControls() {
  el('filters').addEventListener('submit',e=>{e.preventDefault();applyFilters();});
  el('filters').addEventListener('input',()=>{
    model.dirty=true;errorMessage('');
    el('download').disabled=true;
    el('apply').disabled=false;
    if(model.phase==='loading'){model.version++;model.phase='dirty';}
    el('location-count').textContent='Apply filters to update results.';
  });
  el('cities').addEventListener('change',updateCitySummary);
  document.addEventListener('pointerdown',event=>{
    if(!el('city-picker').contains(event.target))el('city-picker').open=false;
  });
  el('city-picker').addEventListener('focusout',event=>{
    if(event.relatedTarget&&!el('city-picker').contains(event.relatedTarget))el('city-picker').open=false;
  });
  el('city-picker').addEventListener('keydown',event=>{
    if(event.key==='Escape'){el('city-picker').open=false;el('city-picker').querySelector('summary').focus();}
  });
  el('toggle-cities').addEventListener('click',()=>{
    const all=selectedIds().length===model.manifest.cities.length;
    document.querySelectorAll('#cities input').forEach(input=>{input.checked=!all;});
    el('cities').dispatchEvent(new Event('change',{bubbles:true}));
    el('cities').dispatchEvent(new Event('input',{bubbles:true}));
  });
  function quickDates(recent){
    const ids=selectedIds(),candidates=model.manifest.cities.filter(c=>ids.includes(c.id));
    if(!candidates.length){errorMessage('Choose at least one city.');return;}
    const first=candidates.map(c=>c.minDate).sort()[0],last=candidates.map(c=>c.maxDate).sort().at(-1);
    const day=new Date(last+'T00:00:00Z');day.setUTCDate(day.getUTCDate()-29);
    el('from').value=recent&&dayText(day)>first?dayText(day):first;
    el('through').value=last;el('through').dispatchEvent(new Event('input',{bubbles:true}));
  }
  el('recent').addEventListener('click',()=>quickDates(true));
  el('all-dates').addEventListener('click',()=>quickDates(false));
  el('reset').addEventListener('click',()=>{setDefaults();applyFilters();});
  el('map-tab').addEventListener('click',()=>selectView('map'));
  el('list-tab').addEventListener('click',()=>{model.page=0;selectView('list');});
  el('fit-map').addEventListener('click',fitCities);
  el('clear-group').addEventListener('click',()=>{model.group=null;model.page=0;renderList();});
  el('previous').addEventListener('click',()=>{model.page--;renderList();el('list-panel').scrollTop=0;});
  el('next').addEventListener('click',()=>{model.page++;renderList();el('list-panel').scrollTop=0;});
  el('download').addEventListener('click',exportRecords);
}
async function start() {
  try {
    initMap();bindControls();
    const r=await fetch('data/manifest.json',{cache:'no-cache'});if(!r.ok)throw new Error('Manifest unavailable');
    const manifest=await r.json();
    if(!Array.isArray(manifest.cities)||!manifest.cities.length)throw new Error('No cities');
    model.manifest=manifest;
    el('updated').textContent=manifest.cities.length+' cities · Updated '+prettyDate(manifest.updated);
    el('edition').hidden=false;el('reset').disabled=false;
    renderCities();renderSources();setDefaults();await applyFilters();
  } catch(e) {
    model.phase='error';mapMessage('The atlas could not load its public data.');
    el('location-count').textContent='Reload the page to try again.';el('source-list').textContent='Source details unavailable.';
    el('cities').textContent='City list unavailable.';errorMessage('The atlas could not start. Reload to try again.');
  }
}
start();
