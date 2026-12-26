# -*- coding: utf-8 -*-
"""Calculator CCIA. Instrument didactic offline pentru ferme plane articulate."""
import json, math, re, sys, os, tempfile, pathlib, datetime
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import numpy as np
from docx import Document
from docx.shared import Pt, Inches
ROOT=pathlib.Path(__file__).resolve().parent
LAST=pathlib.Path.home()/".civilfem-study"/"Ultimul-proiect.json"
BG="#111827"; PANEL="#1e293b"; IN="#0f172a"; TEXT="#e6edf7"; MUTED="#a8b7cc"; ACC="#8b9cff"; GREEN="#67d8ad"; RED="#ff8f98"; LINE="#394a65"
NODES = """# id x_mm y_mm fix_x fix_y fx_kN fy_kN
1 0 0 1 1 0 0
2 4000 0 0 1 0 0
3 2000 3000 0 0 0 -100"""
BARS = """# id node_i node_j E_N_mm2 area_mm2
1 1 2 200000 2000
2 1 3 200000 2000
3 2 3 200000 2000"""
EXNAME = "Exemplu didactic - ferma triunghiulara"

from .core import solve, parse, report, number, arr, g

def atomic(path,data):
    path=pathlib.Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(prefix=path.name+".",suffix=".tmp",dir=path.parent)
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as f: f.write(data);f.flush();os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
def valid_project(data):
    if not isinstance(data,dict) or data.get("schema")!=1: raise ValueError("Fișier de proiect incompatibil.")
    for key in ("title","nodes","bars"):
        if not isinstance(data.get(key),str) or len(data[key])>100000: raise ValueError("Date de proiect invalide.")
    return data
class GUI(tk.Tk):
    def __init__(self):
        super().__init__();self.title("CivilFEM Study | Inginerie civilă");self.geometry("1440x880");self.minsize(1000,680);self.configure(bg=BG);self.model=None;self.report_text="";self.project_title=tk.StringVar(value=EXNAME);self.status=tk.StringVar(value="Gata • aplicație locală")
        self.protocol("WM_DELETE_WINDOW",self.on_close)
        st=ttk.Style(self);st.theme_use("clam");st.configure(".",background=BG,foreground=TEXT,font=("Segoe UI",10));st.configure("TFrame",background=BG);st.configure("TLabel",background=BG,foreground=TEXT);st.configure("TButton",background=PANEL,foreground=TEXT,padding=(12,7),borderwidth=1);st.map("TButton",background=[("active","#33435c"),("pressed","#3a4b64")]);st.configure("Accent.TButton",background="#5669cc",foreground="white",font=("Segoe UI Semibold",10));st.map("Accent.TButton",background=[("active","#6579e7")]);st.configure("TNotebook",background=BG,borderwidth=0);st.configure("TNotebook.Tab",background=PANEL,foreground=MUTED,padding=(18,10));st.map("TNotebook.Tab",background=[("selected","#344567")],foreground=[("selected",TEXT)]);st.configure("TEntry",fieldbackground=IN,foreground=TEXT,insertcolor=TEXT);st.configure("TCombobox",fieldbackground=IN,foreground=TEXT,selectbackground=IN,selectforeground=TEXT);st.map("TCombobox",fieldbackground=[("readonly",IN)],foreground=[("readonly",TEXT)])
        head=tk.Frame(self,bg=PANEL,padx=22,pady=14);head.pack(fill="x")
        tk.Label(head,text="CIVILFEM  STUDY",font=("Segoe UI Semibold",21),fg=TEXT,bg=PANEL).pack(side="left")
        tk.Label(head,text="Instrument didactic • offline • calcule reproductibile",font=("Segoe UI",11),fg=MUTED,bg=PANEL).pack(side="right")
        nb=ttk.Notebook(self);nb.pack(fill="both",expand=True,padx=18,pady=14)
        self.mef=ttk.Frame(nb);self.matrix=ttk.Frame(nb);self.units=ttk.Frame(nb);nb.add(self.mef,text="  MEF • Bare plane  ");nb.add(self.matrix,text="  Calcul matricial  ");nb.add(self.units,text="  Conversii unități  ")
        self.build_mef();self.build_matrix();self.build_units()
        tk.Label(self,textvariable=self.status,fg=MUTED,bg=PANEL,padx=18,pady=8,anchor="w").pack(fill="x",side="bottom")
        data={"schema":1,"title":EXNAME,"nodes":NODES,"bars":BARS}
        try:
            if LAST.exists():data=valid_project(json.loads(LAST.read_text(encoding="utf-8")))
        except Exception as e:self.status.set("Ultimul proiect nu a putut fi deschis; am încărcat exemplul.")
        self.load(data); self.calculate(silent=True)
    def label(self,parent,text,size=10,color=MUTED):
        return tk.Label(parent,text=text,font=("Segoe UI",size),fg=color,bg=BG,anchor="w",justify="left",wraplength=550)
    def txt(self,parent,height=8,font=("Consolas",11)):
        frame=ttk.Frame(parent);frame.pack(fill="both",expand=True,pady=(4,9))
        box=tk.Text(frame,height=height,bg=IN,fg=TEXT,insertbackground=TEXT,selectbackground="#45588a",font=font,wrap="none",relief="flat",padx=10,pady=8,undo=True)
        scroll=ttk.Scrollbar(frame,orient="vertical",command=box.yview);hs=ttk.Scrollbar(frame,orient="horizontal",command=box.xview)
        box.configure(yscrollcommand=scroll.set,xscrollcommand=hs.set);frame.rowconfigure(0,weight=1);frame.columnconfigure(0,weight=1);box.grid(row=0,column=0,sticky="nsew");scroll.grid(row=0,column=1,sticky="ns");hs.grid(row=1,column=0,sticky="ew")
        return box
    def build_mef(self):
        top=ttk.Frame(self.mef);top.pack(fill="x",pady=(0,8))
        ttk.Label(top,text="Proiect:").pack(side="left",padx=(4,8));ttk.Entry(top,textvariable=self.project_title,width=49).pack(side="left",fill="x",expand=True,padx=4)
        for t,fn,style in [("Exemplu didactic",self.example,"TButton"),("Proiect nou",self.new,"TButton"),("Deschide",self.open,"TButton"),("Salvează",self.save,"TButton"),("CALCULEAZĂ",self.calculate,"Accent.TButton")]:ttk.Button(top,text=t,command=fn,style=style).pack(side="left",padx=3)
        pan=ttk.Panedwindow(self.mef,orient="horizontal");pan.pack(fill="both",expand=True)
        left=ttk.Frame(pan,padding=10);right=ttk.Frame(pan,padding=10);pan.add(left,weight=2);pan.add(right,weight=3)
        self.label(left,"01   NODURI • coordonate, blocaje și forțe",12,TEXT).pack(fill="x")
        self.label(left,"ID  X[mm]  Y[mm]  blocX  blocY  Fx[kN]  Fy[kN]\n0=liber, 1=blocat. Forțe x dreapta, y sus.").pack(fill="x")
        self.nodes=self.txt(left,8)
        self.label(left,"02   BARE • conectivitate, modul de elasticitate, arie",12,TEXT).pack(fill="x")
        self.label(left,"ID  nod_i  nod_j  E[N/mm²]  A[mm²]\nFolosește spații sau ; între coloane. Zecimale cu . sau ,").pack(fill="x")
        self.bars=self.txt(left,7)
        self.label(left,"Exemplu didactic: verifică enunțul lucrării tale înainte de utilizare. Modelul acceptă numai bare articulate cu încărcări aplicate în noduri.",10).pack(fill="x")
        self.label(right,"03   REZULTATE • schemă și calcule pas cu pas",12,TEXT).pack(fill="x")
        self.summary=tk.StringVar(value="Introdu datele și calculează.");self.report_var=tk.StringVar(value="")
        tk.Label(right,textvariable=self.summary,fg=GREEN,bg=BG,font=("Segoe UI Semibold",12),anchor="w",wraplength=700,justify="left").pack(fill="x",pady=4)
        self.canvas=tk.Canvas(right,bg=IN,height=255,highlightthickness=1,highlightbackground=LINE);self.canvas.pack(fill="x");self.canvas.bind("<Configure>",lambda _:self.draw())
        row=ttk.Frame(right);row.pack(fill="x",pady=6)
        for t,fn in [("Export TXT",lambda:self.export(False)),("Export Word",lambda:self.export(True)),("Copiază raport",self.copy_report)]:ttk.Button(row,text=t,command=fn).pack(side="left",padx=(0,6))
        self.output=self.txt(right,11);self.output.configure(state="disabled")
        for box in (self.nodes,self.bars):
            box.bind("<<Modified>>",self.edited)
    def edited(self,event):
        box=event.widget
        if box.edit_modified():
            box.edit_modified(False)
            if self.model is not None:
                self.model=None;self.report_text="";self.summary.set("Date modificate — recalculează pentru rezultate actuale.");self.set_output("");self.draw();self.status.set("Date nesalvate.")
    def get_data(self):
        return {"schema":1,"title":self.project_title.get(),"nodes":self.nodes.get("1.0","end-1c"),"bars":self.bars.get("1.0","end-1c")}
    def load(self,data):
        self.model=None;self.report_text="";self.project_title.set(data["title"])
        for box,key in [(self.nodes,"nodes"),(self.bars,"bars")]:
            box.delete("1.0","end");box.insert("1.0",data[key]);box.edit_modified(False)
        self.set_output("");self.summary.set("Date încărcate. Apasă CALCULEAZĂ.");self.draw()
    def example(self):
        if messagebox.askyesno("Exemplu","Înlocuiești datele din editor cu exemplul triunghiular? Salvează înainte dacă dorești să păstrezi proiectul actual."):
            self.load({"schema":1,"title":EXNAME,"nodes":NODES,"bars":BARS});self.calculate()
    def new(self):
        if messagebox.askyesno("Proiect nou","Înlocuiești datele din editor cu un proiect nou? Salvează înainte dacă dorești să păstrezi proiectul actual."):
            self.load({"schema":1,"title":"Proiect MEF nou","nodes":"# ID X Y blocX blocY Fx Fy\n","bars":"# ID nod_i nod_j E A\n"})
    def open(self):
        p=filedialog.askopenfilename(filetypes=[("Proiect CCIA","*.json")])
        if not p:return
        try:
            if pathlib.Path(p).stat().st_size>500000:raise ValueError("Fișier prea mare.")
            data=valid_project(json.loads(pathlib.Path(p).read_text(encoding="utf-8-sig")))
            if messagebox.askyesno("Deschide proiect","Înlocuiești datele din editor cu proiectul ales?"):
                self.load(data);self.calculate()
        except Exception as e:messagebox.showerror("Proiect",str(e))
    def save(self):
        p=filedialog.asksaveasfilename(defaultextension=".json",filetypes=[("Proiect CCIA","*.json")],initialfile="Proiect-CCIA.json")
        if not p:return
        try:atomic(p,json.dumps(self.get_data(),ensure_ascii=False,indent=2));self.status.set("Proiect salvat: "+pathlib.Path(p).name)
        except Exception as e:messagebox.showerror("Salvare",str(e))
    def remember(self):
        atomic(LAST,json.dumps(self.get_data(),ensure_ascii=False,indent=2))
    def on_close(self):
        try:self.remember()
        except Exception as e:
            if not messagebox.askyesno("Salvare nereușită",str(e)+"\nÎnchizi fără a salva?"):return
        self.destroy()
    def set_output(self,txt):
        self.output.configure(state="normal");self.output.delete("1.0","end");self.output.insert("1.0",txt);self.output.configure(state="disabled")
    def calculate(self,silent=False):
        data=self.get_data()
        try:
            m=solve(data["nodes"],data["bars"]);self.model=m;self.report_text=report(m,data["title"])
            md=max(abs(m["d"]),default=0);nn=max((abs(e["N"]) for e in m["elems"]),default=0)
            self.summary.set(f"{len(m['ns'])} noduri • {len(m['elems'])} bare | max |D| = {g(md)} mm | max |N| = {g(nn/1000)} kN | {'VERIFICAT NUMERIC' if m['ok'] else 'VERIFICARE EȘUATĂ'}")
            self.set_output(self.report_text);self.draw()
            try:self.remember();self.status.set("Calcul complet. Ultimul proiect salvat pe disc.")
            except Exception as e:self.status.set("Calcul complet, dar autosalvarea a eșuat: "+str(e))
        except (ValueError,np.linalg.LinAlgError,OverflowError) as e:
            self.model=None;self.report_text="";self.summary.set("Calcul indisponibil: "+str(e));self.set_output("");self.draw();self.status.set("Verifică datele de intrare.")
            if not silent:messagebox.showerror("Date / stabilitate",str(e))
    def draw(self):
        c=self.canvas;c.delete("all")
        if not self.model:return
        m=self.model;ns=m["ns"];xy=np.array([[r[1],r[2]] for r in ns],float);ids={r[0]:k for k,r in enumerate(ns)}
        span=max(float(np.ptp(xy[:,0])),float(np.ptp(xy[:,1])),1);mx=(xy.min(axis=0)+xy.max(axis=0))/2;d=m["d"].reshape(-1,2);md=max(float(np.linalg.norm(d,axis=1).max()),1e-30);factor=0.11*span/md if md>1e-15 else 0
        w=max(c.winfo_width(),400);h=max(c.winfo_height(),250);sx=(w-100)/max(np.ptp(xy[:,0]),span*.12);sy=(h-90)/max(np.ptp(xy[:,1]),span*.12);sc=min(sx,sy)*.8
        def p(q):return (w/2+(q[0]-mx[0])*sc,h/2-(q[1]-mx[1])*sc+4)
        c.create_text(12,13,text="— inițial   - - deformată amplificată × "+g(factor)+"   verde: întindere   roșu: compresiune",anchor="w",fill=MUTED,font=("Segoe UI",9))
        for e in m["elems"]:
            i,j=ids[e["i"]],ids[e["j"]];a,b=p(xy[i]),p(xy[j]);color=GREEN if e["N"]>1e-6 else RED if e["N"]< -1e-6 else MUTED
            c.create_line(*a,*b,fill=color,width=3)
            c.create_text((a[0]+b[0])/2+7,(a[1]+b[1])/2-9,text=str(e["id"]),fill=TEXT,font=("Segoe UI",9))
            if factor:c.create_line(*p(xy[i]+d[i]*factor),*p(xy[j]+d[j]*factor),fill=ACC,dash=(5,4),width=2)
        for k,r in enumerate(ns):
            x,y=p(xy[k]);c.create_oval(x-4,y-4,x+4,y+4,fill=TEXT,outline="")
            if r[3] or r[4]:c.create_polygon(x,y+5,x-8,y+18,x+8,y+18,outline=MUTED,fill="",width=2)
            c.create_text(x+12,y-11,text=f"N{r[0]}",fill=TEXT,font=("Segoe UI Semibold",10),anchor="w")
            fx,fy=r[5],r[6];mag=math.hypot(fx,fy)
            if mag:c.create_line(x-35*fx/mag,y+35*fy/mag,x,y,fill="#fbbf24",width=2,arrow="last")
    def current_report(self):
        if not self.report_text:raise ValueError("Calculează mai întâi.")
        return report(self.model,self.project_title.get())
    def export(self,word):
        try:r=self.current_report()
        except ValueError as e:messagebox.showinfo("Export",str(e));return
        ext=".docx" if word else ".txt";p=filedialog.asksaveasfilename(defaultextension=ext,filetypes=[("Word" if word else "Text","*"+ext)],initialfile="Raport-MEF"+ext)
        if not p:return
        try:
            if word:
                doc=Document();section=doc.sections[0];section.page_width=Inches(11.7);section.page_height=Inches(8.3);section.left_margin=section.right_margin=Inches(0.65);doc.add_heading("Raport de calcul MEF",0)
                for line in r.splitlines():
                    if re.match(r"^\d\. [A-ZĂÎȘȚ]",line):doc.add_heading(line,1)
                    else:
                        para=doc.add_paragraph(line);para.paragraph_format.space_after=Pt(0)
                        for run in para.runs:run.font.name="Consolas";run.font.size=Pt(9)
                doc.save(p)
            else:atomic(p,r)
            self.status.set("Raport salvat: "+pathlib.Path(p).name)
        except Exception as e:messagebox.showerror("Export",str(e))
    def copy_report(self):
        try:self.clipboard_clear();self.clipboard_append(self.current_report());self.status.set("Raport copiat.")
        except ValueError as e:messagebox.showinfo("Raport",str(e))
    def build_matrix(self):
        self.label(self.matrix,"Sistem liniar A·x = b",18,TEXT).pack(anchor="w",pady=(15,5))
        self.label(self.matrix,"Câte un rând al matricei pe linie, valori separate prin spații. Vectorul b: valori separate prin spații.").pack(anchor="w")
        pan=ttk.Panedwindow(self.matrix,orient="horizontal");pan.pack(fill="both",expand=True,pady=10)
        l=ttk.Frame(pan,padding=10);r=ttk.Frame(pan,padding=10);pan.add(l,weight=1);pan.add(r,weight=2)
        self.label(l,"Matricea A").pack(fill="x");self.ma=self.txt(l,6);self.ma.insert("1.0","4 1\n1 3")
        self.label(l,"Vectorul b").pack(fill="x");self.mb=self.txt(l,3);self.mb.insert("1.0","1 2")
        ttk.Button(l,text="Rezolvă sistemul",command=self.matrix_solve,style="Accent.TButton").pack(anchor="w")
        self.label(r,"Rezolvare și verificare",13,TEXT).pack(fill="x");self.mout=self.txt(r,14)
    def matrix_solve(self):
        try:
            a=np.array([[number(x) for x in re.split(r"[;\s]+",s.strip())] for s in self.ma.get("1.0","end").splitlines() if s.strip()],float)
            b=np.array([number(x) for x in re.split(r"[;\s]+",self.mb.get("1.0","end").strip())],float)
            if a.ndim!=2 or a.shape[0]!=a.shape[1] or a.shape[0]!=len(b) or not 1<=len(b)<=80:raise ValueError("A trebuie pătrată, b de aceeași dimensiune (1–80).")
            cond=float(np.linalg.cond(a))
            if not math.isfinite(cond) or cond>1e12:raise ValueError("Matrice singulară sau prost condiționată.")
            x=np.linalg.solve(a,b);res=a@x-b
            s="A·x = b\nA =\n"+arr(a)+"\nb = "+arr(b)+"\nx = "+arr(x)+"\n\nVerificare A·x = "+arr(a@x)+"\nReziduu A·x-b = "+arr(res)+f"\nmax |reziduu| = {g(max(abs(res)))}\ncond(A) = {g(cond)}"
        except Exception as e:s="Eroare: "+str(e)
        self.mout.delete("1.0","end");self.mout.insert("1.0",s)
    def build_units(self):
        self.label(self.units,"Convertor de unități",18,TEXT).pack(anchor="w",pady=(15,5))
        self.label(self.units,"Alege mărimea și unitățile. Conversii dimensionale exacte.").pack(anchor="w")
        self.unitgroups={"Lungime":{"mm":.001,"cm":.01,"m":1},"Arie":{"mm²":1e-6,"cm²":1e-4,"m²":1},"Forță":{"N":1,"kN":1000,"MN":1e6},"Tensiune / E":{"Pa":1,"kPa":1e3,"MPa (N/mm²)":1e6,"GPa":1e9},"Moment":{"N·mm":.001,"N·m":1,"kN·m":1000},"Moment de inerție":{"mm⁴":1e-12,"cm⁴":1e-8,"m⁴":1}}
        self.dim=tk.StringVar(value="Arie");self.u1=tk.StringVar();self.u2=tk.StringVar();self.uv=tk.StringVar(value="91.5");self.ures=tk.StringVar(value="")
        row=ttk.Frame(self.units,padding=14);row.pack(anchor="w",pady=12)
        for i,(label,var) in enumerate([("Mărime",self.dim),("Valoare",self.uv),("Din",self.u1),("În",self.u2)]):ttk.Label(row,text=label).grid(row=0,column=i,padx=10,sticky="w")
        self.dimc=ttk.Combobox(row,textvariable=self.dim,values=tuple(self.unitgroups),state="readonly",width=18);self.dimc.grid(row=1,column=0,padx=10);ttk.Entry(row,textvariable=self.uv,width=15).grid(row=1,column=1,padx=10)
        self.uc1=ttk.Combobox(row,textvariable=self.u1,state="readonly",width=18);self.uc1.grid(row=1,column=2,padx=10);self.uc2=ttk.Combobox(row,textvariable=self.u2,state="readonly",width=18);self.uc2.grid(row=1,column=3,padx=10)
        self.dimc.bind("<<ComboboxSelected>>",lambda _:self.change_units());self.change_units();self.u1.set("cm²");self.u2.set("mm²");ttk.Button(row,text="Convertește",command=self.convert,style="Accent.TButton").grid(row=1,column=4,padx=10)
        tk.Label(self.units,textvariable=self.ures,fg=GREEN,bg=BG,font=("Segoe UI Semibold",20),anchor="w",padx=24).pack(fill="x",pady=22);self.convert()
    def change_units(self):
        units=list(self.unitgroups[self.dim.get()]);self.uc1["values"]=units;self.uc2["values"]=units;self.u1.set(units[0]);self.u2.set(units[-1]);self.ures.set("")
    def convert(self):
        try:
            units=self.unitgroups[self.dim.get()];a=number(self.uv.get());b=a*units[self.u1.get()]/units[self.u2.get()];self.ures.set(f"{g(a)} {self.u1.get()} = {g(b)} {self.u2.get()}")
        except Exception as e:self.ures.set("Valoare invalidă: "+str(e))

if __name__ == '__main__': GUI().mainloop()
