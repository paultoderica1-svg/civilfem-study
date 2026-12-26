# Analytical verification

Coordinates (mm): node 1 (0,0), node 2 (4000,0), node 3 (2000,3000). Node 1 restrains x and y; node 2 restrains y. The apex carries -100 kN vertically. Each bar uses E=200000 N/mm² and A=2000 mm².

By symmetry and global equilibrium, Ry1=Ry2=50 kN and Rx1=0. The inclined lengths are sqrt(2000²+3000²)=3605.551 mm. At the apex, axial forces equal -100/(2*(3000/3605.551))=-60.0925 kN (compression). The bottom bar axial force is 60.0925*(2000/3605.551)=33.3333 kN (tension). Corresponding stresses are -30.0463 MPa and +16.6667 MPa. This static calculation supplies independent expected values for the regression test. The tests also check a single bar with theoretical displacement F L / EA = 0.5 mm, invalid input, mechanism detection, matrix symmetry, residuals, and node ordering.

Numerical consistency is not a design check. No code-compliance or member resistance checks are carried out.
