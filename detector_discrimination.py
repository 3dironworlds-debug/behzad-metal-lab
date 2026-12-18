"""Compatibility adapter for v1.8 soil API; replaces uncalibrated confidence scores."""
from advanced_discrimination import observe,classify,NOTE,FREQS

def discriminate(coil,soil,actual_material,diameter_cm,thickness_mm,tilt_deg=0):
    z,pi,_=observe(coil,soil,actual_material,diameter_cm,thickness_mm,tilt_deg,.1,150)
    d=classify(z,pi,1,1,'combined',150)
    winner=d['candidates'][0] if d['status']=='candidate' else None
    return dict(status=d['status'],best_key=winner['key'] if winner else None,best_name=d['label'],family='نامشخص',confidence_pct=None,ranking=d['candidates'],display_line1=d['label'],display_line2='ابزار مجازی مستقل',note=NOTE,analysis=d)
