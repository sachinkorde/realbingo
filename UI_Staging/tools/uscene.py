import re, io
DOC_RE = re.compile(r'^--- !u!(\d+) &(\d+)(.*)$')
FILEID_RE = re.compile(r'\{fileID:\s*(-?\d+)(?:,\s*guid:\s*([0-9a-f]+))?(?:,\s*type:\s*(\d+))?\}')
def parse(path):
    with io.open(path,'r',encoding='utf-8',errors='replace') as f:
        lines=f.read().split('\n')
    docs,order,cur={},[],None
    for i,ln in enumerate(lines):
        m=DOC_RE.match(ln)
        if m:
            if cur: cur['end']=i
            cur={'class':int(m.group(1)),'fid':int(m.group(2)),'start':i,'end':len(lines)}
            docs[cur['fid']]=cur; order.append(cur['fid'])
    if cur: cur['end']=len(lines)
    return lines,docs,order
def body(d,lines): return lines[d['start']+1:d['end']]
def get(d,lines,key,depth=4):
    pat=re.compile(r'^\s{1,%d}%s:\s*(.*)$'%(depth,re.escape(key)))
    for ln in body(d,lines):
        m=pat.match(ln)
        if m: return m.group(1).strip()
    return None
def ref(v):
    if not v: return None
    m=FILEID_RE.search(v)
    return (int(m.group(1)),m.group(2),m.group(3)) if m else None
