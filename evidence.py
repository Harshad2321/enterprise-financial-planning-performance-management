"""Regenerate the reporting exports and benchmark against a fresh database."""
import csv
import json
import platform
import sqlite3
from pathlib import Path
from statistics import median
from time import perf_counter

from app import ENTITIES, PRESETS
from finance import ACCOUNTS, PERIODS, forecast, initialize, report, scenario, segments

def main():
    out=Path("outputs")
    out.mkdir(exist_ok=True)
    bi=out/"bi"
    bi.mkdir(exist_ok=True)
    db=sqlite3.connect(":memory:")
    now=perf_counter(); initialize(db); init_ms=(perf_counter()-now)*1000
    actual=report(db,"2025-01","2025-12")
    seg=segments(db,"2025-01","2025-12","Group")
    monthly=[report(db,p,p) for p in PERIODS]
    cases={name:scenario(actual,**v) for name,v in PRESETS.items()}
    opening=report(db,"2023-01","2024-12")["bs"]
    def dump(name, headers, rows):
        with (bi/(name+".csv")).open("w",newline="",encoding="utf-8") as f:
            w=csv.writer(f);w.writerow(headers);w.writerows(rows)
    dump("Ledger",["Reference","Month","Entity","Product","Channel","Account","Cents","Activity"],
         db.execute("SELECT ref,period,entity,product,channel,account,cents,activity FROM ledger ORDER BY id"))
    dump("Account",["Account","Label","Class"],((a,l,{"1":"Asset","2":"Liability","3":"Equity","4":"Revenue"}.get(a[0],"Expense")) for a,l in ACCOUNTS.items()))
    dump("Entity",["Entity","Type"],[(e,"Operating entity") for e in ENTITIES]+[("Eliminations","Group adjustment")])
    dump("Budget",["Month","Entity","Product","Channel","RevenueCents","COGSCents","PayrollCents","FreightCents"],
         db.execute("SELECT period,entity,product,channel,plan_units*plan_price,plan_units*plan_cost,plan_pay,plan_freight FROM drivers ORDER BY 1,2,3,4"))
    dump("Scenario",["Scenario","Measure","Cents"],((n,k,v) for n,r in cases.items() for k,v in r.items()))
    dump("Monthly",["Month",*actual["pnl"]],((p,*m["pnl"].values()) for p,m in zip(PERIODS,monthly)))
    f=forecast([m["pnl"]["Revenue"] for m in monthly])
    dump("Forecast",["Month","RevenueCents"],((f"2026-{i:02}",x) for i,x in enumerate(f["outlook"],1)))
    timings={}
    for k,fn in {"Group statements":lambda:report(db,"2025-01","2025-12"),
                 "Scenario":lambda:scenario(actual,**PRESETS["Conservative"]),
                 "Consolidation bridge":lambda:[report(db,"2025-01","2025-12",e) for e in (*ENTITIES,"Group")]}.items():
        samples=[]
        for _ in range(100):
            now=perf_counter();fn();samples.append((perf_counter()-now)*1000)
        timings[k]=[round(median(samples),3),round(sorted(samples)[94],3)]
    data=dict(actual=actual, opening=opening, segments=seg, cases=cases, presets=PRESETS,
              months=PERIODS,monthly=[r["pnl"] for r in monthly],forecast=f,
              ledger_rows=db.execute("SELECT COUNT(*) FROM ledger").fetchone()[0],
              benchmarks=timings,init_ms=round(init_ms,2), platform=platform.platform(),python=platform.python_version())
    (out/"evidence.json").write_text(json.dumps(data,indent=2),encoding="utf-8")
    print(json.dumps({k:data[k] for k in ("ledger_rows","init_ms","benchmarks","platform","python")},indent=2))

if __name__=="__main__":main()
