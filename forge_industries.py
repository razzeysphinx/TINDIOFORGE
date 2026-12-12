"""Extensible industry profiles and shared business-module contracts."""
import datetime as dt

# Each profile chooses a reusable module; adding a profile does not require
# branching the generator, dashboard or standalone request server.
PROFILES={
    "restaurant":("Restaurant / coffee shop","Menu","Opening hours","#78350f","reservation",("restaurant","food","menu","hospitality")),
    "clinic":("Clinic / wellness","Services","Appointment information","#115e59","appointment",("clinic","health","healthcare","booking","appointment")),
    "retail":("Retail / commerce","Products","Shopping information","#3730a3","quantity",("retail","commerce","ecommerce","catalog","product")),
    "salon":("Salon / barber","Services","Appointment information","#854d0e","appointment",("salon","beauty","booking","appointment")),
    "fitness":("Fitness / sports","Classes","Session information","#166534","appointment",("fitness","sport","booking")),
    "hotel":("Hotel / hospitality","Rooms","Stay information","#1e40af","reservation",("hotel","hospitality","travel")),
    "rental":("Rental business","Equipment","Rental information","#0e7490","appointment",("rental","booking","equipment")),
    "professional":("Professional services","Services","Consultation information","#334155","inquiry",("professional","consulting","services")),
    "education":("Education / training","Courses","Enrollment information","#7c2d12","inquiry",("education","course","training")),
    "agency":("Creative / technology agency","Services","Project information","#4c1d95","inquiry",("agency","technology","software","creative")),
    "property":("Real estate","Listings","Viewing information","#365314","appointment",("property","real estate","booking")),
    "nonprofit":("Nonprofit / community","Programs","Participation information","#155e75","inquiry",("nonprofit","community")),
    "logistics":("Logistics / transportation","Services","Coverage and inquiry information","#1e3a5f","inquiry",("logistics","transportation","delivery","services")),
    "manufacturing":("Manufacturing / industrial","Capabilities","Production information","#334155","inquiry",("manufacturing","industrial","equipment","services")),
    "saas":("Software / SaaS","Features","Support information","#4338ca","inquiry",("saas","software","technology","services")),
    "public-services":("Public information / services","Services","Public access information","#155e75","inquiry",("public services","government","community","accessibility")),
}
MODULE_FIELDS={"reservation":("date","time","party"),"appointment":("date","time"),"quantity":("quantity",),"inquiry":("message",)}
FIELD_HTML={
    "date":'<label>Requested date <input name="date" type="date" required></label>',
    "time":'<label>Requested time <input name="time" type="time" required></label>',
    "party":'<label>Party size <input name="party" type="number" min="1" max="20" value="2" required></label>',
    "quantity":'<label>Quantity <input name="quantity" type="number" min="1" max="100" value="1" required></label>',
    "message":'<label>Request details <textarea name="message" maxlength="500" required></textarea></label>',
}
def profile(industry):
    if not isinstance(industry,str) or industry not in PROFILES:
        raise ValueError("Unknown industry")
    label,catalog,info,accent,module,categories=PROFILES[industry]
    return dict(id=industry,label=label,catalog_label=catalog,information_label=info,accent=accent,module=module,categories=list(categories),fields=list(MODULE_FIELDS[module]))

def profiles():
    return [profile(key) for key in PROFILES]

def form_fields(industry):
    return "".join(FIELD_HTML[key] for key in profile(industry)["fields"])

def validate_details(industry,data):
    fields=profile(industry)["fields"]
    if set(data)!=set(fields) or any(not isinstance(v,str) for v in data.values()):
        raise ValueError("Invalid industry fields")
    result={}
    if "date" in fields:
        day=dt.date.fromisoformat(data["date"])
        when=dt.time.fromisoformat(data["time"])
        if when.tzinfo is not None or day<dt.date.today() or day>dt.date.today()+dt.timedelta(days=365):
            raise ValueError("Invalid requested date")
        result.update(date=day.isoformat(),time=when.isoformat(timespec="minutes"))
    for key,maximum in (("party",20),("quantity",100)):
        if key in fields:
            value=int(data[key])
            if not 1<=value<=maximum:
                raise ValueError("Invalid quantity")
            result[key]=value
    if "message" in fields:
        message=data["message"].strip()
        if not 1<=len(message)<=500:
            raise ValueError("Invalid request details")
        result["message"]=message
    return result
