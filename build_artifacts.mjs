import fs from "node:fs/promises";
import { pathToFileURL } from "node:url";

const {Workbook,SpreadsheetFile,Presentation,PresentationFile}=await import(
  process.env.FINORA_ARTIFACT_ENTRY ? pathToFileURL(process.env.FINORA_ARTIFACT_ENTRY).href : "@oai/artifact-tool"
);
const data=JSON.parse(await fs.readFile("outputs/evidence.json","utf8"));
const {actual:a,opening:o}=data;
const money="#,##0.00;[Red](#,##0.00);0.00";
const green="#174638", ivory="#F7F7EF", mint="#DDE9D4";
const wb=Workbook.create();
const sheet=name=>wb.worksheets.add(name);
const cover=sheet("Cover"),summary=sheet("Executive Summary"),cases=sheet("Scenario Comparison"),ass=sheet("Assumptions"),build=sheet("Scenario Build"),src=sheet("Actuals"),checks=sheet("Checks");
function block(s,row,col,rows){s.getRangeByIndexes(row-1,col-1,rows.length,rows[0].length).values=rows}
function formula(s,cell,value){s.getRange(cell).formulas=[[value]]}
function header(s,range){s.getRange(range).format={fill:green,font:{color:"#FFFFFF",bold:true}}}
function setup(s,title,sub){
 block(s,1,1,[[title],[sub]]);
 s.getRange("A1:F1").format={fill:green,font:{size:19,bold:true,color:"#FFFFFF"}};
 s.getRange("A:A").format.columnWidth=35;
 s.getRange("B:F").format.columnWidth=18;
}
setup(cover,"Finora","Alder Trading Group · FY2025 management planning model");
setup(summary,"Executive summary","Group · FY2025 actual and original budget · USD");
setup(cases,"Scenario comparison","Fixed published presets · modeled test results · USD");
setup(ass,"Scenario assumptions","Edit blue cells. Changes flow to Scenario Build.");
setup(build,"Custom scenario","FY2025 comparable-period model · USD");
setup(src,"Actual financial inputs","Group ledger extract · USD · Dec 2024 opening balances where indicated");
setup(checks,"Reconciliation checks","Expected differences are zero · USD");
const keys=["Revenue","COGS","Payroll","Distribution","Depreciation","Interest","Tax"];
const bKeys=["budget","cost_budget","pay_budget","freight_budget"];
block(src,4,1,[["Measure","FY2025 actual","Original budget"],...keys.map((k,i)=>[k,a.pnl[k]/100,i<4?data.segments.reduce((s,r)=>s+r[bKeys[i]],0)/100:null]),
 ...[["Receivables",a.wc.Receivables],["Inventory",a.wc.Inventory],["Payables",a.wc.Payables],["Days",a.days*100],["Cash opening",a.cf["Opening cash"]],["Operating cash flow",a.cf.Operating],["Investing cash flow",a.cf.Investing],["Financing cash flow",a.cf.Financing],["Cash closing",a.cf["Closing cash"]],["Total assets",a.bs["Total assets"]],["Liabilities and equity",a.bs["Liabilities and equity"]]].map(([k,v])=>[k,v/100,null])]);
header(src,"A4:C4");
block(summary,4,1,[["Measure","Actual","Budget","Actual less budget"],...["Revenue","COGS","Gross profit","Payroll","Distribution","EBITDA","Operating profit","Net income","Closing cash","Working capital"].map(k=>[k,null,null,null])]);header(summary,"A4:D4");
["=Actuals!B5","=Actuals!B6","=B5-B6","=Actuals!B7","=Actuals!B8","=B7-B8-B9","=B10-Actuals!B9","=B11-Actuals!B10-Actuals!B11","=Actuals!B20","=Actuals!B12+Actuals!B13-Actuals!B14"].forEach((x,i)=>formula(summary,"B"+(i+5),x));
["=Actuals!C5","=Actuals!C6","=C5-C6","=Actuals!C7","=Actuals!C8","=C7-C8-C9"].forEach((x,i)=>{formula(summary,"C"+(i+5),x);formula(summary,"D"+(i+5),"=B"+(i+5)+"-C"+(i+5))});
block(ass,4,1,[["Driver","Input"],["Volume %",0],["Price %",0],["Supplier cost %",0],["Payroll %",0],["Receivable days Δ",0],["Payable days Δ",0],["Inventory days Δ",0],["Extra capex USD",0]]);header(ass,"A4:B4");
ass.getRange("B5:B12").format={fill:"#E1EDF5",font:{color:"#17487A"}};
const model=[["Revenue","=ROUND(Actuals!B5*(1+Assumptions!B5/100)*(1+Assumptions!B6/100),2)"],
 ["COGS","=ROUND(Actuals!B6*(1+Assumptions!B5/100)*(1+Assumptions!B7/100),2)"],
 ["Payroll","=ROUND(Actuals!B7*(1+Assumptions!B8/100),2)"],
 ["Distribution","=ROUND(Actuals!B8*(1+Assumptions!B5/100),2)"],
 ["Gross profit","=B5-B6"],["EBITDA","=B9-B7-B8"],["Operating profit","=B10-Actuals!B9"],
 ["Net income","=B11-Actuals!B10-MAX(0,Actuals!B11+ROUND((B11-'Executive Summary'!B11)/4,2))"],
 ["Receivables","=MAX(0,ROUND(Actuals!B12*B5/Actuals!B5,2)+ROUND(Assumptions!B9*B5/Actuals!B15,2))"],
 ["Inventory","=MAX(0,ROUND(Actuals!B13*B6/Actuals!B6,2)+ROUND(Assumptions!B11*B6/Actuals!B15,2))"],
 ["Payables","=MAX(0,ROUND(Actuals!B14*B6/Actuals!B6,2)+ROUND(Assumptions!B10*B6/Actuals!B15,2))"],
 ["Working capital","=B13+B14-B15"],["Cash impact","=B12-'Executive Summary'!B12-(B16-'Executive Summary'!B14)-Assumptions!B12"]];
block(build,4,1,[["Measure","Custom"],...model.map(([k])=>[k,null])]);header(build,"A4:B4");
model.forEach(([,f],i)=>formula(build,"B"+(i+5),f));
const caseKeys=["Revenue","Gross profit","Operating profit","Net income","Working capital","Cash impact vs reference"];
block(cases,4,1,[["Scenario",...caseKeys],...Object.entries(data.cases).map(([n,r])=>[n,...caseKeys.map(k=>r[k]/100)])]);header(cases,"A4:G4");
cases.getRange("A:G").format.columnWidth=22;
const chart=cases.charts.add("bar",cases.getRange("A4:B8"));chart.title="Revenue by modeled scenario · USD";chart.hasLegend=false;chart.setPosition("A11","G25");
block(checks,4,1,[["Control","Difference"],["Assets less liabilities and equity",null],["Cash roll-forward",null],["Published baseline income",null]]);header(checks,"A4:B4");
formula(checks,"B5","=Actuals!B21-Actuals!B22");
formula(checks,"B6","=Actuals!B16+Actuals!B17+Actuals!B18+Actuals!B19-Actuals!B20");
formula(checks,"B7","='Executive Summary'!B12-'Scenario Comparison'!E5");
for(const s of [summary,cases,build,src,checks])s.getRange("B5:G23").format.numberFormat=money;
wb.recalculate();
const xlsx=await SpreadsheetFile.exportXlsx(wb);
await xlsx.save("outputs/Finora Financial Model.xlsx");

const deck=Presentation.create({slideSize:{width:1280,height:720}});
const dollars=n=>"$"+(n/100000000).toFixed(2)+"m";
const rev=a.pnl.Revenue,op=a.pnl["Operating profit"];
const budget=data.segments.reduce((s,r)=>s+r.budget,0);
const segments=Object.fromEntries(["Homeware","Outdoor","Essentials"].map(k=>[k,data.segments.filter(s=>s.product===k).reduce((n,s)=>n+s.revenue-s.cogs,0)]));
const lines=[
 ["Finora","Enterprise financial planning & performance management",["Alder Trading Group","Steering committee briefing · fictional consulting case","Harshad Agrawal"],null],
 ["Approve a controlled planning pilot","The case for a two-entity pilot starts with traceable results.",[dollars(rev)+" FY2025 consolidated revenue",dollars(op)+" operating profit","Pilot priorities: ownership, approval, exception resolution."],null],
 ["Spreadsheet fragmentation delays decisions","Current state hypothesis for the fictional organization.",["Finance distributes separate worksheets.","Owners revise inputs while controllers reconcile version differences.","Executives receive findings after manual consolidation."],null],
 ["One ledger supports three statements","Finance can trace each reported balance and cash movement.",["Balance sheet and cash reconciliation pass for every entity-month.","The operating model uses USD and a calendar year.","Cash tagging separates operating, investing and financing flows."],null],
 ["Revenue and earnings tell different stories","FY2025 monthly revenue and operating profit · USD millions",[],["line",data.months.slice(-12).map(x=>x.slice(5)),[["Revenue",data.monthly.slice(-12).map(x=>x.Revenue)],["Operating profit",data.monthly.slice(-12).map(x=>x["Operating profit"])]]]],
 ["Separate price and volume before assigning action","Revenue bridge · FY2025 · USD",["Actual "+dollars(rev)+" and original budget "+dollars(budget),"Price impact "+dollars(data.segments.reduce((s,r)=>s+r.price_effect,0)),"Volume impact "+dollars(data.segments.reduce((s,r)=>s+r.volume_effect,0))],null],
 ["Category gross profit guides commercial review","FY2025 contribution before operating costs · USD millions",[],["bar",Object.keys(segments),[["Gross profit",Object.values(segments)]]]],
 ["Use a seasonal forecast with measured error","Rolling origins use only data available at each origin.",[data.forecast.model+" selected for group revenue",data.forecast.origins+" one-month test origins","Seasonal-naive WAPE "+(data.forecast.wape["Seasonal naive"]/100).toFixed(2)+"%"],null],
 ["The downside case tests margin resilience","Operating profit by modeled scenario · USD millions",[],["bar",Object.keys(data.cases),[["Operating profit",Object.values(data.cases).map(x=>x["Operating profit"])]]]],
 ["Collections affect cash independently of profit","Model customer terms alongside purchasing and inventory.",[a.wc.DSO+" days sales outstanding",a.wc["Cash conversion cycle"]+" days cash conversion cycle",dollars(a.wc["Net operating working capital"])+" closing net operating working capital"],null],
 ["Eliminate the internal advance at group level","The two entities retain their own statutory-style management views.",["Americas holds the intercompany receivable.","Europe holds the matching payable.","Group offsets both balances and reclassifies the internal cash flow."],null],
 ["Budget owners prepare and controllers approve","The pilot workflow assigns accountability at each decision.",["Owner creates draft and validates assumptions.","Controller reviews, rejects with comment or approves.","Revisions receive a new version and audit event."],null],
 ["A small architecture keeps checks reproducible","A ledger-backed model connects browser, workbook and BI outputs.",["SQLite stores synthetic postings, planning versions and workflow records.","Python implements integer-cent calculations and reconciliations.","The browser is the system of record for demo workflow actions."],null],
 ["Pilot success depends on measurable adoption","Collect baseline cycle-time and rework measures before implementation.",["Time from draft submission to approval.","Share of material variances with owner and next action.","Share of monthly reports reconciled before distribution."],null],
 ["Stage rollout around the close calendar","Proposed sequence · four to six weeks after access and sponsorship.",["1   Map accounts, entities and accountable owners.","2   Reconcile a parallel run and perform role-based UAT.","3   Pilot with two teams, then review adoption and controls."],null],
 ["Agree the owners and pilot exit criteria","Decisions requested from the fictional steering committee.",["Name a CFO sponsor and controller control owner.","Approve a parallel close and a time-boxed planning pilot.","Require reconciliation, authorization and acceptance sign-off before scale."],null],
];
function shape(slide,name,value,box,style){
 const s=slide.shapes.add({name,geometry:"textbox",position:box,fill:"none",line:{style:"solid",fill:"none",width:0}});
 s.text=value;
 s.text.style={typeface:"Aptos",...style};
}
for(const [i,[title,sub,points,graph]] of lines.entries()){
 const s=deck.slides.add();s.background.fill=i?ivory:green;
 const ink=i?green:"#FFFFFF";
 shape(s,"Brand","FINORA   /   "+(i?"STEERING COMMITTEE":"CONSULTING CASE STUDY"),{left:64,top:46,width:1100,height:35},{fontSize:17,bold:true,color:i?"#467762":mint});
 shape(s,"Title",title,{left:64,top:i?100:174,width:1150,height:100},{fontSize:i?47:90,bold:true,color:ink});
 shape(s,"Subtitle",sub,{left:66,top:i?184:295,width:1120,height:56},{fontSize:25,color:i?"#496358":mint});
 points.forEach((p,j)=>{
  shape(s,"Finding "+(j+1),p,{left:75,top:(i?285:391)+j*68,width:1115,height:60},{fontSize:i?29:25,color:ink});
 });
 if(graph){
 const [type,categories,series]=graph;
 s.charts.add(type,{position:{left:73,top:251,width:1120,height:365},categories,series:series.map(([name,values],j)=>({name,values:values.map(v=>v/100000000),fill:[green,"#AC6948"][j]})),hasLegend:series.length>1});
 }
 shape(s,"Footer","Alder Trading Group · Fictional management data                                "+String(i+1).padStart(2,"0"),{left:66,top:668,width:1150,height:29},{fontSize:14,color:i?"#496358":mint});
}
await fs.mkdir("build/slides",{recursive:true});
for(const [i,s] of deck.slides.items.entries()){
 const png=await deck.export({slide:s,format:"png",scale:0.5});
 await fs.writeFile("build/slides/"+String(i+1).padStart(2,"0")+".png",new Uint8Array(await png.arrayBuffer()));
}
const pptx=await PresentationFile.exportPptx(deck);
await pptx.save("outputs/Finora Steering Committee.pptx");
