'use strict';
const $=id=>document.getElementById(id);
function setTheme(mode){
 document.documentElement.dataset.theme=mode;
 $(mode+'Theme').checked=true;
}
setTheme(document.documentElement.dataset.theme||'light');
for(const radio of document.querySelectorAll('input[name="theme"]')){
 radio.addEventListener('change',()=>{
  setTheme(radio.value);
  try{localStorage.setItem('investment-outlooks/theme',radio.value)}catch{}
 });
}
window.addEventListener('storage',event=>{
 if(event.key==='investment-outlooks/theme'&&['light','dark'].includes(event.newValue))setTheme(event.newValue);
});
$('readingTop').onclick=()=>window.scrollTo(0,0);


const query=new URLSearchParams(location.search);
const years=Array.from($('year').options, option=>option.value);
const year=years.includes(query.get('year'))?query.get('year'):years[0];
$('year').value=year;
$('year').onchange=()=>location.search='?year='+$('year').value;
document.title=year+' investment outlooks | Research library';
$('heading').textContent=year+' investment outlooks';
document.querySelectorAll('.books em').forEach((el,i)=>el.textContent=year[i]);
const dateText=(value,month='long')=>new Date(value+'T00:00:00Z').toLocaleDateString('en-GB',{day:'numeric',month,year:'numeric',timeZone:'UTC'});

function postedDate(iso){
 if(!iso||!/^\d{4}-\d{2}(-\d{2})?$/.test(iso))return '<span class="posted undated">Date unverified</span>';
 const date=new Date(iso.length===7?iso+'-01T00:00:00Z':iso+'T00:00:00Z');
 if(!Number.isFinite(date.valueOf())||!date.toISOString().startsWith(iso))return '<span class="posted undated">Date unverified</span>';
 const label=date.toLocaleDateString('en-GB',{day:iso.length===10?'numeric':undefined,month:'short',year:'numeric',timeZone:'UTC'});
 return '<span class="posted">Posted <time datetime="'+iso+'">'+label+'</time></span>';
}

async function loadEdition(){
 const response=await fetch('data/'+year+'.json');
 if(!response.ok)throw Error('Missing edition');
 const {updated,entries,workbook}=await response.json();
 if(workbook==='downloads/Outlooks-'+year+'.xlsx'){
  $('sheet').href=workbook;
  $('sheet').hidden=false;
 }
 const all=entries.map((item,i)=>({
  p:item.publisher, t:item.title, g:item.catalogue, y:item.type, topics:item.topics.join(', '),
  desc:item.summary, format:item.format, url:item.url, primary:item.label,
  other:item.additional?.url||'', more:item.additional?.label||'',
  published:item.published, star:item.shortlist, added:item.added, sequence:item.sequence||i+1
 }));
 const latest=[...all].sort((a,b)=>b.added.localeCompare(a.added)||b.sequence-a.sequence)
  .filter((entry,i,sorted)=>i<12||entry.added===sorted[0].added);
 const esc=s=>s.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const icon=s=>'<svg aria-hidden="true"><use href="#s-'+s+'"/></svg>';
function a(url,inner,cl,lab){if(new URL(url).protocol!=="https:")throw Error("Invalid URL");return '<a target="_blank" rel="noopener noreferrer" href="'+esc(url)+'" class="'+cl+'" aria-label="'+esc(lab)+'">'+inner+'</a>'}
$('catalogue').innerHTML=all.map(d=>{
 const label=d.p+', '+d.t,flag=['Indexed','Sign-up','Preview'].includes(d.primary);
 const msg=d.primary==='Indexed'?'Indexed link. The search result was available but the page could not be reopened.':(d.primary==='Preview'?'Public preview. Full access may require registration or a subscription.':d.primary);
 const main=a(d.url,esc(d.primary)+icon('out'),'primary '+(flag?'limited':d.format==='PDF'?'pdf':''),d.primary+' for '+label);
 const more=d.other?a(d.other,esc(d.more),'secondary',d.more+' for '+label):'';
 return '<li><div class="publisher"><span class="pub">'+esc(d.p)+'</span><span class="sub">'+esc(d.y)+'</span>'+postedDate(d.published)+'<small class="dateAdded" hidden>Added to library '+dateText(d.added,'short')+'</small></div><div class="copy"><h3>'+a(d.url,esc(d.t),'title',label)+'</h3><p class="summary">'+esc(d.desc)+'</p></div><div class="links" title="'+esc(msg)+'">'+main+more+'</div><button class="save" aria-label="Bookmark" aria-pressed="false">'+icon('mark')+'</button></li>';
}).join('\n');
const cards=Array.from($('catalogue').children);
const byEntry=new Map(all.map((entry,i)=>[entry,cards[i]]));
const groups=['Banks & wealth','Hedge funds','Private markets','Venture & technology','AI & industry','ETF issuers','Asset managers','Research & ratings','Public forecasts','Commodities & property'];
const scopes=['All publications','Start here','My shelf','Newly added'],nav=[...scopes,...groups];
const aliases={'DWS':'Xtrackers Deutsche Asset Management','Legal & General':'LGIM L&G Legal and General','Amova':'Nikko Asset Management Nikko AM','Manulife':'John Hancock','Global X Investments Canada':'Global X Canada Horizons ETFs','McKinsey':'MGI McKinsey Global Institute','Stanford':'Stanford HAI AI Index','PwC':'PricewaterhouseCoopers','Goldman Sachs':'GS Goldman Sachs GSAM','Morgan Stanley':'MS MSIM','J.P. Morgan':'JPM JPMorgan JMP JP Morgan Chase','Andreessen':'a16z Andreessen Horowitz','State Street':'SPDR SSGA','BlackRock':'iShares Blackrock','Bank of America':'BofA BAC','Capital Fund Management':'CFM','Federal Reserve':'Fed FOMC','European Central Bank':'ECB','US Energy Information':'EIA','International Energy Agency':'IEA'};
$('edition').textContent=all.length+' entries across '+new Set(all.map(d=>d.g)).size+' catalogues. Updated '+dateText(updated)+'.';
const slugs=['all','start','shelf','new',...groups.map(g=>g.toLowerCase().replace(/[^a-z]+/g,'-'))];
const descriptions={
 'Newly added':'This list includes the entire latest update. Posted shows when the publisher released each item. Added shows when it joined the library.',
 'Start here':''+all.filter(d=>d.star).length+' selections for comparing views on economic growth, risk, private markets and technology. The full catalogues include additional reports from each investment team.',
 'My shelf':'Your bookmarks stay in this browser when local storage is available. Export this selection to keep a copy.',
 'Hedge funds':'Man Group and Capital Fund Management offer their own 2027 views. This catalogue also includes forecasts about hedge fund strategies and investor demand. Citadel Securities’ notes are under Research & ratings.',
 'Private markets':'Private equity, credit, infrastructure and deal activity. Blackstone’s entry is an interview with Jon Gray. Brookfield and Oaktree share a single annual report.',
 'Venture & technology':'Compare venture investors’ predictions with data on financing, exits, enterprise technology and digital assets.',
 'AI & industry':'Compare what businesses report today with estimates for 2027 and beyond. McKinsey’s chart shows how much value AI could create or shift by 2035, including benefits that go to customers.',
 'ETF issuers':'Compare annual market outlooks from ETF issuers. Thematic entries cover specific sectors and investor surveys. Briefs include interviews and recorded discussions.',
 'Public forecasts':'Check the publication date on each release. Growth forecasts can use different country weights, and annual averages differ from fourth-quarter growth.',
 'Research & ratings':'This catalogue includes investment consultants, independent researchers and ratings agencies. Citadel Securities publishes the two market notes listed here.',
 'Commodities & property':'Industry forecasts and investor surveys cover energy, gold, other commodities and real estate.'
};
let selected=Math.max(0,slugs.indexOf(query.get('catalogue'))),live=all,saved=new Set();
let lastOrder=null;
const key='research-library-'+year+'/shelf';
try {saved=new Set(JSON.parse(localStorage.getItem(key)||'[]').filter(i=>all.some(d=>d.url===i)))}catch(e){$('storage').hidden=false}
for(const t of [...new Set(all.flatMap(d=>d.topics.split(', ')))].sort())$('topic').add(new Option(t,t));
const normalize=s=>s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/[.‘’']/g,'').replace(/[^a-z0-9&]+/g,' ').trim();
const index=all.map(d=>normalize([d.p,d.desc,d.t,d.g,d.y,d.topics,d.format,...Object.entries(aliases).filter(([a])=>d.p.includes(a)).map(pair=>pair[1]),d.topics.includes('Venture')?'VC startups':'',d.g==='Private markets'?'PE private equity':'',d.g==='Hedge funds'?'HF':'',d.g==='Banks & wealth'?'investment banking':''].join(' ')));
const within=(d,k)=>k===0||k===1&&d.star||k===2&&saved.has(d.url)||k===3&&latest.includes(d)||d.g===nav[k];
const navs=nav.map((label,k)=>{
 const el=document.createElement('button'); el.className='navline';
 const caption=document.createElement('span');
 if(k<4)caption.innerHTML='<svg><use href="#s-'+['book','list','mark','clock'][k]+'"/></svg>';
 caption.append(document.createTextNode(label));el.append(caption,document.createElement('small'));
 $(k<4?'scopes':'collections').append(el);
 el.onclick=()=>choose(k);$('mobileCat').add(new Option(label,String(k)));return el
});
function setSave(i){
 const el=cards[i].querySelector('.save'),has=saved.has(all[i].url);
 el.setAttribute('aria-pressed',String(has)); el.title=has?'Remove from my shelf':'Save to my shelf';
 el.setAttribute('aria-label',el.title+' — '+all[i].p+', '+all[i].t);
}
cards.forEach((card,i)=>{
 setSave(i);card.querySelector('.save').addEventListener('click',()=>{
 const link=all[i].url;if(saved.has(link))saved.delete(link);else saved.add(link);
 try{localStorage.setItem(key,JSON.stringify([...saved]))}catch{$('storage').hidden=false}
 setSave(i);render()
 })});
// The same ordered list drives both the displayed catalogue and the CSV.
const period=$('period'),sort=$('sort'),fromDate=$('from'),toDate=$('to');
const monthKeys=new Set(all.filter(d=>d.published).map(d=>d.published.slice(0,7)));
for(const month of [...monthKeys].sort().reverse()){
 const label=new Date(month+'-01T00:00:00Z').toLocaleDateString('en-GB',{month:'short',year:'numeric',timeZone:'UTC'});
 period.add(new Option(label,month));
}
if(all.some(d=>!d.published))period.add(new Option('Unverified','unknown'));
function byPosted(a,b){
 const x=a.published,y=b.published;
 if(!x||!y)return Number(!x)-Number(!y);
 const direction=sort.value==='oldest'?1:-1;
 const month=x.slice(0,7).localeCompare(y.slice(0,7));
 if(month)return month*direction;
 // Never turn a month-only entry into a fictitious first or last day.
 if(x.length!==y.length)return y.length-x.length;
 return x.localeCompare(y)*direction;
}
function dateFilter(){
 const custom=period.value==='custom';
 const from=custom?fromDate.value:'',to=custom?toDate.value:'';
 const invalid=Boolean(from&&to&&from>to);
 $('dateRange').hidden=!custom;
 $('rangeError').hidden=!invalid;
 toDate.setAttribute('aria-invalid',String(invalid));
 sort.parentElement.classList.toggle('is-sorted',!!sort.value);
 sort.options[0].text=sort.value?'Default order':'Sort by date';
 $('sortIcon').style.transform=sort.value==='oldest'?'scaleY(-1)':'';
 return date=>{
  if(invalid)return false;
  if(!period.value||custom&&!from&&!to)return true;
  if(period.value==='unknown')return !date;
  if(!date)return false;
  if(!custom)return date.startsWith(period.value);
  let start=date,end=date;
  if(date.length===7){
   const [y,m]=date.split('-').map(Number);
   start=date+'-01';
   end=new Date(Date.UTC(y,m,0)).toISOString().slice(0,10);
  }
  return (!from||start>=from)&&(!to||end<=to);
 };
}
function clearPeriod(){
 period.value='';
 fromDate.value=toDate.value='';
}
period.onchange=()=>{
 if(period.value!=='custom')fromDate.value=toDate.value='';
 refresh();
};
$('clearDates').onclick=()=>{clearPeriod();refresh();period.focus({preventScroll:true})};
sort.onchange=refresh;
fromDate.onchange=toDate.onchange=refresh;
let displayOrder=all;


function choose(k){
 selected=k;$('mobileCat').value=String(k);reset(true);window.scrollTo(0,0)
}
function reset(keepSort=false){
 clearPeriod();if(!keepSort)sort.value='';
 $('q').value='';$('pdf').checked=false;$('topic').value='';$('kind').value='';render()
}
function updateAddress(){
 const params=new URLSearchParams({year});
 if(selected!==0)params.set('catalogue',slugs[selected]);
 for(const id of ['q','topic','kind','period','sort'])if($(id).value)params.set(id,$(id).value);
 if(period.value==='custom'){
  if(fromDate.value)params.set('from',fromDate.value);
  if(toDate.value)params.set('to',toDate.value);
 }
 if($('pdf').checked)params.set('pdf','1');
 const target='?'+params;
 if(location.search!==target)history.replaceState(null,'',target);
 $('share').hidden=selected===2;
 $('notice').hidden=true;
}
function render(){
 updateAddress();
 const matchesDate=dateFilter();
 const recent=selected===3;
 const orderKey=sort.value+'|'+recent;
 if(orderKey!==lastOrder){
  displayOrder=recent?[...new Set([...latest,...all])]:[...all];
  if(sort.value)displayOrder.sort(byPosted);
  $('catalogue').replaceChildren(...displayOrder.map(d=>byEntry.get(d)));
  for(const card of cards)card.querySelector('.dateAdded').hidden=!recent;
  lastOrder=orderKey;
 }
 const term=normalize($('q').value),tokens=term.split(' ').filter(t=>t&&t!==year),type=$('kind').value,topic=$('topic').value,pdf=$('pdf').checked;
 const matches=all.map((d,i)=>matchesDate(d.published)&&(!topic||d.topics.split(', ').includes(topic))&&(!type||d.y===type)&&(!pdf||d.format==='PDF')&&tokens.every(t=>t.length<=3?(' '+index[i]+' ').includes(' '+t+' '):index[i].includes(t)));
 const filtering=Boolean(term||type||topic||pdf||period.value||sort.value);
 all.forEach((d,i)=>{const shown=matches[i]&&within(d,selected);cards[i].hidden=!shown});

 live=displayOrder.filter(d=>!byEntry.get(d).hidden);
 navs.forEach((el,k)=>{el.setAttribute('aria-pressed',String(k===selected));const n=all.filter(d=>within(d,k)).length;el.lastChild.textContent=String(n);$('mobileCat').options[k].text=nav[k]+' ('+n+')'});
 $('title').textContent=nav[selected];$('count').textContent=live.length+(live.length===1?' entry':' entries');
 $('context').textContent=descriptions[nav[selected]]||'';$('context').hidden=!$('context').textContent||filtering||!live.length;
 $('reset').hidden=!filtering;$('export').disabled=!live.length;
 $('empty').hidden=!!live.length;
 const noShelf=selected===2&&!saved.size;
 const invalidRange=!$('rangeError').hidden;
 $('empty').querySelector('h2').textContent=invalidRange?'Check your dates':noShelf?'Your shelf is empty':'No matches';
 $('empty').querySelector('p').textContent=invalidRange?'The end date must be on or after the start date.':noShelf?'Use a bookmark beside any title to save it here.':'Try a different search or clear the filters.';
}
function refresh(){render();const t=document.querySelector('.toolbar');if(t.getBoundingClientRect().top<=0)t.scrollIntoView({block:'start'})}
$('mobileCat').onchange=e=>choose(Number(e.target.value));
$('q').oninput=refresh;['pdf','kind','topic'].forEach(id=>$(id).onchange=refresh);
$('reset').onclick=()=>{reset();window.scrollTo(0,0)};$('clear').onclick=()=>{sort.value='';choose(0)};$('back').onclick=()=>window.scrollTo(0,0);
function toggleNotes(){
 const show=$('guide').hidden;$('guide').hidden=!show;
 for(const id of ['notes','mobileHelp']){$(id).setAttribute('aria-expanded',String(show));$(id).setAttribute('aria-controls','guide')}
 $('notes').lastElementChild.textContent=show?'−':'+'; window.scrollTo(0,0)
}
$('notes').onclick=toggleNotes;$('mobileHelp').onclick=toggleNotes;
$('export').onclick=()=>{
 const grid=[['Publisher','Title','Date posted','Category','Type','Topics','What it covers','Source','URL','Additional link','Additional URL','Shortlist','Bookmarked'],...live.map(d=>[d.p,d.t,d.published||'',d.g,d.y,d.topics,d.desc,d.primary,d.url,d.more,d.other,d.star?'Yes':'No',saved.has(d.url)?'Yes':'No'])];
 const file=grid.map(row=>row.map(v=>'"'+v.replace(/"/g,'""')+'"').join(',')).join('\r\n');
 const url=URL.createObjectURL(new Blob(['\ufeff',file],{type:'text/csv;charset=utf-8;'}));
 const a=document.createElement('a');a.href=url;a.download='Outlooks-'+year+'-'+nav[selected].replace(/[^a-z0-9]+/gi,'-')+'.csv';document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),2000)
};
$('share').onclick=async()=>{
 const url=location.href;
 const box=$('notice');
 try{
  await navigator.clipboard.writeText(url);
  box.textContent='Link copied. Anyone with the link can open this selection.';
 }catch{
  const field=document.createElement('input');
  field.value=url;
  field.readOnly=true;
  field.setAttribute('aria-label','Link to this selection');
  box.replaceChildren('Copy this link to share your selection.',field);
 }
 box.hidden=false;
 box.querySelector('input')?.select();
};
$('mobileCat').value=String(selected);
for(const id of ['q','topic','kind','period','sort']){
 $(id).value=query.get(id)||'';
 if(!$(id).value)$(id).value='';
}
if(period.value==='custom'){
 fromDate.value=query.get('from')||'';
 toDate.value=query.get('to')||'';
}
$('pdf').checked=query.get('pdf')==='1';
render();
}
loadEdition().catch(error=>{
 console.error(error);
 $('edition').textContent='The catalogue could not load. Reload the page or download the Excel directory.';
 $('sheet').href='downloads/Outlooks-'+year+'.xlsx';
 $('sheet').hidden=false;
 $('export').disabled=true;
 $('share').hidden=true;
});

