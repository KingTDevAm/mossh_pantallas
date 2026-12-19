import {readFileSync} from 'node:fs';
import {test} from 'node:test';
import assert from 'node:assert/strict';
import vm from 'node:vm';
const read=n=>readFileSync(new URL('../'+n,import.meta.url),'utf8');
const mapping=read('mapping.js').split('function mappingEditor')[0];
const engine=read('media.js').split('// Independent video layers over the entire logical LED raster.')[1].split('mapEditorPC=mappingEditor')[0];
function setup(){
 const released=[],draws=[],stored={},canvas={hidden:true,width:0,height:0};
 const ctx={save(){},restore(){},beginPath(){},rect(...v){draws.push(['rect',...v])},clip(){},fillRect(){},translate(){},rotate(){},drawImage(n,...v){draws.push(['draw',n.name,...v])},clearRect(){}};
 canvas.getContext=()=>ctx;
 const stage={querySelector:()=>canvas},deferred={};
 const env=vm.createContext({
   performance:{now:()=>1000},localStorage:{getItem:k=>stored[k],setItem:(k,v)=>stored[k]=v},
   stage,outputStage:null,$:()=>({checked:true}),s:{width:1920,height:1080,brightness:1},
   mediaItems:[{id:'a',name:'A',blob:'a',kind:'video'},{id:'b',name:'B',blob:'b',kind:'video'}],
   playlistPlaying:true,playlistGeneration:0,mediaStatus(){},renderPlaylist(){},setMediaMode(){},stopMedia(){},
   black:false,test:false,bass:.5,renderScale:()=>.5,document:{hidden:false},
   prepareMedia:async blob=>{if(deferred[blob])await deferred[blob];return {node:{name:blob,tagName:'VIDEO',videoWidth:160,videoHeight:90,readyState:4,play:async()=>{}},url:blob}},
   releaseMedia:(n,u)=>released.push(u),mediaRect:(sw,sh,w,h,fit,z)=>{const k=(fit==='contain'?Math.min(w/sw,h/sh):Math.max(w/sw,h/sh))*z;return {w:sw*k,h:sh*k}},
 });
 vm.runInContext(mapping+'\n'+engine,env);
 const run=src=>vm.runInContext(src,env);
 return {run,released,draws,stored,canvas,deferred};
}
test('normalize full-raster geometry and validate fit',()=>{
  const {run}=setup();const cfg=run("mappingNormalize({x:99,y:-5,w:70,h:0,fit:'bad',angle:900,opacity:200})");
  assert.equal(cfg.x,30);assert.equal(cfg.y,0);assert.equal(cfg.h,1);assert.equal(cfg.angle,180);assert.equal(cfg.fit,'cover');assert.equal(cfg.opacity,100);
});
test('independent layers, movement without decoder restart, draw clipping and persistence',async()=>{
 const {run,released,draws,stored,canvas}=setup();
 await run("mapCommand({op:'apply',slot:0,config:{id:'a',x:0,y:0,w:100,h:50}})");
 await run("mapCommand({op:'apply',slot:1,config:{id:'b',x:0,y:50,w:100,h:50}})");
 assert.equal(run('mapLayers.filter(Boolean).length'),2);assert.equal(canvas.hidden,false);
 run('var qa=mapLayers[0].node;var qb=mapLayers[1].node');
 await run("mapCommand({op:'apply',slot:0,config:{id:'a',x:15,y:5,w:40,h:30}})");
 assert.equal(run('mapLayers[0].node===qa&&mapLayers[1].node===qb'),true);
 assert.deepEqual(released,[]);
 draws.length=0;run('mapDraw(stage.querySelector().getContext(),1000,500,1000)');
 assert.deepEqual(draws.filter(d=>d[0]==='rect'),[['rect',150,25,400,150],['rect',0,250,1000,250]]);
 assert.deepEqual(draws.filter(d=>d[0]==='draw').map(d=>d[1]),['a','b']);
 assert.equal(JSON.parse(stored['mossh-mapping-v1'])[0].x,15);
 await assert.rejects(run("mapCommand({op:'apply',slot:0,config:{id:'missing'}})"));
 assert.equal(run('mapLayers[0].node===qa'),true);
 await run("mapCommand({op:'remove',slot:1})");assert.deepEqual(released,['b']);
 assert.equal(run('mapLayers[0].node===qa'),true);
 await run("mapCommand({op:'exit',slot:0})");assert.equal(canvas.hidden,true);assert.deepEqual(released,['b','a']);
});
test('late decoder cannot revive a removed layer',async()=>{
 const {run,deferred,released}=setup();let resume;deferred.a=new Promise(r=>resume=r);
 const request=run("mapCommand({op:'apply',slot:0,config:{id:'a'}})");
 await run("mapCommand({op:'exit',slot:0})");resume();
 await assert.rejects(request);assert.equal(run('mapLayers[0]'),null);assert.deepEqual(released,['a']);
});
test('blackout and calibration skip compositor rendering',async()=>{
 const {run,draws}=setup();
 await run("mapCommand({op:'apply',slot:0,config:{id:'a'}})");draws.length=0;
 run('black=true;mapPaint(2000)');assert.equal(draws.length,0);
 run('black=false;test=true;mapPaint(2000)');assert.equal(draws.length,0);
});
