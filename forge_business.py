"""Standalone capacity and inventory constraints for manual operator acceptance."""
from forge_industries import profile
import json

def normalize(industry,items,settings=None):
    if settings is None:
        settings={}
    if not isinstance(settings,dict) or set(settings)-{"slot_capacity","stock"}:
        raise ValueError("Invalid business settings")
    module=profile(industry)["module"]
    capacity=settings.get("slot_capacity")
    stock=settings.get("stock",{})
    if capacity is not None and (module not in {"reservation","appointment"} or type(capacity) is not int or not 1<=capacity<=500):
        raise ValueError("Capacity is only for reservation/appointment requests")
    if not isinstance(stock,dict) or (stock and module!="quantity"):
        raise ValueError("Stock is only for quantity requests")
    if any(item not in items or type(qty) is not int or not 0<=qty<=1000000 for item,qty in stock.items()):
        raise ValueError("Invalid stock entry")
    if stock and set(stock)!=set(items):
        raise ValueError("Specify stock for every catalog item")
    return {"slot_capacity":capacity,"stock":stock}

def initialize_stock(conn,settings):
    conn.execute("CREATE TABLE IF NOT EXISTS inventory(item TEXT PRIMARY KEY,quantity INTEGER NOT NULL CHECK(quantity>=0))")
    for item,qty in settings.get("stock",{}).items():
        conn.execute("INSERT OR IGNORE INTO inventory VALUES (?,?)",(item,qty))

def check_acceptance(conn,item,industry,details,settings):
    capacity=settings.get("slot_capacity")
    if capacity is not None:
        if "date" not in details or "time" not in details:
            raise ValueError("Request has no valid slot")
        used=0
        for payload, in conn.execute("SELECT details FROM requests WHERE industry=? AND status='accepted'",(industry,)):
            other=json.loads(payload)
            if other.get("date")==details["date"] and other.get("time")==details["time"]:
                used+=other.get("party",1)
        if used+details.get("party",1)>capacity:
            raise ValueError("Requested slot exceeds configured shared capacity")
    if settings.get("stock"):
        initialize_stock(conn,settings)
        quantity=details.get("quantity")
        if type(quantity) is not int or quantity<1:
            raise ValueError("Invalid quantity")
        if conn.execute("UPDATE inventory SET quantity=quantity-? WHERE item=? AND quantity>=?",(quantity,item,quantity)).rowcount!=1:
            raise ValueError("Insufficient configured stock")
