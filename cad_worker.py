"""Run CAD parsing in a separate process, not in the HTTP server."""
import json, math, sys
from pathlib import Path

def tessellate(path):
    import cadquery as cq
    wp=cq.importers.importStep(str(path))
    shapes=wp.vals()
    if not shapes:raise ValueError('empty STEP')
    shape=cq.Compound.makeCompound(shapes)
    bb=shape.BoundingBox()
    bounds=[[bb.xmin,bb.ymin,bb.zmin],[bb.xmax,bb.ymax,bb.zmax]]
    if not all(math.isfinite(v) and abs(v)<10000 for row in bounds for v in row):raise ValueError('invalid model bounds')
    for tolerance in (.08,.18,.4,.8):
        vertices,faces=shape.tessellate(tolerance,.25)
        if len(faces)<=24000:break
    if not faces or len(faces)>24000 or len(vertices)>72000:raise ValueError('model too complex')
    return {'vertices':[[round(v.x,5),round(v.y,5),round(v.z,5)] for v in vertices], 'faces':[list(f) for f in faces], 'bounds_mm':bounds,'dimensions_mm':[round(bounds[1][i]-bounds[0][i],4) for i in range(3)],'triangle_count':len(faces),'tolerance_mm':tolerance,'units':'mm'}
if __name__=='__main__':
    try:Path(sys.argv[2]).write_text(json.dumps(tessellate(sys.argv[1])),encoding='utf-8')
    except Exception as e: print(str(e),file=sys.stderr);sys.exit(1)
