"""Small balanced S-expression scanner for own generated KiCad text."""
import re

def children(s):
    depth=0;quote=False;escape=False;start=0;out=[]
    for i,c in enumerate(s):
        if quote:
            if escape:escape=False
            elif c=='\\':escape=True
            elif c=='"':quote=False
            continue
        if c=='"':quote=True;continue
        if c=='(':
            if depth==1:start=i
            depth+=1
        elif c==')':
            depth-=1
            if depth==1:out.append(s[start:i+1])
            if depth<0:raise ValueError('unbalanced')
    if depth or quote:raise ValueError('unbalanced')
    return out

def tag(x):return x[1:].split(None,1)[0].rstrip(')')
def split_top(s,name):return [x for x in children(s) if tag(x)==name]
def footprint_library(fp,name):
    result=[]
    for x in children(fp):
        t=tag(x)
        if t in ('at','path','uuid','sheetname','sheetfile'):continue
        if t=='pad':
            for k in children(x):
                if tag(k) in ('net','uuid'):x=x.replace(k,'',1)
        elif t=='property':
            if x.startswith('(property "Reference"'):x=re.sub(r'^\(property "Reference" "(?:[^"\\]|\\.)*"','(property "Reference" "REF**"',x)
        result.append(x)
    return f'(footprint "{name}" (version 20240108) (generator "behzad") '+ '\n'.join(result)+')\n'
