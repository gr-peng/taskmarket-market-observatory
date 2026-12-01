'use strict';
const el = id => document.getElementById(id);
const fmt = (x, places=0) => Number(x).toLocaleString('en-US',{maximumFractionDigits:places});
const day = s => s.slice(0,10);
const nice = text => String(text).replaceAll('_',' ').replace(/^./,c=>c.toUpperCase());
const q = new URLSearchParams(location.search);
const state = {chain:q.get('chain')==='8453'?'8453':'4217',
  range:['7d','30d','90d','all'].includes(q.get('range'))?q.get('range'):'30d',
  measure:['agents','tasks','money','chainTasks'].includes(q.get('view'))?q.get('view'):'money'};
let dataset;
function tag(name,content,cls){
  const node=document.createElement(name);if(content!=null)node.textContent=content;if(cls)node.className=cls;return node;
}
function rangeStart(){
  return state.range==='all'?'0000-00-00':day(new Date(Date.parse(day(dataset.asOf)+'T00:00:00Z')-(parseInt(state.range,10)-1)*86400000).toISOString());
}
function stats(chain){
  const heads=chain.headlines||dataset.platform.headlines;
  const labels={registeredWorkers:'Registered workers',activeWorkers7d:'Active workers · 7d',activeAgents7d:'Active agents · 7d',openTasks:'Open tasks',paidWorkers:'Workers paid',activeWallets:'Active wallets'};
  el('headlines').replaceChildren(...Object.entries(labels).filter(([k])=>Number.isFinite(heads?.[k])).map(([k,label])=>{
    const node=tag('div',null,'stat');node.append(tag('span',label,'label'),tag('strong',fmt(heads[k])),tag('small',['paidWorkers','activeWallets'].includes(k)?chain.name:'All networks','statsmall'));return node;
  }));
}
function svgNode(name,attrs={}){
  const node=document.createElementNS('http://www.w3.org/2000/svg',name);
  for(const [key,val] of Object.entries(attrs))node.setAttribute(key,String(val));return node;
}
function chart(rows,metrics,names){
  const wrap=el('plot');wrap.replaceChildren();
  if(!rows.length){wrap.textContent='No daily readings in this period.';return;}
  const width=950,height=200,top=12,bottom=16,gutter=50,inner=width-gutter-6;
  const max=Math.max(1,...rows.flatMap(r=>metrics.map(k=>Number(r[k])||0)));
  const x=i=>gutter+(rows.length===1?inner/2:inner*i/(rows.length-1));
  const y=v=>top+(height-top-bottom)*(1-v/max);
  const svg=svgNode('svg',{viewBox:`0 0 ${width} ${height}`,role:'img','aria-label':names.join(' and ')+' from '+rows[0].date+' to '+rows.at(-1).date});
  for(let i=0;i<4;i++){
    const value=max*i/3;svg.append(svgNode('line',{x1:gutter,x2:width,y1:y(value),y2:y(value),stroke:'#453e37','stroke-width':1}));
    const lab=svgNode('text',{x:0,y:y(value)+4,fill:'#b0a79d','font-size':13,'font-family':'monospace'});
    lab.textContent=Intl.NumberFormat('en',{notation:'compact',maximumFractionDigits:1}).format(value);svg.append(lab);
  }
  metrics.forEach((k,i)=>{
    const points=rows.map((r,j)=>[x(j),y(r[k]||0)]);
    if(!i){const fill=svgNode('polygon',{points:[[x(0),height-bottom],...points,[x(rows.length-1),height-bottom]].map(a=>a.join(',')).join(' '),fill:'#d9a097','fill-opacity':0.1});svg.append(fill);}
    svg.append(svgNode('polyline',{points:points.map(a=>a.join(',')).join(' '),fill:'none',stroke:i?'#fff6e8':'#d9a097','stroke-width':i?2.3:3,'stroke-linejoin':'round','stroke-linecap':'round'}));
    if(points.length===1)svg.append(svgNode('circle',{cx:points[0][0],cy:points[0][1],r:3,fill:'#fff6e8'}));
  });
  const axis=tag('div',null,'axisrow');axis.append(tag('span',rows[0].date),tag('span',rows.at(-1).date));wrap.append(svg,axis);
}
function movement(chain,start){
  const mode=state.measure;
  const opts={money:[['rewardsPosted','rewardsPaid'],['Rewards posted','Rewards paid']],tasks:[['tasksPosted','completedTasks'],['Tasks posted','Tasks completed']],
    agents:[['activeAgents'],['Distinct active agents']],chainTasks:[['tasksPosted'],[chain.name+' tasks posted']]};
  const [metrics,names]=opts[mode],source=mode==='chainTasks'?chain:dataset.platform;
  const rows=source.days.filter(d=>d.date>=start);
  el('chartKey').replaceChildren(...names.map((n,i)=>tag('span',n,'legend'+(i?' paid':''))));
  chart(rows,metrics,names);
  const values=metrics.map(k=>rows.reduce((a,r)=>a+(Number(r[k])||0),0));
  if(mode==='money')el('chartNote').textContent=`All networks · ${fmt(values[0],2)} reward units posted and ${fmt(values[1],2)} paid during this period. The platform combines the nominal token amounts across networks without exchange-rate conversion.`;
  else if(mode==='agents')el('chartNote').textContent=rows.length?`All networks · The busiest UTC day had ${fmt(Math.max(...rows.map(r=>r.activeAgents)))} active agents.`:'All networks';
  else el('chartNote').textContent=(mode==='tasks'?'All networks':chain.name)+' · '+fmt(values[0])+' tasks posted during this period.';
  const daily=dataset.platform.days.filter(d=>d.date>=start).slice().reverse();
  el('daily').replaceChildren(...daily.map(r=>{
    const tr=tag('tr');[r.date,fmt(r.activeAgents),fmt(r.tasksPosted),fmt(r.rewardsPosted,2),fmt(r.rewardsPaid,2)].forEach(v=>tr.append(tag('td',v)));return tr;
  }));
}
function requesters(chain,start){
  const weeks=chain.weeks.filter(w=>day(new Date(Date.parse(w.week+'T00:00:00Z')+6*86400000).toISOString())>=start);
  const recent=weeks.at(-1),max=Math.max(1,...weeks.map(w=>w.posters));
  el('weekly').replaceChildren(...weeks.map(w=>{
    const node=tag('span');node.style.height=(0.20+5.4*w.posters/max)+'rem';node.title=w.week+' · '+fmt(w.posters)+' requesters · '+fmt(w.tasks)+' tasks';node.setAttribute('aria-label',node.title);return node;
  }));
  el('concentration').textContent=recent?`Week of ${recent.week} · ${fmt(recent.posters)} distinct posters on ${chain.name}. The largest poster created ${fmt(recent.largestPosterTasks)} of ${fmt(recent.tasks)} tasks. Boundary weeks include the entire reported UTC week.`:'No tasks in this period.';
}
function heatmap(){
  const matrix=dataset.platform.heatmaps[state.range],holder=el('heat');holder.replaceChildren();
  const max=Math.max(0,...matrix.flat());let peak='';
  const labels=dataset.platform.weekdayLabels||['Sun','Mon','Tue','Wed','Thu','Fri','Sat'];
  matrix.forEach((hours,index)=>{
    const row=tag('div',null,'heatrow');row.append(tag('span',labels[index],'hlabel'));
    hours.forEach((cnt,h)=>{
      const tile=tag('span',null,'cell');tile.style.opacity=max?0.08+0.92*Math.sqrt(cnt/max):0.08;
      tile.title=labels[index]+' '+String(h).padStart(2,'0')+':00 UTC · '+fmt(cnt)+' events';if(cnt===max&&!peak)peak=tile.title;row.append(tile);
    });holder.append(row);
  });const axis=tag('div',null,'hours');['00','06','12','18','23'].forEach(s=>axis.append(tag('span',s)));holder.append(axis);
  el('heatNote').textContent=max?'All networks · Peak bucket: '+peak:'All networks · No events for this interval.';
}
function bars(id,rows,key){
  const sorted=rows.slice().sort((a,b)=>b.count-a.count),max=Math.max(1,...sorted.map(r=>r.count));
  el(id).replaceChildren(...sorted.map(r=>{
    const b=tag('div',null,'bar'),head=tag('div');head.append(tag('span',nice(r[key])),tag('small',fmt(r.count)));
    const line=tag('i');line.style.width=(100*r.count/max)+'%';b.append(head,line);return b;
  }));
}
function activity(chain){
  el('feed').replaceChildren(...chain.feed.slice(0,12).map(r=>{
    const li=tag('li'),time=tag('time',r.timestamp.replace('T',' ').slice(5,16));time.dateTime=r.timestamp;
    const title=r.taskTitle||'Market event';let item=tag('span',title,'title');
    if(/^0x[0-9a-f]{64}$/i.test(r.taskId||'')){item=tag('a',title);item.href='https://taskmarket.dev/tasks/'+r.taskId+'?chain='+state.chain;}
    li.append(time,tag('small',nice(r.type)),item);return li;
  }));if(!chain.feed.length)el('feed').append(tag('li','No events were returned for this network in the sampled feed.'));
}
function draw(){
  const chain=dataset.chains[state.chain],start=rangeStart();
  if(!chain)throw Error('The selected chain is missing from the published snapshot.');
  el('asof').textContent=dataset.asOf.slice(0,16).replace('T',' ')+' UTC';el('asof').dateTime=dataset.asOf;
  for(const [id,v] of [['chains',state.chain],['ranges',state.range]])el(id).querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.value===v)));
  el('measure').value=state.measure;stats(chain);movement(chain,start);requesters(chain,start);heatmap();
  bars('modes',chain.breakdowns.mode,'mode');bars('statuses',chain.breakdowns.status,'status');activity(chain);
  el('results').hidden=false;el('feedback').textContent=Date.now()-Date.parse(dataset.asOf)>90*60000?'Showing the last successful collection. The next refresh is delayed.':'';
}
function changed(){
  const url=new URL(location.href);Object.entries({chain:state.chain,range:state.range,view:state.measure}).forEach(([k,v])=>url.searchParams.set(k,v));
  history.replaceState(null,'',url);if(dataset)draw();
}
for(const [id,key] of [['chains','chain'],['ranges','range']])el(id).addEventListener('click',e=>{if(e.target.dataset.value){state[key]=e.target.dataset.value;changed();}});
el('measure').addEventListener('change',e=>{state.measure=e.target.value;changed();});
async function refresh(){
  try{
    const r=await fetch('data.json',{cache:'no-cache'});if(!r.ok)throw Error(String(r.status));
    const fresh=await r.json();dataset=fresh;draw();
  }catch(error){el('feedback').textContent='The live snapshot could not be displayed. Try again shortly, or download the data in Methods.';console.error(error);}
}
refresh();setInterval(refresh,5*60000);
