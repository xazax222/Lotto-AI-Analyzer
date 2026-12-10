'use strict';
const $=id=>document.getElementById(id);
let token='',stat=null,result=null,state=null,active='stats',dataKey='',resultLoaded=false,benchmark=null,benchmarkRevision=-1,systemCatalog=null,systemResult=null,systemRevision=-1;
const fmt=(x,n=2)=>x==null?'–':Number(x).toLocaleString('pl-PL',{maximumFractionDigits:n,minimumFractionDigits:n});
const int=x=>x==null?'–':Number(x).toLocaleString('pl-PL');
const pvalue=x=>x==null?'–':x<.0001?x.toExponential(2):fmt(x,4);
function el(tag,txt,cls){const node=document.createElement(tag);if(txt!=null)node.textContent=txt;if(cls)node.className=cls;return node;}
function metrics(id,items){$(id).replaceChildren(...items.map(([label,value])=>{let d=el('div',null,'metric');d.append(el('span',label),el('b',value));return d;}));}
function rows(id,items,selected=-1){$(id).replaceChildren(...items.map((values,i)=>{let tr=el('tr',null,i===selected?'selected':'');values.forEach(v=>tr.append(el('td',v)));return tr;}));}
async function api(path,opts){let r=await fetch(path,opts);let data=await r.json();if(!r.ok)throw Error(data.error||r.statusText);return data;}
function err(text){$('error').textContent=text||'';$('error').hidden=!text;}
async function post(path,body){try{err('');await api(path,{method:'POST',headers:{'X-Local-Token':token},body});await refresh();}catch(e){err(e.message);}}
function chart(id,labels,sets,opts={}){
 const host=$(id);host.replaceChildren();if(!labels.length)return;
 const canvas=el('canvas');canvas.setAttribute('role','img');canvas.setAttribute('aria-label',opts.title||'Wykres');host.append(canvas);
 let w=Math.max(540,host.clientWidth||850),h=opts.height||220,dpr=window.devicePixelRatio||1;canvas.width=w*dpr;canvas.height=h*dpr;const ctx=canvas.getContext('2d');ctx.scale(dpr,dpr);
 const pad={left:49,right:16,top:25,bottom:36},pw=w-pad.left-pad.right,ph=h-pad.top-pad.bottom;let vals=sets.flatMap(s=>s.values);if(opts.ref!=null)vals.push(opts.ref);
 let ymax=Math.max(...vals,0.001)*1.12,ymin=0;if(opts.min!=null)ymin=opts.min;
 let sy=v=>pad.top+ph-(v-ymin)/(ymax-ymin)*ph;let step=pw/labels.length;
 ctx.font='11px system-ui';ctx.textBaseline='middle';ctx.fillStyle='#607086';ctx.strokeStyle='#e2e8ee';
 for(let i=0;i<=4;i++){let v=ymin+(ymax-ymin)*i/4,y=sy(v);ctx.beginPath();ctx.moveTo(pad.left,y);ctx.lineTo(w-pad.right,y);ctx.stroke();ctx.textAlign='right';ctx.fillText(fmt(v,opts.decimals??0),pad.left-7,y);}
 let skip=Math.max(1,Math.ceil(labels.length/(w/36)));ctx.textAlign='center';labels.forEach((v,i)=>{if(i%skip===0||i===labels.length-1)ctx.fillText(v,pad.left+(i+.5)*step,h-19);});
 const colors=['#167c87','#a0afbd','#bd7548'];
 sets.forEach((s,j)=>{ctx.fillStyle=colors[j%colors.length];let bw=Math.min(28,step*.8/sets.length);s.values.forEach((v,i)=>{let x=pad.left+(i+.5)*step+(j-(sets.length-1)/2)*bw,y=sy(v);ctx.fillRect(x-bw/2,y,bw,Math.max(0,sy(0)-y));});});
 if(opts.ref!=null){let y=sy(opts.ref);ctx.strokeStyle='#a45b25';ctx.setLineDash([6,4]);ctx.beginPath();ctx.moveTo(pad.left,y);ctx.lineTo(w-pad.right,y);ctx.stroke();ctx.setLineDash([]);}
 let x=pad.left;ctx.textAlign='left';sets.forEach((s,j)=>{ctx.fillStyle=colors[j%colors.length];ctx.fillRect(x,6,9,9);ctx.fillStyle='#42536a';ctx.fillText(s.name,x+13,11);x+=ctx.measureText(s.name).width+29;});if(opts.ref!=null){ctx.fillStyle='#a45b25';ctx.fillText('— wartość oczekiwana',x,11);}
}
function renderStats(){if(!stat){metrics('statMetrics',[]);rows('numberRows',[]);rows('pairRows',[]);$('freq').replaceChildren(el('p','Zaimportuj wyniki, aby rozpocząć analizę.','muted'));$('annualChart').replaceChildren();$('dist').replaceChildren();$('pairExpected').textContent='';return;}
 const key=$('window').value,n=state.meta.count,win=key==='count'?n:Math.min(n,Number(key.slice(1)));
 metrics('statMetrics',[['Oczekiwana częstość / liczba',fmt(stat.expected,1)],['Test globalny, p',pvalue(stat.chi_p)],['Średnia suma',fmt(stat.mean_sum,1)],['Śr. wspólnych liczb z poprzednim',fmt(stat.mean_overlap,3)]]);
 chart('freq',stat.numbers.map(v=>v.number),[{name:'Wystąpienia',values:stat.numbers.map(v=>v[key])}],{ref:win*6/49,title:'Częstotliwość liczb od 1 do 49'});
 rows('numberRows',[...stat.numbers].sort((a,b)=>b[key]-a[key]||a.number-b.number).map(v=>[v.number,int(v[key]),fmt(v.z),int(v.gap)]));
 rows('pairRows',stat.pairs_top.map(v=>[v.slice(0,2).join(' + '),int(v[2])]));$('pairExpected').textContent='Oczekiwana liczba wystąpień dowolnej pary: '+fmt(stat.pair_expected,1)+'. Ekstrema są naturalne przy 1 176 porównaniach.';
 renderAnnual();$('dist').replaceChildren();for(const [title,values] of [['Liczba nieparzystych',stat.odd_hist],['Powtórzenia z poprzedniego losowania',stat.overlap_hist]]){let div=el('div');let cid='dist'+$('dist').children.length;div.append(el('h3',title));let c=el('div',null,'chart');c.id=cid;div.append(c);$('dist').append(div);chart(cid,values.map((_,i)=>i),[{name:'Losowania',values}],{title});}
}
function renderAnnual(){if(!stat)return;let k=Number($('annualNumber').value||1)-1;chart('annualChart',stat.annual.map(y=>y.year),[{name:'Częstość (%)',values:stat.annual.map(y=>100*y.counts[k]/y.draws)}],{ref:600/49,decimals:1,title:'Udział wybranej liczby w losowaniach danego roku'});}
function renderResult(){let r=result;if(!r){$('verdict').hidden=true;$('next').hidden=true;metrics('testMeta',[]);rows('modelRows',[]);$('testChart').replaceChildren();$('hitChart').replaceChildren();$('modelErrors').textContent='';return;}
 let selected=r.models.find(m=>m.name===r.selected);let demo=state.source?.kind==='demo';$('verdict').hidden=false;$('verdict').textContent=(demo?(r.signal?'DEMO – przypadkowy fałszywy sygnał na danych syntetycznych. Generator demonstracyjny jest uczciwy.':'DEMO – dane syntetyczne. Brak sygnału przewagi.'):(r.signal?'Wykryto wstępny sygnał statystyczny. To nie jest potwierdzenie przyszłej przewagi; potrzebna niezależna replikacja.':'Brak potwierdzonego sygnału przewagi nad uczciwym losowaniem.'));
 metrics('testMeta',[['Model wybrany na walidacji',r.selected],['Walidacja',r.validation_range.join(' / ')],['Test',r.test_range.join(' / ')],['Monte Carlo: 95% zakres średniej',fmt(r.monte_carlo.low,3)+'–'+fmt(r.monte_carlo.high,3)]]);
 rows('modelRows',r.models.map(m=>[m.name,fmt(m.validation.mean,4),fmt(m.test.mean,4),int(m.test.ge3),pvalue(m.test.p),pvalue(m.test.p_holm),fmt(m.elapsed_seconds,3)]),r.models.indexOf(selected));
 // Table retains the exact model names; chart uses compact labels to avoid overlaps.
 let labels=r.models.map(m=>({'Bayes (cała historia)':'Bayes','Częstość 50':'Cz.50','Częstość 200':'Cz.200','Trend 50/200':'Trend','Przejścia':'Przej.','Odstępy':'Odst.','Random Forest':'RF','XGBoost':'XGB'})[m.name]||m.name);
 chart('testChart',labels,[{name:'Walidacja',values:r.models.map(m=>m.validation.mean)},{name:'Test',values:r.models.map(m=>m.test.mean)}],{ref:36/49,decimals:2,title:'Średnia liczba trafień poszczególnych modeli'});
 chart('hitChart',[0,1,2,3,4,5,6],[{name:'Wynik testu',values:selected.test.hist},{name:'Oczekiwanie losowe',values:selected.test.expected_hist}],{title:'Rozkład liczby trafień od 0 do 6'});
 $('next').hidden=false;$('balls').replaceChildren(...selected.next.map(n=>el('span',n,'ball')));$('pickNote').textContent=(demo?'Wynik z danych sztucznych. ':'')+'Zestaw najwyżej oceniony przez '+r.selected+'. '+(r.signal&&!demo?'Sygnał wstępny, bez potwierdzonej szansy wyższej od 1/13 983 816.':'Nie ma podstaw do traktowania go jako bardziej prawdopodobnego od innych kombinacji.');$('modelErrors').textContent=r.errors.join(' | ');
}
function renderBenchmark(){
 const b=benchmark;
 $('benchmarkResults').hidden=!b;$('exportBenchmark').hidden=!b;
 if(!b){rows('benchmarkRows',[]);metrics('benchmarkMeta',[]);$('benchmarkChart').replaceChildren();$('benchmarkErrors').hidden=true;return;}
 const demo=b.data_audit.source?.kind==='demo';
 $('benchmarkNotice').textContent=(demo?'DEMO – dane syntetyczne. ':'')+
  (b.all_requested_models_ok?'Wszystkie wybrane modele ukończyły benchmark.':'Benchmark niepełny: część modeli zwróciła błędy. Nie porównuj ich bez sprawdzenia liczby ukończonych prób.')+
  ' Stabilność na tych samych danych nie potwierdza przewagi predykcyjnej.';
 metrics('benchmarkMeta',[['Ziarna',b.seed_count],['Walidacja',b.validation_range.join(' / ')],['Test',b.test_range.join(' / ')],['Czas łączny [s]',fmt(b.elapsed_seconds,1)]]);
 rows('benchmarkRows',b.models.map(m=>[m.name,m.successful_seeds+'/'+b.seed_count,fmt(m.validation.mean,4),fmt(m.test.mean,4),fmt(m.test.min,4),fmt(m.test.max,4),fmt(m.test.std,4),m.above_reference_fraction==null?'–':m.above_reference_count+'/'+m.successful_seeds+' ('+fmt(m.above_reference_fraction*100,0)+'%)',int(m.selected_on_validation_count),fmt(m.mean_elapsed_seconds,2)]));
 const complete=b.models.filter(m=>m.successful_seeds===b.seed_count);
 const labels=complete.map(m=>({'Bayes (cała historia)':'Bayes','Częstość 50':'Cz.50','Częstość 200':'Cz.200','Trend 50/200':'Trend','Przejścia':'Przej.','Odstępy':'Odst.','Random Forest':'RF','XGBoost':'XGB'})[m.name]||m.name);
 chart('benchmarkChart',labels,[{name:'Walidacja: średnia',values:complete.map(m=>m.validation.mean)},{name:'Test: średnia',values:complete.map(m=>m.test.mean)}],{ref:b.reference_mean,decimals:2,title:'Średnia trafień w kompletnych seriach Multi-Seed'});
 const messages=b.errors.map(e=>'Seed '+e.seed+': '+e.messages.join('; ')).join(' | ');
 $('benchmarkErrors').textContent=messages;$('benchmarkErrors').hidden=!messages;
}
function previewSeeds(){
 const seed=Number($('seed').value),count=Number($('seedCount').value);
 const valid=$('seed').value!==''&&Number.isInteger(seed)&&seed>=0&&seed<=2147483647;
 if(!valid){$('seedPreview').textContent='Nieprawidłowe ziarno początkowe.';return;}
 const plan=Array.from({length:count},(_,i)=>(seed+i)%2147483648);
 $('seedPreview').textContent='Ziarna: '+plan.join(', ')+'. Czas obliczeń może wzrosnąć około '+count+' razy; zacznij od 5.';
}
function renderSystemInfo(){
 if(!systemCatalog)return;
 const systems=systemCatalog.systems,s=systems.find(x=>x.size===Number($('systemSize').value));
 if(!s)return;
 metrics('systemInfo',[['Kombinacje',int(s.combinations)],['Koszt Lotto',int(s.cost_pln)+' zł'],['Szansa 6/6','1 : '+int(Math.round(s.jackpot_one_in))],['Szansa ≥3 trafień',fmt(s.any_prize_probability*100,3)+'%'],['Średnia losowa',fmt(s.expected_hits,4)]]);
 $('systemPriceNote').textContent='Cennik Lotto: '+s.price_per_combination_pln+' zł / kombinację (stan '+s.price_date+'). Plus pokazany tylko w kosztach. Źródło: lotto.pl/faq.';
 rows('systemSizesRows',systems.map(x=>[x.size,int(x.combinations),int(x.cost_pln)+' zł',int(x.cost_plus_pln)+' zł','1 : '+int(Math.round(x.jackpot_one_in)),fmt(x.expected_hits,4)]),systems.indexOf(s));
 rows('systemTierRows',s.tiers.map(t=>[t.system_hits,fmt(s.probabilities[t.system_hits]*100,6)+'%',...t.combinations_by_hits.slice(3).map(int)]));
}
function renderSystemSet(){
 if(!systemResult)return;
 const m=systemResult.models.find(x=>x.name===$('systemResultModel').value);
 $('systemBalls').replaceChildren(...(m?.experimental_set||[]).map(n=>el('span',n,'ball')));
 $('systemPickNote').textContent=(systemResult.data_audit.source?.kind==='demo'?'DEMO – sztuczne dane. ':'')+
 'Zestaw systemu '+systemResult.system.size+' z ocen modelu '+(m?.name||'')+'. Nie wykazano, że jest bardziej prawdopodobny od innego zestawu tej samej wielkości.';
}
function renderSystemResult(){
 const r=systemResult;
 $('systemResults').hidden=!r;$('exportSystem').hidden=!r;
 if(!r){rows('systemResultRows',[]);metrics('systemResultMeta',[]);$('systemChart').replaceChildren();$('systemBalls').replaceChildren();$('systemResultModel').replaceChildren();$('systemErrors').hidden=true;return;}
 const s=r.system;
 $('systemResultNote').textContent=(r.data_audit.source?.kind==='demo'?'DEMO – dane syntetyczne. ':'')+
 'Zakończony test: system '+s.size+'. '+(r.all_requested_models_ok?'Wszystkie wybrane modele wykonane. ':'Część modeli zwróciła błędy. ')+'Wybór modelu wyłącznie na walidacji; wynik nie dowodzi przewagi.';
 metrics('systemResultMeta',[['System',s.size],['Średnia losowa',fmt(s.expected_hits,4)],['Walidacja',r.validation_range.join(' / ')],['Test',r.test_range.join(' / ')],['Model wybrany na walidacji',r.selected_on_validation],['Czas [s]',fmt(r.elapsed_seconds,2)]]);
 rows('systemResultRows',r.models.map(m=>[m.name,fmt(m.validation.mean_hits,4),fmt(m.test.mean_hits,4),int(m.test.draws_with_any_prize),...m.test.combinations_by_hits.slice(3).map(int)]),r.models.findIndex(m=>m.name===r.selected_on_validation));
 const names=r.models.map(m=>({'Bayes (cała historia)':'Bayes','Częstość 50':'Cz.50','Częstość 200':'Cz.200','Trend 50/200':'Trend','Przejścia':'Przej.','Odstępy':'Odst.','Random Forest':'RF','XGBoost':'XGB'})[m.name]||m.name);
 chart('systemChart',names,[{name:'Walidacja',values:r.models.map(m=>m.validation.mean_hits)},{name:'Test',values:r.models.map(m=>m.test.mean_hits)}],{ref:s.expected_hits,decimals:2,title:'Średnia liczba trafień w systemie'});
 const select=$('systemResultModel'),old=select.value;
 select.replaceChildren(...r.models.map(m=>{const o=el('option',m.name);o.value=m.name;return o;}));
 select.value=r.models.some(m=>m.name===old)?old:r.selected_on_validation;
 renderSystemSet();
 $('systemErrors').textContent=r.errors.join(' | ');$('systemErrors').hidden=!r.errors.length;
}
async function refresh(){try{
 let old=state;state=await api('/api/state');token=state.token;$('status').textContent=state.status;$('status').setAttribute('aria-busy',String(state.busy));if(state.error)err(state.error);
 $('demoBanner').hidden=state.source?.kind!=='demo';
 if(!systemCatalog){systemCatalog=await api('/api/system/info');renderSystemInfo();}
 let m=state.meta,key=m.sha256+'|'+state.source?.kind;metrics('metadata',[['Liczba losowań',int(m.count)],['Pierwsza data',m.first||'–'],['Ostatnia data',m.last||'–'],['Ostatni wynik',m.last_numbers?.join(' · ')||'–']]);
 let desc=state.source?.label||'Brak danych. Pobierz archiwum lub importuj plik.';if(m.count&&(m.first_id!==1||m.first!=='1957-01-27'||m.missing_ids))desc+=' | Niepełny zakres archiwum Lotto lub dane demonstracyjne.';$('source').textContent=desc+(m.count?' | Braki numeracji: '+int(m.missing_ids):'');
 ['download','import','demo','run','updateRun','runBenchmark','runSystem'].forEach(id=>$(id).disabled=state.busy||(['run','runBenchmark','runSystem'].includes(id)&&m.count<340));
 $('benchmarkProgress').textContent=state.busy&&state.status.startsWith('Multi-Seed')?state.status:'';
 $('systemProgress').textContent=state.busy&&state.status.startsWith('System ')?state.status:'';
 if(key!==dataKey){dataKey=key;stat=state.has_stats?await api('/api/stats'):null;result=null;resultLoaded=false;benchmark=null;benchmarkRevision=-1;systemResult=null;systemRevision=-1;if(active==='stats')renderStats();else if(active==='models'){renderResult();renderBenchmark();}else if(active==='system')renderSystemResult();}
 if(state.has_result&&(!resultLoaded||old?.busy&&!state.busy)){result=await api('/api/result');resultLoaded=true;if(active==='models')renderResult();}
 else if(!state.has_result&&resultLoaded){result=null;resultLoaded=false;if(active==='models')renderResult();}
 if(state.has_benchmark&&benchmarkRevision!==state.benchmark_revision){benchmark=await api('/api/benchmark');benchmarkRevision=state.benchmark_revision;if(active==='models')renderBenchmark();}
 else if(!state.has_benchmark&&benchmark){benchmark=null;benchmarkRevision=-1;if(active==='models')renderBenchmark();}
 if(state.has_system&&systemRevision!==state.system_revision){systemResult=await api('/api/system/result');systemRevision=state.system_revision;if(active==='system')renderSystemResult();}
 else if(!state.has_system&&systemResult){systemResult=null;systemRevision=-1;if(active==='system')renderSystemResult();}
 }catch(e){err('Błąd połączenia lokalnego: '+e.message);}}
$('download').addEventListener('click',()=>post('/api/download'));
$('import').addEventListener('click',()=>$('file').click());$('file').addEventListener('change',()=>{let file=$('file').files[0];if(file)post('/api/import',file);$('file').value='';});
$('demo').addEventListener('click',()=>post('/api/demo'));
function analysisSettings(){return JSON.stringify({validation:Number($('validation').value),holdout:Number($('holdout').value),seed:Number($('seed').value),models:[...document.querySelectorAll('.model:checked')].map(e=>e.value)});}
$('run').addEventListener('click',()=>post('/api/backtest',analysisSettings()));
$('updateRun').addEventListener('click',()=>post('/api/update-and-test',analysisSettings()));
$('runBenchmark').addEventListener('click',()=>post('/api/multi-seed',JSON.stringify({...JSON.parse(analysisSettings()),count:Number($('seedCount').value)})));
$('systemSize').addEventListener('change',renderSystemInfo);
$('systemResultModel').addEventListener('change',renderSystemSet);
$('runSystem').addEventListener('click',()=>post('/api/system/backtest',JSON.stringify({size:Number($('systemSize').value),validation:Number($('systemValidation').value),holdout:Number($('systemHoldout').value),seed:Number($('systemSeed').value),models:[...document.querySelectorAll('.systemModel:checked')].map(e=>e.value)})));
$('seed').addEventListener('input',previewSeeds);$('seedCount').addEventListener('change',previewSeeds);previewSeeds();
$('window').addEventListener('change',renderStats);$('annualNumber').replaceChildren(...Array.from({length:49},(_,i)=>el('option',i+1)));$('annualNumber').addEventListener('change',renderAnnual);
document.querySelectorAll('[data-tab]').forEach(b=>b.addEventListener('click',()=>{active=b.dataset.tab;document.querySelectorAll('[data-tab]').forEach(x=>x.classList.toggle('active',x===b));document.querySelectorAll('.view').forEach(x=>x.hidden=x.id!==active);if(active==='stats')renderStats();if(active==='models'){renderResult();renderBenchmark();}if(active==='system'){renderSystemInfo();renderSystemResult();}}));
window.addEventListener('resize',()=>{if(active==='stats')renderStats();if(active==='models'){renderResult();renderBenchmark();}if(active==='system')renderSystemResult();});
(async()=>{await refresh();setInterval(refresh,1400);})();
