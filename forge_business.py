"""Standalone capacity and inventory constraints for manual operator acceptance."""
from forge_industries import profile
import json
import datetime as dt
from forge_hours import normalize_hours,check_hours

def normalize(industry,items,settings=None):
    if settings is None:
        settings={}
    if not isinstance(settings,dict) or set(settings)-{"slot_capacity","stock","slot_minutes","service_minutes","providers","hours"}:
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
    providers=settings.get("providers",{})
    if not isinstance(providers,dict) or len(providers)>20 or (providers and (module!="appointment" or capacity is None)):
        raise ValueError("Provider capacity requires appointment profile and shared capacity")
    for name,provider in providers.items():
        if not isinstance(name,str) or not 1<=len(name.strip())<=100 or name!=name.strip() or not isinstance(provider,dict) or set(provider)!={"capacity","services"}:
            raise ValueError("Invalid provider")
        limit,services=provider["capacity"],provider["services"]
        if type(limit) is not int or not 1<=limit<=capacity or not isinstance(services,list) or not services or any(not isinstance(item,str) or item not in items for item in services) or len(set(services))!=len(services):
            raise ValueError("Invalid provider capacity or services")
    if providers and set(items)!=set(item for p in providers.values() for item in p["services"]):
        raise ValueError("Each catalog item must have an assigned provider")
    hours=normalize_hours(settings.get("hours"),providers,module)
    return {"slot_capacity":capacity,"stock":stock,"slot_minutes":minutes,"service_minutes":durations,"providers":providers,"hours":hours}

def validate_provider(item,details,settings):
    providers=settings.get("providers",{})
    selected=details.get("provider")
    if providers:
        if not isinstance(selected,str) or selected not in providers or item not in providers[selected]["services"]:
            raise ValueError("Choose an eligible provider for the service")
    elif selected is not None:
        raise ValueError("Provider selection is not configured")
    return selected

def assert_capacity(events,limit,message):
    used=0
    for point in sorted(events):
        used+=events[point]
        if used>limit:
            raise ValueError(message)

def initialize_stock(conn,settings):
    conn.execute("CREATE TABLE IF NOT EXISTS inventory(item TEXT PRIMARY KEY,quantity INTEGER NOT NULL CHECK(quantity>=0))")
    for item,qty in settings.get("stock",{}).items():
        conn.execute("INSERT OR IGNORE INTO inventory VALUES (?,?)",(item,qty))

def interval(item,details,settings):
    start=dt.datetime.fromisoformat(details["date"]+"T"+details["time"])
    duration=settings.get("service_minutes",{}).get(item,settings.get("slot_minutes") or 1)
    return start,start+dt.timedelta(minutes=duration)

def check_schedule(item,details,settings):
    selected=validate_provider(item,details,settings)
    if "date" in details and "time" in details:
        start,end=interval(item,details,settings)
        check_hours(start,end,settings.get("hours"),selected)
    return selected

def check_acceptance(conn,item,industry,details,settings,exclude_id=None):
    selected=check_schedule(item,details,settings)
    allocation={"stock":0,"start":None,"end":None,"provider":selected}
    capacity=settings.get("slot_capacity")
    if capacity is not None:
        if "date" not in details or "time" not in details:
            raise ValueError("Request has no valid slot")
        start,end=interval(item,details,settings)
        events={start:details.get("party",1),end:-details.get("party",1)}
        provider_events=dict(events)
        for other_item,payload,stored in conn.execute("SELECT item,details,allocation FROM requests WHERE industry=? AND status IN ('accepted','fulfilled') AND (? IS NULL OR id<>?)",(industry,exclude_id,exclude_id)):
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
                # Legacy bookings with no assigned provider conservatively consume capacity on every provider.
                old_provider=previous.get("provider") or other.get("provider")
                if selected and (not old_provider or old_provider==selected):
                    provider_events[a]=provider_events.get(a,0)+units
                    provider_events[b]=provider_events.get(b,0)-units
        assert_capacity(events,capacity,"Requested interval exceeds configured shared capacity")
        if selected:
            assert_capacity(provider_events,settings["providers"][selected]["capacity"],"Requested interval exceeds provider capacity")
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
