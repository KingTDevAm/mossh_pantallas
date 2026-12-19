'use strict';
const MEDIA_DEFAULT={effect:'pulse',fit:'contain',scale:100,angle:0,x:0,y:0,intensity:.6,mix:.7};
function normalizeMedia(v){let m={...MEDIA_DEFAULT,...(v||{})};if(!['pulse','drift','blend','plain'].includes(m.effect))m.effect='pulse';if(!['cover','contain'].includes(m.fit))m.fit='contain';for(const [k,l,h] of [['scale',10,300],['angle',-180,180],['x',-100,100],['y',-100,100],['intensity',0,1],['mix',.1,1]])m[k]=clamp(num(m[k],MEDIA_DEFAULT[k]),l,h);return m;}
function mediaRect(sw,sh,w,h,fit,zoom){let k=(fit==='contain'?Math.min(w/sw,h/sh):Math.max(w/sw,h/sh))*zoom;return {w:sw*k,h:sh*k};}
let mediaDB=null,mediaItems=[],mediaActive=null,mediaNode=null,mediaURL='',mediaSeq=0,mediaLoading=false,mediaSince=0,mediaMode='milk',mediaSeconds=20,mediaCursor=-1,mediaBusy=false;
try{mediaSeconds=clamp(num(localStorage.getItem('mossh-media-seconds')||20,20),5,180)}catch{}
function mediaStatus(t){$('mediaStatus').textContent=t;}
function mediaKind(f){let ext=(f.name||'').split('.').pop().toLowerCase();if(['image/jpeg','image/png','image/webp'].includes(f.type)||(!f.type&&['jpg','jpeg','png','webp'].includes(ext)))return 'image';if(['video/mp4','video/webm'].includes(f.type)||(!f.type&&['mp4','webm'].includes(ext)))return 'video';return null;}
function openMediaDB(){return new Promise((ok,no)=>{if(!window.indexedDB)return no(Error('Almacenamiento no disponible'));const r=indexedDB.open('mossh-media-studio',1);r.onupgradeneeded=()=>r.result.createObjectStore('media',{keyPath:'id'});r.onsuccess=()=>ok(r.result);r.onerror=()=>no(r.error);});}
function dbMedia(fn,write=false){return new Promise((ok,no)=>{if(!mediaDB)return no(Error('Biblioteca local no disponible'));const tx=mediaDB.transaction('media',write?'readwrite':'readonly');let r;try{r=fn(tx.objectStore('media'));}catch(e){no(e);return;}tx.oncomplete=()=>ok(r.result);tx.onabort=tx.onerror=()=>no(tx.error||Error('Error de almacenamiento'));});}
function releaseMedia(node,url){if(node?.tagName==='VIDEO'){node.pause();node.removeAttribute('src');node.load();}if(url)URL.revokeObjectURL(url);}
function prepareMedia(file,kind){return new Promise((ok,no)=>{const url=URL.createObjectURL(file),node=kind==='video'?document.createElement('video'):new Image();let done=false;const finish=(error)=>{if(done)return;done=true;clearTimeout(timer);node.onerror=null;node.onload=null;node.onloadeddata=null;if(error){releaseMedia(node,url);no(Error(error));}else ok({node,url});};const timer=setTimeout(()=>finish('Tiempo de lectura agotado'),15000);node.onerror=()=>finish('Formato o códec no compatible');if(kind==='video'){node.muted=true;node.defaultMuted=true;node.volume=0;node.loop=true;node.playsInline=true;node.preload='auto';node.onloadeddata=()=>finish(node.videoWidth&&node.videoHeight?'':'Video inválido');}else node.onload=()=>finish(node.naturalWidth&&node.naturalHeight?'':'Imagen inválida');node.src=url;});}
function syncMediaLayers(){for(const st of [stage,outputStage].filter(Boolean)){const el=st.querySelector('.media-layer');if(!el)continue;el.hidden=!mediaActive||!!(outputStage&&st===stage&&!$('pcPreview').checked);el.style.opacity=mediaActive?.settings.effect==='blend'&&engine&&!rafError?String(mediaActive.settings.mix):'1';}}
function stopMedia(){mediaSeq++;mediaLoading=false;releaseMedia(mediaNode,mediaURL);mediaNode=null;mediaURL='';mediaActive=null;syncMediaLayers();renderMediaList();if(current)$('presetNow').textContent=current;}
function setMediaMode(v){mediaMode=['milk','media','mixed'].includes(v)?v:'milk';$('mediaMode').value=mediaMode;lastChange=performance.now();}
function backMilk(){mapClear();playlistPlaying=false;renderPlaylist();setMediaMode('milk');stopMedia();mediaStatus('Butterchurn activo. Tus archivos se conservan.');}
function renderMediaList(){mapRefresh();const list=$('mediaList');list.replaceChildren();$('mediaCount').textContent='· '+mediaItems.length;$('mediaEditor').hidden=!mediaActive;if(mediaActive){$('mediaName').textContent=mediaActive.name;for(const el of document.querySelectorAll('[data-media]'))if(document.activeElement!==el)el.value=mediaActive.settings[el.dataset.media];}updateXY();for(const item of mediaItems){const row=document.createElement('div');row.className='media-row'+(mediaActive?.id===item.id?' active':'');let play=document.createElement('button');play.textContent=item.name;play.title=item.name;play.onclick=()=>{playlistPlaying=false;renderPlaylist();if(mediaMode==='milk')setMediaMode('media');selectMedia(item);};let del=document.createElement('button');del.textContent='Quitar';del.onclick=async()=>{if(!confirm('¿Quitar '+item.name+' de la biblioteca?'))return;try{await dbMedia(x=>x.delete(item.id),true);if(mediaActive?.id===item.id||mediaLoading)backMilk();for(let i=0;i<2;i++)if(mapLayers[i]?.config.id===item.id)mapRelease(i);mapSync();mediaItems=mediaItems.filter(x=>x.id!==item.id);playlist=playlist.filter(x=>x.id!==item.id);storePlaylist();renderPlaylist();renderMediaList();}catch(e){mediaStatus(e.message)}};row.append(play,del);list.append(row);}}
async function addMedia(files,transferId=null){if(mediaBusy)return {added:0,errors:['Otra carga en proceso']};mediaBusy=true;let added=0,errors=[];try{for(const file of files){try{if(transferId&&mediaItems.some(x=>x.id===transferId)){added++;continue;}if(!mediaDB)throw Error('Biblioteca no disponible');let kind=mediaKind(file);if(!kind)throw Error('Formato no admitido');if(!file.size||file.size>150*1024*1024)throw Error('Máximo 150 MB');if(mediaItems.length>=200)throw Error('Máximo 200 archivos');mediaStatus('Verificando '+file.name+'…');const p=await prepareMedia(file,kind);releaseMedia(p.node,p.url);const item={id:transferId||(crypto.randomUUID?.()||Date.now()+'-'+Math.random()),name:file.name.slice(0,200),kind,blob:file,settings:normalizeMedia(),created:Date.now()};await dbMedia(x=>x.put(item),true);mediaItems.push(item);added++;renderMediaList();}catch(e){errors.push(file.name+': '+(e.name==='QuotaExceededError'?'Sin espacio local':e.message));}}mediaStatus(added+' guardado(s). '+errors.join(' | '));return {added,errors};}finally{mediaBusy=false;$('mediaFiles').value='';}}
async function selectMedia(item){if(!item)return false;const seq=++mediaSeq;mediaLoading=true;let p;try{mediaStatus('Abriendo '+item.name+'…');p=await prepareMedia(item.blob,item.kind);if(p.node.tagName==='VIDEO')await p.node.play();if(seq!==mediaSeq){releaseMedia(p.node,p.url);return false;}mapClear();releaseMedia(mediaNode,mediaURL);mediaNode=p.node;mediaURL=p.url;mediaActive=item;mediaCursor=mediaItems.indexOf(item);mediaSince=performance.now();mediaLoading=false;drawMediaFrame(mediaSince);syncMediaLayers();renderMediaList();$('presetNow').textContent='Archivo · '+item.name;mediaStatus('En directo: '+item.name);return true;}catch(e){if(p)releaseMedia(p.node,p.url);if(seq===mediaSeq){mediaLoading=false;lastChange=mediaSince=performance.now();mediaStatus(e.message+' · Se conserva el contenido anterior.');}return false;}}
function nextMedia(){if(mediaLoading||!mediaItems.length)return false;mediaCursor=(mediaCursor+1)%mediaItems.length;return selectMedia(mediaItems[mediaCursor]);}
function random(){if(playlistPlaying)return advancePlaylist();if(mediaMode==='media')return nextMedia();if(mediaMode==='mixed'&&!mediaActive&&mediaItems.length)return nextMedia();if(mediaActive&&mediaMode==='mixed'){if(!randomPreset())return nextMedia();return;}return randomPreset();}
function mediaRotation(now){if(rotationPaused||mapLayers.some(Boolean))return;if(playlistPlaying){if(!mediaLoading&&!playlistHeld&&mediaActive&&now-mediaSince>=playlistDuration()*1000){mediaSince=now;advancePlaylist();}return;}if(mediaLoading)return;if(mediaActive){if(now-mediaSince>=mediaSeconds*1000){mediaSince=now;if(mediaMode==='mixed'){if(!randomPreset())nextMedia();}else if(mediaMode==='media'&&mediaItems.length>1)nextMedia();}return;}if(now-lastChange>=1000&&mediaMode==='media'&&mediaItems.length){lastChange=now;nextMedia();return;}if(s.rotation>0&&now-lastChange>=s.rotation*1000){lastChange=now;random();}}
const mediaDrawCache=new WeakMap();let mediaPCAt=0;
function drawMediaFrame(now){if(!mediaActive||!mediaNode)return;const cfg=mediaActive.settings,turn=s.a.rotate%180!==0,W=turn?s.a.h:s.a.w,H=turn?s.a.w:s.a.h,ratio=renderScale(W,H),w=Math.max(32,Math.round(W*ratio)),h=Math.max(32,Math.round(H*ratio)),sw=mediaActive.kind==='video'?mediaNode.videoWidth:mediaNode.naturalWidth,sh=mediaActive.kind==='video'?mediaNode.videoHeight:mediaNode.naturalHeight;if(!sw||!sh||(mediaActive.kind==='video'&&mediaNode.readyState<2))return;let t=(now-mediaSince)/1000,k=cfg.intensity,zoom=cfg.scale/100,dx=cfg.x*w/100,dy=cfg.y*h/100;if(cfg.effect==='pulse'||cfg.effect==='blend')zoom*=1+k*(.12*bass+.025*Math.sin(t*.7));if(cfg.effect==='drift'){zoom*=1+.06*k;dx+=Math.sin(t*.32)*w*.025*k;dy+=Math.cos(t*.27)*h*.025*k;}const r=mediaRect(sw,sh,w,h,cfg.fit,zoom);for(const st of (outputStage?[outputStage,...($('pcPreview').checked&&!document.hidden?[stage]:[])]:[stage])){const cv=st.querySelector('.media-layer');if(!cv)continue;const localCopy=!!outputStage&&st===stage;if(localCopy&&now-mediaPCAt<500)continue;if(localCopy)mediaPCAt=now;const kcopy=localCopy?Math.min(1,320/w,180/h):1,cw=Math.max(2,Math.round(w*kcopy)),ch=Math.max(2,Math.round(h*kcopy));const cacheKey=JSON.stringify([mediaActive.id,cfg,w,h,cw,ch,!!engine,rafError]);if(mediaActive.kind==='image'&&cfg.effect==='plain'&&mediaDrawCache.get(cv)===cacheKey)continue;mediaDrawCache.set(cv,cacheKey);if(cv.width!==cw||cv.height!==ch){cv.width=cw;cv.height=ch;}const ctx=cv.getContext('2d');ctx.setTransform(cw/w,0,0,ch/h,0,0);ctx.clearRect(0,0,w,h);if(cfg.effect!=='blend'||!engine||rafError){ctx.fillStyle='#000';ctx.fillRect(0,0,w,h);}ctx.translate(w/2+dx,h/2+dy);ctx.rotate(cfg.angle*Math.PI/180);ctx.drawImage(mediaNode,-r.w/2,-r.h/2,r.w,r.h);}}
async function editMedia(delta){if(!mediaActive)return false;const item=mediaActive,old=item.settings;item.settings=normalizeMedia({...old,...delta});syncMediaLayers();renderMediaList();try{await dbMedia(x=>x.put(item),true);mediaStatus('Ajustes guardados: '+item.name);return true;}catch(e){item.settings=old;syncMediaLayers();renderMediaList();mediaStatus('No se guardó: '+e.message);return false;}}
$('mediaMode').onchange=()=>{playlistPlaying=false;renderPlaylist();setMediaMode($('mediaMode').value);if(mediaMode==='milk')backMilk();else if(mediaMode==='media'&&!mediaActive)nextMedia();};
$('mediaSeconds').value=mediaSeconds;$('mediaSeconds').onchange=()=>{mediaSeconds=clamp(num($('mediaSeconds').value,20),5,180);$('mediaSeconds').value=mediaSeconds;try{localStorage.setItem('mossh-media-seconds',mediaSeconds)}catch{}};
$('mediaAdd').onclick=()=>$('mediaFiles').click();$('mediaFiles').onchange=()=>addMedia([...$('mediaFiles').files]);$('mediaBack').onclick=backMilk;$('mediaNext').onclick=()=>{if(playlistPlaying){advancePlaylist();return;}if(mediaMode==='milk')setMediaMode('media');nextMedia();};
$('mediaReset').onclick=()=>editMedia(MEDIA_DEFAULT);for(const el of document.querySelectorAll('[data-media]'))el.addEventListener('change',()=>editMedia({[el.dataset.media]:el.value}));
$('mediaDrop').ondragover=e=>e.preventDefault();$('mediaDrop').ondrop=e=>{e.preventDefault();addMedia([...e.dataTransfer.files]);};
$('mediaPersist').onclick=async()=>{try{let ok=await navigator.storage?.persist?.();mediaStatus(ok?'Persistencia autorizada.':'El navegador no concedió persistencia. Conserva respaldo.');}catch(e){mediaStatus(e.message)}};
async function initMedia(){renderMediaList();try{mediaDB=await openMediaDB();mediaItems=(await dbMedia(x=>x.getAll())).filter(x=>x?.blob instanceof Blob&&['image','video'].includes(x.kind)).map(x=>({...x,settings:normalizeMedia(x.settings)})).sort((a,b)=>a.created-b.created);renderMediaList();mediaStatus(mediaItems.length+' archivo(s) disponibles localmente.');}catch(e){mediaStatus('Biblioteca: '+e.message);}}
const lanToken=new URLSearchParams(location.hash.slice(1)).get('key');let lanBusy=false,lanReady=false,lastLanPoll=0,lanLastAck=null;
async function lanFetch(path,opt={}){const r=await fetch('/api/'+path,{...opt,headers:{'X-Mossh-Key':lanToken,...opt.headers},cache:'no-store'});if(!r.ok)throw Error('Control local: '+r.status);return r;}
async function lanPoll(){if(lanBusy)return;lanBusy=true;try{const poll=await (await lanFetch('next')).json();const cmd=poll.command;previewWanted=!!poll.preview;if(cmd){let result='';if(lanLastAck?.id===cmd.id)result=lanLastAck.result;else{try{if(cmd.action==='upload'){const r=await lanFetch('file/'+cmd.id),f=new File([await r.blob()],cmd.name,{type:cmd.type});const x=await addMedia([f],cmd.id);if(!x.added)throw Error(x.errors.join('; '));result='Archivo guardado en PC';}else if(cmd.action==='play'){const item=mediaItems.find(x=>x.id===cmd.value);if(!item)throw Error('Archivo no encontrado');playlistPlaying=false;renderPlaylist();setMediaMode('media');if(!await selectMedia(item))throw Error('No se pudo reproducir');result='Proyectando '+item.name;}else if(cmd.action==='next'){await random();result='Siguiente solicitado';}else if(cmd.action==='milk'){backMilk();result='Butterchurn activo';}else if(cmd.action==='text'){announcement=null;s.text=String(cmd.value||'').slice(0,240);s.brandMode='text';apply();save();result='Texto actualizado';}else if(cmd.action==='adjust'){if(!mediaActive||cmd.value?.id!==mediaActive.id)throw Error('El archivo activo cambió. Selecciónalo nuevamente.');if(!await editMedia(cmd.value.settings))throw Error('Ajuste no guardado');result='Ajustes guardados';}else if(cmd.action==='control'){result=await applyRemoteControl(cmd.value);}else throw Error('Acción no permitida');}catch(e){result='Error: '+e.message;}lanLastAck={id:cmd.id,result};}await lanFetch('ack',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({id:cmd.id,result})});}await lanFetch('state',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({active:mediaActive?.id||'',name:mediaActive?.name||current,settings:mediaActive?.settings||null,items:mediaItems.map(({id,name,kind})=>({id,name,kind})),...remoteState()})});$('lanStatus').textContent='Control local conectado. Mantén abierta esta pestaña.';}catch(e){catalogSignature='';$('lanStatus').textContent=e.message;}finally{lanBusy=false;}}
function tickLan(now){if(lanReady&&!lanBusy&&now-lastLanPoll>=1200){lastLanPoll=now;lanPoll();}}
async function initLan(){if(!lanToken||!['localhost','127.0.0.1'].includes(location.hostname))return;try{const info=await (await lanFetch('info')).json();$('lanLink').textContent=info.url;try{if(window.QRCode){$('lanQR').hidden=false;new QRCode($('lanQR'),{text:info.url,width:144,height:144,correctLevel:QRCode.CorrectLevel.M});}}catch{}$('lanCopy').hidden=false;$('lanCopy').onclick=()=>navigator.clipboard.writeText(info.url).catch(()=>{});lanReady=true;await lanPoll();}catch(e){$('lanStatus').textContent=e.message;}}


// Independent video layers over the entire logical LED raster.
const mapLayers=[null,null],mapRequests=[0,0];
let mapSaved=[null,null],mapEditorPC=null,mapPCAt=-Infinity;
try{const a=JSON.parse(localStorage.getItem('mossh-mapping-v1')||'null');if(Array.isArray(a))mapSaved=[0,1].map(i=>a[i]?.id?mappingNormalize(a[i]):null);}catch{}
function mapLive(){return mapLayers.map(x=>x?.config||null);}
function mapRefresh(){if(mapEditorPC)mapEditorPC.update(mediaItems,mapLive(),mapSaved,s.width/s.height);}
function mapPersist(){try{localStorage.setItem('mossh-mapping-v1',JSON.stringify(mapSaved));}catch{mediaStatus('Composición en directo; no se pudo guardar el diseño local.');}}
function mapCanvas(st){
  let cv=st.querySelector('.map-output');
  if(!cv){cv=st.ownerDocument.createElement('canvas');cv.className='map-output';cv.hidden=true;st.append(cv);}
  return cv;
}
function mapSync(){
  for(const st of [stage,outputStage].filter(Boolean)){
    const cv=mapCanvas(st);cv.hidden=!mapLayers.some(Boolean)||!!(outputStage&&st===stage&&!$('pcPreview').checked);
  }
}
function mapRelease(i){mapRequests[i]++;const old=mapLayers[i];mapLayers[i]=null;if(old)releaseMedia(old.node,old.url);}
function mapClear(){mapRelease(0);mapRelease(1);mapSync();mapRefresh();}
async function mapCommand(v){
  if(!v||typeof v!=='object'||!['apply','remove','exit'].includes(v.op)||![0,1].includes(v.slot))throw Error('Composición inválida');
  const i=v.slot;
  if(v.op==='exit'){mapClear();return 'Modo original activo';}
  if(v.op==='remove'){mapRelease(i);mapSync();mapRefresh();return 'Capa retirada';}
  if(!v.config||typeof v.config!=='object')throw Error('Configuración inválida');
  const cfg=mappingNormalize(v.config),item=mediaItems.find(m=>m.id===cfg.id);
  if(!item)throw Error('Archivo no disponible: importa el archivo primero');
  const seq=++mapRequests[i],old=mapLayers[i];let p=null;
  try{
    // Repositioning the same file does not restart the video.
    if(old?.config.id===cfg.id){old.config=cfg;}
    else{
      p=await prepareMedia(item.blob,item.kind);
      if(p.node.tagName==='VIDEO')await p.node.play();
      if(seq!==mapRequests[i]||!mediaItems.includes(item))throw Error('La operación fue reemplazada');
      if(!mapLayers.some(Boolean)){playlistPlaying=false;playlistGeneration++;renderPlaylist();setMediaMode('milk');stopMedia();}
      if(old)releaseMedia(old.node,old.url);
      mapLayers[i]={...p,config:cfg,since:performance.now()};p=null;
    }
    mapSaved[i]={...cfg};mapPersist();mapSync();mapRefresh();
    mapPaint(performance.now(),true);
    return 'Capa '+(i+1)+' en directo: '+item.name;
  }catch(e){if(p)releaseMedia(p.node,p.url);throw e;}
}
function mapDraw(ctx,W,H,now){
  for(const entry of mapLayers){
    if(!entry)continue;
    const {node,config:c,since}=entry,video=node.tagName==='VIDEO';
    const sw=video?node.videoWidth:node.naturalWidth,sh=video?node.videoHeight:node.naturalHeight;
    if(!sw||!sh||(video&&node.readyState<2))continue;
    const x=W*c.x/100,y=H*c.y/100,w=W*c.w/100,h=H*c.h/100;
    const zoom=c.pulse?1+.09*bass+.015*Math.sin((now-since)/700):1;
    const a=c.angle*Math.PI/180,turnW=Math.abs(Math.cos(a))*w+Math.abs(Math.sin(a))*h,turnH=Math.abs(Math.sin(a))*w+Math.abs(Math.cos(a))*h;
    const dims=c.fit==='stretch'?{w:turnW*zoom,h:turnH*zoom}:mediaRect(sw,sh,turnW,turnH,c.fit,zoom);
    ctx.save();ctx.globalAlpha=c.opacity/100;ctx.beginPath();ctx.rect(x,y,w,h);ctx.clip();
    ctx.fillStyle='#000';if(c.opacity===100)ctx.fillRect(x,y,w,h);
    ctx.translate(x+w/2,y+h/2);ctx.rotate(a);ctx.filter='brightness('+s.brightness+')';ctx.drawImage(node,-dims.w/2,-dims.h/2,dims.w,dims.h);ctx.restore();
  }
}
function mapPaint(now,force=false){
  if(!mapLayers.some(Boolean)||black||test)return;
  for(const st of [outputStage||stage,...(outputStage&&$('pcPreview').checked?[stage]:[])]){
    const cv=mapCanvas(st),copy=!!outputStage&&st===stage;
    if(copy&&!force&&(document.hidden||now-mapPCAt<500))continue;
    if(copy)mapPCAt=now;
    const ratio=copy?Math.min(320/s.width,180/s.height):renderScale(s.width,s.height);
    const w=Math.max(2,Math.round(s.width*ratio)),h=Math.max(2,Math.round(s.height*ratio));
    if(cv.width!==w)cv.width=w;if(cv.height!==h)cv.height=h;
    const ctx=cv.getContext('2d');ctx.clearRect(0,0,w,h);mapDraw(ctx,w,h,now);
  }
}
mapEditorPC=mappingEditor($('mappingPanel'),mapCommand);
mapRefresh();
