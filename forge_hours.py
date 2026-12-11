"""Local business wall-clock operating hours, exceptions and booking grid."""
import datetime as dt
import re
DAYS=("mon","tue","wed","thu","fri","sat","sun")
def minute(value,end=False):
    if end and value=="24:00":
        return 1440
    if not isinstance(value,str) or not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d",value):
        raise ValueError("Use HH:MM")
    h,m=map(int,value.split(":"))
    return h*60+m
def windows(value):
    if not isinstance(value,list) or len(value)>8:
        raise ValueError("Invalid daily windows")
    result=[]
    for pair in value:
        if not isinstance(pair,list) or len(pair)!=2:
            raise ValueError("Invalid time window")
        a,b=minute(pair[0]),minute(pair[1],True)
        if a>=b:
            raise ValueError("Use same-day nonempty windows")
        result.append((a,b))
    result.sort()
    if any(a<prev for (_,prev),(a,_) in zip(result,result[1:])):
        raise ValueError("Overlapping operating windows")
    return [[f"{a//60:02}:{a%60:02}",f"{b//60:02}:{b%60:02}"] for a,b in result]
def weekly(value):
    if not isinstance(value,dict) or set(value)-set(DAYS):
        raise ValueError("Unknown weekday")
    return {key:windows(value[key]) for key in DAYS if key in value}
def normalize_hours(value,providers,module):
    if value is None:
        return None
    if module not in {"reservation","appointment"} or not isinstance(value,dict) or set(value)-{"weekly","exceptions","provider_weekly","step"}:
        raise ValueError("Invalid operating hours")
    week=weekly(value.get("weekly",{}))
    exceptions=value.get("exceptions",{})
    if not isinstance(exceptions,dict) or len(exceptions)>366:
        raise ValueError("Invalid date exceptions")
    for day in exceptions:
        if dt.date.fromisoformat(day).isoformat()!=day:
            raise ValueError("Use ISO dates")
    provider=value.get("provider_weekly",{})
    if not isinstance(provider,dict) or set(provider)-set(providers):
        raise ValueError("Unknown provider schedule")
    step=value.get("step",15)
    if type(step) is not int or not 1<=step<=120:
        raise ValueError("Invalid booking step")
    return {"weekly":week,"exceptions":{k:windows(v) for k,v in exceptions.items()},"provider_weekly":{k:weekly(v) for k,v in provider.items()},"step":step}
def check_hours(start,end,hours,provider=None,now=None):
    now=dt.datetime.now() if now is None else now
    if start<now:
        raise ValueError("Requested time is in the past")
    if hours is None:
        return
    if start.date()!= (end-dt.timedelta(microseconds=1)).date():
        raise ValueError("Booking crosses business day")
    day=start.date()
    key=DAYS[day.weekday()]
    a=start.hour*60+start.minute
    b=int((end-dt.datetime.combine(day,dt.time())).total_seconds()/60)
    def fits(ranges):
        return any(minute(x)<=a and b<=minute(y,True) for x,y in ranges)
    if a%hours["step"]:
        raise ValueError("Requested time is outside booking grid")
    if not fits(hours["exceptions"].get(day.isoformat(),hours["weekly"].get(key,[]))):
        raise ValueError("Outside business operating hours")
    if provider in hours["provider_weekly"] and not fits(hours["provider_weekly"][provider].get(key,[])):
        raise ValueError("Outside provider operating hours")
