"""Curated manufacturer datasheet registry.
Only exact manufacturer documents are marked as datasheets; generic component families
are explicitly reported as requiring an exact MPN before a datasheet can be trusted.
"""
from copy import deepcopy

DATASHEETS = {
    "BC547B_ONSEMI": {
        "id": "BC547B_ONSEMI", "type": "bjt", "package_id": "BC547B_ONSEMI_TO92",
        "name_fa": "ترانزیستور BC547B", "manufacturer": "onsemi",
        "mpn": "BC547B", "package": "TO-92 Case 29-11 Style 17",
        "datasheet_url": "https://www.onsemi.com/pub/Collateral/BC546-D.PDF",
        "product_url": "https://www.onsemi.com/pub/Collateral/BC546-D.PDF",
        "revision": "Rev. 8 (Aug 2021)", "status": "manufacturer_document",
        "note_fa": "نقشه بسته و ترتیب پایه ۱=کلکتور، ۲=بیس، ۳=امیتر در سند onsemi."
    },
    "1N4148_VISHAY": {
        "id": "1N4148_VISHAY", "type": "diode", "package_id": "1N4148_VISHAY_DO35",
        "name_fa": "دیود سیگنال 1N4148", "manufacturer": "Vishay",
        "mpn": "1N4148", "package": "DO-35 / DO-204AH",
        "datasheet_url": "https://www.vishay.com/docs/81857/1n4148.pdf",
        "product_url": "https://www.vishay.com/docs/81857/1n4148.pdf",
        "revision": "", "status": "manufacturer_document",
        "note_fa": "قطب کاتد با نوار بدنه مشخص می‌شود؛ گام پایه فوت‌پرینت انتخاب طراحی است."
    },
    "NE555P_TI": {
        "id": "NE555P_TI", "type": "timer555", "package_id": "NE555P_TI_PDIP8",
        "name_fa": "تایمر NE555P", "manufacturer": "Texas Instruments",
        "mpn": "NE555P", "package": "PDIP-8 (P)",
        "datasheet_url": "https://www.ti.com/lit/ds/symlink/ne555.pdf",
        "product_url": "https://www.ti.com/product/NE555",
        "revision": "SLFS022K · Rev. K (Mar 2026)", "status": "manufacturer_document",
        "note_fa": "جدول پایه‌ها و نقشه بسته PDIP-8 در دیتاشیت TI."
    },
    "IRLZ44NPBF_INFINEON": {
        "id": "IRLZ44NPBF_INFINEON", "type": "mosfet", "package_id": "IRLZ44N_INFINEON_TO220AB",
        "name_fa": "ماسفت IRLZ44NPbF", "manufacturer": "Infineon Technologies",
        "mpn": "IRLZ44NPbF", "package": "TO-220",
        "datasheet_url": "https://www.infineon.com/assets/row/public/documents/24/49/infineon-irlz44n-datasheet-en.pdf",
        "product_url": "https://www.infineon.com/part/IRLZ44N",
        "revision": "Rev. 2.1 (Aug 2026)", "status": "manufacturer_document_with_notice",
        "note_fa": "دیتاشیت Rev. 2.1 پایه‌های G، D، S و بسته TO-220 را نشان می‌دهد. نقشه TO-220AB در سند پایه ۴/زبانه را Drain نشان می‌دهد. PDF یک notice حقوقی درباره وضعیت عرضه دارد، درحالی‌که صفحه محصول Infineon وضعیت Active را نشان می‌دهد؛ شماره سفارش/وضعیت تأمین را هنگام خرید بررسی کنید."
    },
    "LM358N_TI": {
        "id": "LM358N_TI", "type": "lm358n", "package_id": "LM358N_TI_PDIP8",
        "name_fa": "آپ‌امپ دوگانه LM358N", "manufacturer": "Texas Instruments",
        "mpn": "LM358N/NOPB", "package": "PDIP-8 (P)",
        "datasheet_url": "https://www.ti.com/lit/ds/symlink/lm358-n.pdf",
        "product_url": "https://www.ti.com/product/LM358-N/part-details/LM358N/NOPB",
        "revision": "Rev. J (Mar 2022)", "status": "manufacturer_document",
        "note_fa": "دو آپ‌امپ مستقل؛ بسته PDIP-8. مدل شبیه‌سازی اختصاصی هنوز در نرم‌افزار فعال نیست."
    },
    "LM393P_TI": {
        "id": "LM393P_TI", "type": "lm393p", "package_id": "LM393P_TI_PDIP8",
        "name_fa": "مقایسه‌گر دوگانه LM393P", "manufacturer": "Texas Instruments",
        "mpn": "LM393P", "package": "PDIP-8 (P)",
        "datasheet_url": "https://www.ti.com/lit/ds/symlink/lm393.pdf",
        "product_url": "https://www.ti.com/product/LM393/part-details/LM393P",
        "revision": "Rev. AH (Apr 2025)", "status": "manufacturer_document",
        "note_fa": "دو مقایسه‌گر با خروجی کلکتور باز؛ به مقاومت بالاکش نیاز دارند."
    },
    "LM7805_TI": {
        "id": "LM7805_TI", "type": "regulator7805", "package_id": "LM7805_TI_TO220",
        "name_fa": "رگولاتور خطی خانواده 7805", "manufacturer": "Texas Instruments",
        "mpn": "LM7805 family · NDE", "package": "TO-220 (NDE)",
        "datasheet_url": "https://www.ti.com/lit/ds/symlink/lm7800.pdf",
        "product_url": "https://www.ti.com/product/LM7800",
        "revision": "SNOSBT0L · Rev. L", "status": "manufacturer_family_document",
        "note_fa": "سند خانواده LM340/LM7805 است؛ شماره سفارش دقیق و سازنده قطعه خریداری‌شده را تطبیق دهید."
    },
    "1N4007_VISHAY": {
        "id": "1N4007_VISHAY", "type": "diode4007", "package_id": "1N4007_VISHAY_DO41",
        "name_fa": "دیود یکسوساز 1N4007", "manufacturer": "Vishay",
        "mpn": "1N4007", "package": "DO-41 / DO-204AL",
        "datasheet_url": "https://www.vishay.com/docs/88503/1n4001.pdf",
        "product_url": "https://www.vishay.com/docs/88503/1n4001.pdf",
        "revision": "Document 88503 · Rev. 29-Apr-2020", "status": "manufacturer_document",
        "note_fa": "دیتاشیت خانواده 1N4001 تا 1N4007؛ نوار رنگی سمت کاتد را مشخص می‌کند."
    }
}


MANUFACTURER_CATALOGS = {
    "resistor": {"manufacturer":"Vishay","url":"https://www.vishay.com/en/resistors/","label_fa":"کاتالوگ مقاومت‌های Vishay"},
    "capacitor": {"manufacturer":"Murata","url":"https://www.murata.com/en-global/products/capacitor","label_fa":"کاتالوگ خازن‌های Murata"},
    "electrolytic": {"manufacturer":"Panasonic Industry","url":"https://industrial.panasonic.com/ww/products/capacitors","label_fa":"کاتالوگ خازن‌های Panasonic"},
    "filmcap": {"manufacturer":"Vishay","url":"https://www.vishay.com/en/capacitors/","label_fa":"کاتالوگ خازن‌های Vishay"},
    "inductor": {"manufacturer":"TDK","url":"https://product.tdk.com/en/products/inductor/index.html","label_fa":"کاتالوگ سلف‌های TDK"},
    "coil": {"manufacturer":"TDK","url":"https://product.tdk.com/en/products/inductor/index.html","label_fa":"مرجع سلف و کویل TDK"},
    "transformer": {"manufacturer":"TDK","url":"https://product.tdk.com/en/products/transformer/index.html","label_fa":"کاتالوگ ترانسفورماتورهای TDK"},
    "crystal": {"manufacturer":"TDK","url":"https://product.tdk.com/en/products/crystal/index.html","label_fa":"کاتالوگ کریستال‌های TDK"},
    "pot": {"manufacturer":"Bourns","url":"https://www.bourns.com/products/potentiometers","label_fa":"کاتالوگ پتانسیومترهای Bourns"},
    "trimpot": {"manufacturer":"Bourns","url":"https://www.bourns.com/products/trimmers","label_fa":"کاتالوگ تریمرهای Bourns"},
    "bjt": {"manufacturer":"onsemi","url":"https://www.onsemi.com/products/discrete-power-modules/bipolar-transistors","label_fa":"کاتالوگ ترانزیستورهای onsemi"},
    "pnp": {"manufacturer":"onsemi","url":"https://www.onsemi.com/products/discrete-power-modules/bipolar-transistors","label_fa":"کاتالوگ ترانزیستورهای PNP onsemi"},
    "mosfet": {"manufacturer":"Infineon","url":"https://www.infineon.com/products/power/mosfet","label_fa":"کاتالوگ MOSFETهای Infineon"},
    "pmosfet": {"manufacturer":"Infineon","url":"https://www.infineon.com/products/power/mosfet","label_fa":"کاتالوگ MOSFETهای کانال P"},
    "diode": {"manufacturer":"Vishay","url":"https://www.vishay.com/en/diodes/","label_fa":"کاتالوگ دیودهای Vishay"},
    "diode4007": {"manufacturer":"Vishay","url":"https://www.vishay.com/docs/88503/1n4001.pdf","label_fa":"دیتاشیت خانواده 1N4001 تا 1N4007"},
    "zener": {"manufacturer":"Vishay","url":"https://www.vishay.com/en/diodes/zener-diodes/","label_fa":"کاتالوگ دیودهای زنر"},
    "schottky": {"manufacturer":"Vishay","url":"https://www.vishay.com/en/diodes/schottky-diodes/","label_fa":"کاتالوگ دیودهای شاتکی"},
    "bridge": {"manufacturer":"Vishay","url":"https://www.vishay.com/en/diodes/","label_fa":"کاتالوگ پل‌های یکسوساز"},
    "led": {"manufacturer":"Vishay","url":"https://www.vishay.com/en/leds/","label_fa":"کاتالوگ LEDهای Vishay"},
    "ledgreen": {"manufacturer":"Vishay","url":"https://www.vishay.com/en/leds/","label_fa":"کاتالوگ LEDهای سبز"},
    "ledblue": {"manufacturer":"Vishay","url":"https://www.vishay.com/en/leds/","label_fa":"کاتالوگ LEDهای آبی"},
    "rgbled": {"manufacturer":"Vishay","url":"https://www.vishay.com/en/leds/","label_fa":"کاتالوگ LEDهای RGB"},
    "photodiode": {"manufacturer":"Vishay","url":"https://www.vishay.com/en/optical-sensors/","label_fa":"کاتالوگ حسگرهای نوری"},
    "optocoupler": {"manufacturer":"Vishay","url":"https://www.vishay.com/en/optocouplers/","label_fa":"کاتالوگ اپتوکوپلرهای Vishay"},
    "opamp": {"manufacturer":"Texas Instruments","url":"https://www.ti.com/amplifier-circuit/op-amps/overview.html","label_fa":"کاتالوگ آپ‌امپ‌های TI"},
    "lm358n": {"manufacturer":"Texas Instruments","url":"https://www.ti.com/product/LM358-N","label_fa":"صفحه محصول LM358N"},
    "comparator": {"manufacturer":"Texas Instruments","url":"https://www.ti.com/amplifier-circuit/comparators/overview.html","label_fa":"کاتالوگ مقایسه‌گرهای TI"},
    "lm393p": {"manufacturer":"Texas Instruments","url":"https://www.ti.com/product/LM393","label_fa":"صفحه محصول LM393"},
    "timer555": {"manufacturer":"Texas Instruments","url":"https://www.ti.com/product/NE555","label_fa":"صفحه محصول NE555"},
    "regulator": {"manufacturer":"Texas Instruments","url":"https://www.ti.com/power-management/linear-regulators/overview.html","label_fa":"کاتالوگ رگولاتورهای خطی TI"},
    "regulator7805": {"manufacturer":"Texas Instruments","url":"https://www.ti.com/product/LM7800","label_fa":"صفحه خانواده LM7805"},
    "relay": {"manufacturer":"Omron","url":"https://components.omron.com/us-en/products/relays","label_fa":"کاتالوگ رله‌های Omron"},
    "fuse": {"manufacturer":"Littelfuse","url":"https://www.littelfuse.com/products/fuses","label_fa":"کاتالوگ فیوزهای Littelfuse"},
    "thermistor": {"manufacturer":"TDK","url":"https://product.tdk.com/en/products/sensor/ntc/index.html","label_fa":"کاتالوگ ترمیستورهای TDK"},
    "hall_sensor": {"manufacturer":"Allegro MicroSystems","url":"https://www.allegromicro.com/en/products/sense","label_fa":"کاتالوگ حسگرهای اثر هال"},
    "ultrasonic": {"manufacturer":"Murata","url":"https://www.murata.com/en-global/products/sensor/ultrasonic","label_fa":"کاتالوگ حسگرهای فراصوت Murata"},
    "buzzer": {"manufacturer":"Murata","url":"https://www.murata.com/en-global/products/sound","label_fa":"کاتالوگ بیزرهای Murata"},
    "speaker": {"manufacturer":"Murata","url":"https://www.murata.com/en-global/products/sound","label_fa":"کاتالوگ قطعات صوتی Murata"},
    "microphone": {"manufacturer":"Murata","url":"https://www.murata.com/en-global/products/sound","label_fa":"کاتالوگ میکروفون‌های Murata"},
    "microcontroller": {"manufacturer":"Microchip","url":"https://www.microchip.com/en-us/products/microcontrollers-and-microprocessors","label_fa":"کاتالوگ میکروکنترلرهای Microchip"},
    "terminal": {"manufacturer":"Phoenix Contact","url":"https://www.phoenixcontact.com/en-us/products/connectors","label_fa":"کاتالوگ کانکتورهای Phoenix Contact"},
    "usb": {"manufacturer":"TE Connectivity","url":"https://www.te.com/usa-en/products/connectors/usb-connectors.html","label_fa":"کاتالوگ کانکتورهای USB"},
    "lcd": {"manufacturer":"Newhaven Display","url":"https://newhavendisplay.com/","label_fa":"کاتالوگ نمایشگرهای Newhaven"},
    "display7": {"manufacturer":"Kingbright","url":"https://www.kingbrightusa.com/","label_fa":"کاتالوگ نمایشگرهای Kingbright"},
    "servo": {"manufacturer":"TowerPro","url":"https://www.towerpro.com.tw/","label_fa":"کاتالوگ سرووهای TowerPro"},
    "fan": {"manufacturer":"Sunon","url":"https://www.sunon.com/en/","label_fa":"کاتالوگ فن‌های Sunon"},
    "switch": {"manufacturer":"C&K","url":"https://www.ckswitches.com/","label_fa":"کاتالوگ کلیدهای C&K"},
    "button": {"manufacturer":"C&K","url":"https://www.ckswitches.com/","label_fa":"کاتالوگ شستی‌های C&K"},
    "rocker": {"manufacturer":"C&K","url":"https://www.ckswitches.com/","label_fa":"کاتالوگ کلیدهای راکری C&K"},
    "battery": {"manufacturer":"Panasonic","url":"https://industrial.panasonic.com/ww/products/batteries","label_fa":"کاتالوگ باتری‌های Panasonic"}
}
SIMULATOR_ONLY_TYPES = {"ac","dc","pulse","detector","voltmeter","oscilloscope"}

TYPE_HINTS = {
    "resistor": "برای مقاومت باید سازنده، سری، مقدار، توان و پکیج (مثلاً 1/4W axial یا 0805) مشخص شود.",
    "capacitor": "برای خازن باید فناوری، ظرفیت، ولتاژ، تلرانس، سری سازنده و ابعاد دقیق مشخص شود.",
    "coil": "برای کویل سفارشی دیتاشیت عمومی وجود ندارد؛ مشخصات سیم، هسته، دور، هندسه و اندازه‌گیری L/R لازم است.",
    "inductor": "برای سلف ثابت شماره‌قطعه، جریان اشباع، DCR، پکیج و دیتاشیت سازنده لازم است.",
    "led": "برای LED باید شماره‌قطعه، رنگ، جریان نامی، Vf، قطر بدنه و گام پایه مشخص شود.",
    "pnp": "برای ترانزیستور PNP، شماره‌قطعه دقیق لازم است؛ TO-92 به‌تنهایی پین‌اوت را تعیین نمی‌کند.",
    "opamp": "آپ‌امپ عمومی یک نماد آموزشی است؛ قطعه واقعی مثل LM358، TL072 یا مدل دیگر را انتخاب کنید.",
    "comparator": "مقایسه‌گرها ممکن است خروجی push-pull یا open-collector داشته باشند؛ شماره‌قطعه دقیق لازم است."
}

TYPE_HINTS.update({
    "ac": "منبع AC در این محیط یک منبع ایده‌آل شبیه‌سازی است، نه قطعه فیزیکی؛ برای منبع واقعی باید مدل و سازنده مشخص شود.",
    "dc": "منبع DC در این محیط یک منبع ایده‌آل شبیه‌سازی است، نه باتری یا آداپتور با شماره‌قطعه مشخص.",
    "pulse": "مولد پالس یک ابزار شبیه‌سازی است؛ دیتاشیت سازنده ندارد مگر اینکه آن را با IC یا ماژول واقعی جایگزین کنید.",
    "detector": "بلوک آشکارساز در حال حاضر نماد/بلوک آموزشی است؛ برای قطعه واقعی شماره‌قطعه آشکارساز یا مقایسه‌گر را انتخاب کنید.",
    "voltmeter": "ولت‌متر مجازی ابزار اندازه‌گیری نرم‌افزار است، نه قطعه الکترونیکی نصب‌شونده روی برد.",
    "oscilloscope": "اسیلوسکوپ مجازی ابزار اندازه‌گیری نرم‌افزار است، نه قطعه نصب‌شونده روی PCB.",
    "coil": "کویل جست‌وجو معمولاً سفارشی است؛ دیتاشیت ساخت باید شامل قطر، تعداد دور، قطر سیم، هسته، مقاومت DC و اندوکتانس اندازه‌گیری‌شده باشد.",
    "ldr": "برای LDR باید سازنده، شماره‌قطعه، مقاومت روشن/تاریک، پاسخ طیفی، توان و ابعاد مشخص شود."
})

def datasheets_by_type():
    out = {}
    for rec in DATASHEETS.values():
        out.setdefault(rec["type"], []).append(deepcopy(rec))
    for typ, rows in out.items():
        rows.sort(key=lambda x: x["mpn"])
    return out

def manufacturer_catalogs_by_type():
    return deepcopy(MANUFACTURER_CATALOGS)

def catalog():
    return {"records": [deepcopy(x) for x in DATASHEETS.values()],
            "manufacturer_catalogs_by_type": manufacturer_catalogs_by_type(),
            "simulator_only_types": sorted(SIMULATOR_ONLY_TYPES),
            "type_hints_fa": deepcopy(TYPE_HINTS),
            "note_fa": "۸ رکورد دیتاشیت دقیق و ۵۱ لینک کاتالوگ رسمی سازندگان ثبت شده‌اند؛ بازکردن لینک‌ها به اینترنت نیاز دارد. قطعات عمومی بدون شماره‌قطعه دقیق دیتاشیت یکتا ندارند."}

def for_part(part):
    typ = part.get("type")
    package_id = part.get("package_id")
    matches = [deepcopy(x) for x in DATASHEETS.values()
               if x["type"] == typ and (not package_id or x["package_id"] == package_id)]
    return matches
