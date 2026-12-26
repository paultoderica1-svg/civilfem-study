# CivilFEM Study

A small, transparent offline finite-element learning tool for civil-engineering students.

CivilFEM Study solves **linear-elastic, pin-jointed, planar trusses** using the direct stiffness method. Instead of returning only a number, it exposes element geometry, direction cosines, local stiffness contributions, the assembled global matrix, boundary conditions, nodal displacements, support reactions, axial forces, stresses and equilibrium checks.

## Who it is for

Students working through mechanics and introductory FEM exercises, instructors preparing examples, and anyone learning how stiffness matrices are assembled. The project is educational; it is **not** a structural-design or code-compliance tool.

## Quick start

Python 3.10+ and NumPy are required. From the project directory:

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -e .
.venv\Scripts\python.exe -m civilfem examples/triangle.json
.venv\Scripts\python.exe -m civilfem examples/triangle.json --format json --output result.json
.venv\Scripts\python.exe -m unittest discover -s tests -v
```

On macOS/Linux, substitute `.venv/bin/python`. The text report is currently Romanian; the JSON output uses English field names and documented units. There is no network access, account, API key or AI dependency.

Optional Windows/Linux/macOS desktop interface (Romanian, Tk required): install the optional dependencies with `python -m pip install -e ".[gui]"` and run `python -m civilfem.gui`. Tk is shipped with many Python installations; on some Linux distributions the system's Python Tk package is required. The interface lets users edit nodes and elements, display a scaled deformed shape, save project files, and export reports.

## Input format

`examples/triangle.json` is a synthetic, hand-checkable example. JSON fields:

- `schema`: version 1.
- `title`: a descriptive project title.
- `nodes`: one whitespace- or semicolon-separated row per node: `id x_mm y_mm fix_x fix_y fx_kN fy_kN`. IDs are positive integers; 1 means fixed, 0 means free. Positive forces act along the positive global axes.
- `bars`: one row per element: `id node_i node_j E_N_mm2 area_mm2`. Material modulus and area must be positive.

Lines beginning with `#` are comments. Decimal dots and commas are accepted; use spaces or semicolons to separate fields.

The example is a symmetrical three-bar triangle, with a 100 kN downward load at the apex. It has vertical support reactions of 50 kN each. The two inclined bars are in compression and the horizontal bar is in tension. See [the benchmark](docs/verification.md) for derivation.

## Numerical method

For each element, let `L` be the length, `c = dx / L`, `s = dy / L`, and `B = [-c, -s, c, s]`. Assemble `k = (EA/L) B^T B` into the global stiffness matrix; eliminate zero prescribed displacements and solve the free system. Recover `R = Kd - F`, then `N = (EA/L) B d_e` and `sigma = N/A`. Positive axial force denotes tension.

The solver uses N and mm internally, converting input kN to N. It rejects invalid geometry, zero-length elements, singular or severely ill-conditioned constrained systems. The reported equilibrium and free-DOF residual checks verify numerical consistency, not design adequacy.

## Scope and limitations

Only small-displacement, static, linear-elastic, pin-jointed 2D trusses with nodal forces and zero prescribed translations; maximum 40 nodes and 120 bars. No frames, beam bending, distributed loads, buckling, nonlinear material behavior, reinforced-concrete design, resistance checks, Eurocode compliance or construction-ready output. An apparent converged result does not establish safety.

For real structures consult a qualified engineer and an appropriately validated professional workflow. For academic assignments use the tool within the instructor's requirements and review the derivations.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Useful contributions include independently verified benchmarks, test coverage, documentation, accessibility improvements, translations and additional error checks. Feature ideas: improve report formatting, CSV import/export, and develop a separately validated beam/frame module.

## License

Licensed under the [MIT License](LICENSE).
