'use strict';
const D=window.HYDRA_DATA,rows=D.rows,models=D.models,$=id=>document.getElementById(id);
const number=new Intl.NumberFormat('pt-BR',{maximumFractionDigits:0});
const decimal=(v,d=3)=>v==null||!Number.isFinite(v)?'—':v.toLocaleString('pt-BR',{minimumFractionDigits:d,maximumFractionDigits:d});
const pct=v=>v==null?'—':decimal(v*100,1)+'%';
const scenario={normal:'Normal',pequeno:'Pequeno',moderado:'Moderado',grande:'Grande',progressivo:'Progressivo',pico_consumo:'Pico de consumo',erro_sensor:'Erro de sensor'};
const sectors=[...new Set(rows.map(r=>r[1]))].sort(),minDate=rows.reduce((a,r)=>r[0].slice(0,10)<a?r[0].slice(0,10):a,rows[0][0].slice(0,10)),maxDate=rows.reduce((a,r)=>r[0].slice(0,10)>a?r[0].slice(0,10):a,rows[0][0].slice(0,10));
function options(el,items,selected){items.forEach((o,i)=>{let op=document.createElement('option');op.value=String(i);op.textContent=o;el.append(op)});el.value=selected}
sectors.forEach(v=>{let op=document.createElement('option');op.value=v;op.textContent='Setor '+v;$('sector').append(op)});
options($('method'),models,'4');options($('detailMethod'),models,'4');
for(let id of ['start','end']){$(id).min=minDate;$(id).max=maxDate}
$('start').value=minDate;$('end').value=maxDate;
let activeTab='monitor',current=[],page=0,chartState={};
function methodIndex(){return 11+Number($('method').value)}
function metrics(list,m){let tp=0,fp=0,tn=0,fn=0,valid=0,input=0,res=0,events=new Set(),det=new Set();
 for(const r of list){if(r[8]>=0)events.add(r[8]);if(!r[10])continue;valid++;input+=r[2];res+=r[5];if(r[m]===1){if(r[9]===1){tp++;if(r[8]>=0)det.add(r[8])}else fp++}else if(r[9]===1)fn++;else tn++}
 let precision=tp+fp?tp/(tp+fp):null,recall=tp+fn?tp/(tp+fn):null,f1=2*tp+fp+fn?2*tp/(2*tp+fp+fn):null;
 return {tp,fp,tn,fn,valid,input,res,events:events.size,det:det.size,precision,recall,f1,rate:valid?(tp+fp)/valid:null};
}
function groupRows(list,interval,m){let g={};for(const r of list){const key=r[0].slice(0,interval==='day'?10:13);if(!g[key])g[key]={key,input:0,cons:0,alert:0,leak:0,valid:0};if(!r[10])continue;let p=g[key];p.input+=r[2];p.cons+=r[3]+r[4];p.alert+=r[m]===1?1:0;p.leak+=r[9];p.valid++}return Object.values(g).sort((a,b)=>a.key.localeCompare(b.key))}
function setText(id,v){$(id).textContent=v}
function render(){const a=$('start').value,b=$('end').value,sec=$('sector').value,m=methodIndex();if(a&&b&&a>b){$('end').value=a}let end=$('end').value;
 current=rows.filter(r=>(sec==='all'||r[1]===sec)&&(!a||r[0].slice(0,10)>=a)&&(!end||r[0].slice(0,10)<=end));const k=metrics(current,m);
 setText('coverage',number.format(k.valid)+' de '+number.format(current.length)+' leituras válidas');setText('kInput',k.valid?number.format(k.input):'—');setText('kLoss',k.valid?number.format(k.res):'—');setText('kAlert',number.format(k.tp+k.fp));setText('kAlertSub',k.rate==null?'Sem observações válidas':pct(k.rate)+' das leituras válidas');setText('kEvents',k.events?k.det+'/'+k.events:'—');
 let allDate=rows.filter(r=>(!a||r[0].slice(0,10)>=a)&&(!end||r[0].slice(0,10)<=end));
 $('sectorList').innerHTML='';for(const se of sectors){let q=metrics(allDate.filter(r=>r[1]===se),m),but=document.createElement('button');but.className='sectorrow'+(sec===se?' active':'');but.innerHTML='<span>'+se+'</span><span class="track"><b style="width:'+Math.max(0,100*(q.rate||0))+'%"></b></span><strong>'+pct(q.rate)+'</strong>';but.onclick=()=>{$('sector').value=sec===se?'all':se;page=0;render()};$('sectorList').append(but)}
 $('confusion').innerHTML=[['Verdadeiros positivos',k.tp,false],['Falsos positivos',k.fp,true],['Falsos negativos',k.fn,true],['Verdadeiros negativos',k.tn,false]].map(v=>'<div class="'+(v[2]?'bad':'')+'"><span>'+v[0]+'</span><strong>'+number.format(v[1])+'</strong></div>').join('');
 $('sliceMetrics').innerHTML=[['Precisão',k.precision],['Revocação',k.recall],['F1-score',k.f1]].map(v=>'<div>'+v[0]+'<strong>'+decimal(v[1])+'</strong></div>').join('');
 chartState.volume=groupRows(current,$('granularity').value,m);chartState.events=groupRows(current,'day',m);if(activeTab==='monitor')drawCharts();renderAlerts();
}
function drawChart(canvas,data,fields,colors,unit,bar=false){let box=canvas.getBoundingClientRect();if(!box.width||!box.height)return;
 let dpr=window.devicePixelRatio||1;canvas.width=box.width*dpr;canvas.height=box.height*dpr;const ctx=canvas.getContext('2d');ctx.scale(dpr,dpr);let W=box.width,H=box.height,left=64,right=15,top=11,bottom=33,pw=W-left-right,ph=H-top-bottom;
 ctx.clearRect(0,0,W,H);ctx.font='12px system-ui';ctx.fillStyle='#617b87';
 if(!data.length||!data.some(x=>x.valid)){ctx.textAlign='center';ctx.fillText('Nenhuma observação válida neste recorte.',W/2,H/2);return}
 const max=Math.max(1,...data.flatMap(p=>fields.map(f=>p[f]))),step=Math.pow(10,Math.floor(Math.log10(max/4))),nice=Math.ceil(max/step)*step;
 ctx.textAlign='right';ctx.textBaseline='middle';for(let i=0;i<=4;i++){let yy=top+ph-i*ph/4,v=nice*i/4;ctx.strokeStyle='#e1ecee';ctx.lineWidth=1;ctx.beginPath();ctx.moveTo(left,yy);ctx.lineTo(W-right,yy);ctx.stroke();ctx.fillStyle='#617b87';ctx.fillText(number.format(v)+' '+unit,left-6,yy)}
 let xp=i=>left+(data.length===1?pw/2:i*pw/(data.length-1)),yp=v=>top+ph-v*ph/nice;
 if(bar){let width=Math.min(10,pw/Math.max(1,data.length)*.38);for(let i=0;i<data.length;i++)fields.forEach((f,j)=>{let v=data[i][f];ctx.fillStyle=colors[j];ctx.fillRect(xp(i)+(j-.5)*width-width/2,yp(v),width,ph-top+top-(yp(v)-top))})}
 else fields.forEach((f,j)=>{ctx.beginPath();ctx.strokeStyle=colors[j];ctx.lineWidth=2;let open=false;data.forEach((p,i)=>{if(!p.valid){open=false;return}let x=xp(i),y=yp(p[f]);if(open)ctx.lineTo(x,y);else {ctx.moveTo(x,y);open=true}});ctx.stroke();if(data.length===1){ctx.fillStyle=colors[j];ctx.beginPath();ctx.arc(xp(0),yp(data[0][f]),4,0,Math.PI*2);ctx.fill()}});
 ctx.textBaseline='top';ctx.textAlign='center';ctx.fillStyle='#617b87';let ticks=Math.min(data.length,Math.max(2,Math.floor(pw/85)));for(let i=0;i<ticks;i++){let idx=ticks===1?0:Math.round(i*(data.length-1)/(ticks-1));let s=data[idx].key.slice(5,10).split('-').reverse().join('/');if(data[idx].key.length>10)s+=' '+data[idx].key.slice(11,13)+'h';ctx.fillText(s,Math.max(left+15,Math.min(W-right-10,xp(idx))),top+ph+10)}
 canvas._plot={data,left,pw,fields,colors,unit,point:xp};
}
function drawCharts(){drawChart($('volume'),chartState.volume||[],['input','cons'],['#008f93','#729bad'],'m³');drawChart($('eventsChart'),chartState.events||[],['alert','leak'],['#e7a24c','#008f93'],'',true)}
$('volume').addEventListener('pointermove',e=>{const c=$('volume'),p=c._plot;if(!p||!p.data.length)return;let rect=c.getBoundingClientRect(),i=Math.max(0,Math.min(p.data.length-1,Math.round((e.clientX-rect.left-p.left)*(p.data.length-1)/p.pw))),v=p.data[i],tip=$('tip');tip.innerHTML='<strong>'+v.key+'</strong><br>Entrada: '+decimal(v.input,1)+' m³<br>Saída + consumo: '+decimal(v.cons,1)+' m³';tip.hidden=false;tip.style.left=Math.max(0,Math.min(rect.width-190,e.clientX-rect.left+12))+'px';tip.style.top='12px'});$('volume').addEventListener('pointerleave',()=>$('tip').hidden=true);
function renderAlerts(){let m=methodIndex(),filter=$('alertFilter').value,alerts=current.filter(r=>r[10]&&r[m]===1&&(filter==='all'||(filter==='tp'&&r[9]===1)||(filter==='fp'&&r[9]===0))).sort((a,b)=>b[0].localeCompare(a[0])||a[1].localeCompare(b[1]));let size=12,total=alerts.length,pages=Math.max(1,Math.ceil(total/size));page=Math.max(0,Math.min(page,pages-1));let visible=alerts.slice(page*size,(page+1)*size);
 $('alertRows').innerHTML=visible.length?visible.map(r=>'<tr><td>'+r[0].slice(0,10).split('-').reverse().join('/')+' '+r[0].slice(11)+'</td><td>'+r[1]+'</td><td>'+pct(r[6])+'</td><td>'+scenario[r[7]]+'</td><td><span class="badge '+(r[9]?'':'false')+'">'+(r[9]?'Vazamento simulado':'Falso positivo')+'</span></td></tr>').join(''):'<tr><td colspan="5" class="empty">Nenhum alerta neste recorte.</td></tr>';
 setText('pageInfo',total?number.format(page*size+1)+'–'+number.format(Math.min(total,(page+1)*size))+' de '+number.format(total)+' alertas':'0 alertas');$('prev').disabled=page===0;$('next').disabled=page>=pages-1;
}
$('prev').onclick=()=>{page--;renderAlerts()};$('next').onclick=()=>{page++;renderAlerts()};$('alertFilter').onchange=()=>{page=0;renderAlerts()};
['sector','method','start','end','granularity'].forEach(id=>$(id).addEventListener('change',()=>{page=0;render()}));
$('reset').onclick=()=>{$('sector').value='all';$('method').value='4';$('start').value=minDate;$('end').value=maxDate;$('granularity').value='day';$('alertFilter').value='all';page=0;render()};
$('export').onclick=()=>{let cols=['data_hora','setor','entrada_m3','saida_m3','consumo_m3','residuo_m3','perda_relativa','cenario','evento_id','vazamento_simulado','leitura_valida','alerta_'+models[Number($('method').value)]],csv=cols.join(';')+'\n'+current.map(r=>[...r.slice(0,11),r[methodIndex()]].map(v=>v==null?'':String(v).replace(/;/g,',')).join(';')).join('\n');let url=URL.createObjectURL(new Blob(['\ufeff'+csv],{type:'text/csv;charset=utf-8'}));let a=document.createElement('a');a.href=url;a.download='HydraControl_recorte_teste.csv';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)};
function drawCompare(){let f=$('metric').value;let best=f==='fpr'?Math.min(...D.metrics.map(r=>r[f])):Math.max(...D.metrics.map(r=>r[f]));$('modelBars').innerHTML=D.metrics.map(r=>'<div class="modelbar '+(r[f]===best?'highlight':'')+'"><span>'+r.modelo+'</span><span class="track"><b style="width:'+100*r[f]+'%"></b></span><strong>'+decimal(r[f])+'</strong></div>').join('');
 let q=D.metrics[Number($('detailMethod').value)];$('detailMetrics').innerHTML=[['Precisão',decimal(q.precision)],['Revocação',decimal(q.recall)],['F1-score',decimal(q.f1)],['Falsos positivos',number.format(q.fp)],['Eventos detectados',q.eventos_detectados+'/'+q.eventos_total],['Atraso mediano¹',q.atraso_mediano_h+' h']].map(r=>'<div class="detailrow">'+r[0]+'<strong>'+r[1]+'</strong></div>').join('')+'<p class="chartnote">¹ Entre os eventos detectados.</p>';
}
$('metric').onchange=drawCompare;$('detailMethod').onchange=drawCompare;
$('heatmap').innerHTML='<thead><tr><th>Cenário (n válidos)</th>'+models.map(v=>'<th>'+v+'</th>').join('')+'</tr></thead><tbody>'+['normal','pico_consumo','erro_sensor','pequeno','moderado','grande','progressivo'].map(c=>{let refs=models.map(m=>D.scenarios.find(q=>q.modelo===m&&q.cenario===c));return '<tr><td>'+scenario[c]+' ('+number.format(refs[0].n)+')</td>'+refs.map(v=>'<td style="background:rgba('+(v.positivos?'0,142,135':'226,154,71')+','+(.10+v.taxa_alerta*.65)+')">'+pct(v.taxa_alerta)+'</td>').join('')+'</tr>'}).join('')+'</tbody>';
$('modelTable').innerHTML='<thead><tr><th>Modelo</th><th>Precisão</th><th>Revocação</th><th>F1</th><th>Falsos positivos</th><th>Eventos</th></tr></thead><tbody>'+D.metrics.map(r=>'<tr><td>'+r.modelo+'</td><td>'+decimal(r.precision)+'</td><td>'+decimal(r.recall)+'</td><td><strong>'+decimal(r.f1)+'</strong></td><td>'+number.format(r.fp)+'</td><td>'+r.eventos_detectados+'/'+r.eventos_total+'</td></tr>').join('')+'</tbody>';
document.querySelectorAll('.nav').forEach(b=>b.addEventListener('click',()=>{activeTab=b.dataset.tab;document.querySelectorAll('.page').forEach(p=>p.hidden=p.id!==activeTab);document.querySelectorAll('.nav').forEach(n=>{n.classList.toggle('active',n===b);n.setAttribute('aria-selected',n===b?'true':'false')});window.scrollTo({top:0});if(activeTab==='monitor')requestAnimationFrame(drawCharts);if(activeTab==='compare')drawCompare()}));
window.addEventListener('resize',()=>{if(activeTab==='monitor')drawCharts()});
render();drawCompare();
