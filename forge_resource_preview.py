"""Render original static component samples, never upstream executable code."""
from html import escape

def preview(service, token, resource_id, sha, component="card"):
    service.auth.identity(token)
    if service.governance.status(resource_id,sha)!="approved":
        raise PermissionError("Approved version required")
    row=service.registry.db.execute("SELECT name,category FROM resource WHERE id=?",(resource_id,)).fetchone()
    if not row:
        raise ValueError("Unknown resource")
    name,category=map(escape,row)
    samples={"card":'<article><h2>Example card</h2><p>Original Forge component sample.</p></article>',"button":'<button type="button">Example action</button>',"navigation":'<nav aria-label="Example"><span>Home</span> · <span>About</span></nav>'}
    if component not in samples:
        raise ValueError("Unknown component")
    return {"html":f'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><style>body{{font:16px system-ui;padding:24px;color:#17212b;background:white}}article,nav,button{{padding:16px;border:1px solid #777;border-radius:8px}}</style><h1>{name}</h1><p>{category} · {escape(sha)}</p><p>Original illustrative sample; not upstream rendering.</p>{samples[component]}</html>'}
