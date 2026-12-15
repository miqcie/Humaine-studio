/* Interactive maps for /clover-hill-planmod/. Data: mapdata.js (window.CH), built from county GIS. */
(function(){
if(!window.L||!window.CH){var cb0=document.getElementById('pend');
 if(cb0)cb0.addEventListener('change',function(){var on=cb0.checked,f=on?'approved-pending.png':'approved.png';
  document.getElementById('aimg').src=f;document.getElementById('amap').href=f;document.getElementById('pnote').hidden=!on});
 return;}
document.documentElement.classList.add('has-maps');
var D=window.CH;
var KLEIN='#002fa7',MID='#4f74d1',LIGHT='#9db3ea',EMPTY='#c7301c',DROP='#f4cdc4',INK='#0e1230',YEL='#f7b902';
var MU={'Regional Mixed Use':{f:KLEIN,n:'Regional Mixed-Use',d:'at least 20 homes an acre, with shops and offices'},
 'Community Mixed Use':{f:MID,n:'Community Mixed-Use',d:'at least 12 homes an acre, with shops and offices'},
 'Neighborhood Mixed Use':{f:LIGHT,n:'Neighborhood Mixed-Use',d:'at least 8 homes an acre, with small shops'}};
var NOW={'Residential Neighborhood 8':'homes, up to 8 an acre','Residential Neighborhood 12':'homes, up to 12 an acre',
 'Residential Neighborhood 4':'homes, up to 4 an acre','Residential Neighborhood 2':'homes, up to 2 an acre',
 'Office, Light Production & Assembly':'offices and light industry','Arterial Business':'roadside business',
 'Institutional':'schools and other public uses','Light Business':'small business'};
function ac(a){return a<1?'under 1 acre':'about '+Math.round(a).toLocaleString('en-US')+(Math.round(a)==1?' acre':' acres')}
function esc(s){return String(s).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
var touch=L.Browser.mobile;
function mk(id,center,zoom){
 var m=L.map(id,{center:center,zoom:zoom,minZoom:11,maxZoom:17,scrollWheelZoom:false,dragging:!touch,tap:false,zoomSnap:0.5,attributionControl:true});
 m.attributionControl.setPrefix(false);
 m.getPane('tooltipPane').style.zIndex=900;
 L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}',
  {attribution:'Tiles &copy; Esri',maxZoom:17}).addTo(m);
 m.createPane('ref');m.getPane('ref').style.zIndex=640;m.getPane('ref').style.pointerEvents='none';
 L.geoJSON(D.district,{pane:'ref',interactive:false,style:{color:INK,weight:2,dashArray:'6 4',fill:false}}).addTo(m);
 return m;
}
function tip(l,html){l.bindTooltip(html,{sticky:true,className:'chtip',direction:'top',offset:[0,-6]});}
function muLayer(gj,label){
 return L.geoJSON(gj,{style:function(f){var c=MU[f.properties.LandUsePlan]||{f:KLEIN};return{color:'#fff',weight:1,fillColor:c.f,fillOpacity:.82}},
  onEachFeature:function(f,l){var c=MU[f.properties.LandUsePlan]||{n:f.properties.LandUsePlan,d:''};
   tip(l,'<b>'+label+': '+esc(c.n)+'</b><br>'+esc(c.d)+'<br><span>This piece: '+ac(f.properties.ac)+'</span>')}});
}
function loweredLayer(){
 return L.geoJSON(D.lowered,{style:{color:EMPTY,weight:1.2,fillColor:DROP,fillOpacity:.75},
  onEachFeature:function(f,l){var p=f.properties,w=MU[p.was];
   tip(l,'<b>PlanMod lowers density here</b><br>Adopted plan: '+esc(w?w.n:p.was)+(w?' ('+esc(w.d)+')':'')+'<br>PlanMod: '+esc(p.now)+(NOW[p.now]?' ('+esc(NOW[p.now])+')':'')+'<br><span>This piece: '+ac(p.ac)+'</span>')}});
}
function emptyLayer(){
 return L.geoJSON(D.empty,{style:{color:EMPTY,weight:.6,fillColor:EMPTY,fillOpacity:.85},
  onEachFeature:function(f,l){tip(l,'<b>Still empty</b><br>County parcel records show no building value.<br>About 840 empty acres in all at Route 288 and Charter Colony.')}});
}
var INT={'Powhite Pkwy & Rt 288':'Powhite & Rt 288','Genito Rd & Rt 288':'Genito & Rt 288','Rt 288 & Woolridge Rd':'Rt 288 & Woolridge',
 'Hull St & Rt 288':'Hull St & Rt 288','Hull St & Courthouse Rd':'Hull St & Courthouse','Hull St & Hicks Rd / Walmsley Blvd':'Hull St & Walmsley'};
function labels(m,keys,extra){
 var g=L.layerGroup();
 D.ints.forEach(function(p){if(keys.indexOf(p.n)<0)return;
  L.circleMarker([p.lat,p.lon],{pane:'ref',radius:4,color:'#fff',weight:1.5,fillColor:INK,fillOpacity:1,interactive:false})
   .bindTooltip(INT[p.n]||p.n,{permanent:true,direction:'auto',className:'chlab',offset:[4,0]}).addTo(g)});
 (extra||[]).forEach(function(p){L.circleMarker(p.ll,{pane:'ref',radius:5,color:INK,weight:1.5,fillColor:'#fff',fillOpacity:1,interactive:false})
   .bindTooltip(p.n,{permanent:true,direction:'auto',className:'chlab',offset:[4,0]}).addTo(g)});
 g.addTo(m);
 function vis(){var on=m.getZoom()>=12.5;g.eachLayer(function(l){var t=l.getTooltip();if(t&&t._container)t._container.style.display=on?'':'none'})}
 m.on('zoomend',vis);setTimeout(vis,0);
}
var STF=[{n:'St. Francis',ll:[37.46678,-77.65918]}];
var CORNER=['Powhite Pkwy & Rt 288','Genito Rd & Rt 288','Rt 288 & Woolridge Rd','Hull St & Rt 288','Hull St & Courthouse Rd','Hull St & Hicks Rd / Walmsley Blvd'];

/* Map 1: adopted (left) and PlanMod (right), moving together */
if(document.getElementById('mapA')){
 var c=[37.462,-77.658],z=13;
 if(window.innerWidth<700)z=12.5;
 var A=mk('mapA',c,z),B=mk('mapB',c,z);
 muLayer(D.adopted,'Adopted plan').addTo(A);
 loweredLayer().addTo(B);emptyLayer().addTo(B);muLayer(D.planmod,'PlanMod keeps or adds').addTo(B);
 labels(A,CORNER,STF);labels(B,CORNER,STF);
 var busy=false;
 function sync(a,b){a.on('move zoom',function(){if(busy)return;busy=true;b.setView(a.getCenter(),a.getZoom(),{animate:false});busy=false})}
 sync(A,B);sync(B,A);
 var r=document.getElementById('mapreset');
 if(r)r.addEventListener('click',function(){A.setView(c,z)});
 var w=document.getElementById('mapwhole');
 if(w)w.addEventListener('click',function(){A.fitBounds(L.geoJSON(D.district).getBounds())});
}

/* Map 2: approved homes, with open zoning cases on a switch */
if(document.getElementById('mapH')){
 var H=mk('mapH',[37.455,-77.63],window.innerWidth<700?11.5:12.5);
 L.geoJSON(D.lowered,{style:{color:EMPTY,weight:1,fillColor:DROP,fillOpacity:.6},
  onEachFeature:function(f,l){var p=f.properties;tip(l,'<b>PlanMod lowers density here</b><br>PlanMod: '+esc(p.now)+(NOW[p.now]?' ('+esc(NOW[p.now])+')':''))}}).addTo(H);
 muLayer(D.planmod,'PlanMod keeps or adds').setStyle(function(){return{fillOpacity:.6}}).addTo(H);
 H.createPane('dots');H.getPane('dots').style.zIndex=650;
 H.createPane('cases');H.getPane('cases').style.zIndex=660;
 var T={'Zoning Case':'zoning case','Site Plan':'site plan','Preliminary Plan':'subdivision plan'};
 D.homes.slice().sort(function(a,b){return b.u-a.u}).forEach(function(h){
  var big=h.u>=1000,r=Math.max(4,Math.sqrt(h.u)*0.9);
  var m=L.circleMarker([h.lat,h.lon],{pane:'dots',radius:r,color:big?INK:'#fff',weight:big?3:1.2,fillColor:INK,fillOpacity:big?0:.85}).addTo(H);
  var n=h.n.replace(/\b(And|At|The|On|Of)\b/g,function(s){return s.toLowerCase()}).replace(/^the/,'The');
  tip(m,'<b>'+esc(n)+'</b><br>'+h.u.toLocaleString('en-US')+' approved homes not yet built<br><span>'+esc(T[h.t]||h.t)+' '+esc(h.c)+', '+h.y+'</span>'+(big?'<br><span>Shown at one point; covers about 1,400 acres.</span>':''));
 });
 var CN={'25SN1065':['Car N Go, Hull St.','change to a past approval'],'25SN1197':['The Exchange at Rountrey','about 169 acres, agricultural and commercial to commercial plus urban residential. Planning Commission Dec. 15.',1],
  '25SN1314':['Suncrest','about 149 acres, to townhomes and low-rise apartments plus commercial'],'26SN2159':['Genito Crossing condominiums','about 14 acres. Board of Supervisors Dec. 16.'],
  '26SN2104':['Cashion Place townhomes','about 7 acres, agricultural to townhomes. Planning Commission Dec. 15.',1],'26SN2189':['The Hamlet at Cross Pointe','about 32 acres, to age-restricted homes. Pending.',1],
  '26SN2205':['7 Brew','change to a past approval'],'26SN2254':['Accessory dwelling','one backyard home'],'26SN2260':['Woolridge and Watermill','adds restaurant use'],
  '26SN2280':['Reams Towns','about 10 acres, agricultural to townhomes'],'26SN2301':['Cell tower, Woodlake','communications tower']};
 var cases=L.layerGroup();
 D.cases.forEach(function(k){var x=CN[k.c]||[k.n,''];
  var m=L.circleMarker([k.lat,k.lon],{pane:'cases',radius:8,color:INK,weight:2,fillColor:YEL,fillOpacity:1}).addTo(cases);
  tip(m,'<b>Open zoning case: '+esc(x[0])+'</b><br>'+esc(x[1])+'<br><span>Case '+esc(k.c)+(x[2]?'. Sits on land where PlanMod lowers density.':'')+'</span>');
  if(x[2])L.tooltip({permanent:true,direction:'left',className:'chlab',offset:[-8,0]}).setLatLng([k.lat,k.lon]).setContent(esc(x[0])).addTo(cases);
 });
 labels(H,['Powhite Pkwy & Rt 288','Hull St & Rt 288','Rt 288 & Woolridge Rd','Hull St & Courthouse Rd']);
 var cb=document.getElementById('pend'),note=document.getElementById('pnote');
 function set(){if(cb.checked){cases.addTo(H)}else{H.removeLayer(cases)}if(note)note.hidden=!cb.checked}
 if(cb){cb.addEventListener('change',set);set()}
}
})();
