"""Load a few sample assets on first start."""
from app.main import Session, Base, engine, Asset, Handover, AuditLog, select

Base.metadata.create_all(engine)
s = Session()
if not s.scalars(select(Asset)).first():
    items = [("LAP-001", "Laptop 14 inch", "IT", "Sara Haddad", "good"), ("PRJ-001", "Projector", "Meeting room", "", "good"),
             ("CAM-001", "Camera kit", "Media", "Omar Khalil", "fair")]
    for code, name, cat, holder, cond in items:
        a = Asset(code=code, name=name, category=cat, holder=holder, condition=cond)
        s.add(a)
        s.flush()
        s.add(AuditLog(action="asset.create", detail=f"{code} {name}"))
        if holder:
            s.add(Handover(asset_id=a.id, from_person="", to_person=holder, condition=cond, notes="Initial issue"))
            s.add(AuditLog(action="handover", detail=f"{code}: 'store' -> '{holder}' ({cond})"))
    s.commit()
s.close()
