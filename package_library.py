"""Package geometry and physical pin mapping database.

Profiles explicitly distinguish manufacturer/datasheet-backed entries from generic
teaching estimates. All dimensions are millimetres. PCB pad pitch may be a chosen
footprint convention when not directly specified by the component datasheet.
"""
from copy import deepcopy

PACKAGES = {
    "BC547B_ONSEMI_TO92": {
        "id": "BC547B_ONSEMI_TO92", "name_fa": "ترانزیستور BC547B در بسته TO-92 (onsemi)",
        "shape": "to92", "body_w": 5.20, "body_h": 4.19, "body_height_mm": 5.33,
        "body_thickness_mm": 4.19, "lead_pitch_mm": 1.27, "lead_span_mm": 2.54,
        "lead_width_mm": 0.53, "pad": 1.0, "drill": 0.6,
        "pads": [[-1.27, 0], [0, 0], [1.27, 0]],
        "physical_to_logical": [1, 0, 2], "physical_pin_names_fa": ["کلکتور", "بیس", "امیتر"],
        "pin_numbers": [1, 2, 3], "pin_number_kind": "manufacturer_pin", "pinout_verified": True, "verified": True,
        "manufacturer": "onsemi", "part_number": "BC547B", "package_name": "TO-92 Case 29-11 Style 17",
        "source": "https://www.onsemi.com/pub/Collateral/BC546-D.PDF",
        "source_note_fa": "ابعاد بدنه و شماره پایه‌ها از نقشه Case 29-11 Style 17؛ پایه ۱ کلکتور، ۲ بیس، ۳ امیتر.",
        "caveat_fa": "جهت مشاهده از روبه‌روی سطح تخت و پایه‌ها رو به پایین است. سازنده یا پکیج متفاوت ممکن است آرایش دیگری داشته باشد."
    },
    "1N4148_VISHAY_DO35": {
        "id": "1N4148_VISHAY_DO35", "name_fa": "دیود 1N4148 در بسته شیشه‌ای DO-35 (Vishay)",
        "shape": "do35", "body_w": 3.4, "body_h": 1.75, "body_height_mm": 1.75,
        "body_thickness_mm": 1.75, "lead_pitch_mm": 7.62, "lead_span_mm": 7.62,
        "lead_width_mm": 0.55, "pad": 1.8, "drill": 0.8,
        "pads": [[-3.81, 0], [3.81, 0]], "physical_to_logical": [1, 0],
        "physical_pin_names_fa": ["کاتد", "آند"], "pin_numbers": [1, 2],
        "pinout_verified": True, "verified": True, "pin_number_kind": "footprint_terminal", "manufacturer": "Vishay", "part_number": "1N4148",
        "package_name": "DO-35 / DO-204AH", "source": "https://www.vishay.com/docs/81857/1n4148.pdf",
        "source_note_fa": "طول بدنه حداکثر ۳٫۴ میلی‌متر، قطر بدنه ۱٫۵ تا ۱٫۷۵ میلی‌متر و قطر پایه حداکثر ۰٫۵۵ میلی‌متر. گام ۷٫۶۲ میلی‌متر انتخاب فوت‌پرینت است؛ شماره ۱ و ۲ در این گزارش ترمینال‌های فوت‌پرینت هستند، نه شماره‌گذاری سازنده.",
        "cathode_band_logical_pin": 1, "caveat_fa": "علامت نوار مشکی روی بدنه، کاتد را مشخص می‌کند؛ جهت قطعه را هنگام مونتاژ کنترل کنید."
    },
    "NE555P_TI_PDIP8": {
        "id": "NE555P_TI_PDIP8", "name_fa": "تایمر NE555P در بسته DIP-8 (Texas Instruments)",
        "shape": "dip", "body_w": 8.26, "body_h": 10.16, "body_height_mm": 5.08,
        "body_thickness_mm": 8.26, "lead_pitch_mm": 2.54, "row_spacing_mm": 7.62,
        "pad": 1.8, "drill": 0.8,
        "pads": [[-3.81, 3.81], [-3.81, 1.27], [-3.81, -1.27], [-3.81, -3.81],
                 [3.81, -3.81], [3.81, -1.27], [3.81, 1.27], [3.81, 3.81]],
        "physical_to_logical": [0, 1, 2, 3, 4, 5, 6, 7],
        "physical_pin_names_fa": ["زمین", "تحریک", "خروجی", "بازنشانی", "کنترل", "آستانه", "تخلیه", "تغذیه مثبت"],
        "pin_numbers": list(range(1, 9)), "pin_number_kind": "manufacturer_pin", "pinout_verified": True, "verified": True,
        "manufacturer": "Texas Instruments", "part_number": "NE555P", "package_name": "P / PDIP-8",
        "source": "https://www.ti.com/lit/ds/symlink/ne555.pdf",
        "source_note_fa": "گام پایه‌ها ۲٫۵۴ میلی‌متر و فاصله مراکز دو ردیف ۷٫۶۲ میلی‌متر؛ ابعاد بدنه و ارتفاع از بیشینه‌های نقشه پکیج P/PDIP برای پاکت مکانیکی محافظه‌کارانه انتخاب شده‌اند.",
        "caveat_fa": "این پروفایل فقط برای NE555P با بسته PDIP-8 است؛ SOIC-8 یا TSSOP-8 با این فوت‌پرینت سازگار نیست."
    },
    "IRLZ44N_INFINEON_TO220AB": {
        "id": "IRLZ44N_INFINEON_TO220AB", "name_fa": "ماسفت IRLZ44N در بسته TO-220AB",
        "shape": "to220", "body_w": 10.54, "body_h": 4.69, "body_height_mm": 15.24,
        "body_thickness_mm": 4.69, "lead_pitch_mm": 2.54, "lead_span_mm": 5.08,
        "lead_width_mm": 0.93, "pad": 2.0, "drill": 1.0,
        "pads": [[-2.54, 0], [0, 0], [2.54, 0]], "physical_to_logical": [0, 1, 2],
        "physical_pin_names_fa": ["گیت", "درین", "سورس"], "pin_numbers": [1, 2, 3], "pin_number_kind": "manufacturer_pin",
        "pinout_verified": True, "verified": True, "manufacturer": "International Rectifier / Infineon",
        "part_number": "IRLZ44NPbF", "package_name": "TO-220AB",
        "source": "https://www.infineon.com/assets/row/public/documents/24/49/infineon-irlz44n-datasheet-en.pdf",
        "mechanical_source": "https://www.infineon.com/assets/row/public/documents/24/49/infineon-irlz44n-datasheet-en.pdf",
        "source_note_fa": "نقشه بسته TO-220AB در دیتاشیت Infineon پایه ۴/زبانه را Drain نشان می‌دهد؛ پایه‌های ۱=Gate، ۲=Drain و ۳=Source هستند.",
        "tab_logical_pin": 1, "tab_physical_pin": 4, "tab_name_fa": "زبانه فلزی / درین", "tab_verified": True, "caveat_fa": "زبانه فلزی به درین (پایه ۲) متصل است؛ اگر هیت‌سینک به زمین یا شاسی وصل می‌شود، عایق الکتریکی مناسب لازم است."
    },
    "AXIAL_GENERIC_P762": {
        "id": "AXIAL_GENERIC_P762", "name_fa": "قطعه محوری دوپایه عمومی، گام ۷٫۶۲ میلی‌متر",
        "shape": "axial", "body_w": 6.3, "body_h": 2.5, "body_height_mm": 2.5,
        "body_thickness_mm": 2.5, "lead_pitch_mm": 7.62, "pad": 1.8, "drill": 0.8,
        "pads": [[-3.81, 0], [3.81, 0]], "physical_to_logical": [0, 1],
        "physical_pin_names_fa": ["پایه ۱", "پایه ۲"], "pin_numbers": [1, 2], "pin_number_kind": "generic_terminal",
        "pinout_verified": False, "verified": False, "manufacturer": "عمومی", "part_number": "قطعه عمومی",
        "package_name": "AXIAL_P7.62_GENERIC", "source": None,
        "source_note_fa": "ابعاد تقریبی آموزشی؛ مقدار واقعی به مدل و سازنده قطعه بستگی دارد.",
        "caveat_fa": "برای ساخت واقعی، قطر بدنه، قطر پایه و گام پایه را از دیتاشیت همان قطعه وارد کنید."
    },
    "RADIAL_CAP_GENERIC_P250": {
        "id": "RADIAL_CAP_GENERIC_P250", "name_fa": "خازن شعاعی عمومی، گام ۲٫۵ میلی‌متر",
        "shape": "radial_cap", "body_w": 6.3, "body_h": 6.3, "body_height_mm": 11.0,
        "body_thickness_mm": 6.3, "lead_pitch_mm": 2.5, "pad": 1.8, "drill": 0.8,
        "pads": [[-1.25, 0], [1.25, 0]], "physical_to_logical": [0, 1],
        "physical_pin_names_fa": ["پایه ۱", "پایه ۲"], "pin_numbers": [1, 2], "pin_number_kind": "generic_terminal",
        "pinout_verified": False, "verified": False, "manufacturer": "عمومی", "part_number": "خازن عمومی",
        "package_name": "RADIAL_P2.50_GENERIC", "source": None,
        "source_note_fa": "ابعاد تقریبی آموزشی؛ پلاریته خازن الکترولیتی باید از دیتاشیت و علامت بدنه تأیید شود.",
        "caveat_fa": "قطر، ارتفاع و گام پایه در خازن‌های مختلف متفاوت است."
    },
    "LED_5MM_GENERIC_P254": {
        "id": "LED_5MM_GENERIC_P254", "name_fa": "LED پنج میلی‌متری عمومی",
        "shape": "led5", "body_w": 5.0, "body_h": 5.0, "body_height_mm": 8.6,
        "body_thickness_mm": 5.0, "lead_pitch_mm": 2.54, "pad": 1.8, "drill": 0.8,
        "pads": [[-1.27, 0], [1.27, 0]], "physical_to_logical": [0, 1],
        "physical_pin_names_fa": ["آند", "کاتد"], "pin_numbers": [1, 2], "pin_number_kind": "generic_terminal",
        "pinout_verified": False, "verified": False, "manufacturer": "عمومی", "part_number": "LED 5mm",
        "package_name": "LED_D5.0_P2.54_GENERIC", "source": None,
        "source_note_fa": "ابعاد متداول آموزشی؛ گام پایه و ارتفاع به مدل LED بستگی دارد.",
        "caveat_fa": "پایه بلند معمولاً آند است، اما برای قطعه واقعی علامت بدنه و دیتاشیت را بررسی کنید."
    },
    "DIP8_GENERIC": {
        "id": "DIP8_GENERIC", "name_fa": "بسته DIP هشت‌پایه عمومی",
        "shape": "dip", "body_w": 9.0, "body_h": 7.62, "body_height_mm": 3.5,
        "body_thickness_mm": 7.62, "lead_pitch_mm": 2.54, "row_spacing_mm": 7.62,
        "pad": 1.8, "drill": 0.8,
        "pads": [[-3.81, 3.81], [-3.81, 1.27], [-3.81, -1.27], [-3.81, -3.81],
                 [3.81, -3.81], [3.81, -1.27], [3.81, 1.27], [3.81, 3.81]],
        "physical_to_logical": list(range(8)), "physical_pin_names_fa": [f"پایه {i}" for i in range(1, 9)],
        "pin_numbers": list(range(1, 9)), "pinout_verified": False, "verified": False,
        "manufacturer": "عمومی", "part_number": "IC DIP-8", "package_name": "DIP8_GENERIC",
        "source": None, "source_note_fa": "ابعاد و پین‌مپ عمومی آموزشی؛ شماره پایه‌های عملکردی به مدل آی‌سی وابسته است.",
        "caveat_fa": "برای مونتاژ واقعی، شماره پایه‌های آی‌سی و جهت شیار/نقطه پایه ۱ باید از دیتاشیت تأیید شود."
    },
    "DIP8_5LOGICAL_GENERIC": {
        "id": "DIP8_5LOGICAL_GENERIC", "name_fa": "بسته آموزشی ۵ پایه روی بدنه DIP-8",
        "shape": "dip", "body_w": 9.0, "body_h": 7.62, "body_height_mm": 3.5,
        "body_thickness_mm": 7.62, "lead_pitch_mm": 2.54, "row_spacing_mm": 7.62,
        "pad": 1.8, "drill": 0.8,
        "pads": [[-3.81, 3.81], [-3.81, 1.27], [-3.81, -1.27], [3.81, -1.27], [3.81, 1.27]],
        "physical_to_logical": [0, 1, 2, 3, 4],
        "physical_pin_names_fa": ["ورودی مثبت", "ورودی منفی", "تغذیه مثبت", "تغذیه منفی", "خروجی"],
        "pin_numbers": [1, 2, 3, 4, 5], "pinout_verified": False, "verified": False,
        "manufacturer": "عمومی", "part_number": "مدل آموزشی پنج پایه", "package_name": "DIP8_5LOGICAL_GENERIC",
        "source": None, "source_note_fa": "مدل آموزشی پنج پایه روی بدنه‌ای شبیه DIP-8؛ شماره‌گذاری پایه‌ها با هیچ آی‌سی تجاری تأیید نشده است.",
        "caveat_fa": "برای ساخت واقعی، مدل دقیق آپ‌امپ/مقایسه‌گر و پین‌مپ سازنده را انتخاب کنید."
    },
    "DIP28_GENERIC": {
        "id": "DIP28_GENERIC", "name_fa": "بسته DIP-28 عمومی برای ریزکنترل‌گر",
        "shape": "dip", "body_w": 34.8, "body_h": 7.62, "body_height_mm": 3.5,
        "body_thickness_mm": 7.62, "lead_pitch_mm": 2.54, "row_spacing_mm": 7.62,
        "pad": 1.8, "drill": 0.8,
        "pads": [[-3.81, 16.51-i*2.54] for i in range(14)] + [[3.81, -16.51+i*2.54] for i in range(14)],
        "physical_to_logical": list(range(28)),
        "physical_pin_names_fa": [f"پایه فیزیکی {i}" for i in range(1,29)],
        "pin_numbers": list(range(1,29)), "pinout_verified": False, "verified": False,
        "manufacturer": "عمومی", "part_number": "DIP-28", "package_name": "DIP28_GENERIC",
        "source": None, "source_note_fa": "ابعاد و پین‌مپ عمومی آموزشی؛ ترتیب عملکردی پایه‌ها برای ATmega328P در این مدل تأیید نشده است.",
        "caveat_fa": "برای تولید PCB باید مدل دقیق میکروکنترلر و پین‌مپ فیزیکی دیتاشیت انتخاب شود."
    },
    "TO220_GENERIC": {
        "id": "TO220_GENERIC", "name_fa": "بسته سه‌پایه TO-220 عمومی",
        "shape": "to220", "body_w": 10.54, "body_h": 4.69, "body_height_mm": 15.24,
        "body_thickness_mm": 4.69, "lead_pitch_mm": 2.54, "lead_span_mm": 5.08,
        "lead_width_mm": 0.93, "pad": 2.0, "drill": 1.0,
        "pads": [[-2.54, 0], [0, 0], [2.54, 0]], "physical_to_logical": [0, 1, 2],
        "physical_pin_names_fa": ["پایه ۱", "پایه ۲", "پایه ۳"], "pin_numbers": [1, 2, 3],
        "pinout_verified": False, "verified": False, "manufacturer": "عمومی", "part_number": "TO-220-3",
        "package_name": "TO220_GENERIC", "source": None,
        "source_note_fa": "ابعاد تقریبی خانواده TO-220؛ ترتیب پایه‌ها برای قطعه عمومی تأیید نشده است.",
        "caveat_fa": "پایه میانی در بسیاری از ماسفت‌ها به زبانه متصل است، اما این موضوع برای همه قطعات یکسان نیست."
    },
    "TO92_GENERIC": {
        "id": "TO92_GENERIC", "name_fa": "بسته TO-92 سه‌پایه عمومی",
        "shape": "to92", "body_w": 5.2, "body_h": 4.19, "body_height_mm": 5.33,
        "body_thickness_mm": 4.19, "lead_pitch_mm": 1.27, "lead_span_mm": 2.54,
        "lead_width_mm": 0.53, "pad": 1.0, "drill": 0.6,
        "pads": [[-1.27, 0], [0, 0], [1.27, 0]], "physical_to_logical": [0, 1, 2],
        "physical_pin_names_fa": ["پایه ۱", "پایه ۲", "پایه ۳"], "pin_numbers": [1, 2, 3],
        "pinout_verified": False, "verified": False, "manufacturer": "عمومی", "part_number": "TO-92-3",
        "package_name": "TO92_GENERIC", "source": None,
        "source_note_fa": "ابعاد اسمی تقریبی خانواده TO-92؛ پین‌مپ باید از دیتاشیت مدل انتخابی تأیید شود.",
        "caveat_fa": "همه ترانزیستورهای TO-92 آرایش پایه یکسان ندارند."
    },
    "POT_3PIN_GENERIC_P254": {
        "id": "POT_3PIN_GENERIC_P254", "name_fa": "پتانسیومتر سه‌پایه عمومی، گام ۲٫۵۴ میلی‌متر",
        "shape": "pot", "body_w": 8.0, "body_h": 8.0, "body_height_mm": 7.0,
        "body_thickness_mm": 8.0, "lead_pitch_mm": 2.54, "pad": 1.8, "drill": 0.8,
        "pads": [[-2.54, 2.54], [0, -2.54], [2.54, 2.54]], "physical_to_logical": [0,1,2],
        "physical_pin_names_fa": ["سر اول", "جاروبک", "سر دوم"], "pin_numbers": [1,2,3],
        "pinout_verified": False, "verified": False, "manufacturer": "عمومی", "part_number": "POT-3",
        "package_name": "POT_3PIN_P2.54_GENERIC", "source": None,
        "source_note_fa": "چیدمان سه‌پایه آموزشی؛ ترتیب پایه‌ها در پتانسیومترهای واقعی باید با دیتاشیت یا اندازه‌گیری اهم‌متر تأیید شود.",
        "caveat_fa": "پایه وسط معمولاً جاروبک است، اما جهت افزایش مقاومت به سمت چرخش و سازنده بستگی دارد."
    },
    "DETECTOR_5PIN_GENERIC": {
        "id": "DETECTOR_5PIN_GENERIC", "name_fa": "کانکتور آشکارساز پنج‌پایه عمومی",
        "shape": "terminal", "body_w": 12.0, "body_h": 5.0, "body_height_mm": 4.0,
        "body_thickness_mm": 5.0, "lead_pitch_mm": 2.54, "pad": 1.8, "drill": 0.8,
        "pads": [[-5.08,0],[-2.54,0],[0,0],[2.54,0],[5.08,0]], "physical_to_logical": [0,1,2,3,4],
        "physical_pin_names_fa": ["ورودی مثبت", "ورودی منفی", "تغذیه مثبت", "زمین", "خروجی"],
        "pin_numbers": [1,2,3,4,5], "pinout_verified": False, "verified": False,
        "manufacturer": "عمومی", "part_number": "DET-5", "package_name": "DET_HDR_5PIN_P2.54",
        "source": None, "source_note_fa": "فوت‌پرینت عمومی برای بلوک آموزشی آشکارساز؛ قطعه واقعی ممکن است آی‌سی یا ماژول با پکیج متفاوت باشد.",
        "caveat_fa": "این مدل برای جانمایی آموزشی است و نباید بدون تعیین قطعه واقعی برای ساخت استفاده شود."
    },
    "TERMINAL_2PIN_P508": {
        "id": "TERMINAL_2PIN_P508", "name_fa": "ترمینال دوپایه عمومی، گام ۵٫۰۸ میلی‌متر",
        "shape": "terminal", "body_w": 10.0, "body_h": 7.0, "body_height_mm": 8.0,
        "body_thickness_mm": 7.0, "lead_pitch_mm": 5.08, "pad": 2.2, "drill": 1.1,
        "pads": [[-2.54, 0], [2.54, 0]], "physical_to_logical": [0, 1],
        "physical_pin_names_fa": ["پایه ۱", "پایه ۲"], "pin_numbers": [1, 2], "pin_number_kind": "generic_terminal",
        "pinout_verified": False, "verified": False, "manufacturer": "عمومی", "part_number": "TERM-2",
        "package_name": "TERM_2PIN_5.08", "source": None,
        "source_note_fa": "ابعاد آموزشی؛ ترمینال واقعی را بر اساس سازنده انتخاب کنید.",
        "caveat_fa": "محدوده قطر سوراخ و فاصله ترمینال به مدل واقعی بستگی دارد."
    }
,

    "1N4007_VISHAY_DO41": {
        "id": "1N4007_VISHAY_DO41", "name_fa": "دیود 1N4007 ویشای در بسته DO-41",
        "shape": "do41", "body_w": 5.2, "body_h": 2.7, "body_height_mm": 2.7,
        "body_thickness_mm": 2.7, "lead_pitch_mm": 10.16, "lead_span_mm": 10.16,
        "lead_width_mm": 0.86, "pad": 2.0, "drill": 1.0,
        "pads": [[-5.08, 0], [5.08, 0]], "physical_to_logical": [1, 0],
        "physical_pin_names_fa": ["کاتد (نوار)", "آند"], "pin_numbers": [1, 2],
        "pin_number_kind": "footprint_terminal", "pinout_verified": True, "verified": True,
        "manufacturer": "Vishay", "part_number": "1N4007", "package_name": "DO-41 / DO-204AL",
        "source": "https://www.vishay.com/docs/88503/1n4001.pdf",
        "source_note_fa": "بدنه DO-41 با قطر حداکثر ۲٫۷ و طول حداکثر ۵٫۲ میلی‌متر؛ گام ۱۰٫۱۶ میلی‌متر و شماره ترمینال‌های فوت‌پرینت انتخاب طراحی هستند، نه شماره‌گذاری سازنده.",
        "caveat_fa": "نوار بدنه کاتد را مشخص می‌کند. قطر سوراخ و پد باید با قطر پایه و فرایند مونتاژ سازگار شود."
    },
    "LM358N_TI_PDIP8": {
        "id": "LM358N_TI_PDIP8", "name_fa": "آپ‌امپ LM358N تگزاس اینسترومنتس در PDIP-8",
        "shape": "dip", "body_w": 9.81, "body_h": 6.35, "body_height_mm": 5.08,
        "body_thickness_mm": 6.35, "lead_pitch_mm": 2.54, "row_spacing_mm": 7.62,
        "pad": 1.8, "drill": 0.8,
        "pads": [[-3.81, 3.81], [-3.81, 1.27], [-3.81, -1.27], [-3.81, -3.81],
                 [3.81, -3.81], [3.81, -1.27], [3.81, 1.27], [3.81, 3.81]],
        "physical_to_logical": list(range(8)),
        "physical_pin_names_fa": ["خروجی ۱", "ورودی معکوس ۱", "ورودی غیرمعکوس ۱", "تغذیه منفی", "ورودی غیرمعکوس ۲", "ورودی معکوس ۲", "خروجی ۲", "تغذیه مثبت"],
        "pin_numbers": list(range(1, 9)), "pin_number_kind": "manufacturer_pin",
        "pinout_verified": True, "verified": True, "manufacturer": "Texas Instruments",
        "part_number": "LM358N/NOPB", "package_name": "PDIP (P), 8 pins",
        "source": "https://www.ti.com/lit/ds/symlink/lm358-n.pdf",
        "product_url": "https://www.ti.com/product/LM358-N/part-details/LM358N/NOPB",
        "source_note_fa": "پروفایل فقط برای نسخه LM358N در بسته PDIP-8 است. شماره پایه‌ها مطابق جدول Pin Configuration دیتاشیت TI.",
        "caveat_fa": "این مدل در نرم‌افزار فعلاً برای شماتیک، پین‌مپ، سه‌بعدی و PCB است؛ حل‌گر الکتریکی اختصاصی LM358 هنوز فعال نیست."
    },
    "LM393P_TI_PDIP8": {
        "id": "LM393P_TI_PDIP8", "name_fa": "مقایسه‌گر LM393P تگزاس اینسترومنتس در PDIP-8",
        "shape": "dip", "body_w": 9.81, "body_h": 6.35, "body_height_mm": 5.08,
        "body_thickness_mm": 6.35, "lead_pitch_mm": 2.54, "row_spacing_mm": 7.62,
        "pad": 1.8, "drill": 0.8,
        "pads": [[-3.81, 3.81], [-3.81, 1.27], [-3.81, -1.27], [-3.81, -3.81],
                 [3.81, -3.81], [3.81, -1.27], [3.81, 1.27], [3.81, 3.81]],
        "physical_to_logical": list(range(8)),
        "physical_pin_names_fa": ["خروجی ۱", "ورودی معکوس ۱", "ورودی غیرمعکوس ۱", "زمین", "ورودی غیرمعکوس ۲", "ورودی معکوس ۲", "خروجی ۲", "تغذیه مثبت"],
        "pin_numbers": list(range(1, 9)), "pin_number_kind": "manufacturer_pin",
        "pinout_verified": True, "verified": True, "manufacturer": "Texas Instruments",
        "part_number": "LM393P", "package_name": "PDIP (P), 8 pins",
        "source": "https://www.ti.com/lit/ds/symlink/lm393.pdf",
        "product_url": "https://www.ti.com/product/LM393/part-details/LM393P",
        "source_note_fa": "پروفایل فقط برای LM393P در بسته PDIP-8 است؛ پایه ۴ زمین و پایه ۸ تغذیه مثبت است.",
        "caveat_fa": "خروجی‌های LM393 از نوع کلکتور باز هستند و به مقاومت بالاکش نیاز دارند. حل‌گر الکتریکی اختصاصی هنوز فعال نیست."
    },
    "LM7805_TI_TO220": {
        "id": "LM7805_TI_TO220", "name_fa": "رگولاتور 7805 تگزاس اینسترومنتس در TO-220",
        "shape": "to220", "body_w": 10.16, "body_h": 4.58, "body_height_mm": 15.24,
        "body_thickness_mm": 4.58, "lead_pitch_mm": 2.54, "lead_span_mm": 5.08,
        "lead_width_mm": 0.8, "pad": 2.0, "drill": 1.0,
        "pads": [[-2.54, 0], [0, 0], [2.54, 0]], "physical_to_logical": [0, 1, 2],
        "physical_pin_names_fa": ["ورودی", "زمین", "خروجی"], "pin_numbers": [1, 2, 3],
        "pin_number_kind": "manufacturer_pin", "pinout_verified": True, "verified": True,
        "manufacturer": "Texas Instruments", "part_number": "LM7805 (NDE / TO-220 family)",
        "package_name": "NDE / TO-220, 3 pins",
        "source": "https://www.ti.com/lit/ds/symlink/lm7800.pdf",
        "product_url": "https://www.ti.com/product/LM7800",
        "source_note_fa": "پایه ۱ ورودی، پایه ۲ زمین، پایه ۳ خروجی؛ زبانه فلزی نیز به زمین متصل است. این پروفایل برای خانواده 7805 در بسته TO-220 است.",
        "tab_logical_pin": 1, "tab_physical_pin": 4, "tab_name_fa": "زبانه فلزی / زمین", "tab_verified": True,
        "caveat_fa": "مدل خانواده 7805 است، نه یک شماره سفارش کامل. پسوند قطعه و سازنده واقعی را پیش از ساخت تطبیق دهید."
    },

}

DEFAULT_PACKAGE = {
    "bjt": "BC547B_ONSEMI_TO92", "pnp": "TO92_GENERIC", "diode": "AXIAL_GENERIC_P762",
    "zener": "AXIAL_GENERIC_P762", "schottky": "AXIAL_GENERIC_P762",
    "timer555": "NE555P_TI_PDIP8", "pot": "POT_3PIN_GENERIC_P254", "trimpot": "POT_3PIN_GENERIC_P254", "detector": "DETECTOR_5PIN_GENERIC", "opamp": "DIP8_5LOGICAL_GENERIC", "comparator": "DIP8_5LOGICAL_GENERIC",
    "mosfet": "TO220_GENERIC", "pmosfet": "TO220_GENERIC", "regulator": "TO220_GENERIC",
    "resistor": "AXIAL_GENERIC_P762", "fuse": "AXIAL_GENERIC_P762", "crystal": "AXIAL_GENERIC_P762",
    "led": "LED_5MM_GENERIC_P254", "ledgreen": "LED_5MM_GENERIC_P254", "ledblue": "LED_5MM_GENERIC_P254",
    "rgbled": "LED_5MM_GENERIC_P254", "capacitor": "RADIAL_CAP_GENERIC_P250",
    "electrolytic": "RADIAL_CAP_GENERIC_P250", "filmcap": "AXIAL_GENERIC_P762",
    "battery": "TERMINAL_2PIN_P508", "dc": "TERMINAL_2PIN_P508", "ac": "TERMINAL_2PIN_P508",
    "pulse": "TERMINAL_2PIN_P508", "coil": "TERMINAL_2PIN_P508", "inductor": "TERMINAL_2PIN_P508",
    "buzzer": "TERMINAL_2PIN_P508", "speaker": "TERMINAL_2PIN_P508", "terminal": "TERMINAL_2PIN_P508", "microcontroller": "DIP28_GENERIC",
    "diode4007": "1N4007_VISHAY_DO41", "lm358n": "LM358N_TI_PDIP8",
    "lm393p": "LM393P_TI_PDIP8", "regulator7805": "LM7805_TI_TO220"
}

TYPE_OPTIONS = {
    "bjt": ["BC547B_ONSEMI_TO92", "TO92_GENERIC"],
    "pnp": ["TO92_GENERIC"],
    "diode": ["1N4148_VISHAY_DO35", "AXIAL_GENERIC_P762"],
    "zener": ["AXIAL_GENERIC_P762"],
    "schottky": ["AXIAL_GENERIC_P762"],
    "timer555": ["NE555P_TI_PDIP8", "DIP8_GENERIC"],
    "pot": ["POT_3PIN_GENERIC_P254"], "trimpot": ["POT_3PIN_GENERIC_P254"], "detector": ["DETECTOR_5PIN_GENERIC"],
    "opamp": ["DIP8_5LOGICAL_GENERIC"], "comparator": ["DIP8_5LOGICAL_GENERIC"],
    "mosfet": ["TO220_GENERIC", "IRLZ44N_INFINEON_TO220AB"],
    "pmosfet": ["TO220_GENERIC"], "regulator": ["TO220_GENERIC"],
    "resistor": ["AXIAL_GENERIC_P762"], "fuse": ["AXIAL_GENERIC_P762"],
    "crystal": ["AXIAL_GENERIC_P762"],
    "led": ["LED_5MM_GENERIC_P254"], "ledgreen": ["LED_5MM_GENERIC_P254"],
    "ledblue": ["LED_5MM_GENERIC_P254"], "rgbled": ["LED_5MM_GENERIC_P254"],
    "capacitor": ["RADIAL_CAP_GENERIC_P250"], "electrolytic": ["RADIAL_CAP_GENERIC_P250"],
    "filmcap": ["AXIAL_GENERIC_P762"],
    "battery": ["TERMINAL_2PIN_P508"], "dc": ["TERMINAL_2PIN_P508"],
    "ac": ["TERMINAL_2PIN_P508"], "pulse": ["TERMINAL_2PIN_P508"],
    "coil": ["TERMINAL_2PIN_P508"], "inductor": ["TERMINAL_2PIN_P508"],
    "buzzer": ["TERMINAL_2PIN_P508"], "speaker": ["TERMINAL_2PIN_P508"],
    "terminal": ["TERMINAL_2PIN_P508"], "microcontroller": ["DIP28_GENERIC"],
    "diode4007": ["1N4007_VISHAY_DO41"], "lm358n": ["LM358N_TI_PDIP8"],
    "lm393p": ["LM393P_TI_PDIP8"], "regulator7805": ["LM7805_TI_TO220"]
}


def _generic_auto_profile(part, pin_count):
    cols = 2 if pin_count > 4 else 1
    rows = (pin_count + cols - 1) // cols
    pads = []
    for i in range(pin_count):
        col, row = i // rows, i % rows
        pads.append([((col - (cols - 1) / 2) * 2.54), ((row - (rows - 1) / 2) * 2.54)])
    return {"id": "GENERIC_AUTO_" + str(pin_count), "name_fa": f"بسته عمومی خودکار {pin_count} پایه",
            "package_name": f"GENERIC_THT_{pin_count}", "shape": "generic",
            "body_w": max(8, cols * 2.54 + 5), "body_h": max(6, rows * 2.54 + 3),
            "body_height_mm": 4.0, "body_thickness_mm": 3.0,
            "lead_pitch_mm": 2.54, "pad": 1.8, "drill": 0.8, "pads": pads,
            "physical_to_logical": list(range(pin_count)),
            "physical_pin_names_fa": [f"پایه {i+1}" for i in range(pin_count)],
            "pin_numbers": list(range(1, pin_count + 1)),
            "pinout_verified": False, "verified": False, "manufacturer": "عمومی",
            "part_number": "AUTO-GENERIC", "source": None,
            "source_note_fa": "بسته عمومی خودکار؛ تعداد پایه‌ها تطبیق داده شده ولی ابعاد و پین‌مپ واقعی تأیید نشده است.",
            "caveat_fa": "برای ساخت واقعی، مدل قطعه و دیتاشیت آن را مشخص و فوت‌پرینت را جایگزین کنید."}


def package_for(part, pin_count=None):
    typ = part["type"]
    pid = part.get("package_id") or DEFAULT_PACKAGE.get(typ)
    if pid in PACKAGES:
        profile = deepcopy(PACKAGES[pid])
        if typ in TYPE_OPTIONS and pid not in TYPE_OPTIONS[typ]:
            raise ValueError(f"بسته {profile['name_fa']} برای این نوع قطعه مجاز نیست.")
        if pin_count is not None and len(profile.get("pads", [])) != pin_count and not part.get("package_id"):
            return _generic_auto_profile(part, pin_count)
        return profile
    fallback = DEFAULT_PACKAGE.get(typ, "TERMINAL_2PIN_P508")
    profile = deepcopy(PACKAGES[fallback])
    if pin_count is not None and len(profile.get("pads", [])) != pin_count and not part.get("package_id"):
        return _generic_auto_profile(part, pin_count)
    return profile


def package_options_for_type(typ):
    ids = TYPE_OPTIONS.get(typ, [DEFAULT_PACKAGE.get(typ, "TERMINAL_2PIN_P508")])
    return [{"id": pid, "name_fa": PACKAGES[pid]["name_fa"], "verified": PACKAGES[pid]["verified"],
             "pinout_verified": PACKAGES[pid].get("pinout_verified", False),
             "package_name": PACKAGES[pid]["package_name"],
             "pin_number_kind": PACKAGES[pid].get("pin_number_kind", "generic_terminal"),
             "shape": PACKAGES[pid].get("shape"), "body_w": PACKAGES[pid].get("body_w"),
             "body_h": PACKAGES[pid].get("body_h"), "body_height_mm": PACKAGES[pid].get("body_height_mm"),
             "pads": PACKAGES[pid].get("pads"), "physical_to_logical": PACKAGES[pid].get("physical_to_logical"),
             "tab_logical_pin": PACKAGES[pid].get("tab_logical_pin"), "tab_physical_pin": PACKAGES[pid].get("tab_physical_pin"),
             "tab_name_fa": PACKAGES[pid].get("tab_name_fa"), "tab_verified": PACKAGES[pid].get("tab_verified", True),
             "manufacturer": PACKAGES[pid].get("manufacturer"),
             "part_number": PACKAGES[pid].get("part_number"),
             "source": PACKAGES[pid].get("source"),
             "product_url": PACKAGES[pid].get("product_url"),
             "source_note_fa": PACKAGES[pid].get("source_note_fa"),
             "caveat_fa": PACKAGES[pid].get("caveat_fa"),
             "lead_pitch_mm": PACKAGES[pid].get("lead_pitch_mm"),
             "lead_width_mm": PACKAGES[pid].get("lead_width_mm"),
             "pad_mm": PACKAGES[pid].get("pad"), "drill_mm": PACKAGES[pid].get("drill")}
            for pid in ids]


def package_config():
    return {typ: {"default": DEFAULT_PACKAGE.get(typ, "TERMINAL_2PIN_P508"),
                  "options": package_options_for_type(typ)} for typ in set(DEFAULT_PACKAGE) | set(TYPE_OPTIONS)}


def audit_package(part, logical_pins):
    profile = package_for(part, len(logical_pins))
    mapping = profile.get("physical_to_logical", [])
    issues = []
    if len(profile.get("pads", [])) != len(logical_pins):
        level = "block" if part.get("package_id") else "warning"
        issues.append({"level": level, "code": "package_pin_count",
                       "message": f"{part['id']}: تعداد پدهای بسته پیش‌فرض با پایه‌های مدل برابر نیست؛ فوت‌پرینت عمومی خودکار ساخته می‌شود و برای ساخت واقعی باید بسته درست انتخاب شود."})
    if sorted(mapping) != list(range(len(logical_pins))):
        level = "block" if part.get("package_id") else "warning"
        issues.append({"level": level, "code": "package_pin_map",
                       "message": f"{part['id']}: نگاشت پایه‌های فیزیکی به پایه‌های منطقی معتبر نیست؛ نگاشت عمومی موقت استفاده می‌شود."})
    if not profile.get("pinout_verified"):
        issues.append({"level": "warning", "code": "package_pinout_unverified",
                       "message": f"{profile['name_fa']} برای {part['id']}: ترتیب پایه‌های فیزیکی از دیتاشیت مدل دقیق قطعه تأیید نشده است."})
    pin_rows = []
    for physical_idx, logical_idx in enumerate(mapping):
        if logical_idx >= len(logical_pins):
            continue
        pin_rows.append({"physical_pin": profile.get("pin_numbers", list(range(1, len(mapping)+1)))[physical_idx],
                         "physical_name_fa": profile.get("physical_pin_names_fa", [])[physical_idx],
                         "logical_index": logical_idx, "logical_name_fa": logical_pins[logical_idx]})
    auxiliary_contacts = []
    if profile.get("tab_logical_pin") is not None and profile.get("tab_physical_pin") is not None:
        idx = profile["tab_logical_pin"]
        auxiliary_contacts.append({"physical_pin": profile["tab_physical_pin"], "physical_name_fa": profile.get("tab_name_fa", "زبانه فلزی"),
                                   "logical_index": idx, "logical_name_fa": logical_pins[idx] if idx < len(logical_pins) else "نامشخص"})
    return {"profile": profile, "pin_rows": pin_rows, "auxiliary_contacts": auxiliary_contacts, "issues": issues}
