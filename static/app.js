"use strict";
const $=id=>document.getElementById(id);
const esc=x=>String(x??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const usd=c=>c==null?"—":new Intl.NumberFormat("en-US",{style:"currency",currency:"USD",maximumFractionDigits:0}).format(c/100);
const compact=c=>c==null?"—":new Intl.NumberFormat("en-US",{style:"currency",currency:"USD",notation:"compact",maximumFractionDigits:2}).format(c/100);
const rate=(a,b)=>b?(100*a/b).toFixed(1)+"%":"—";
const sum=(a,k)=>a.reduce((s,r)=>s+r[k],0);
const options=(xs,selected)=>xs.map(x=>'<option '+(x===selected?'selected':'')+'>'+esc(x)+'</option>').join("");
const button=(label,fn,i="")=>'<button class="action" data-act="'+fn+'" data-id="'+esc(i)+'">'+esc(label)+'</button>';
const panel=(title,subtitle,html)=>'<article class="panel"><h2>'+esc(title)+'</h2><p>'+esc(subtitle)+'</p>'+html+'</article>';
const table=(headers,rows)=>'<div class="scroll"><table><thead><tr>'+headers.map(h=>'<th>'+esc(h)+'</th>').join("")+'</tr></thead><tbody>'+rows.map(row=>'<tr>'+row.map(x=>'<td>'+x+'</td>').join("")+'</tr>').join("")+'</tbody></table></div>';
const groupNames={"Management":["Executive overview","Financial statements","Profitability","Working capital"],"Planning":["Budget workbench","Variance review","Rolling forecast","Scenario studio"],"Control":["Consolidation","Journal explorer","Audit history"]};
let me={},page="Executive overview",data={},ticket=0,offset=0,acc="",product="",channel="",cases=[],plans=[],edit=null,caseResult=null;
const params=()=>new URLSearchParams({entity:$("entity").value,start:$("start").value,end:$("end").value});
async function api(path,body){
 const r=await fetch(path,body===undefined?{}:{method:"POST",headers:{"Content-Type":"application/json","X-Finora-Token":me.csrf||""},body:JSON.stringify(body)});
 const result=await r.json();if(!r.ok)throw Error(result.error||r.statusText);return result;
}
function err(e){$("status").textContent=e.message}
function metrics(rows){return '<div class="metrics">'+rows.map(([l,v,n])=>'<div class="metric"><label>'+esc(l)+'</label><strong>'+esc(v)+'</strong><span>'+esc(n)+'</span></div>').join("")+'</div>'}
function trend(rows){
 const width=680, base=210, step=606/rows.length;
 const ceiling=Math.ceil(Math.max(...rows.flatMap(r=>[r.Revenue,r.budget]))/10000000)*10000000;
 const y=v=>base-v/ceiling*184;
 const x=i=>65+step*(i+.5);
 let svg="";
 for(let i=0;i<=4;i++){
  const v=ceiling*i/4;
  svg+='<path d="M60 '+y(v)+' H675" stroke="#dde6e1" stroke-dasharray="3 3"/><text x="51" y="'+(y(v)+4)+'" text-anchor="end">'+compact(v)+'</text>';
 }
 const points=rows.map((r,i)=>x(i)+","+y(r.budget)).join(" ");
 rows.forEach((r,i)=>{
  const w=Math.min(38,step*.58);
  const date=new Date(r.period+"-01T12:00:00Z").toLocaleString("en-US",{month:"short",year:rows.length>12?"2-digit":undefined,timeZone:"UTC"});
  svg+='<rect x="'+(x(i)-w/2)+'" y="'+y(r.Revenue)+'" width="'+w+'" height="'+(base-y(r.Revenue))+'" rx="3" fill="#227b68"/>';
  if(i%Math.ceil(rows.length/12)===0)svg+='<text x="'+x(i)+'" y="232" text-anchor="middle">'+date+'</text>';
 });
 svg+='<polyline points="'+points+'" fill="none" stroke="#bf7335" stroke-width="2.5"/>';
 rows.forEach((r,i)=>{
  svg+='<circle cx="'+x(i)+'" cy="'+y(r.budget)+'" r="4" stroke="#bf7335" stroke-width="2" fill="white"/>';
  svg+='<rect class="month-hit" data-act="month" data-id="'+r.period+'" x="'+(x(i)-step/2)+'" y="10" height="209" width="'+step+'"><title>'+r.period+' · Revenue '+usd(r.Revenue)+' · Budget '+usd(r.budget)+' · Inspect variance</title></rect>';
 });
 return '<div class="legend"><b>▰ Actual revenue</b>　<em>─●─ Original budget</em></div><svg class="chart" role="img" aria-label="Monthly sales and budget" viewBox="0 0 680 245">'+svg+'</svg>';
}
function ranked(){
 const groups={};
 for(const s of data.segments)groups[s.product]=(groups[s.product]||0)+s.revenue-s.cogs;
 const list=Object.entries(groups).sort((a,b)=>b[1]-a[1]);
 const total=data.pnl["Gross profit"];
 const colors=["#18735e","#76aa91","#d69c5f"];
 let end=0;
 const bands=list.map(([,v],i)=>{
  const start=end;
  end+=100*v/total;
  return colors[i]+" "+start+"% "+end+"%";
 });
 return '<div class="mix" style="background:conic-gradient('+bands.join(",")+')"><div>'+compact(total)+'<small>Gross profit</small></div></div>'+list.map(([k,v],i)=>'<div class="row allocation"><span><i style="background:'+colors[i]+'"></i>'+esc(k)+'</span><strong>'+compact(v)+'</strong><span>'+rate(v,total)+'</span></div>').join("");
}
function performance(){
 const rows=data.segments.map((s,i)=>({...s,i,gap:s.revenue-s.budget}));
 rows.sort((a,b)=>a.gap-b.gap);
 return table(["Product","Channel","Entity","Revenue","Budget","Sales gap","Gross margin","Journal"],rows.map(s=>[s.product,s.channel,s.entity,usd(s.revenue),usd(s.budget),'<strong class="'+(s.gap<0?"bad":"good")+'">'+(s.gap>0?"+":"")+usd(s.gap)+'</strong>',rate(s.revenue-s.cogs,s.revenue),button("Inspect","drill",s.i)]))
}
function overview(){
 const p=data.pnl,b=sum(data.segments,"budget");
 const gap=p.Revenue-b;
 const stats=metrics([["Revenue",compact(p.Revenue),(gap>0?"+":"")+rate(gap,b)+" vs budget"],["Gross margin",rate(p["Gross profit"],p.Revenue),compact(p["Gross profit"])+" gross profit"],["Operating profit",compact(p["Operating profit"]),rate(p["Operating profit"],p.Revenue)+" operating margin"],["Closing cash",compact(data.bs.Cash),compact(data.cf.Operating)+" operating cash flow"]]);
 const review='<div class="bridge"><strong>Revenue bridge</strong><span>Price <b>'+usd(sum(data.segments,"price_effect"))+'</b></span><span>Volume <b>'+usd(sum(data.segments,"volume_effect"))+'</b></span><span>Net variance <b>'+usd(gap)+'</b></span>'+button("Review drivers →","variance")+'</div>';
 return stats+'<div class="grid">'+panel("Trading performance","Select a month to review its variance.",trend(data.monthly))+panel("Gross profit by category","Contribution within the selected scope",ranked())+'</div>'+review+panel("Operating segments","Largest sales shortfalls first. Inspect a segment to trace journal lines.",performance());
}
const values=(obj,days=false)=>table(["Measure",days?"Value":"USD"],Object.entries(obj).map(([k,v])=>[esc(k),days&&["DSO","DIO","DPO","Cash conversion cycle"].includes(k)?v+" days":usd(v)]));
const planFields={units:"Sales units",price:"Unit price · cents",cost:"Unit cost · cents",staff:"Headcount",salary:"Monthly pay · cents",capex:"Capital spend · cents"};
const caseFields={volume:"Volume change %",price:"Price change %",supplier:"Unit cost change %",payroll:"Payroll change %",dso:"Collection days Δ",dpo:"Payment days Δ",dio:"Inventory days Δ",capex:"Extra capex · cents"};
function inputs(fields,vals,readonly=false){return Object.entries(fields).map(([k,l])=>'<label>'+esc(l)+'<input type="number" step="1" '+(readonly?'readonly ':'')+'id="f_'+k+'" value="'+esc(vals[k]??0)+'"></label>').join("")}
function numbers(fields){return Object.fromEntries(Object.keys(fields).map(k=>[k,$("f_"+k).value===""?null:Number($("f_"+k).value)]))}
function budget(){
 const own=me.role==="Budget owner",selected=edit&&plans.find(p=>p.id===edit);
 let html=panel("Budget register","Monthly entity submissions · versioned independently of the original operating budget.",table(["Entity / period","Version","State","Revenue","Payroll","Capex","Review"],plans.map(p=>[esc(p.entity)+" · "+p.period,p.version,p.state,usd(p.units*p.price),usd(p.staff*p.salary),usd(p.capex),button("Open","edit",p.id)]))+(plans.length?"":"<p>No submissions in this scope.</p>"));
 if(own||selected){
 const p=selected||{units:5000,price:4200,cost:2400,staff:16,salary:270000,capex:460000,period:"2026-01"};
 const action=own&&(!selected||p.state==="Draft")?(selected?button("Save draft","plan","Save")+button("Submit for review","plan","Submit"):button("Create draft","plan","Create")):
 me.role==="Controller"&&p.state==="Submitted"?'<label>Controller comment<input id="comment" maxlength="300"></label>'+button("Approve","plan","Approve")+button("Reject","plan","Reject"):"";
 html+=panel(selected?"Version "+p.version+" · "+p.state:"New budget submission","Single blended selling price and cost per unit. Each draft has a named owner.",'<label>Plan month<input type="month" id="planmonth" value="'+p.period+'" '+(selected?'disabled':'')+'></label><div class="casegrid compact">'+inputs(planFields,p,!own||selected&&p.state!=="Draft")+'</div><p id="preview"></p><div class="controls">'+action+(own&&selected?button("Start another version","new"):"")+'</div><p>'+esc(p.comment||"")+'</p>');
 }
 return html
}
function preview(){if(!$("f_units"))return;const p=numbers(planFields);$("preview").textContent="Revenue "+usd(p.units*p.price)+"  ·  Gross profit "+usd(p.units*(p.price-p.cost))+"  ·  Payroll "+usd(p.staff*p.salary)}
function studios(){
 return panel("Model assumptions","Changes apply to the selected reporting window. Positive collection days delay cash receipts.",'<div class="controls"><label>Starting case<select id="preset">'+options(Object.keys(me.presets))+'</select></label></div><div class="casegrid">'+inputs(caseFields,me.presets.Baseline)+'</div><div class="controls"><button data-act="model">Calculate impact</button>'+(!["Executive","Auditor"].includes(me.role)?'<label>Scenario name<input id="casename" maxlength="80"></label>'+button("Save as new case","savecase"):"")+'</div>')+'<div id="caseout"></div>'+panel("Saved scenarios","Load a saved set of drivers to review or duplicate it.",table(["Case","Reference period","Author","Assumptions"],cases.map((r,i)=>[esc(r.name),r.start+" – "+r.end,esc(r.owner),button("Load","loadcase",i)])))
}
async function caseout(save=false){
 let b=numbers(caseFields);if(save)b.name=$("casename").value;
 const scopeKey=params().toString(),r=await api("/api/"+(save?"cases":"scenario")+"?"+scopeKey,b);
 if(page!=="Scenario studio"||scopeKey!==params().toString())return;
 const base=await api("/api/scenario?"+scopeKey,me.presets.Baseline);
 $("caseout").innerHTML=panel("Modeled outcomes","Comparison with the same period under baseline assumptions.",table(["Measure","Baseline","Scenario","Change"],Object.entries(r).map(([k,v])=>[esc(k),usd(base[k]),usd(v),usd(v==null||base[k]==null?null:v-base[k])])));
 if(save){await render();$("status").textContent="Scenario saved."}
}
async function render(){
 const id=++ticket;let html="";$("title").textContent=page;$("crumb").textContent=page;$("section").textContent=Object.keys(groupNames).find(k=>groupNames[k].includes(page))+" reporting";
 document.querySelectorAll("nav button").forEach(b=>b.classList.toggle("active",b.textContent===page));
 $("status").textContent="Loading…";$("content").innerHTML="";
 try{
 const q=params().toString(),r=await api("/api/report?"+q);if(id!==ticket)return;data=r;
 switch(page){
 case "Executive overview":html=overview();break;
 case "Financial statements":html=panel("Income statement","Flows for the selected period.",values(r.pnl))+'<div class="grid">'+panel("Balance sheet","Closing position · accumulated earnings through period end.",values(r.bs))+panel("Cash flow","Direct cash movements by activity.",values(r.cf))+'</div>';break;
 case "Profitability":html=panel("Gross profit by category","Direct product cost is traceable to inventory issues.",ranked())+panel("Segment profitability","Entity, channel and category contribution.",performance());break;
 case "Working capital":html=panel("Cash conversion","Average opening and closing balances. DPO uses cost of sales as a purchases proxy.",values(r.wc,true));break;
 case "Consolidation":{
 const group=$("entity").value==="Group";const entities=group?me.entities.filter(e=>e!=="Group"):[$("entity").value];
 const parts=await Promise.all(entities.map(e=>{const p=params();p.set("entity",e);return api("/api/report?"+p)}));
 html=panel("Consolidation bridge","USD management consolidation · wholly owned operations · IC-01 treasury advance.",table(["Measure",...entities,"Eliminations","Reported"],["Total assets","Intercompany receivable","Intercompany payable","Liabilities and equity","Cash"].map(k=>[k,...parts.map(s=>usd(s.bs[k])),usd(r.bs[k]-parts.reduce((t,s)=>t+s.bs[k],0)),usd(r.bs[k])])))+panel("Reconciliation","Signed differences should equal zero.",values({"Balance sheet difference":r.bs["Total assets"]-r.bs["Liabilities and equity"],"Cash flow difference":r.cf["Opening cash"]+r.cf.Operating+r.cf.Investing+r.cf.Financing-r.bs.Cash}));break;}
 case "Variance review":{
 const [exceptions,approved]=await Promise.all([api("/api/exceptions?"+q),api("/api/approved-variance?"+q)]);
 const measures=[["Revenue",r.pnl.Revenue,sum(r.segments,"budget"),1],["Cost of sales",r.pnl.COGS,sum(r.segments,"cost_budget"),-1],["Payroll",r.pnl.Payroll,sum(r.segments,"pay_budget"),-1],["Distribution",r.pnl.Distribution,sum(r.segments,"freight_budget"),-1]];
 html=panel("Actual versus original budget","Expense overruns reduce profit. Positive profit impact is favorable.",table(["Measure","Actual","Budget","Difference","Variance %","Profit impact"],measures.map(([k,a,b,s])=>[k,usd(a),usd(b),usd(a-b),rate(a-b,b),'<span class="'+((a-b)*s>=0?"good":"bad")+'">'+usd((a-b)*s)+'</span>'])))+panel("Revenue bridge","Price effect uses actual units. Volume effect uses planned price.",table(["Product","Channel","Entity","Price effect","Volume effect","Revenue gap"],r.segments.map(s=>[s.product,s.channel,s.entity,usd(s.price_effect),usd(s.volume_effect),usd(s.revenue-s.budget)])))+panel("Exception register","Record the observed gap and an investigation owner.",table(["Observation","Owner","State","Action"],exceptions.map(e=>[esc(e.note),esc(e.owner),e.state,e.state==="Open"&&(e.owner===me.user||me.role==="Controller")?button("Close","closeexception",e.id):"—"]))+(["Controller","Budget owner","FP&A analyst"].includes(me.role)?'<div class="controls"><label>Investigation note<input id="note" maxlength="300"></label>'+button("Open follow-up","exception")+'</div>':""));
 html+=panel("Actual versus approved revisions","Latest approved version per entity and month. Positive profit impact is favorable.",approved.length?table(["Entity","Month","Version","Revenue impact","COGS impact","Payroll impact"],approved.map(p=>[esc(p.entity),p.period,p.version,usd(p.revenue-p.revenue_plan),usd(p.cogs_plan-p.cogs),usd(p.payroll_plan-p.payroll)])):"<p>No approved versions cover the selected historical months.</p>");break;}
 case "Budget workbench":plans=await api("/api/plans?"+q);html=budget();break;
 case "Rolling forecast":{
 const f=await api("/api/forecast?"+q);html=panel("Forecast accuracy","One-month rolling origins · weighted absolute percentage error. Lower is better.",table(["Measure","Selected method","Origins","Prior month","Seasonal naive","Seasonal trend"],Object.entries(f).map(([k,v])=>[k,v.model,v.origins,...Object.values(v.wape).map(n=>n==null?"—":(n/100).toFixed(2)+"%")])))+panel("Twelve-month outlook","Independent series forecasts. Model evaluation covers one-step horizons.",table(["Period",...Object.keys(f)],f.Revenue.outlook.map((v,i)=>{let d=new Date($("end").value+"-01T12:00:00Z");d.setUTCMonth(d.getUTCMonth()+i+1);return [d.toISOString().slice(0,7),...Object.values(f).map(s=>usd(s.outlook[i]))]})));break;}
 case "Scenario studio":cases=await api("/api/cases?"+q);html=studios();break;
 case "Audit history":{const a=await api("/api/audit");html=panel("Change history","Latest 500 committed workflow events · UTC.",table(["Event","Time","Actor","Action","Object","Detail"],a.map(r=>[r.id,r.time,r.actor,r.action,esc(r.object),'<details><summary>Inspect</summary><pre>'+esc(JSON.stringify(JSON.parse(r.detail),null,2))+'</pre></details>'])));break;}
 case "Journal explorer":{
 const p=params();if(acc)p.set("account",acc);if(product)p.set("product",product);if(channel)p.set("channel",channel);p.set("offset",offset);
 const rows=await api("/api/ledger?"+p);
 html=panel("Journal lines","Debit and credit shown separately · "+(product?product+" / "+channel:"All segments"),'<div class="controls"><label>Account<select id="account"><option value="">All accounts</option>'+Object.entries(me.accounts).map(([k,v])=>'<option value="'+k+'" '+(k===acc?'selected':'')+'>'+k+' · '+v+'</option>').join("")+'</select></label>'+button("Clear filters","clear")+'</div>'+table(["Reference","Month","Entity","Account","Debit","Credit","Narrative"],rows.slice(0,50).map(r=>[r.ref,r.period,r.entity,r.account,usd(Math.max(0,r.cents)),usd(Math.max(0,-r.cents)),r.memo]))+'<div class="controls">'+(offset?button("Previous","prev"):"")+'<small>Page '+(offset/50+1)+'</small>'+(rows.length>50?button("Next","next"):"")+'</div>');break;}
 }
 if(id!==ticket)return;$("content").innerHTML=html;$("status").textContent="";preview();if(page==="Scenario studio")await caseout()
 }catch(e){if(id===ticket)err(e)}
}
async function init(){
 me=await api("/api/session");$("shell").hidden=false;$("login").hidden=true;$("identity").textContent=me.role;$("entity").innerHTML=options(me.entities);$("start").innerHTML=options(me.periods,"2025-01");$("end").innerHTML=options(me.periods,"2025-12");
 $("nav").innerHTML=Object.entries(groupNames).map(([k,v])=>'<small>'+k+'</small>'+v.filter(n=>n!=="Audit history"||["Controller","Finance administrator","Auditor"].includes(me.role)).map(n=>'<button>'+n+'</button>').join("")).join("");await render()
}
$("nav").onclick=e=>{if(e.target.tagName==="BUTTON"){page=e.target.textContent;edit=null;render()}};
$("signin").onsubmit=async e=>{e.preventDefault();try{await api("/api/login",{user:$("user").value,password:$("password").value});$("password").value="";await init()}catch(x){$("signerror").textContent=x.message}};
$("guest").onclick=async()=>{try{await api("/guest",{});await init()}catch(x){$("signerror").textContent=x.message}};
$("logout").onclick=async()=>{await api("/api/logout",{});location.reload()};
$("export").onclick=()=>{const p=params();if(page==="Journal explorer"){for(const [k,v] of Object.entries({account:acc,product,channel}))if(v)p.set(k,v)}location.href="/api/export?"+p};
for(const key of ["start","end","entity"])$(key).onchange=()=>{offset=0;edit=null;render()};
$("content").onchange=e=>{if(e.target.id==="preset"){Object.entries(me.presets[e.target.value]).forEach(([k,v])=>$("f_"+k).value=v);caseout().catch(err)}if(e.target.id==="account"){acc=e.target.value;offset=0;render()}};
$("content").oninput=()=>{preview();if(page==="Scenario studio"&&$("caseout"))$("caseout").textContent="Calculate to refresh the comparison."};
$("content").onclick=async e=>{
 const act=e.target.dataset.act,i=e.target.dataset.id;if(!act)return;
 try{
 switch(act){
 case "month":$("start").value=i;$("end").value=i;page="Variance review";break;
 case "variance":page="Variance review";break;
 case "drill":{const s=data.segments[i];$("entity").value=s.entity;product=s.product;channel=s.channel;acc="";offset=0;page="Journal explorer";break}
 case "clear":acc=product=channel="";offset=0;break;case "prev":offset-=50;break;case "next":offset+=50;break;
 case "edit":edit=Number(i);break;case "new":edit=null;break;
 case "plan":{const p=plans.find(r=>r.id===edit);const b={...numbers(planFields),entity:$("entity").value,period:$("planmonth").value,action:i,rev:p?.rev??0,comment:$("comment")?.value||""};const res=await api("/api/plans"+(i==="Create"?"":"/"+edit),b);if(res.id)edit=res.id;break}
 case "model":return await caseout();case "savecase":return await caseout(true);
 case "loadcase":{const c=cases[i];$("start").value=c.start;$("end").value=c.end;await render();Object.entries(JSON.parse(c.assumptions)).forEach(([k,v])=>$("f_"+k).value=v);if($("casename"))$("casename").value=c.name+" copy";return await caseout()}
 case "exception":await api("/api/exceptions?"+params(),{note:$("note").value});break;
 case "closeexception":await api("/api/exceptions?"+params(),{id:Number(i)});break;
 }await render()
 }catch(x){err(x)}
};
init().catch(()=>{$("login").hidden=false});
