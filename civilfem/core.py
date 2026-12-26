"""Numerical 2D truss solver. Educational use only."""
import math, re
import numpy as np

def rows(txt,n,label):
    out=[]
    for i,raw in enumerate(txt.splitlines(),1):
        s=raw.split("#",1)[0].strip()
        if not s: continue
        tok=re.split(r"[;\s]+",s)
        if len(tok)!=n: raise ValueError(f"{label}, linia {i}: aștept {n} coloane, am {len(tok)}.")
        out.append((i,tok))
    if not out: raise ValueError(f"{label}: tabel gol.")
    return out
def number(x):
    v=float(x.replace(",","."))
    if not math.isfinite(v): raise ValueError("Valori infinite/NaN nepermise.")
    return v
def integer(x):
    return int(x)
def parse(nodes_text,bars_text):
    ns=[]; es=[]; ids=set(); eids=set()
    for ln,t in rows(nodes_text,7,"Noduri"):
        i=integer(t[0]); x,y=map(number,t[1:3]); bx,by=map(integer,t[3:5]); fx,fy=map(number,t[5:])
        if i<=0 or i in ids: raise ValueError(f"Nod invalid/duplicat: {i}.")
        if bx not in (0,1) or by not in (0,1): raise ValueError(f"Nod {i}: blocajele trebuie 0 sau 1.")
        ids.add(i); ns.append((i,x,y,bx,by,fx,fy))
    if len(ns)>40: raise ValueError("Maximum 40 de noduri în acest modul didactic.")
    for ln,t in rows(bars_text,5,"Bare"):
        e,a,b=map(integer,t[:3]); E,A=map(number,t[3:])
        if e<=0 or e in eids: raise ValueError(f"Element invalid/duplicat: {e}.")
        if a==b or a not in ids or b not in ids: raise ValueError(f"Bara {e}: conectivitate invalidă.")
        if E<=0 or A<=0: raise ValueError(f"Bara {e}: E și A trebuie pozitive.")
        eids.add(e);es.append((e,a,b,E,A))
    if len(es)>120: raise ValueError("Maximum 120 de bare.")
    return ns,es
def solve(nodes_text,bars_text):
    ns,es=parse(nodes_text,bars_text)
    n=len(ns); pos={node[0]:i for i,node in enumerate(ns)}
    K=np.zeros((2*n,2*n))
    F=np.array([[r[5]*1000,r[6]*1000] for r in ns],dtype=float).flatten()
    fixed=np.array([v for r in ns for v in (r[3],r[4])],dtype=bool)
    free=np.flatnonzero(~fixed); restrained=np.flatnonzero(fixed)
    elems=[]
    for eid,i,j,E,A in es:
        u,v=ns[pos[i]],ns[pos[j]]
        dx=v[1]-u[1];dy=v[2]-u[2]; L=math.hypot(dx,dy)
        if L<=1e-9:raise ValueError(f"Bara {eid}: lungime nulă.")
        c,s=dx/L,dy/L
        B=np.array([-c,-s,c,s]); k=E*A/L*np.outer(B,B)
        ix=np.array([2*pos[i],2*pos[i]+1,2*pos[j],2*pos[j]+1])
        K[np.ix_(ix,ix)]+=k
        elems.append(dict(id=eid,i=i,j=j,E=E,A=A,L=L,c=c,s=s,B=B,k=k,ix=ix))
    d=np.zeros(2*n); condition=1.0
    Kff=K[np.ix_(free,free)]
    if not len(restrained): raise ValueError("Structura nu are reazeme.")
    if len(free):
        eig=np.linalg.eigvalsh(Kff)
        if eig[-1]<=0 or eig[0]<=max(1e-12*eig[-1],1e-12):
            raise ValueError("Structură instabilă sau matrice prost condiționată. Verifică reazemele și conectivitatea; nu se dau rezultate.")
        condition=float(eig[-1]/eig[0]);d[free]=np.linalg.solve(Kff,F[free])
    R=K@d-F
    for e in elems:
        dl=float(e["B"]@d[e["ix"]]); e["dl"]=dl;e["N"]=e["E"]*e["A"]/e["L"]*dl;e["sigma"]=e["N"]/e["A"]
    loads=(F+R).reshape(n,2)
    eqx,eqy=loads.sum(axis=0)
    eqmom=sum(r[1]*loads[a,1]-r[2]*loads[a,0] for a,r in enumerate(ns))
    residual=float(np.max(np.abs(R[free]))) if len(free) else 0
    scale=max(1.,np.max(np.abs(F)),np.max(np.abs(R)))
    Lref=max(1.,max(math.hypot(r[1],r[2]) for r in ns))
    ok=bool(residual<=1e-7*scale and abs(eqx)<=1e-7*scale and abs(eqy)<=1e-7*scale and abs(eqmom)<=1e-7*scale*Lref)
    return dict(ns=ns,elems=elems,K=K,F=F,d=d,R=R,free=free,fixed=restrained,Kff=Kff,condition=condition,eq=(eqx,eqy,eqmom),res=residual,ok=ok)
def arr(a):
    return np.array2string(np.asarray(a),precision=6,suppress_small=False,max_line_width=115,threshold=100000)
def g(v):return f"{float(v):.7g}"
def report(m,title):
    ns,es=m["ns"],m["elems"]
    a=[f"CALCULATOR CCIA | {title}","Analiză statică liniară MEF: bare plane articulate, încărcări nodale.","Unități: mm, N, N/mm²; încărcări introduse în kN, deplasări în mm. +N = întindere, -N = compresiune.","Model didactic; nu este verificare de rezistență conform normativului și nu este proiect de execuție.","",
       "1. DISCRETIZARE ȘI DATE","Nod | x [mm] | y [mm] | blocaj x,y | Fx,Fy [kN]"]
    for i,x,y,bx,by,fx,fy in ns:a.append(f"{i:>3} | {g(x):>11} | {g(y):>11} | {bx},{by} | {g(fx)}, {g(fy)}")
    a.extend(["","Grade de libertate în ordinea nodurilor din tabel: "+", ".join(f"D{2*k+1}=ux({r[0]}), D{2*k+2}=uy({r[0]})" for k,r in enumerate(ns)),
              "D restricționate: "+", ".join("D"+str(k+1) for k in m["fixed"]),"D libere: "+", ".join("D"+str(k+1) for k in m["free"]),
              "P [N] = "+arr(m["F"]),"","2. RIGIDITATE ELEMENTALĂ","L = sqrt((xj-xi)^2+(yj-yi)^2); c=(xj-xi)/L; s=(yj-yi)/L","b=[-c,-s,c,s]; k=(E*A/L) * bᵀ*b [N/mm]."])
    for e in es:
        u=next(r for r in ns if r[0]==e["i"]);v=next(r for r in ns if r[0]==e["j"])
        a.extend(["",f"Bara {e['id']}: {e['i']} → {e['j']}; E={g(e['E'])}; A={g(e['A'])}",f"L = sqrt(({g(v[1])}-{g(u[1])})²+({g(v[2])}-{g(u[2])})²) = {g(e['L'])} mm",f"c={g(e['c'])}; s={g(e['s'])}; EA/L = {g(e['E'])} * {g(e['A'])} / {g(e['L'])} = {g(e['E']*e['A']/e['L'])} N/mm",f"GL: {list((e['ix']+1).tolist())}",arr(e["k"])])
    a.extend(["","3. ASAMBLARE: K = suma matricelor elementale extinse [N/mm]",arr(m["K"]),"","4. CONDIȚII LA LIMITĂ ȘI DEPLASĂRI","K_LL * D_L = P_L; deplasări impuse nule","K_LL =",arr(m["Kff"]),"P_L [N] = "+arr(m["F"][m["free"]]),"D [mm] = "+arr(m["d"]),"","5. REACȚIUNI: R = K*D - P [N]","Nod | ux [mm] | uy [mm] | Rx [kN] | Ry [kN]"])
    for k,r in enumerate(ns):
        a.append(f"{r[0]:>3} | {g(m['d'][2*k]):>13} | {g(m['d'][2*k+1]):>13} | {g(m['R'][2*k]/1000) if r[3] else 'liber':>13} | {g(m['R'][2*k+1]/1000) if r[4] else 'liber':>13}")
    a.extend(["","6. EFORTURI AXIALE ȘI TENSIUNI","ΔL=b*D_e; N=EA/L*ΔL; σ=N/A."])
    for e in es:
        a.append(f"Bara {e['id']}: ΔL = {arr(e['B'])} · {arr(m['d'][e['ix']])} = {g(e['dl'])} mm; N=({g(e['E'])}*{g(e['A'])}/{g(e['L'])})*{g(e['dl'])} = {g(e['N']/1000)} kN; σ={g(e['N'])}/{g(e['A'])} = {g(e['sigma'])} MPa.")
    a.extend(["","7. VERIFICĂRI NUMERICE",f"Reziduu maxim la GL libere: {g(m['res'])} N",f"ΣFx={g(m['eq'][0])} N; ΣFy={g(m['eq'][1])} N; ΣM₀={g(m['eq'][2])} N·mm",f"Condiționare K_LL: {g(m['condition'])}",f"Verificare numerică: {'OK' if m['ok'] else 'NU A TRECUT; verifică intrările'}.", "Notă: nu sunt verificate flambajul, deformațiile admisibile, îmbinările, plasticitatea sau normele de dimensionare."])
    return "\n".join(a)
