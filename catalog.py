"""Curated functional pins, not physical package pin numbers. No vendor model claims."""
EXTRA={}
def add(t,name,cat,prefix,pins,value,unit,image,model,desc,symbol=None,alias=None,scale=1):
 EXTRA[t]=dict(name=name,category=cat,prefix=prefix,pins=pins.split('|') if pins else [],value=value,unit=unit,image=image,model=model,desc=desc,symbol=symbol or t,supported=bool(alias),alias=alias,scale=scale)
add('dc','منبع تغذیه DC','منابع','V','+|−',5,'V','power','power','ولتاژ ثابت ایجاد می‌کند؛ خروجی مثبت و منفی را به مدار وصل کنید.','battery','battery')
add('electrolytic','خازن الکترولیتی','خازن و سلف','CE','+|−',100,'µF','electrolytic','electrolytic','انرژی ذخیره می‌کند و معمولاً برای صاف کردن تغذیه است؛ قطب مثبت را به ولتاژ بالاتر وصل کنید.','capacitor','capacitor',1000)
add('filmcap','خازن فیلمی','خازن و سلف','CF','1|2',1,'µF','capacitor','film','برای فیلتر و مدارهای تشدید مناسب است و قطب ندارد.','capacitor','capacitor',1000)
add('inductor','سلف ثابت','خازن و سلف','LF','1|2',100,'µH','inductor','inductor','انرژی در میدان مغناطیسی ذخیره می‌کند؛ برخلاف کویل جست‌وجو، هدف سه‌بعدی روی این قطعه اثر داده نمی‌شود.','coil','inductor')
add('pot','پتانسیومتر','مقاومتی','RV','1|W|2',10000,'Ω','pot','pot','دو سر مقاومت و یک پایه جاروبک دارد. موقعیت جاروبک را در تنظیمات قطعه از صفر تا صد درصد تغییر دهید.','pot','pot')
add('trimpot','تریمر تنظیم دقیق','مقاومتی','RT','1|W|2',2500,'Ω','trimpot','trimpot','برای تنظیم آستانه یا حساسیت؛ جاروبک را به مسیر تنظیم وصل کنید. موقعیت جاروبک در تنظیمات قطعه قابل تغییر است.','pot','pot')
add('ledgreen','LED سبز','دیود و نور','LG','A +|K −',2.2,'Vf','ledgreen','ledgreen','مانند LED قرمز؛ مقاومت محدودکننده جریان و قطب درست لازم است.','led','led')
add('ledblue','LED آبی','دیود و نور','LB','A +|K −',3.1,'Vf','ledblue','ledblue','افت ولتاژ بیشتر از بسیاری از LEDهای قرمز دارد؛ جریان باید محدود شود.','led','led')
add('button','شستی دو کنتاکت','کنترل','PB','1|2',0,'0/1','button','button','کلید لحظه‌ای؛ مقدار ۱ برای حالت فشرده و ۰ برای رها شده.','switch','switch')
add('rocker','کلید راکر','کنترل','SR','1|2',1,'0/1','rocker','switch','برای قطع و وصل یک مسیر الکتریکی.','switch','switch')
add('ldr','مقاومت نوری LDR','حسگر','RL','1|2',10000,'Ω','ldr','ldr','مقاومت تابع نور است؛ این مدل فقط مقاومت دستی ثابت را محاسبه می‌کند.','resistor','resistor')
add('thermistor','ترمیستور NTC','حسگر','TH','1|2',10000,'Ω','thermistor','ceramic','مقاومت با دما تغییر می‌کند؛ در این مدل مقدار به صورت دستی تنظیم می‌شود.','resistor','resistor')
add('voltmeter','ولت‌متر DC','ابزار','VM','+|−',10000000,'Ω in','panel_voltmeter','panelmeter','دو سر نقطه مورد نظر را به ورودی وصل کنید؛ مقدار ولتاژ در نتایج مهندسی نمایش داده می‌شود. مدل بار ورودی مقاومتی است.','meter','resistor')
# The semiconductor entries below have limited DC models; remaining entries without an alias are design/learning only until a model is added.
add('diode','دیود سیگنال 1N4148','دیود و نور','D','A|K',.7,'Vf','diode','diode','مدل تقریبی پیوند PN برای تحلیل نقطه‌کار DC؛ در بایاس مستقیم جریان عبور می‌دهد و نوار بدنه کاتد است.','diode','diode')
add('zener','دیود زنر 3.9V','دیود و نور','ZD','A|K',3.9,'Vz','zener','diode','مدل تقریبی شکست معکوس؛ برای تثبیت ولتاژ به مقاومت محدودکننده جریان نیاز دارد.','zener','zener')
add('schottky','دیود شاتکی','دیود و نور','DS','A|K',.35,'Vf','schottky','diode','مدل تقریبی دیود شاتکی با افت مستقیم کمتر.','diode','schottky')
add('bridge','پل دیود','دیود و نور','BR','AC1|AC2|+|−',1,'مدل','bridge','bridge','چهار دیود برای تبدیل AC به DC پالسی.')
add('bjt','ترانزیستور NPN BC547B','ترانزیستور','Q','B|C|E',200,'β','bjt','bjt','مدل آموزشی Ebers–Moll برای نقطه‌کار DC؛ جریان پایه B جریان کلکتور C به امیتر E را کنترل می‌کند. ترتیب فیزیکی پایه‌ها را از دیتاشیت قطعه واقعی بررسی کنید.','npn','bjt')
add('pnp','ترانزیستور PNP عمومی','ترانزیستور','QP','B|C|E',100,'β','pnp','bjt','مدل آموزشی PNP برای نقطه‌کار DC؛ جهت بایاس آن با NPN متفاوت است.','pnp','pnp')
add('mosfet','ماسفت کانال N','ترانزیستور','MN','G|D|S',10,'A','mosfet','mosfet','ولتاژ گیت نسبت به سورس رسانایی مسیر درین–سورس را کنترل می‌کند.','mosfet')
add('pmosfet','ماسفت کانال P','ترانزیستور','MP','G|D|S',10,'A','pmosfet','mosfet','با ولتاژ گیت مناسب نسبت به سورس هدایت می‌کند.','mosfet')
add('scr','تریستور SCR','ترانزیستور','SCR','G|A|K',1,'A','scr','mosfet','پس از تحریک گیت ممکن است تا قطع جریان روشن بماند.')
add('triac','تریاک','ترانزیستور','TR','G|MT1|MT2',1,'A','triac','mosfet','کلید نیمه‌هادی دوطرفه برای AC؛ این برنامه برای برق شهر اعتبار ندارد.')
add('opamp','آپ‌امپ عمومی','تراشه','U','IN+|IN−|V+|V−|OUT',1,'مدل','opamp','ic8','اختلاف ولتاژ ورودی‌ها را تقویت می‌کند؛ نوع واقعی و تغذیه باید مشخص شود.','amp')
add('comparator','مقایسه‌گر عمومی','تراشه','CMP','IN+|IN−|V+|V−|OUT',1,'مدل','opamp','ic8','دو ولتاژ را مقایسه می‌کند؛ بعضی مدل‌ها خروجی open-collector دارند.','amp')
add('timer555','تایمر NE555','تراشه','U','GND|TRIG|OUT|RESET|CTRL|THR|DIS|VCC',1,'مدل','timer555','ic8','برای ایجاد پالس و نوسان؛ خازن و مقاومت زمان‌بندی به پایه‌های مناسب وصل می‌شوند.')
add('regulator','رگولاتور 7805','منابع','VR','IN|GND|OUT',5,'V','regulator','mosfet','ولتاژ ۵ ولت تنظیم‌شده ایجاد می‌کند؛ ورودی و خازن‌های مناسب ضروری‌اند.')
add('relay','رله SPDT','کنترل','K','COIL1|COIL2|COM|NO|NC',5,'V','relay','relay','جریان سیم‌پیچ کنتاکت‌ها را تغییر می‌دهد؛ دیود هرزگرد برای تحریک DC معمولاً لازم است.')
add('fuse','فیوز شیشه‌ای','محافظت','F','1|2',1,'A','fuse','fuse','در جریان بیش از حد مدار را قطع می‌کند؛ زمان قطع به نوع فیوز بستگی دارد.','fuse')
add('transformer','ترانسفورماتور','خازن و سلف','T','P1|P2|S1|S2',1,'ratio','transformer','transformer','انتقال انرژی از سیم‌پیچ اولیه به ثانویه با میدان مغناطیسی.')
add('crystal','کریستال کوارتز','خازن و سلف','Y','1|2',16,'MHz','crystal','crystal','مرجع فرکانس پایدار در نوسان‌ساز؛ قطعه به تنهایی نوسان نمی‌سازد.')
add('speaker','بلندگو','صوتی','SP','+|−',8,'Ω','speaker','speaker','سیگنال الکتریکی متغیر را به صوت تبدیل می‌کند؛ به تقویت‌کننده مناسب نیاز دارد.')
add('microphone','میکروفون الکترت','صوتی','MIC','+|−',1,'مدل','microphone','mic','صوت را به سیگنال کوچک تبدیل می‌کند؛ معمولاً بایاس لازم دارد.')
add('photodiode','فتودیود','حسگر','PD','A|K',1,'مدل','photodiode','ledblue','نور را به جریان الکتریکی تبدیل می‌کند.','diode')
add('hall_sensor','حسگر هال عمومی','حسگر','H','VCC|GND|OUT',5,'V','hall_sensor','bjt','برای اندازه‌گیری میدان مغناطیسی؛ ترتیب پایه‌ها به مدل بستگی دارد.')
add('ultrasonic','ماژول HC-SR04','حسگر','US','VCC|TRIG|ECHO|GND',5,'V','ultrasonic','ultrasonic','فاصله را با زمان رفت و برگشت صوت اندازه می‌گیرد.')
add('optocoupler','اپتوکوپلر عمومی','تراشه','OP','A|K|C|E',1,'مدل','optocoupler','ic8','نور داخلی بین ورودی LED و ترانزیستور خروجی جداسازی ایجاد می‌کند.')
add('rgbled','LED RGB کاتد مشترک','دیود و نور','RGB','R|G|B|K',3,'Vf','ledblue','rgbled','سه LED با کاتد مشترک؛ هر رنگ به مقاومت مستقل نیاز دارد.')
add('lcd','LCD کاراکتری 1602','نمایشگر','LCD','VSS|VDD|VO|RS|RW|E|D0|D1|D2|D3|D4|D5|D6|D7|A|K',16,'ستون','lcd','lcd','نمایشگر متنی با رابط موازی؛ کنتراست و نور پس‌زمینه جداگانه تنظیم می‌شوند.')
add('display7','سون سگمنت کاتد مشترک','نمایشگر','SEG','a|b|c|d|e|f|g|dp|COM',1,'رقم','display7','display7','هر بخش یک LED است و به محدودکننده جریان نیاز دارد؛ پایه‌ها عملکردی هستند.')
add('servo','سرووموتور','کنترل','M','VCC|GND|PWM',5,'V','servo','servo','زاویه محور با پالس کنترلی تنظیم می‌شود.')
add('fan','فن DC','کنترل','FAN','+|−',12,'V','fan','fan','برای گردش هوا؛ قطب و ولتاژ تغذیه مهم است.')
add('oscilloscope','اسیلوسکوپ تک کانال','ابزار','OSC','TIP|GND',1,'کانال','oscilloscope','oscilloscope','شکل موج ولتاژ در زمان را نشان می‌دهد؛ در این نسخه فقط مدل آموزشی دارد.')
add('terminal','ترمینال دو خانه','اتصالات','J','1|2',2,'پین','terminal','terminal','اتصال مکانیکی سیم؛ خانه‌ها به هم متصل نیستند.')
add('usb','USB نوع A','اتصالات','USB','VBUS|D−|D+|GND',5,'V','usb','usb','تغذیه و داده USB را منتقل می‌کند؛ خطوط داده را به تغذیه وصل نکنید.')
add('microcontroller','میکروکنترلر نمونه ATmega328P DIP','تراشه','MC','RESET|PD0|PD1|PD2|PD3|PD4|VCC|GND|XTAL1|XTAL2|PD5|PD6|PD7|PB0|PB1|PB2|PB3|PB4|PB5|AVCC|AREF|GND2|PC0|PC1|PC2|PC3|PC4|PC5',28,'پین','microcontroller','ic16','اجرای برنامه و کنترل پایه‌ها؛ در این نسخه برنامه اجرا نمی‌شود و بسته سه‌بعدی تقریبی است.')

# Exact manufacturer variants added in v1.1. Parts without a validated electrical model
# remain available for schematic/3D/PCB design but are blocked from unsupported simulation.
add('diode4007','دیود یکسوساز 1N4007','دیود و نور','D4K','A|K',1.1,'Vf','diode','diode',
    'دیود یکسوساز ۱ آمپر؛ نوار بدنه کاتد را نشان می‌دهد. مدل الکتریکی از مدل عمومی دیود استفاده می‌کند.',
    'diode','diode')
EXTRA['diode4007']['modes']=['dc-op','spice','transient']
EXTRA['diode4007']['model_note']='مدل عمومی دیود؛ مشخصات جریان/ولتاژ باید از دیتاشیت 1N4007 کنترل شود.'
add('lm358n','آپ‌امپ دوگانه LM358N','تراشه','U358',
    'خروجی ۱|ورودی معکوس ۱|ورودی غیرمعکوس ۱|تغذیه منفی|ورودی غیرمعکوس ۲|ورودی معکوس ۲|خروجی ۲|تغذیه مثبت',
    1,'مدل','opamp','ic8',
    'دو تقویت‌کننده عملیاتی مستقل در بسته PDIP-8. مدل الکتریکی اختصاصی این شماره‌قطعه هنوز فعال نیست؛ برای طراحی و مونتاژ استفاده کنید.',
    'ic8',None)
add('lm393p','مقایسه‌گر دوگانه LM393P','تراشه','U393',
    'خروجی ۱|ورودی معکوس ۱|ورودی غیرمعکوس ۱|زمین|ورودی غیرمعکوس ۲|ورودی معکوس ۲|خروجی ۲|تغذیه مثبت',
    1,'مدل','opamp','ic8',
    'مقایسه‌گر دوگانه با خروجی کلکتور باز؛ مقاومت Pull-up خارجی لازم است. مدل الکتریکی اختصاصی این شماره‌قطعه هنوز فعال نیست.',
    'ic8',None)
add('regulator7805','رگولاتور خطی 7805','منابع','VR78',
    'ورودی|زمین|خروجی ۵ ولت',
    5,'V','regulator','regulator',
    'رگولاتور خطی مثبت ۵ ولت در بسته TO-220. برای طراحی واقعی افت ولتاژ، توان تلفاتی و هیت‌سینک باید محاسبه شوند.',
    'regulator',None)

BASE_DESC={
'ac':('منابع','منبع سینوسی ایده‌آل، انرژی AC برای تحریک شبکه RLC ایجاد می‌کند؛ معادل نوسان‌ساز واقعی نیست.'),
'battery':('منابع','منبع DC؛ قطب مثبت انرژی مدار را تأمین می‌کند و منفی مسیر برگشت است.'),
'resistor':('مقاومتی','محدودکردن جریان یا تبدیل جریان به افت ولتاژ. مقدار مناسب به نقش آن در شبکه بستگی دارد.'),
'capacitor':('خازن و سلف','ذخیره بار و تغییر امپدانس با فرکانس؛ با کویل مدار تشدید تشکیل می‌دهد.'),
'coil':('خازن و سلف','جریان AC میدان مغناطیسی ایجاد می‌کند؛ هدف رسانا امپدانس را تغییر می‌دهد. هندسه و اندوکتانس باید اندازه‌گیری شوند.'),
'switch':('کنترل','مسیر را باز یا بسته می‌کند؛ ۱ بسته، ۰ باز.'),
'detector':('تراشه','مدل رفتاری ایده‌آل؛ دامنه بین ورودی‌ها را با آستانه مقایسه می‌کند. قطعه تجاری واقعی نیست.'),
'led':('دیود و نور','جریان مستقیم از آند به کاتد موجب نور می‌شود؛ مقاومت محافظ یا منبع جریان لازم است.'),
'buzzer':('صوتی','بیزر فعال با تغذیه DC؛ مدل مقاومت معادل و صدای رایانه است.')}
def extend(parts):
 for k,(cat,desc) in BASE_DESC.items():parts[k].update(category=cat,desc=desc,symbol=k,supported=True,alias=k,scale=1)
 parts.update(EXTRA)

# Nonlinear semiconductor models are available in the dedicated DC operating-point solver
# and in the generated SPICE netlist. They are intentionally not part of the linear AC solver.
for _t in ('diode','zener','schottky','bjt','pnp'):
    EXTRA[_t]['modes']=['dc-op','spice']
    EXTRA[_t]['model_note']='مدل عمومی آموزشی؛ جایگزین مدل رسمی سازنده یا اندازه‌گیری قطعه نیست.'

# New cumulative v0.7 models: simplified enhancement MOSFETs for transient switching only.
for _t in ("mosfet", "pmosfet"):
    EXTRA[_t]["alias"] = _t
    EXTRA[_t]["supported"] = True
    EXTRA[_t]["modes"] = ["transient", "spice"]
    EXTRA[_t]["value"] = 20.0  # mA/V^2
    EXTRA[_t]["unit"] = "mA/V²"
    EXTRA[_t]["model_note"] = "مدل کانال افزایشی ساده؛ فاقد بار گیت، دیود بدنه، اثر دما و مدل سازنده."
