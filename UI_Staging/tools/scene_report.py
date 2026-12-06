import sys,os,re,json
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
rt={};gor={};par={}
for fid,d in D.items():
    if d['class'] not in (224,4): continue
    g=uscene.ref(uscene.get(d,L,'m_GameObject'));p=uscene.ref(uscene.get(d,L,'m_Father'))
    if g: rt[g[0]]=fid; gor[fid]=g[0]
    par[fid]=p[0] if p else 0
def path(g):
    o=[];x=rt.get(g);n=0
    while x and n<24:
        o.append(gos.get(gor.get(x),{}).get('name','?'));x=par.get(x) or 0;n+=1
    return '/'.join(reversed(o))
def rect(g):
    d=D.get(rt.get(g))
    if not d: return {}
    b='\n'.join(uscene.body(d,L))
    out={}
    for k in ('m_SizeDelta','m_AnchoredPosition','m_LocalScale','m_AnchorMin','m_AnchorMax','m_Pivot'):
        m=re.search(k+r':\s*\{x:\s*([\d.e+-]+),\s*y:\s*([\d.e+-]+)',b)
        if m: out[k[2:]]=(round(float(m.group(1)),2),round(float(m.group(2)),2))
    return out
want=sys.argv[1:]
for g in sorted(gos,key=lambda x:path(x)):
    p=path(g)
    if not any(w.lower() in p.lower() for w in want): continue
    r=rect(g)
    info=[]
    for c in gos[g]['comps']:
        d=D.get(c)
        if not d: continue
        if d['class']==114:
            b='\n'.join(uscene.body(d,L))
            s=uscene.ref(uscene.get(d,L,'m_Script'))
            nm=os.path.basename(G2P.get(s[1],s[1] if s else '?')) if s else '?'
            if re.search(r'^\s+m_Sprite:',b,re.M):
                sp=uscene.ref(uscene.get(d,L,'m_Sprite'))
                col=re.search(r'm_Color:\s*\{r:\s*([\d.e+-]+),\s*g:\s*([\d.e+-]+),\s*b:\s*([\d.e+-]+),\s*a:\s*([\d.e+-]+)\}',b)
                cc=tuple(round(float(x),3) for x in col.groups()) if col else None
                info.append("IMG[%d] sprite=%s color=%s"%(c,G2P.get(sp[1],'NONE') if sp and sp[1] else 'NONE',cc))
            elif 'm_fontColor' in b:
                fc=re.search(r'm_fontColor:\s*\{r:\s*([\d.e+-]+),\s*g:\s*([\d.e+-]+),\s*b:\s*([\d.e+-]+),\s*a:\s*([\d.e+-]+)\}',b)
                fa=uscene.ref(uscene.get(d,L,'m_fontAsset'))
                info.append("TMP[%d] text=%r size=%s color=%s font=%s"%(c,(uscene.get(d,L,'m_text') or '')[:20],uscene.get(d,L,'m_fontSize'),tuple(round(float(x),3) for x in fc.groups()) if fc else None, os.path.basename(G2P.get(fa[1],'?')) if fa and fa[1] else '?'))
            else:
                info.append("%s[%d]"%(nm.replace('.cs',''),c))
        else:
            info.append(uscene.typename(d,L) if hasattr(uscene,'typename') else str(d['class']))
    act='' if gos[g]['active']=='1' else ' [INACTIVE]'
    print("%s%s\n    rect=%s"%(p,act,r))
    for i in info: print("      "+i)
