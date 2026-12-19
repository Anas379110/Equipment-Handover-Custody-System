import csv
import io
import os
import secrets
from typing import Literal
import qrcode
from fastapi import FastAPI, Header, HTTPException, Depends, Request
from fastapi.responses import FileResponse, Response, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy import select
from qrcode.image.pure import PyPNGImage
from .db import engine, Session, Base
from .models import Asset, Handover, AuditLog

Base.metadata.create_all(engine)
app = FastAPI(title="Equipment Handover & Custody System")
STATIC = os.path.join(os.path.dirname(__file__), "static")
ADMIN_TOKEN = os.environ.get("ADMIN_TOKEN", "")
Condition = Literal["new", "good", "fair", "damaged"]


def db():
    s = Session()
    try:
        yield s
    finally:
        s.close()


def need_admin(x_admin_token: str = Header(default="")):
    if not ADMIN_TOKEN or not secrets.compare_digest(x_admin_token.encode(), ADMIN_TOKEN.encode()):
        raise HTTPException(401, "admin token required")


@app.middleware("http")
async def protect_api_cache(request: Request, call_next):
    response = await call_next(request)
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


class AssetIn(BaseModel):
    code: str = Field(min_length=2, max_length=40, pattern=r"^[A-Za-z0-9._-]+$")
    name: str = Field(min_length=1, max_length=160)
    category: str = ""


class HandoverIn(BaseModel):
    asset_id: int
    from_person: str = ""
    to_person: str = Field(min_length=1, max_length=120)
    condition: Condition
    notes: str = ""


def asset_out(a: Asset):
    return {"id": a.id, "code": a.code, "name": a.name, "category": a.category,
            "holder": a.holder or None, "condition": a.condition, "handovers": len(a.handovers)}


def audit(s, action, detail):
    s.add(AuditLog(action=action, detail=detail))


@app.get("/health")
def health(s=Depends(db)):
    s.execute(select(1))
    return {"status": "ok"}


@app.get("/api/assets", dependencies=[Depends(need_admin)])
def assets(s=Depends(db)):
    return [asset_out(a) for a in s.scalars(select(Asset).order_by(Asset.code))]


@app.post("/api/assets", dependencies=[Depends(need_admin)])
def add_asset(body: AssetIn, s=Depends(db)):
    if s.scalar(select(Asset).where(Asset.code == body.code)):
        raise HTTPException(409, "code already exists")
    a = Asset(code=body.code, name=body.name, category=body.category)
    s.add(a)
    audit(s, "asset.create", f"{body.code} {body.name}")
    s.commit()
    return asset_out(a)


@app.get("/api/assets/{code}", dependencies=[Depends(need_admin)])
def one(code: str, s=Depends(db)):
    a = s.scalar(select(Asset).where(Asset.code == code))
    if not a:
        raise HTTPException(404, "asset not found")
    return {**asset_out(a), "history": [{"at": h.at.isoformat(), "from": h.from_person or None, "to": h.to_person,
                                         "condition": h.condition, "notes": h.notes} for h in a.handovers]}


@app.get("/api/assets/{code}/qr.png", dependencies=[Depends(need_admin)])
def qr(code: str, s=Depends(db)):
    if not s.scalar(select(Asset.id).where(Asset.code == code)):
        raise HTTPException(404, "asset not found")
    buf = io.BytesIO()
    qrcode.make(f"/api/assets/{code}", image_factory=PyPNGImage).save(buf)
    return Response(buf.getvalue(), media_type="image/png")


@app.post("/api/handovers", dependencies=[Depends(need_admin)])
def handover(body: HandoverIn, s=Depends(db)):
    a = s.get(Asset, body.asset_id)
    if not a:
        raise HTTPException(404, "asset not found")
    if (a.holder or "") != body.from_person.strip():
        raise HTTPException(409, f"current holder is '{a.holder or 'store'}', not '{body.from_person}'")
    if body.to_person.strip() == (a.holder or ""):
        raise HTTPException(400, "asset is already held by that person")
    s.add(Handover(asset_id=a.id, from_person=body.from_person.strip(), to_person=body.to_person.strip(),
                   condition=body.condition, notes=body.notes))
    a.holder, a.condition = body.to_person.strip(), body.condition
    audit(s, "handover", f"{a.code}: '{body.from_person.strip() or 'store'}' -> '{body.to_person.strip()}' ({body.condition})")
    s.commit()
    return asset_out(a)


@app.get("/api/audit", dependencies=[Depends(need_admin)])
def audit_log(s=Depends(db)):
    rows = s.scalars(select(AuditLog).order_by(AuditLog.id.desc()).limit(200)).all()
    return [{"at": r.at.isoformat(), "action": r.action, "detail": r.detail} for r in rows]


@app.get("/api/reports/custody.csv", dependencies=[Depends(need_admin)])
def report(s=Depends(db)):
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["code", "name", "category", "holder", "condition", "handovers"])
    for a in s.scalars(select(Asset).order_by(Asset.code)):
        w.writerow([a.code, a.name, a.category, a.holder, a.condition, len(a.handovers)])
    return PlainTextResponse(out.getvalue(), media_type="text/csv")


@app.get("/")
def index():
    return FileResponse(os.path.join(STATIC, "index.html"))


app.mount("/static", StaticFiles(directory=STATIC), name="static")
