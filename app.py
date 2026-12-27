import argparse
import csv
import io
import json
import os
import secrets
import sqlite3
from contextlib import closing
from datetime import timedelta
from pathlib import Path

from flask import Flask, abort, g, jsonify, render_template, request, session
from werkzeug.security import check_password_hash, generate_password_hash

from finance import ACCOUNTS, ENTITIES, PERIODS, forecast, initialize, report, scenario, scope, segments

ROOT = Path(__file__).resolve().parent
ROLES = {"owner": "Budget owner", "europe": "Budget owner", "controller": "Controller",
         "analyst": "FP&A analyst", "auditor": "Auditor", "admin": "Finance administrator", "viewer": "Executive"}
OWNER_ENTITY = {"owner": ENTITIES[0], "europe": ENTITIES[1]}
DEFAULT = dict(volume=0, price=0, supplier=0, payroll=0, dso=0, dpo=0, dio=0, capex=0)
PRESETS = {"Baseline": DEFAULT, "Conservative": {**DEFAULT,"volume":-8,"supplier":5,"dso":7},
           "Expected": {**DEFAULT,"volume":3,"payroll":2}, "Optimistic": {**DEFAULT,"volume":8,"price":2}}
FIELDS = ("units","price","cost","staff","salary","capex")


def connect(path):
    db=sqlite3.connect(path,timeout=10)
    db.row_factory=sqlite3.Row
    return db


def setup(path):
    Path(path).parent.mkdir(parents=True,exist_ok=True)
    with closing(connect(path)) as db, db:
        initialize(db)
        db.execute("CREATE TABLE IF NOT EXISTS users(name TEXT PRIMARY KEY, hash TEXT)")
        db.execute("CREATE TABLE IF NOT EXISTS config(key TEXT PRIMARY KEY,value TEXT)")
        db.execute("INSERT OR IGNORE INTO config VALUES('session',?)",(secrets.token_hex(32),))
        for name in ROLES:
            if not db.execute("SELECT 1 FROM users WHERE name=?",(name,)).fetchone():
                password=secrets.token_urlsafe(15)
                db.execute("INSERT INTO users VALUES(?,?)",(name,generate_password_hash(password)))
                print(f"{name:12} {password}")


def create_app(path=None):
    path=path or os.getenv("FINORA_DB",str(ROOT/"instance"/"finora.sqlite"))
    setup(path)
    app=Flask(__name__)
    with closing(connect(path)) as db:
        app.secret_key=db.execute("SELECT value FROM config WHERE key='session'").fetchone()[0]
    app.config.update(SESSION_COOKIE_HTTPONLY=True,SESSION_COOKIE_SAMESITE="Strict",SESSION_COOKIE_SECURE=os.getenv("FINORA_HTTPS")=="1",
                      MAX_CONTENT_LENGTH=16384,PERMANENT_SESSION_LIFETIME=timedelta(hours=4))

    @app.before_request
    def before():
        g.db=connect(path)
        g.user=session.get("user")
        if request.path.startswith("/api/") and request.path!="/api/login" and not g.user:
            abort(401)
        if request.method=="POST":
            if not request.is_json: abort(415)
            if request.path not in ("/api/login","/guest") and request.headers.get("X-Finora-Token")!=session.get("csrf"): abort(403)
            if not isinstance(request.get_json(),dict): abort(400)
            g.db.execute("BEGIN IMMEDIATE")

    @app.after_request
    def headers(response):
        response.headers.update({"X-Content-Type-Options":"nosniff","Cache-Control":"no-store",
            "Content-Security-Policy":"default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"})
        return response

    @app.teardown_request
    def close(exc):
        if "db" in g: g.db.close()

    @app.errorhandler(ValueError)
    def invalid(exc): return jsonify(error=str(exc)),400

    @app.errorhandler(400)
    @app.errorhandler(401)
    @app.errorhandler(403)
    @app.errorhandler(404)
    @app.errorhandler(409)
    def failure(exc): return jsonify(error=exc.description),exc.code

    def audit(action,obj,detail):
        g.db.execute("INSERT INTO audit(actor,action,object,detail) VALUES(?,?,?,?)",(g.user,action,obj,json.dumps(detail)))
        g.db.commit()

    def permission(*roles):
        if ROLES[g.user] not in roles: abort(403)

    def entity_check(entity):
        scope(entity)
        if g.user in OWNER_ENTITY and entity!=OWNER_ENTITY[g.user]: abort(403)
        return entity

    def selected():
        return (request.args.get("start","2025-01"),request.args.get("end","2025-12"),
                entity_check(request.args.get("entity",OWNER_ENTITY.get(g.user,"Group"))))

    def integer(body,k,lo,hi):
        v=body.get(k)
        if type(v)!=int or not lo<=v<=hi: raise ValueError(f"{k} must be an integer between {lo} and {hi}")
        return v

    def note(body,k,required=True):
        v=body.get(k,"")
        if not isinstance(v,str) or len(v)>300 or (required and not v.strip()): raise ValueError(f"Enter a short {k}")
        return v.strip()

    @app.get("/")
    def home(): return render_template("index.html",roles=ROLES)

    @app.get("/health")
    def health():
        return {"ready":bool(g.db.execute("SELECT 1 FROM ledger LIMIT 1").fetchone())}

    @app.post("/api/login")
    def login():
        b=request.json; name=b.get("user",""); pw=b.get("password","")
        if not isinstance(name,str) or not isinstance(pw,str): abort(400)
        row=g.db.execute("SELECT hash FROM users WHERE name=?",(name,)).fetchone()
        if not row or not check_password_hash(row[0],pw): abort(401,"Check account and password")
        session.clear(); session.update(user=name,csrf=secrets.token_urlsafe(24)); session.permanent=True
        return {"ok":True}

    @app.post("/guest")
    def guest():
        session.clear()
        session.update(user="viewer",csrf=secrets.token_urlsafe(24))
        session.permanent=True
        return {"ok":True}

    @app.post("/api/logout")
    def logout():
        session.clear()
        return {"ok":True}

    @app.get("/api/session")
    def identity():
        return dict(user=g.user,role=ROLES[g.user],csrf=session["csrf"],entities=[OWNER_ENTITY[g.user]] if g.user in OWNER_ENTITY else ["Group",*ENTITIES],periods=PERIODS,presets=PRESETS,accounts=ACCOUNTS)

    @app.get("/api/report")
    def financials():
        start,end,entity=selected()
        actual=report(g.db,start,end,entity)
        clause,args=scope(entity)
        budgets=dict(g.db.execute("""SELECT period,SUM(plan_units*plan_price) FROM drivers
            WHERE period BETWEEN ? AND ?"""+clause+" GROUP BY period",(start,end,*args)))
        monthly=[dict(period=m,budget=budgets[m],**report(g.db,m,m,entity)["pnl"])
                 for m in PERIODS if start<=m<=end]
        return {**actual,"segments":segments(g.db,start,end,entity),"monthly":monthly}

    @app.get("/api/ledger")
    @app.get("/api/export")
    def ledger():
        start,end,entity=selected()
        if start not in PERIODS or end not in PERIODS or start>end: abort(400)
        clause,args=scope(entity)
        for key in ("account","product","channel","memo"):
            value=request.args.get(key)
            if value: clause+=" AND "+key+"=?"; args+= (value,)
        query="SELECT ref,period,entity,product,channel,account,cents,memo,activity FROM ledger WHERE period BETWEEN ? AND ?"+clause+" ORDER BY period,id"
        params=(start,end,*args)
        if request.path.endswith("export"):
            rows=g.db.execute(query,params)
            buf=io.StringIO(); writer=csv.writer(buf);writer.writerow([d[0] for d in rows.description]);writer.writerows(rows)
            return app.response_class(buf.getvalue(),mimetype="text/csv",headers={"Content-Disposition":"attachment; filename=finora-ledger.csv"})
        offset=max(0,request.args.get("offset",0,type=int))
        return jsonify([dict(x) for x in g.db.execute(query+" LIMIT 51 OFFSET ?",(*params,offset))])

    @app.get("/api/forecast")
    def outlook():
        _,end,entity=selected()
        months=[m for m in PERIODS if m<=end]
        if end not in PERIODS or len(months)<15: raise ValueError("Select March 2024 or later for seasonal history")
        history=[report(g.db,m,m,entity) for m in months]
        return {k:forecast([h[group][k] for h in history]) for group,k in
                (("pnl","Revenue"),("pnl","Payroll"),("pnl","Gross profit"),("pnl","Operating profit"),("cf","Operating"))}

    @app.post("/api/scenario")
    @app.post("/api/cases")
    def model():
        b=request.json; start,end,entity=selected()
        drivers={k:integer(b,k,-90 if k!="capex" else 0,200 if k!="capex" else 10000000000) for k in DEFAULT}
        result=scenario(report(g.db,start,end,entity),**drivers)
        if request.path.endswith("cases"):
            permission("FP&A analyst","Finance administrator","Controller","Budget owner")
            g.db.execute("INSERT INTO cases(owner,name,entity,start,end,assumptions) VALUES(?,?,?,?,?,?)",
                (g.user,note(b,"name"),entity,start,end,json.dumps(drivers)))
            audit("Save scenario",entity,drivers)
        return result

    @app.get("/api/cases")
    def cases():
        _,_,entity=selected()
        return jsonify([dict(r) for r in g.db.execute("SELECT * FROM cases WHERE entity=? ORDER BY id DESC",(entity,))])

    @app.get("/api/plans")
    def plans():
        _,_,entity=selected(); clause,args=scope(entity)
        return jsonify([dict(r) for r in g.db.execute("SELECT * FROM plans WHERE 1=1"+clause+" ORDER BY id DESC",args)])

    @app.get("/api/approved-variance")
    def approved_variance():
        start,end,entity=selected()
        if start not in PERIODS or end not in PERIODS or start>end:
            raise ValueError("Choose an ordered reporting period")
        clause,args=scope(entity)
        approved=g.db.execute("""SELECT * FROM plans AS p
          WHERE p.state='Approved' AND p.period BETWEEN ? AND ?"""+clause+"""
          AND p.version=(SELECT MAX(v.version) FROM plans AS v WHERE v.entity=p.entity
            AND v.period=p.period AND v.state='Approved') ORDER BY p.period,p.entity""",(start,end,*args))
        result=[]
        for row in approved:
            actual=report(g.db,row["period"],row["period"],row["entity"])["pnl"]
            result.append(dict(entity=row["entity"],period=row["period"],version=row["version"],
                revenue=actual["Revenue"],revenue_plan=row["units"]*row["price"],
                cogs=actual["COGS"],cogs_plan=row["units"]*row["cost"],
                payroll=actual["Payroll"],payroll_plan=row["staff"]*row["salary"]))
        return jsonify(result)

    @app.post("/api/plans")
    def create_plan():
        permission("Budget owner")
        b=request.json; entity=entity_check(b.get("entity")); period=b.get("period")
        if period not in PERIODS+[f"2026-{m:02}" for m in range(1,13)]: abort(400)
        last=g.db.execute("SELECT * FROM plans WHERE entity=? AND period=? ORDER BY version DESC LIMIT 1",(entity,period)).fetchone()
        if last and last["state"] not in ("Approved","Rejected"): abort(409,"Finish the current version first")
        vals=tuple(integer(b,k,0,10000000) for k in FIELDS)
        cur=g.db.execute("INSERT INTO plans(entity,period,owner,version,units,price,cost,staff,salary,capex,state,comment) VALUES(?,?,?,?,?,?,?,?,?,?,'Draft','')",
                         (entity,period,g.user,1 if not last else last["version"]+1,*vals))
        audit("Create budget",str(cur.lastrowid),b)
        return {"id":cur.lastrowid},201

    @app.post("/api/plans/<int:pid>")
    def change(pid):
        b=request.json; r=g.db.execute("SELECT * FROM plans WHERE id=?",(pid,)).fetchone()
        if not r: abort(404)
        entity_check(r["entity"])
        if integer(b,"rev",0,1000000)!=r["rev"]: abort(409,"Reload this version before editing")
        action=b.get("action")
        if action in ("Save","Submit"):
            if g.user!=r["owner"]: abort(403)
            if r["state"]!="Draft": abort(409,"This version is locked")
            vals=tuple(integer(b,k,0,10000000) for k in FIELDS)
            state="Draft" if action=="Save" else "Submitted"
            g.db.execute("UPDATE plans SET units=?,price=?,cost=?,staff=?,salary=?,capex=?,state=?,rev=rev+1 WHERE id=?",(*vals,state,pid))
        elif action in ("Approve","Reject"):
            permission("Controller")
            if g.user==r["owner"]: abort(403)
            if r["state"]!="Submitted": abort(409)
            g.db.execute("UPDATE plans SET state=?,comment=?,rev=rev+1 WHERE id=?",("Approved" if action=="Approve" else "Rejected",note(b,"comment"),pid))
        else: abort(400)
        audit(action,str(pid),{"before":dict(r),"request":b})
        return {"ok":True}

    @app.route("/api/exceptions",methods=["GET","POST"])
    def exceptions():
        start,end,entity=selected(); clause,args=scope(entity)
        if start not in PERIODS or end not in PERIODS or start>end: abort(400)
        if request.method=="POST":
            permission("Controller","Budget owner","FP&A analyst")
            b=request.json
            if "id" in b:
                row=g.db.execute("SELECT * FROM exceptions WHERE id=?",(integer(b,"id",1,1000000),)).fetchone()
                if not row: abort(404)
                entity_check(row["entity"])
                if row["owner"]!=g.user and ROLES[g.user]!="Controller": abort(403)
                g.db.execute("UPDATE exceptions SET state='Closed' WHERE id=?",(row["id"],))
            else:
                g.db.execute("INSERT INTO exceptions(entity,period,owner,note,state) VALUES(?,?,?,?,'Open')",(entity,end,g.user,note(b,"note")))
            audit("Variance follow-up",entity,b)
        return jsonify([dict(r) for r in g.db.execute("SELECT * FROM exceptions WHERE period BETWEEN ? AND ?"+clause+" ORDER BY id DESC",(start,end,*args))])

    @app.get("/api/audit")
    def trail():
        permission("Controller","Auditor","Finance administrator")
        return jsonify([dict(r) for r in g.db.execute("SELECT * FROM audit ORDER BY id DESC LIMIT 500")])

    return app


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--host",default="127.0.0.1")
    parser.add_argument("--port",default=8080,type=int)
    args=parser.parse_args()
    create_app().run(host=args.host,port=args.port,debug=False)
