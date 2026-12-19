'use strict';
// Shared compositor editor: coordinates are percentages of the entire LED raster.
function mappingNormalize(raw={}) {
  const n=(k,d,min,max)=>Math.max(min,Math.min(max,Number.isFinite(Number(raw[k]))&&raw[k]!==''?Number(raw[k]):d));
  const w=n('w',100,1,100),h=n('h',50,1,100);
  return {id:typeof raw.id==='string'?raw.id:'',x:n('x',0,0,100-w),y:n('y',0,0,100-h),w,h,
    fit:['contain','cover','stretch'].includes(raw.fit)?raw.fit:'cover',angle:n('angle',0,-180,180),
    opacity:n('opacity',100,0,100),pulse:raw.pulse===true};
}
function mappingEditor(root, send) {
  const by=k=>root.querySelector('[data-map="'+k+'"]');
  let slot=0, items=[], live=[null,null], saved=[null,null], dirty=false, pending=false, drag=null, signature='', draft=mappingNormalize();
  const fields=['x','y','w','h','fit','angle','opacity'];
  const read=()=>mappingNormalize({id:by('file').value,...Object.fromEntries(fields.map(k=>[k,by(k).value])),pulse:by('pulse').checked});
  function paint(){
    for(const k of fields)by(k).value=draft[k];
    by('file').value=draft.id;by('pulse').checked=draft.pulse;
    const box=by('canvas');
    box.querySelectorAll('.map-rect').forEach((el,i)=>{
      const r=i===slot?draft:live[i];el.hidden=!r;el.classList.toggle('selected',i===slot);
      if(r){Object.assign(el.style,{left:r.x+'%',top:r.y+'%',width:r.w+'%',height:r.h+'%'});el.querySelector('span').textContent='Capa '+(i+1)+(i===slot?' · borrador':' · directo');}
    });
  }
  function select(i){slot=i;by('slot').value=String(i);draft=mappingNormalize(live[i]||saved[i]||{y:i*50});dirty=false;paint();}
  function update(nextItems,nextLive,nextSaved,aspect=16/9){
    items=nextItems||[];live=nextLive||[null,null];saved=nextSaved||[null,null];
    const sig=JSON.stringify(items.map(({id,name})=>[id,name]));
    if(sig!==signature){signature=sig;by('file').replaceChildren(new Option('Seleccionar archivo',''),...items.map(x=>new Option(x.name,x.id)));}
    by('canvas').style.aspectRatio=String(aspect);
    by('live').textContent='En directo: '+live.map((r,i)=>r?'Capa '+(i+1)+' · '+(items.find(x=>x.id===r.id)?.name||'Archivo'):null).filter(Boolean).join(' | ');
    if(!live.some(Boolean))by('live').textContent='Sin capas en directo · modo original';
    if(!dirty&&!pending&&!drag)select(slot);
    else if(!root.contains(document.activeElement)||!['INPUT','SELECT'].includes(document.activeElement.tagName))paint();
  }
  by('slot').onchange=()=>select(Number(by('slot').value));
  for(const k of ['file',...fields,'pulse']){by(k).oninput=()=>{dirty=true;};by(k).onchange=()=>{draft=read();dirty=true;paint();};}
  for(const b of root.querySelectorAll('[data-map-preset]'))b.onclick=()=>{
    const presets={top:{x:0,y:0,w:100,h:50},bottom:{x:0,y:50,w:100,h:50},full:{x:0,y:0,w:100,h:100}};
    draft=mappingNormalize({...read(),...presets[b.dataset.mapPreset]});dirty=true;paint();
  };
  by('canvas').onpointerdown=e=>{
    const el=e.target.closest('.map-rect');if(!el||Number(el.dataset.slot)!==slot)return;
    e.preventDefault();el.setPointerCapture(e.pointerId);
    drag={id:e.pointerId,x:e.clientX,y:e.clientY,base:{...draft},resize:!!e.target.closest('.map-handle')};
  };
  by('canvas').onpointermove=e=>{
    if(!drag||drag.id!==e.pointerId)return;
    const r=by('canvas').getBoundingClientRect(),dx=(e.clientX-drag.x)*100/r.width,dy=(e.clientY-drag.y)*100/r.height,b=drag.base;
    draft=mappingNormalize(drag.resize?{...b,w:Math.min(100-b.x,b.w+dx),h:Math.min(100-b.y,b.h+dy)}:{...b,x:b.x+dx,y:b.y+dy});
    for(const k of ['x','y','w','h'])draft[k]=Math.round(draft[k]*10)/10;
    dirty=true;paint();
  };
  by('canvas').onpointerup=by('canvas').onpointercancel=()=>{drag=null;};
  async function submit(op){
    if(pending)return;
    if(op==='apply'){draft=read();if(!draft.id){by('status').textContent='Selecciona un archivo de la biblioteca.';return;}}
    pending=true;by('status').textContent='Esperando confirmación del PC…';
    for(const k of ['apply','remove','exit','slot'])by(k).disabled=true;
    try{await send({op,slot,config:{...draft}});dirty=false;by('status').textContent=op==='apply'?'Capa aplicada en directo.':'Salida actualizada.';}
    catch(e){by('status').textContent=e.message||String(e);}
    finally{pending=false;for(const k of ['apply','remove','exit','slot'])by(k).disabled=false;}
  }
  by('apply').onclick=()=>submit('apply');by('remove').onclick=()=>submit('remove');by('exit').onclick=()=>submit('exit');
  paint();return {update};
}
