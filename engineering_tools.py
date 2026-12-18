"""Offline engineering calculators for the beginner-friendly electronics lab."""
import math
from engine import number

COPPER_RHO = 1.724e-8

def _nearest_e24(value):
    if value <= 0:
        return None
    series = [1.0,1.1,1.2,1.3,1.5,1.6,1.8,2.0,2.2,2.4,2.7,3.0,3.3,3.6,3.9,4.3,4.7,5.1,5.6,6.2,6.8,7.5,8.2,9.1]
    decade = 10**math.floor(math.log10(value))
    choices = [x*decade for x in series] + [x*decade*10 for x in series] + [x*decade/10 for x in series]
    return min(choices, key=lambda x: abs(x-value))

def calculate(payload):
    mode = payload.get("mode")
    if mode == "thermal":
        voltage = number(payload.get("voltage_V"), 0.0, 1000.0)
        current = number(payload.get("current_A"), 0.0, 1000.0)
        theta = number(payload.get("theta_JA_C_per_W"), 0.1, 1000.0)
        ambient = number(payload.get("ambient_C"), -20.0, 150.0)
        max_junction = number(payload.get("max_junction_C"), 50.0, 250.0)
        rated_power = number(payload.get("rated_power_W"), 0.001, 10000.0)
        if ambient >= max_junction:
            raise ValueError("دمای محیط باید کمتر از حداکثر دمای پیوند باشد.")
        power = abs(voltage * current)
        junction = ambient + power * theta
        thermal_power_limit = (max_junction - ambient) / theta
        effective_limit = min(rated_power, thermal_power_limit)
        utilization = power / rated_power * 100.0
        thermal_utilization = power / thermal_power_limit * 100.0 if thermal_power_limit > 0 else math.inf
        issues = []
        if power > rated_power:
            issues.append({"level": "block", "code": "rated_power_exceeded", "message": "توان محاسبه‌شده از توان نامی واردشده بیشتر است."})
        elif utilization > 80:
            issues.append({"level": "warning", "code": "power_derating_low_margin", "message": "بیش از ۸۰٪ توان نامی مصرف می‌شود؛ حاشیه اطمینان کم است."})
        if junction > max_junction:
            issues.append({"level": "block", "code": "junction_overtemperature", "message": "دمای پیوند تخمینی از حداکثر مجاز واردشده بیشتر است."})
        elif max_junction - junction < 15:
            issues.append({"level": "warning", "code": "junction_low_margin", "message": "حاشیه دمای پیوند کمتر از ۱۵°C است."})
        return dict(mode=mode, voltage_V=voltage, current_A=current, dissipated_power_W=power,
            rated_power_W=rated_power, power_utilization_percent=utilization,
            theta_JA_C_per_W=theta, ambient_C=ambient, estimated_junction_C=junction,
            max_junction_C=max_junction, thermal_power_limit_W=thermal_power_limit,
            effective_power_limit_W=effective_limit, thermal_utilization_percent=thermal_utilization,
            temperature_margin_C=max_junction-junction, issues=issues,
            passed=not any(x["level"] == "block" for x in issues),
            explanation="برآورد حالت پایدار با Tj ≈ Ta + P×θJA است. θJA و توان نامی باید از دیتاشیت همان قطعه، شرایط نصب و PCB واقعی وارد شوند؛ این محاسبه مدل گذرای حرارتی یا تأیید ایمنی نیست.")
    if mode == "ohm":
        v = number(payload.get("voltage_V"), 0.0, 1000.0)
        r = number(payload.get("resistance_ohm"), 0.001, 1e9)
        i = v/r
        return dict(mode=mode,voltage_V=v,resistance_ohm=r,current_A=i,current_mA=i*1000,
            power_W=v*i,explanation="قانون اهم: جریان برابر ولتاژ تقسیم بر مقاومت است.")
    if mode == "led":
        vs=number(payload.get("supply_V"),.1,100.0)
        vf=number(payload.get("led_Vf"),.1,20.0)
        ma=number(payload.get("current_mA"),.1,100.0)
        if vs<=vf: raise ValueError("ولتاژ منبع باید از افت ولتاژ LED بیشتر باشد.")
        r=(vs-vf)/(ma/1000.0);power=(ma/1000.0)**2*r
        return dict(mode=mode,resistance_ohm=r,nearest_e24_ohm=_nearest_e24(r),
            resistor_power_W=power,recommended_power_W=max(.125,power*2),
            explanation="مقاومت سری باید جریان LED را محدود کند؛ مقدار نهایی را با دیتاشیت LED و منبع بررسی کنید.")
    if mode == "lc":
        l=number(payload.get("inductance_uH"),.01,1e9)*1e-6
        c=number(payload.get("capacitance_nF"),.001,1e9)*1e-9
        f=1/(2*math.pi*math.sqrt(l*c))
        return dict(mode=mode,frequency_Hz=f,frequency_kHz=f/1000,
            explanation="فرکانس تشدید ایده‌آل LC؛ مقاومت سیم‌پیچ، بار و پارازیت‌ها فرکانس واقعی را تغییر می‌دهند.")
    if mode == "rc":
        r=number(payload.get("resistance_ohm"),.001,1e9)
        c=number(payload.get("capacitance_uF"),.001,1e9)*1e-6
        tau=r*c
        return dict(mode=mode,tau_s=tau,tau_ms=tau*1000,settle_5tau_s=5*tau,
            explanation="ثابت زمانی RC برابر R×C است؛ پس از حدود پنج ثابت زمانی شارژ به نزدیکی مقدار نهایی می‌رسد.")
    if mode == "coil":
        kind=payload.get("geometry","flat")
        turns=number(payload.get("turns"),1,5000)
        wire_mm=number(payload.get("wire_diameter_mm"),.05,5)
        if kind=="flat":
            din=number(payload.get("inner_diameter_cm"),.1,100)
            dout=number(payload.get("outer_diameter_cm"),din+.01,150)
            ravg_in=((din+dout)/4)/2.54
            width_in=((dout-din)/2)/2.54
            L_uH=(ravg_in*ravg_in*turns*turns)/(8*ravg_in+11*width_in)
            ravg_m=(din+dout)/400
            length_m=2*math.pi*ravg_m*turns
        elif kind=="solenoid":
            diameter=number(payload.get("diameter_cm"),.1,100)
            length=number(payload.get("length_cm"),.1,200)
            radius_in=(diameter/2)/2.54
            length_in=length/2.54
            L_uH=(radius_in*radius_in*turns*turns)/(9*radius_in+10*length_in)
            length_m=math.sqrt((math.pi*(diameter/100)*turns)**2+(length/100)**2)
        else:
            raise ValueError("هندسه کویل نامعتبر است.")
        area=math.pi*(wire_mm/2000)**2
        resistance=COPPER_RHO*length_m/area
        cap_nf=number(payload.get("capacitance_nF",0),0,1e9)
        resonance=None if cap_nf<=0 else 1/(2*math.pi*math.sqrt(L_uH*1e-6*cap_nf*1e-9))
        return dict(mode=mode,inductance_uH=L_uH,wire_length_m=length_m,
            copper_resistance_ohm=resistance,resonance_Hz=resonance,
            explanation="برآورد هندسی با فرمول Wheeler و مقاومت مس در دمای اتاق است. شکل سیم‌پیچ، لایه‌بندی، هسته، فاصله دورها و فرکانس می‌توانند نتیجه واقعی را تغییر دهند.")
    raise ValueError("نوع محاسبه ناشناخته است.")
