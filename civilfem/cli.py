"""CLI for a local project JSON input. No network or AI services."""
import argparse
import json
import sys
from pathlib import Path
import numpy as np
from .core import solve, report

def load_project(path):
    path=Path(path)
    if path.stat().st_size>500_000:
        raise ValueError("Project file exceeds 500 KB.")
    obj=json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(obj,dict) or obj.get("schema")!=1:
        raise ValueError("Expected project schema 1.")
    for key in ("title","nodes","bars"):
        if not isinstance(obj.get(key),str) or len(obj[key])>100000:
            raise ValueError(f"Invalid project field: {key}")
    return obj

def result_dict(m):
    ns=m["ns"]
    nodes=[{"id":r[0],"ux_mm":float(m["d"][2*k]),"uy_mm":float(m["d"][2*k+1]),"rx_kN":float(m["R"][2*k]/1000) if r[3] else None,"ry_kN":float(m["R"][2*k+1]/1000) if r[4] else None} for k,r in enumerate(ns)]
    e=[{"id":v["id"],"node_i":v["i"],"node_j":v["j"],"length_mm":v["L"],"direction_cosines":[v["c"],v["s"]],"axial_force_kN":float(v["N"]/1000),"stress_MPa":float(v["sigma"]),"extension_mm":v["dl"]} for v in m["elems"]]
    return {"units":{"displacement":"mm","reaction":"kN","axial_force":"kN","stress":"MPa","stiffness":"N/mm"},"nodes":nodes,"elements":e,"stiffness_matrix":m["K"].tolist(),"checks":{"passed":m["ok"],"free_dof_residual_N":m["res"],"sum_Fx_N":float(m["eq"][0]),"sum_Fy_N":float(m["eq"][1]),"sum_M_N_mm":float(m["eq"][2]),"condition_number":m["condition"]}}

def main(argv=None):
    p=argparse.ArgumentParser(description="Educational 2D truss finite-element calculator")
    p.add_argument("project",type=Path)
    p.add_argument("--format",choices=("text","json"),default="text")
    p.add_argument("--output",type=Path)
    args=p.parse_args(argv)
    try:
        job=load_project(args.project);m=solve(job["nodes"],job["bars"])
        out=report(m,job["title"]) if args.format=="text" else json.dumps(result_dict(m),indent=2,ensure_ascii=False,allow_nan=False)
        if args.output:
            if args.output.resolve()==args.project.resolve():
                raise ValueError("Output must not overwrite the project.")
            # Exclusive creation: avoid replacing an existing report.
            with args.output.open("x",encoding="utf-8") as f:f.write(out+"\n")
        else:
            if hasattr(sys.stdout,"reconfigure"):sys.stdout.reconfigure(encoding="utf-8")
            print(out)
        return 0 if m["ok"] else 2
    except (ValueError,OSError,np.linalg.LinAlgError,OverflowError) as e:
        print(f"Error: {e}",file=sys.stderr)
        return 1
