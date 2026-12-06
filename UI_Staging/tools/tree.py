import sys,os,re
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import uscene
R=os.path.abspath(os.path.join(os.path.dirname(__file__),'..','..'))
L,D,O=uscene.parse(os.path.join(R,'Assets','Scenes','GameScene.unity'))
G2P={}
for dp,dn,fn in os.walk(os.path.join(R,'Assets')):
    for f in fn:
        if f.endswith('.meta'):
            p=os.path.join(dp,f)
            try:t=open(p,encoding='utf-8',errors='replace').read()
            except:continue
            m=re.search(r'guid:\s*([0-9a-f]{32})',t)
            if m:G2P[m.group(1)]=os.path.relpath(p[:-5],R).replace(os.sep,'/')
gos={}
for fid,d in D.items():
    if d['class']!=1: continue
    nm=None;comps=[]
    for ln in uscene.body(d,L):
        m=re.match(r'^\s+m_Name:\s*(.*)$',ln)
        if m and nm is None: nm=m.group(1).strip()
        m2=re.search(r'component:\s*\{fileID:\s*(\d+)\}',ln)
        if m2: comps.append(int(m2.group(1)))
    gos[fid]={'name':nm or '','comps':comps,'active':uscene.get(d,L,'m_IsActive')}
rt={};gor={};kids={}
for fid,d in D.items():
    if d['class'] not in (224,4): continue
    g=uscene.ref(uscene.get(d,L,'m_GameObject'));p=uscene.ref(uscene.get(d,L,'m_Father'))
    if g: rt[g[0]]=fid; gor[fid]=g[0]
    kids.setdefault(p[0] if p else 0,[]).append(fid)
IMG='fe87c0e1cc204ed48ad3b37840f39efc';BTN='4e29b1a8efbd4b44bb3f3716e73f07ff';TMP='f4688fdb7df04437aeb418b961361dc5'
def desc(go):
    out=[]
    for c in gos[go]['comps']:
        d=D.get(c)
        if not d: continue
        if d['class']!=114: continue
        s=uscene.ref(uscene.get(d,L,'m_Script'))
        g=s[1] if s else None
        b='\n'.join(uscene.body(d,L))
        if g==IMG:
            sp=uscene.ref(uscene.get(d,L,'m_Sprite'))
            col=re.search(r'm_Color:\s*\{r:\s*([\d.e+-]+),\s*g:\s*([\d.e+-]+),\s*b:\s*([\d.e+-]+),\s*a:\s*([\d.e+-]+)\}',b)
            out.append("IMG[%d] %s col=%s pa=%s"%(c,os.path.basename(G2P.get(sp[1],'NONE')) if sp and sp[1] else 'NONE',
               tuple(round(float(x),2) for x in col.groups()) if col else None, uscene.get(d,L,'m_PreserveAspect')))
        elif g==BTN:
            meths=re.findall(r'm_MethodName:\s*(\S+)',b)
            out.append("BTN[%d] onClick=%s"%(c,meths))
        elif g==TMP:
            fc=re.search(r'm_fontColor:\s*\{r:\s*([\d.e+-]+),\s*g:\s*([\d.e+-]+),\s*b:\s*([\d.e+-]+),\s*a:\s*([\d.e+-]+)\}',b)
            fa=uscene.ref(uscene.get(d,L,'m_fontAsset'))
            out.append("TMP[%d] %r sz=%s col=%s font=%s"%(c,(uscene.get(d,L,'m_text') or '')[:22],uscene.get(d,L,'m_fontSize'),
               tuple(round(float(x),2) for x in fc.groups()) if fc else None, os.path.basename(G2P.get(fa[1],'?')) if fa and fa[1] else '?'))
        else:
            out.append("%s[%d]"%(os.path.basename(G2P.get(g,g or '?')).replace('.cs',''),c))
    return out
def rect(go):
    d=D.get(rt.get(go))
    if not d: return ''
    b='\n'.join(uscene.body(d,L))
    o=[]
    for k in ('m_SizeDelta','m_AnchoredPosition'):
        m=re.search(k+r':\s*\{x:\s*([\d.e+-]+),\s*y:\s*([\d.e+-]+)',b)
        if m: o.append('%s=(%g,%g)'%(k[2:],float(m.group(1)),float(m.group(2))))
    return ' '.join(o)
MAX=int(sys.argv[2]) if len(sys.argv)>2 else 4
def prt(r,dep):
    go=gor.get(r)
    if go is None: return
    v=gos[go]; a='' if v['active']=='1' else ' [OFF]'
    print('  '*dep+'- %s%s   %s'%(v['name'],a,rect(go)))
    for x in desc(go): print('  '*dep+'    '+x)
    if dep>=MAX:
        n=len(kids.get(r,[]))
        if n: print('  '*(dep+1)+'... %d children'%n)
        return
    for c in kids.get(r,[]): prt(c,dep+1)
for go,v in gos.items():
    if v['name']==sys.argv[1]: prt(rt[go],0)
