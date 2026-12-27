import contextlib
import io
import sqlite3
import tempfile
import unittest
from pathlib import Path

from app import DEFAULT, ENTITIES, connect, create_app
from finance import PERIODS, forecast, initialize, pct, report, scenario, segments


class Accounts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db=sqlite3.connect(":memory:")
        initialize(cls.db)

    def test_journals(self):
        self.assertFalse(self.db.execute("SELECT ref FROM ledger GROUP BY ref HAVING SUM(cents)<>0 OR COUNT(*)<>2").fetchall())
        self.assertFalse(self.db.execute("SELECT 1 FROM ledger WHERE typeof(cents)<>'integer'").fetchall())

    def test_every_month(self):
        for e in (*ENTITIES,"Group"):
            last=None
            for m in PERIODS:
                r=report(self.db,m,m,e)
                bs,cf=r["bs"],r["cf"]
                self.assertEqual(bs["Total assets"],bs["Liabilities and equity"])
                self.assertEqual(cf["Closing cash"],cf["Opening cash"]+cf["Operating"]+cf["Investing"]+cf["Financing"])
                if last is not None:self.assertEqual(last,cf["Opening cash"])
                last=bs["Cash"]
                s=segments(self.db,m,m,e)
                self.assertEqual(sum(x["revenue"] for x in s),r["pnl"]["Revenue"])
                self.assertEqual(sum(x["cogs"] for x in s),r["pnl"]["COGS"])
                for x in s:self.assertEqual(x["price_effect"]+x["volume_effect"],x["revenue"]-x["budget"])

    def test_elimination(self):
        results=[report(self.db,"2024-03","2024-03",e) for e in (*ENTITIES,"Group")]
        a,b,g=results
        self.assertEqual(a["bs"]["Intercompany receivable"],8000000)
        self.assertEqual(b["bs"]["Intercompany payable"],8000000)
        self.assertEqual(g["bs"]["Intercompany receivable"],0)
        self.assertEqual(g["bs"]["Intercompany payable"],0)
        for k,adjust in (("Investing",8000000),("Financing",-8000000)):
            self.assertEqual(g["cf"][k],a["cf"][k]+b["cf"][k]+adjust)

    def test_scenario(self):
        r=report(self.db,"2025-01","2025-12")
        baseline=scenario(r)
        self.assertEqual(baseline["Net income"],r["pnl"]["Net income"])
        self.assertEqual(baseline["Cash impact vs reference"],0)
        slower=scenario(r,dso=10,capex=10000)
        self.assertEqual(slower["Net income"],baseline["Net income"])
        self.assertEqual(slower["Cash impact vs reference"],-(slower["Working capital"]-baseline["Working capital"])-10000)
        self.assertEqual(r,report(self.db,"2025-01","2025-12"))

    def test_rolling_validation(self):
        seq=[100+i%12 for i in range(36)]
        f=forecast(seq)
        self.assertEqual(f["wape"]["Seasonal naive"],0)
        self.assertEqual(f["outlook"],seq[-12:])
        self.assertEqual(f["origins"],12)
        self.assertIsNone(pct(2,0))

    def test_idempotent(self):
        n=self.db.execute("SELECT COUNT(*) FROM ledger").fetchone()
        initialize(self.db)
        self.assertEqual(n,self.db.execute("SELECT COUNT(*) FROM ledger").fetchone())


class Workflow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.path=Path(cls.tmp.name)/"test.sqlite"
        out=io.StringIO()
        with contextlib.redirect_stdout(out):cls.app=create_app(cls.path)
        cls.pw=dict(line.split() for line in out.getvalue().splitlines())

    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()

    def login(self,user):
        client=self.app.test_client()
        self.assertEqual(client.post("/api/login",json=dict(user=user,password=self.pw[user])).status_code,200)
        client.environ_base["HTTP_X_FINORA_TOKEN"]=client.get("/api/session").json["csrf"]
        return client

    def test_permissions(self):
        anon=self.app.test_client()
        self.assertEqual(anon.get("/api/report").status_code,401)
        anon.post("/guest",json={})
        self.assertEqual(anon.get("/api/report").status_code,200)
        self.assertEqual(anon.post("/api/plans",json={}).status_code,403)
        owner=self.login("owner")
        self.assertEqual(owner.get("/api/export?entity=Group").status_code,403)
        self.assertEqual(owner.get("/api/audit").status_code,403)
        self.assertEqual(owner.get("/api/forecast").status_code,200)
        self.assertEqual(owner.get("/api/report?start=2025-12&end=2025-01").status_code,400)

    def test_approval_chain(self):
        o,c=self.login("owner"),self.login("controller")
        body=dict(entity=ENTITIES[0],period="2025-11",units=150,price=2123,cost=1400,staff=4,salary=180000,capex=20000)
        pid=o.post("/api/plans",json=body).json["id"]
        url="/api/plans/"+str(pid)
        def step(client,action,rev):
            return client.post(url,json={**body,"rev":rev,"action":action,"comment":"Checked drivers"})
        self.assertEqual(step(o,"Save",0).status_code,200)
        self.assertEqual(step(o,"Submit",0).status_code,409)
        self.assertEqual(step(o,"Submit",1).status_code,200)
        self.assertEqual(step(o,"Approve",2).status_code,403)
        self.assertEqual(step(c,"Reject",2).status_code,200)
        pid=o.post("/api/plans",json=body).json["id"];url="/api/plans/"+str(pid)
        self.assertEqual(step(o,"Submit",0).status_code,200)
        self.assertEqual(step(c,"Approve",1).status_code,200)
        self.assertEqual(step(o,"Save",2).status_code,409)
        self.assertEqual(o.get("/api/plans").json[0]["version"],2)
        planned=c.get("/api/approved-variance").json[0]
        self.assertEqual((planned["version"],planned["revenue_plan"],planned["payroll_plan"]),(2,318450,720000))
        self.assertEqual(c.get("/api/audit").json[0]["action"],"Approve")

    def test_cases(self):
        a=self.login("analyst")
        base=a.post("/api/scenario",json=DEFAULT).json
        variant=a.post("/api/cases",json={**DEFAULT,"supplier":10,"name":"Supplier stress"}).json
        self.assertLess(variant["Operating profit"],base["Operating profit"])
        self.assertEqual(len(a.get("/api/cases").json),1)
        self.assertEqual(a.post("/api/scenario",json={**DEFAULT,"volume":-110}).status_code,400)
        self.assertEqual(self.login("viewer").post("/api/cases",json={**DEFAULT,"name":"Invalid"}).status_code,403)

    def test_exception(self):
        a=self.login("analyst")
        row=a.post("/api/exceptions",json={"note":"Investigate freight"}).json[0]
        self.assertEqual(a.post("/api/exceptions",json={"id":row["id"]}).json[0]["state"],"Closed")


if __name__=="__main__":unittest.main()
