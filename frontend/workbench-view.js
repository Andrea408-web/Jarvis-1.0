/* Local, bounded design viewer. It displays validated geometry, never substitutes a stock object. */
import * as THREE from './vendor/three/three.module.min.js';
import {OrbitControls} from './vendor/three/OrbitControls.js';

const text=(node,value)=>{node.textContent=String(value??'');};
const vector=value=>Array.isArray(value)&&value.length===3&&value.every(n=>Number.isFinite(n)&&Math.abs(n)<=10000);
function geometry(part){
 const [w,h,d]=part.size,shape=part.shape;let g;
 if(shape==='box'){
  const r=Math.min(w,h,d)*.08,s=new THREE.Shape(),x=-w/2,y=-h/2;
  s.moveTo(x+r,y);s.lineTo(x+w-r,y);s.quadraticCurveTo(x+w,y,x+w,y+r);s.lineTo(x+w,y+h-r);s.quadraticCurveTo(x+w,y+h,x+w-r,y+h);s.lineTo(x+r,y+h);s.quadraticCurveTo(x,y+h,x,y+h-r);s.lineTo(x,y+r);s.quadraticCurveTo(x,y,x+r,y);
  g=new THREE.ExtrudeGeometry(s,{depth:Math.max(d-2*r,d*.5),bevelEnabled:true,bevelThickness:r,bevelSize:r*.35,bevelSegments:3,steps:1,curveSegments:6});g.center();g.computeBoundingBox();const b=g.boundingBox,span=new THREE.Vector3();b.getSize(span);g.scale(w/span.x,h/span.y,d/span.z);
 }else if(shape==='sphere'){g=new THREE.SphereGeometry(.5,36,24);g.scale(w,h,d);}
 else if(shape==='cylinder'||shape==='shade'){g=new THREE.CylinderGeometry(shape==='shade'?.28:.5,.5,1,48,1,shape==='shade');g.scale(w,h,d);}
 else if(shape==='torus'){if(d>=Math.min(w,h)*.5)throw Error('Ringdurchmesser und Ringstärke passen nicht zusammen.');const tube=d/2,radius=Math.min(w,h)/2-tube;g=new THREE.TorusGeometry(radius,tube,16,64);g.scale(w/(2*(radius+tube)),h/(2*(radius+tube)),1);}
 else if(shape==='tube'){
  const r=w/2,wall=part.wall;if(!Number.isFinite(wall)||wall<=0||wall>=r)throw Error('Ungültige Wandstärke.');
  g=new THREE.LatheGeometry([[r,-h/2],[r,h/2],[r-wall,h/2],[r-wall,-h/2],[r,-h/2]].map(p=>new THREE.Vector2(...p)),64);g.scale(1,1,d/w);
 }else if(shape==='lathe'){
  if(!Array.isArray(part.profile)||part.profile.length<3||part.profile.length>32||part.profile.some(p=>!Array.isArray(p)||p.length!==2||p.some(n=>!Number.isFinite(n)||Math.abs(n)>1)))throw Error('Ungültiges Drehprofil.');
  g=new THREE.LatheGeometry(part.profile.map(p=>new THREE.Vector2(p[0]*w,p[1]*h)),64);g.scale(1,1,d/w);
 }else if(shape==='extrude'){
  const valid=points=>Array.isArray(points)&&points.length>=3&&points.length<=96&&points.every(p=>Array.isArray(p)&&p.length===2&&p.every(n=>Number.isFinite(n)&&Math.abs(n)<=1));
  if(!valid(part.outline)||!Array.isArray(part.holes||[])||(part.holes||[]).length>8||(part.holes||[]).some(hole=>!valid(hole)))throw Error('Ungültige Kontur.');
  const form=new THREE.Shape(part.outline.map(p=>new THREE.Vector2(p[0]*w,p[1]*h)));
  for(const hole of part.holes||[])form.holes.push(new THREE.Path(hole.map(p=>new THREE.Vector2(p[0]*w,p[1]*h))));
  const bevel=Math.min(w,h,d)*.025;g=new THREE.ExtrudeGeometry(form,{depth:d-2*bevel,bevelEnabled:true,bevelThickness:bevel,bevelSize:bevel,bevelSegments:3,steps:1,curveSegments:24});g.translate(0,0,-(d-2*bevel)/2);
 }else throw Error('Nicht unterstützte Bauteilform: '+shape);
 return g;
}
function paragraph(parent,value,className){if(!value)return;const p=document.createElement('p');if(className)p.className=className;text(p,value);parent.append(p);return p;}
function list(parent,values){const ul=document.createElement('ul');for(const value of (Array.isArray(values)?values:[]).slice(0,80)){const li=document.createElement('li');text(li,value);ul.append(li);}parent.append(ul);return ul;}
function heading(parent,title,tag='h3'){const h=document.createElement(tag);text(h,title);parent.append(h);return h;}

export function mountWorkbench(host){
 host.innerHTML='<div class="workbench-heading"><div><small>JARVIS / KONSTRUKTION</small><h2 class="workbench-title">Dein Bauentwurf</h2></div><span class="workbench-state">Entwurf · nicht praktisch geprüft</span></div><p class="workbench-status" role="status"></p><div class="workbench-layout"><section class="workbench-model"><div class="workbench-toolbar"><button type="button" class="workbench-home">Gesamtes Modell</button><button type="button" class="workbench-part-zoom">Bauteil vergrößern</button><label>Teile auseinander <input class="workbench-explode" type="range" min="0" max="100" value="0" aria-label="Explosionsansicht"></label><label><input id="workbench-wire" type="checkbox"> Gitter</label><label><input class="workbench-grid" type="checkbox" checked> Bodenraster</label></div><div class="workbench-viewport"><p class="workbench-empty">Noch kein validiertes Modell geliefert.</p></div><p class="workbench-hint">Ziehen: drehen · Scrollen / zwei Finger: zoomen · Bauteil antippen: auswählen</p><p class="workbench-part-info">Maße werden mit dem Modell angezeigt.</p><div class="workbench-part-list" aria-label="Bauteile auswählen"></div></section><section class="workbench-guide" aria-label="Bauanleitung in Jarvis"></section></div>';
 const get=selector=>host.querySelector(selector),viewport=get('.workbench-viewport'),guide=get('.workbench-guide'),partList=get('.workbench-part-list');
 let renderer,scene,camera,controls,group,grid,resize,frame=0,disposed=false,meshes=[],modelKey='',guideKey='',selected=null,lastModelTitle='',failed=false;
 const wire=get('#workbench-wire'),gridToggle=get('.workbench-grid');
 function render(){if(disposed||!renderer||frame)return;frame=requestAnimationFrame(()=>{frame=0;if(!disposed&&renderer)renderer.render(scene,camera);});}
 function select(mesh){
  selected=mesh;for(const item of meshes){const on=item===mesh;item.userData.edges.visible=on||wire.checked;item.material.color.setHex(on?0xc9cbd0:0xa4a7ad);}
  for(const [i,button]of [...partList.children].entries())button.setAttribute('aria-pressed',String(meshes[i]===mesh));
  if(mesh){const p=mesh.userData.part;text(get('.workbench-part-info'),p.name+' · '+p.size.map(n=>Math.round(n*10)/10).join(' × ')+' mm · '+({wood:'Holz',metal:'Metall',plastic:'Kunststoff',diffuser:'Diffusor',light:'Lichtmodul'}[p.material]||p.material||'Material offen'));}render();
 }
 function fit(target=group){if(!group||!meshes.length)return;const bounds=new THREE.Box3().setFromObject(target),center=bounds.getCenter(new THREE.Vector3()),size=bounds.getSize(new THREE.Vector3()),radius=Math.max(size.x,size.y,size.z,1);controls.target.copy(center);camera.near=Math.max(radius/1000,.001);camera.far=radius*100;camera.position.copy(center).add(new THREE.Vector3(radius*1.35,radius*.95,radius*1.55));camera.updateProjectionMatrix();controls.minDistance=radius*.15;controls.maxDistance=radius*12;controls.update();render();}
 function init(){
  if(renderer||failed)return !!renderer;
  try{
   const canvas=document.createElement('canvas');canvas.setAttribute('aria-label','Drehbare 3D-Ansicht deines Bauentwurfs');canvas.dataset.renderedParts='0';
   renderer=new THREE.WebGLRenderer({canvas,antialias:true,alpha:false,powerPreference:'low-power'});renderer.setPixelRatio(Math.min(devicePixelRatio||1,1.5));renderer.setClearColor(0x202226);renderer.outputColorSpace=THREE.SRGBColorSpace;renderer.toneMapping=THREE.ACESFilmicToneMapping;
   scene=new THREE.Scene();camera=new THREE.PerspectiveCamera(38,1,.01,10000);group=new THREE.Group();scene.add(group,new THREE.HemisphereLight(0xf5f5ff,0x4a4c50,2.3));
   const key=new THREE.DirectionalLight(0xffffff,3);key.position.set(3,5,4);scene.add(key);const rim=new THREE.DirectionalLight(0xa5b4ca,1.5);rim.position.set(-4,2,-3);scene.add(rim);
   controls=new OrbitControls(camera,canvas);controls.enableDamping=false;controls.addEventListener('change',render);controls.enablePan=true;viewport.replaceChildren(canvas);
   resize=new ResizeObserver(()=>{if(disposed||!renderer)return;const w=Math.max(viewport.clientWidth,1),h=Math.max(viewport.clientHeight,1);renderer.setSize(w,h,false);camera.aspect=w/h;camera.updateProjectionMatrix();render();});resize.observe(viewport);
   let down=null;canvas.addEventListener('pointerdown',e=>{down=[e.clientX,e.clientY];});canvas.addEventListener('pointerup',e=>{if(!down||Math.hypot(e.clientX-down[0],e.clientY-down[1])>6)return;const rect=canvas.getBoundingClientRect(),ray=new THREE.Raycaster();ray.setFromCamera(new THREE.Vector2((e.clientX-rect.left)/rect.width*2-1,-(e.clientY-rect.top)/rect.height*2+1),camera);const hit=ray.intersectObjects(meshes,false)[0];if(hit)select(hit.object);});
   canvas.addEventListener('webglcontextlost',e=>{if(disposed)return;e.preventDefault();text(get('.workbench-status'),'Die 3D-Anzeige hat den Grafik-Kontext verloren. Die Bauanleitung bleibt lesbar. Schließe und öffne die Arbeitsansicht erneut.');});
   return true;
  }catch(_){failed=true;renderer?.dispose();renderer=null;viewport.replaceChildren();paragraph(viewport,'Diese Browser-/Grafikumgebung kann die 3D-Ansicht nicht öffnen. Die Anleitung und Bauteilliste bleiben unten verfügbar.','workbench-empty');return false;}
 }
 function clearGeometry(){for(const mesh of meshes){mesh.geometry.dispose();mesh.material.dispose();mesh.userData.edges.geometry.dispose();mesh.userData.edges.material.dispose();}meshes=[];group?.clear();if(grid){scene.remove(grid);grid.geometry.dispose();grid.material.dispose();grid=null;}partList.replaceChildren();}
 function showModel(snapshot){
  const parts=snapshot.parts;if(!Array.isArray(parts)||!parts.length)return;
  if(parts.length>96)throw Error('Zu viele Bauteile für die begrenzte 3D-Anzeige.');
  for(const p of parts)if(!p||!vector(p.size)||p.size.some(n=>n<=0||n>1200)||!vector(p.position)||p.rotation&&!vector(p.rotation))throw Error('Die gelieferten Bauteilmaße oder Positionen sind ungültig.');
  const key=JSON.stringify(parts);if(key===modelKey)return;
  const geometries=[];try{for(const p of parts)geometries.push(geometry(p));}catch(e){geometries.forEach(g=>g.dispose());throw e;}
  if(!init()){geometries.forEach(g=>g.dispose());partList.replaceChildren();for(const p of parts)paragraph(partList,p.name+' · '+p.size.join(' × ')+' mm');return;}
  clearGeometry();modelKey=key;get('.workbench-explode').value='0';lastModelTitle=snapshot.title||'Bauentwurf';
  for(const [i,p]of parts.entries()){
   const material=new THREE.MeshStandardMaterial({color:0xa4a7ad,metalness:.13,roughness:.4,wireframe:false,side:p.shape==='shade'?THREE.DoubleSide:THREE.FrontSide});
   if(p.material==='light'){material.emissive.setHex(0xffeab7);material.emissiveIntensity=.4;}
   const mesh=new THREE.Mesh(geometries[i],material);mesh.position.set(...p.position);mesh.rotation.set(...(p.rotation||[0,0,0]).map(n=>THREE.MathUtils.degToRad(n)));mesh.userData.part=p;
   const edges=new THREE.LineSegments(new THREE.EdgesGeometry(mesh.geometry,25),new THREE.LineBasicMaterial({color:0xf5c263,transparent:true,opacity:.8}));edges.visible=false;mesh.add(edges);mesh.userData.edges=edges;mesh.userData.origin=mesh.position.clone();group.add(mesh);meshes.push(mesh);
   const button=document.createElement('button');button.type='button';text(button,p.name||'Bauteil '+(i+1));button.onclick=()=>select(mesh);button.setAttribute('aria-pressed','false');partList.append(button);
  }
  const bounds=new THREE.Box3().setFromObject(group),size=bounds.getSize(new THREE.Vector3()),extent=Math.max(size.x,size.y,size.z,1);grid=new THREE.GridHelper(extent*2.5,20,0x68615a,0x393b40);grid.position.set(bounds.getCenter(new THREE.Vector3()).x,bounds.min.y-.003*extent,bounds.getCenter(new THREE.Vector3()).z);grid.visible=gridToggle.checked;scene.add(grid);renderer.domElement.dataset.renderedParts=String(meshes.length);fit();select(meshes[0]);
 }
 function showGuide(data){
  if(!data||typeof data!=='object')return;const key=JSON.stringify(data);if(key===guideKey)return;guideKey=key;guide.replaceChildren();heading(guide,'Deine Bauanleitung','h3');paragraph(guide,data.overview);
  if(data.feasibility){paragraph(guide,data.feasibility.summary,'workbench-caution');list(guide,data.feasibility.questions);}
  heading(guide,'Material & Bauteile','h4');const materials=document.createElement('ul');materials.className='workbench-materials';
  for(const item of(Array.isArray(data.materials)?data.materials:[]).slice(0,96)){const li=document.createElement('li');text(li,typeof item==='string'?item:[item.name,({wood:'Holz',metal:'Metall',plastic:'Kunststoff',diffuser:'Diffusor',light:'Lichtmodul'}[item.material]||item.material),Array.isArray(item.size)?item.size.join(' × ')+' mm':''].filter(Boolean).join(' · '));materials.append(li);}guide.append(materials);
  if(data.tools?.length){heading(guide,'Werkzeuge','h4');list(guide,data.tools);}
  heading(guide,'Schritt für Schritt','h4');
  const read=document.createElement('button');read.type='button';read.className='workbench-read-guide';text(read,'Überblick vorlesen');
  read.onclick=async()=>{const content=String(data.overview||'')+' '+String(data.feasibility?.summary||'');if(!content.trim())return;await window.JarvisBridge?.prepareAudio();window.JarvisBridge?.speak(content.slice(0,1800));};guide.append(read);const steps=document.createElement('ol');steps.className='workbench-guide-steps';
  for(const [i,step]of(Array.isArray(data.steps)?data.steps:[]).slice(0,48).entries()){
   const li=document.createElement('li'),details=document.createElement('details');details.open=i===0;const summary=document.createElement('summary');text(summary,typeof step==='string'?'Schritt '+(i+1):step.title||'Schritt '+(i+1));details.append(summary);paragraph(details,typeof step==='string'?step:step.body);const speak=document.createElement('button');speak.type='button';speak.className='workbench-read-step';text(speak,'Schritt vorlesen');speak.onclick=async()=>{await window.JarvisBridge?.prepareAudio();window.JarvisBridge?.speak('Schritt '+(i+1)+': '+(typeof step==='string'?step:(step.title||'')+'. '+(step.body||'')));};details.append(speak);if(step.checks?.length){paragraph(details,'Selbst prüfen:');list(details,step.checks);}li.append(details);steps.append(li);
  }guide.append(steps);
  if(data.limits?.length){heading(guide,'Grenzen & Prüfpunkte','h4');list(guide,data.limits);}
  paragraph(guide,'Digitaler Bauentwurf · nicht praktisch geprüft. Maße, Materialeignung und Sicherheit vor dem Bauen selbst prüfen.','workbench-caution');
 }
 wire.onchange=()=>{for(const mesh of meshes)mesh.userData.edges.visible=wire.checked||mesh===selected;render();};gridToggle.onchange=()=>{if(grid)grid.visible=gridToggle.checked;render();};get('.workbench-home').onclick=()=>fit();get('.workbench-part-zoom').onclick=()=>{if(selected)fit(selected);};
 get('.workbench-explode').oninput=e=>{if(!group||!meshes.length)return;const amount=Number(e.target.value)/100,box=new THREE.Box3();for(const mesh of meshes)mesh.position.copy(mesh.userData.origin);box.setFromObject(group);const center=box.getCenter(new THREE.Vector3()),extent=Math.max(...box.getSize(new THREE.Vector3()).toArray(),1);for(const [i,mesh]of meshes.entries()){const direction=mesh.userData.origin.clone().sub(center);if(direction.length()<extent*.02)direction.set(Math.cos(i*2.4),.4,Math.sin(i*2.4));direction.normalize();mesh.position.addScaledVector(direction,extent*.65*amount);}renderer.domElement.dataset.exploded=String(amount);render();};
 return {
  update(snapshot){if(disposed)return;host.hidden=false;text(get('.workbench-title'),snapshot.title||'Dein Bauentwurf');text(get('.workbench-status'),snapshot.message||snapshot.stage||'');text(get('.workbench-state'),snapshot.state==='running'?'Jarvis arbeitet · '+(snapshot.stage||'Entwurf'):snapshot.state==='ready'?'Entwurf · nicht praktisch geprüft':snapshot.state==='needs_details'?'Rückfrage zum Entwurf':snapshot.state==='error'?'Entwurf konnte nicht erstellt werden':'Auftrag beendet');
   try{if(snapshot.parts?.length)showModel(snapshot);}catch(e){text(get('.workbench-status'),e.message+' Es wurde kein Ersatzmodell eingesetzt.');}
   if(snapshot.guide)showGuide(snapshot.guide);else if(!guideKey){guide.replaceChildren();paragraph(guide,snapshot.state==='running'?'Die Anleitung erscheint nach der geprüften Ausgabe des Modells.':'Noch keine passende Bauanleitung geliefert.');if(snapshot.questions?.length)list(guide,snapshot.questions);}
   if(snapshot.state==='error'&&meshes.length)paragraph(guide,'Der bisherige validierte Entwurf „'+lastModelTitle+'“ bleibt erhalten.','workbench-caution');
  },
  dispose(){if(disposed)return;disposed=true;cancelAnimationFrame(frame);resize?.disconnect();controls?.dispose();clearGeometry();renderer?.dispose();renderer?.forceContextLoss();renderer=null;host.replaceChildren();host.hidden=true;},
 };
}
