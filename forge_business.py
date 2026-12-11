"""Standalone capacity and inventory constraints for manual operator acceptance."""
from forge_industries import profile
import json
import datetime as dt

def normalize(industry,items,settings=None):
    if settings is None:
        settings={}
    if not isinstance(settings,dict) or set(settings)-{"slot_capacity","stock","slot_minutes","service_minutes"}:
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
    minutes=settings.get("slot_minutes")
    durations=settings.get("service_minutes",{})
    if minutes is not None and (capacity is None or type(minutes) is not int or not 1<=minutes<=1440):
        raise ValueError("Booking duration requires configured capacity")
    if not isinstance(durations,dict) or (durations and capacity is None) or any(k not in items or type(v) is not int or not 1<=v<=1440 for k,v in durations.items()):
        raise ValueError("Invalid service duration")
    return {"slot_capacity":capacity,"stock":stock,"slot_minutes":minutes,"service_minutes":durations}

def initialize_stock(conn,settings):
    conn.execute("CREATE TABLE IF NOT EXISTS inventory(item TEXT PRIMARY KEY,quantity INTEGER NOT NULL CHECK(quantity>=0))")
    for item,qty in settings.get("stock",{}).items():
        conn.execute("INSERT OR IGNORE INTO inventory VALUES (?,?)",(item,qty))

def interval(item,details,settings):
    start=dt.datetime.fromisoformat(details["date"]+"T"+details["time"])
    duration=settings.get("service_minutes",{}).get(item,settings.get("slot_minutes") or 1)
    return start,start+dt.timedelta(minutes=duration)

def check_acceptance(conn,item,industry,details,settings):
    allocation={"stock":0,"start":None,"end":None}
    capacity=settings.get("slot_capacity")
    if capacity is not None:
        if "date" not in details or "time" not in details:
            raise ValueError("Request has no valid slot")
        start,end=interval(item,details,settings)
        events={start:details.get("party",1),end:-details.get("party",1)}
        for other_item,payload,stored in conn.execute("SELECT item,details,allocation FROM requests WHERE industry=? AND status IN ('accepted','fulfilled')",(industry,)):
            other=json.loads(payload)
            if "date" not in other or "time" not in other:
                continue
            previous=json.loads(stored or "{}")
            if previous.get("start") and previous.get("end"):
                a,b=dt.datetime.fromisoformat(previous["start"]),dt.datetime.fromisoformat(previous["end"])
            else:
                # Older accepted rows lack duration snapshots; conservatively use the current configured duration.
                a,b=interval(other_item,other,settings)
            a,b=max(a,start),min(b,end)
            if a<b:
                units=other.get("party",1)
                events[a]=events.get(a,0)+units
                events[b]=events.get(b,0)-units
        used=0
        for point in sorted(events):
            used+=events[point]
            if used>capacity:
                raise ValueError("Requested interval exceeds configured shared capacity")
        allocation.update(start=start.isoformat(),end=end.isoformat())
    if settings.get("stock"):
        initialize_stock(conn,settings)
        quantity=details.get("quantity")
        if type(quantity) is not int or quantity<1:
            raise ValueError("Invalid quantity")
        if conn.execute("UPDATE inventory SET quantity=quantity-? WHERE item=? AND quantity>=?",(quantity,item,quantity)).rowcount!=1:
            raise ValueError("Insufficient configured stock")
        allocation["stock"]=quantity
    return allocation

def release_stock(conn,item,allocation):
    quantity=allocation.get("stock",0)
    if quantity:
        if conn.execute("UPDATE inventory SET quantity=quantity+? WHERE item=?",(quantity,item)).rowcount!=1:
            raise ValueError("Original inventory allocation unavailable")
