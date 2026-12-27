"""Deterministic management accounts. Every posting is an integer number of USD cents."""
import calendar
import sqlite3
from collections import defaultdict
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

ENTITIES = ("Alder Americas", "Alder Europe")
PRODUCTS = ("Homeware", "Outdoor", "Essentials")
CHANNELS = ("Stores", "Wholesale")
ACCOUNTS = {
    "1000": "Cash", "1100": "Receivables", "1200": "Inventory", "1300": "Intercompany receivable",
    "1500": "Plant and equipment, net", "2000": "Trade payables", "2100": "Intercompany payable",
    "2200": "Borrowings", "3000": "Contributed capital", "4000": "Revenue", "5000": "Cost of sales",
    "6100": "Payroll", "6200": "Distribution", "6300": "Depreciation", "7100": "Interest", "7200": "Tax",
}
PERIODS = [f"{y}-{m:02}" for y in range(2023, 2026) for m in range(1, 13)]
SEASON = (88, 85, 94, 97, 102, 105, 99, 96, 103, 109, 126, 145)


def rounded(n, d=1):
    return int((Decimal(n) / Decimal(d)).quantize(Decimal(1), rounding=ROUND_HALF_UP))


def pct(a, b):
    return None if not b else rounded(a * 10000, b)  # basis points


def initialize(db):
    db.executescript("""
    CREATE TABLE IF NOT EXISTS ledger(id INTEGER PRIMARY KEY, ref TEXT, period TEXT, entity TEXT,
      product TEXT, channel TEXT, account TEXT, cents INTEGER NOT NULL, activity TEXT, memo TEXT);
    CREATE INDEX IF NOT EXISTS ledger_slice ON ledger(entity,period,account);
    CREATE TABLE IF NOT EXISTS drivers(period TEXT, entity TEXT, product TEXT, channel TEXT,
      units INTEGER, price INTEGER, cost INTEGER, plan_units INTEGER, plan_price INTEGER,
      plan_cost INTEGER, plan_pay INTEGER, plan_freight INTEGER, PRIMARY KEY(period,entity,product,channel));
    CREATE TABLE IF NOT EXISTS plans(id INTEGER PRIMARY KEY,entity TEXT,period TEXT,owner TEXT,
      version INTEGER,units INTEGER,price INTEGER,cost INTEGER,staff INTEGER,salary INTEGER,capex INTEGER,
      state TEXT, comment TEXT, rev INTEGER DEFAULT 0, UNIQUE(entity,period,version));
    CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY, time TEXT DEFAULT CURRENT_TIMESTAMP,
      actor TEXT, action TEXT, object TEXT, detail TEXT);
    CREATE TABLE IF NOT EXISTS cases(id INTEGER PRIMARY KEY, owner TEXT,name TEXT,entity TEXT,
      start TEXT,end TEXT,assumptions TEXT);
    CREATE TABLE IF NOT EXISTS exceptions(id INTEGER PRIMARY KEY,entity TEXT,period TEXT,owner TEXT,
      note TEXT,state TEXT);
    """)
    db.execute("BEGIN IMMEDIATE")
    if db.execute("SELECT COUNT(*) FROM ledger").fetchone()[0]:
        db.commit()
        return
    lines = []
    seq = 0

    def post(period, entity, product, channel, dr, cr, amount, memo, activity="Operating"):
        nonlocal seq
        if amount < 0:
            raise ValueError("Negative journal amount")
        seq += 1
        for account, value in ((dr, amount), (cr, -amount)):
            lines.append((f"JE-{seq:06}", period, entity, product, channel, account, value, activity, memo))

    for ei, entity in enumerate(ENTITIES):
        for acc, offset, value in [("1000","3000",90000000),("1500","3000",40000000),
                                   ("1000","2200",20000000)]:
            post("2022-12", entity, "Corporate", "Treasury", acc, offset, value, "Opening capital","Opening")
        for pi, product in enumerate(PRODUCTS):
            for ci, channel in enumerate(CHANNELS):
                ar = ap = inventory = 0
                for t, period in enumerate(PERIODS):
                    units0 = (600 + 145*pi + 230*ci + 125*ei) * SEASON[t%12] * (100+5*(t//12)) // 10000
                    units = units0 * (96 + (7*t+pi*3+ei+ci)%11) // 100
                    price0 = (4200, 6800, 2500)[pi] - 460*ci
                    cost0 = (2210, 4050, 1390)[pi]
                    price = price0 + 50*(t//12) - 140*(ei and pi==1 and t>=24)
                    cost = cost0 + 75*(t//12) + 180*(pi==1 and t>=24)
                    sales, cogs = units*price, units*cost
                    pay0 = (3+ci)*270000
                    pay = pay0*(100+3*(t//12))//100
                    freight0 = units0*145
                    freight = units*(145+18*ei+12*(t//12))
                    db.execute("INSERT INTO drivers VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                        (period,entity,product,channel,units,price,cost,units0,price0,cost0,pay0,freight0))
                    def book(dr, cr, cents, memo, activity="Operating"):
                        post(period,entity,product,channel,dr,cr,cents,memo,activity)
                    target_ar = sales*(50+20*ci)//100
                    target_inventory = cogs*80//100
                    purchase = cogs + target_inventory - inventory
                    target_ap = purchase*65//100
                    book("1100","4000",sales,"Customer invoices")
                    book("1000","1100",ar+sales-target_ar,"Customer receipts")
                    book("1200","2000",purchase,"Inventory receipts")
                    book("5000","1200",cogs,"Stock issued")
                    book("2000","1000",ap+purchase-target_ap,"Supplier payments")
                    book("6100","1000",pay,"Payroll run")
                    book("6200","1000",freight,"Distribution fees")
                    book("1500","1000",110000,"Equipment purchases","Investing")
                    book("6300","1500",80000,"Depreciation")
                    book("7100","1000",12000,"Interest paid")
                    tax=max(0,sales-cogs-pay-freight-92000)//4
                    book("7200","1000",tax,"Illustrative tax paid")
                    ar,ap,inventory=target_ar,target_ap,target_inventory
    post("2024-03",ENTITIES[0],"Corporate","Treasury","1300","1000",8000000,"IC-01 advance","Investing")
    post("2024-03",ENTITIES[1],"Corporate","Treasury","1000","2100",8000000,"IC-01 receipt","Financing")
    post("2024-03","Eliminations","Corporate","Treasury","2100","1300",8000000,"IC-01 group offset")
    # Remove the internal cash transfer from group cash-flow classifications.
    post("2024-03","Eliminations","Corporate","Treasury","1000","1300",8000000,"IC-01 cash bridge","Investing")
    post("2024-03","Eliminations","Corporate","Treasury","1300","1000",8000000,"IC-01 cash bridge","Financing")
    db.executemany("INSERT INTO ledger(ref,period,entity,product,channel,account,cents,activity,memo) VALUES(?,?,?,?,?,?,?,?,?)",lines)
    db.commit()


def scope(entity):
    if entity=="Group":
        return "", ()
    if entity not in ENTITIES:
        raise ValueError("Unknown reporting entity")
    return " AND entity=?", (entity,)


def report(db,start,end,entity="Group"):
    if start not in PERIODS or end not in PERIODS or start>end:
        raise ValueError("Choose an ordered reporting period")
    clause,args=scope(entity)
    rows=db.execute("""SELECT account,SUM(CASE WHEN period>=? THEN cents ELSE 0 END),SUM(cents)
       FROM ledger WHERE period<=?"""+clause+" GROUP BY account",(start,end,*args))
    flow,bal=defaultdict(int),defaultdict(int)
    for acc,movement,closing in rows:
        flow[acc],bal[acc]=movement,closing
    r=-flow["4000"]; c=flow["5000"]; gp=r-c
    op=gp-flow["6100"]-flow["6200"]-flow["6300"]; pbt=op-flow["7100"]
    pnl=dict(Revenue=r,COGS=c,**{"Gross profit":gp,"Payroll":flow["6100"],"Distribution":flow["6200"],
        "EBITDA":op+flow["6300"],"Depreciation":flow["6300"],"Operating profit":op,"Interest":flow["7100"],
        "Pretax profit":pbt,"Tax":flow["7200"],"Net income":pbt-flow["7200"]})
    bs={ACCOUNTS[a]:bal[a]*(1 if a[0]=="1" else -1) for a in ACCOUNTS if a[0] in "123"}
    bs["Retained earnings"]=-sum(bal[a] for a in ACCOUNTS if a[0] in "4567")
    bs["Total assets"]=sum(bal[a] for a in ACCOUNTS if a.startswith("1"))
    bs["Liabilities and equity"]=bs["Retained earnings"]-sum(bal[a] for a in ACCOUNTS if a[0] in "23")
    activities=dict(db.execute("""SELECT activity,SUM(cents) FROM ledger WHERE account='1000'
        AND period BETWEEN ? AND ?"""+clause+" GROUP BY activity",(start,end,*args)))
    cf={"Opening cash":bal["1000"]-flow["1000"],**{k:activities.get(k,0) for k in ("Operating","Investing","Financing")},"Closing cash":bal["1000"]}
    days=(date.fromisoformat(end+f"-{calendar.monthrange(int(end[:4]),int(end[5:]))[1]}")-date.fromisoformat(start+"-01")).days+1
    wc={"Receivables":bal["1100"],"Inventory":bal["1200"],"Payables":-bal["2000"],"Net operating working capital":bal["1100"]+bal["1200"]+bal["2000"]}
    for label,acc,den in [("DSO","1100",r),("DIO","1200",c),("DPO","2000",c)]:
        wc[label]=rounded((2*bal[acc]-flow[acc])*days*(1 if acc!="2000" else -1),2*den) if den else None
    wc["Cash conversion cycle"]=wc["DSO"]+wc["DIO"]-wc["DPO"] if all(wc[k] is not None for k in ("DSO","DIO","DPO")) else None
    return dict(pnl=pnl,bs=bs,cf=cf,wc=wc,days=days)


def segments(db,start,end,entity):
    clause,args=scope(entity)
    records=db.execute("""SELECT product,channel,entity,SUM(units*price),SUM(units*cost),
       SUM(plan_units*plan_price),SUM(plan_units*plan_cost),SUM(units*(price-plan_price)),
       SUM((units-plan_units)*plan_price),SUM(plan_pay),SUM(plan_freight)
       FROM drivers WHERE period BETWEEN ? AND ?"""+clause+" GROUP BY product,channel,entity ORDER BY 1,2,3",(start,end,*args))
    return [dict(zip(("product","channel","entity","revenue","cogs","budget","cost_budget","price_effect","volume_effect","pay_budget","freight_budget"),row)) for row in records]


def scenario(actual,volume=0,price=0,supplier=0,payroll=0,dso=0,dpo=0,dio=0,capex=0):
    p=actual["pnl"]; w=actual["wc"]; days=actual["days"]
    sales=rounded(p["Revenue"]*(100+volume)*(100+price),10000)
    cost=rounded(p["COGS"]*(100+volume)*(100+supplier),10000)
    freight=rounded(p["Distribution"]*(100+volume),100)
    salaries=rounded(p["Payroll"]*(100+payroll),100)
    op=sales-cost-freight-salaries-p["Depreciation"]
    pretax=op-p["Interest"]
    tax=max(0,p["Tax"]+rounded((pretax-p["Pretax profit"]),4))
    net=pretax-tax
    def target(base, new, old, delta):
        return max(0,rounded(base*new,old)+rounded(delta*new,days)) if old else 0
    nwc=target(w["Receivables"],sales,p["Revenue"],dso)+target(w["Inventory"],cost,p["COGS"],dio)-target(w["Payables"],cost,p["COGS"],dpo)
    return {"Revenue":sales,"Gross profit":sales-cost,"EBITDA":op+p["Depreciation"],"Operating profit":op,"Net income":net,
        "Working capital":nwc,"Cash impact vs reference":net-p["Net income"]-(nwc-w["Net operating working capital"])-capex,
        "Break-even revenue":rounded((salaries+p["Depreciation"])*sales,sales-cost-freight) if sales>cost+freight else None}


def forecast(history):
    """Rolling one-month-origin evaluation. Forward path uses last year's seasonal shape."""
    errors={"Prior month":0,"Seasonal naive":0,"Seasonal trend":0}
    def estimate(h):
        growth=rounded(sum(h[-3:])*10000,sum(h[-15:-12])) if sum(h[-15:-12]) else 10000
        return {"Prior month":h[-1],"Seasonal naive":h[-12],"Seasonal trend":rounded(h[-12]*growth,10000)}
    for i in range(24,len(history)):
        for name,val in estimate(history[:i]).items():
            errors[name]+=abs(val-history[i])
    winner=min(errors,key=errors.get) if len(history)>24 else "Seasonal naive"
    path=list(history)
    for _ in range(12):
        path.append(estimate(path)[winner])
    return {"model":winner,"wape":{k:pct(v,sum(abs(x) for x in history[24:])) for k,v in errors.items()},"outlook":path[-12:],"origins":max(0,len(history)-24)}
