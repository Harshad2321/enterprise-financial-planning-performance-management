"""Independently aggregate the published CSV feed and compare with report outputs."""
import csv
import json
from pathlib import Path
from zipfile import ZipFile

out=Path("outputs")
e=json.loads((out/"evidence.json").read_text(encoding="utf-8"))
def rows(name):
    with (out/"bi"/(name+".csv")).open(encoding="utf-8",newline="") as f:
        return list(csv.DictReader(f))
ledger=rows("Ledger")
fy=[r for r in ledger if r["Month"].startswith("2025")]
total=lambda data,key:sum(int(r[key]) for r in data)
revenue=-total([r for r in fy if r["Account"]=="4000"],"Cents")
cogs=total([r for r in fy if r["Account"]=="5000"],"Cents")
cash=total([r for r in ledger if r["Account"]=="1000"],"Cents")
assert (revenue,cogs,cash)==(e["actual"]["pnl"]["Revenue"],e["actual"]["pnl"]["COGS"],e["actual"]["bs"]["Cash"])
assert len(ledger)==e["ledger_rows"]
budget=total([r for r in rows("Budget") if r["Month"].startswith("2025")],"RevenueCents")
assert budget==sum(s["budget"] for s in e["segments"])
print(f"CSV tied to backend: revenue {revenue/100:,.2f}, COGS {cogs/100:,.2f}, closing cash {cash/100:,.2f}, budget {budget/100:,.2f}")
with ZipFile(out/"Finora Steering Committee.pptx") as f:
    names=f.namelist()
    assert sum(n.startswith("ppt/slides/slide") and n.endswith(".xml") for n in names)==16
    assert sum("/charts/chart" in n and n.endswith(".xml") for n in names)==3
    assert sum("/embeddings/" in n and n.endswith(".xlsx") for n in names)==3
print("PPTX package verified: 16 slides and 3 native charts")
