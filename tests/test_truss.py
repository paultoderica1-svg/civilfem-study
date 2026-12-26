import json
import math
import unittest
from pathlib import Path
import numpy as np
from civilfem.core import solve, parse, report
from civilfem.cli import load_project, result_dict

ROOT = Path(__file__).resolve().parents[1]
MODEL = load_project(ROOT / "examples" / "triangle.json")

class TrussTests(unittest.TestCase):
    def test_axial_single_bar(self):
        m=solve("1 0 0 1 1 0 0\n2 1000 0 0 1 10 0","1 1 2 200000 100")
        self.assertAlmostEqual(m["d"][2], 0.5)
        self.assertAlmostEqual(m["R"][0], -10000)
        self.assertAlmostEqual(m["elems"][0]["sigma"],100)
        self.assertTrue(m["ok"])

    def test_symmetric_triangle_analytic(self):
        m=solve(MODEL["nodes"],MODEL["bars"])
        # Vertical equilibrium and symmetry: 50 kN at each support.
        np.testing.assert_allclose(m["R"][[0,1,3]], [0,50000,50000], atol=1e-7)
        # Apex joint: N_diagonal = -P/(2 sin theta), theta=atan(3000/2000).
        diag=-100000*math.sqrt(13)/6
        base=100000/3
        forces={e["id"]:e["N"] for e in m["elems"]}
        np.testing.assert_allclose([forces[1],forces[2],forces[3]],[base,diag,diag],rtol=1e-9,atol=1e-6)
        self.assertTrue(m["ok"])
        self.assertLess(m["res"],1e-7)
        np.testing.assert_allclose(m["K"],m["K"].T,atol=1e-10)

    def test_node_order_independence(self):
        lines=[l for l in MODEL["nodes"].splitlines() if l.strip() and not l.startswith("#")]
        a=solve(MODEL["nodes"],MODEL["bars"]);b=solve("\n".join(reversed(lines)),MODEL["bars"])
        np.testing.assert_allclose([e["N"] for e in a["elems"]],[e["N"] for e in b["elems"]],atol=1e-7)
        self.assertTrue(b["ok"])

    def test_unstable_mechanism(self):
        with self.assertRaises(ValueError):
            solve("1 0 0 1 1 0 0\n2 1000 0 0 0 0 1","1 1 2 200000 100")
    def test_zero_length(self):
        with self.assertRaises(ValueError):
            solve("1 0 0 1 1 0 0\n2 0 0 0 1 10 0","1 1 2 200000 100")
    def test_invalid_material_duplicate_node_and_connectivity(self):
        n="1 0 0 1 1 0 0\n2 1000 0 0 1 10 0"
        for bars in ("1 1 2 0 100","1 1 3 200000 100","1 1 1 200000 100"):
            with self.subTest(bars=bars), self.assertRaises(ValueError):parse(n,bars)
        with self.assertRaises(ValueError):parse(n+"\n1 1 1 0 0 0 0","1 1 2 200000 100")
    def test_report_and_json_serialization(self):
        m=solve(MODEL["nodes"],MODEL["bars"])
        self.assertIn("ASAMBLARE",report(m,MODEL["title"]))
        out=json.loads(json.dumps(result_dict(m),allow_nan=False))
        self.assertEqual(len(out["elements"]),3)
        self.assertTrue(out["checks"]["passed"])
        self.assertEqual(out["units"]["axial_force"],"kN")
if __name__=="__main__":
    unittest.main()
