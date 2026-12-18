"""Design suggestions layered on topology checks; recommendations are not sign-off."""
from engine import PARTS

def suggestions(project):
    parts=project.get("parts",[]);wires=project.get("wires",[])
    by={p["id"]:p for p in parts}
    parent={(p["id"],i):(p["id"],i) for p in parts for i in range(len(PARTS[p["type"]]["pins"]))}
    def root(k):
        while parent[k]!=k:
            parent[k]=parent[parent[k]];k=parent[k]
        return k
    for w in wires:
        a=(w["a"],w["pa"]);b=(w["b"],w["pb"])
        if a in parent and b in parent:parent[root(a)]=root(b)
    out=[]
    def add(code,level,title,detail,ids=()):
        out.append(dict(code=code,level=level,title=title,detail=detail,parts=list(ids)))
    if not any(p["type"] in ("battery","dc","ac","pulse") for p in parts):
        add("no_source","block","منبع انرژی وجود ندارد","یک باتری یا منبع سیگنال به پروژه اضافه کنید.")
    for p in parts:
        t=p["type"];ident=p["id"];fa=PARTS[t].get('name_fa',PARTS[t]['name'])
        if t in ("led","ledgreen","ledblue","rgbled"):
            neighbours={w["b"] if w["a"]==ident else w["a"] for w in wires if w["a"]==ident or w["b"]==ident}
            if not any(by[n]["type"]=="resistor" for n in neighbours if n in by):
                add("led_resistor","warning",f"{fa} {ident}: مقاومت سری مستقیم پیدا نشد","برای محدود کردن جریان LED از مقاومت سری یا درایور جریان استفاده کنید؛ توپولوژی شاخه را نیز بررسی کنید.",[ident])
        if t in ("bjt","pnp"):
            gate=root((ident,0))
            netparts={pid for (pid,pin),r in parent.items() if r==gate and pid!=ident}
            if not any(by[x]["type"]=="resistor" for x in netparts):
                add("bjt_base_resistor","warning",f"{fa} {ident}: مقاومت پایه ممکن است وجود نداشته باشد","جریان پایه باید محدود شود. مقدار مقاومت را با جریان کلکتور و بهره واقعی ترانزیستور محاسبه کنید.",[ident])
        if t in ("mosfet","pmosfet"):
            gate=root((ident,0))
            netparts={pid for (pid,pin),r in parent.items() if r==gate and pid!=ident}
            if not netparts:
                add("mosfet_gate_open","block",f"{fa} {ident}: گیت شناور است","گیت را به درایور کنترل وصل کنید و برای حالت خاموش، مقاومت pull-down یا pull-up مناسب در نظر بگیرید.",[ident])
            elif not any(by[x]["type"]=="resistor" for x in netparts):
                add("mosfet_gate_resistor","info",f"{fa} {ident}: مقاومت گیت بررسی شود","برای محدود کردن جریان شارژ گیت و کنترل ringing معمولاً مقاومت سری گیت بررسی می‌شود.",[ident])
            if not any(w["a"]==ident and w["pa"]==0 and by.get(w["b"],{}).get("type")=="resistor" or w["b"]==ident and w["pb"]==0 and by.get(w["a"],{}).get("type")=="resistor" for w in wires):
                add("mosfet_pull","warning",f"{fa} {ident}: مقاومت بالاکش/پایین‌کش گیت بررسی شود","برای جلوگیری از روشن شدن ناخواسته هنگام شناور بودن گیت، مقاومت مناسب بین Gate و Source را بررسی کنید.",[ident])
    coils=[p for p in parts if p["type"]=="coil"]
    if coils and not project.get("couplings"):
        add("no_coupling","info","تزویج مغناطیسی تعریف نشده","اگر کویل جست‌وجو و سیم‌پیچ فیدبک دارید، ارتباط مغناطیسی را با ضریب k تعریف کنید؛ این اتصال سیمی نیست.",[p["id"] for p in coils])
    if any(p["type"] in ("bjt","pnp","mosfet","pmosfet") for p in parts) and not any(p["type"]=="capacitor" for p in parts):
        add("decoupling","info","خازن بای‌پس تغذیه بررسی شود","در مدار واقعی معمولاً خازن بای‌پس نزدیک پایه تغذیه قطعات فعال قرار می‌گیرد.",[])
    if not out:
        add("general","info","پیشنهاد ساختاری خاصی پیدا نشد","این بررسی فقط قواعد اولیه را پوشش می‌دهد و جایگزین شبیه‌سازی، دیتاشیت و بازبینی مهندسی نیست.")
    return {"suggestions":out,"count":len(out),"disclaimer":"پیشنهادها مبتنی بر قواعد هستند؛ عدم نمایش هشدار به معنی تأیید کامل مدار نیست."}
