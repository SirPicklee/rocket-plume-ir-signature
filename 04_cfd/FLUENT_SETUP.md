# Ansys Fluent setup

Case files (`.cas.h5/.dat.h5`) are not in the repository (size); this page lists every setting needed to rebuild them from `03_mesh/plume_blocks_<level>.msh`.

## Solver
- 2D **axisymmetric**, double precision, pressure-based **Coupled**, pseudo-transient (Global Time Step, automatic, factor 1).
- Energy on. Operating pressure 101 325 Pa.
- Viscous: **SST k-ω** + Compressibility Effects + Production Limiter.
- Species transport, **no reactions (frozen)**, `mixture-template`: h2o, o2, h2, co, co2, n2 (n2 last).
  Density ideal-gas, Cp mixing-law (species: piecewise polynomial, 300–5000 K); μ, k, D constant (Fluent defaults).
- Discretisation: second-order upwind for all equations (first order for the start-up), least-squares gradients.
- Species AMG stabilisation: BCGSTAB.
- Convergence: continuity 1e-5, others 1e-6 (absolute).

## Boundary conditions
| Zone | Type | Settings |
|---|---|---|
| inlet | pressure-inlet | p0 = 9.6 MPa gauge (97 bar abs), initial 9.5 MPa, T0 = 3643 K; Y: H2O 0.2629, CO2 0.3525, CO 0.3721, H2 0.0124, O2 0; 5 %, Dh = 0.498 m |
| farfield_upstream | pressure-inlet | 0 Pa gauge, 300 K, air (Y_O2 0.233); 1 %, μt/μ = 1 |
| farfield_top, outlet | pressure-outlet | 0 Pa gauge, backflow 300 K air; 5 %, μt/μ = 10 |
| nozzle_wall, lip, body_wall | wall | adiabatic, no slip |
| axis | axis | — |

Inlet composition: CEA equilibrium composition at the nozzle exit (01_cea), held frozen everywhere (mole fractions H2O 0.347, CO 0.316, CO2 0.190, H2 0.147).

## Start-up sequence (what worked)
1. Initialise from `farfield_upstream`, axial velocity 50 m/s, species = exhaust composition, first-order schemes, **laminar**.
2. Pressure ramp at the inlet: 11 bar / 1500 K → 41 bar / 3000 K → 97 bar / 3643 K (300–400 iterations each).
3. Switch to SST k-ω, then to second order; iterate to the convergence criteria.

Lesson learned: inviscid flow + species transport diverges at the first iteration (no diffusion and zero initial
velocity leave the species matrix empty); laminar viscosity and a small initial velocity fix it.

## Mass flow through the nozzle
| Stage | ṁ (kg/s) |
|---|---|
| 11 bar / 1500 K (laminar, 1st order) | 54.0 |
| 41 bar / 3000 K | 139.4 |
| 97 bar / 3643 K, SST, 2nd order, medium mesh | **291.6** |
| CEA ideal (equilibrium) | ~282 |

## Files here
- `profiles_{coarse,medium,fine}.csv` – node values on the axis and on radial lines at x = 2, 5, 10, 20 m.
- `mesh_independence_gci.csv` – grid-convergence (Roache GCI) table, from `mesh_independence.py`.
- `field_medium.csv.gz` – full medium-mesh field (cell centres): T, absolute p, mole fractions of H2O/CO2/CO, Mach, axial velocity, cell volume. Input to `05_ir`.
