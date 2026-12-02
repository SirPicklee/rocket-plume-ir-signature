# Rocket Plume IR Signature — from combustion chemistry to detection range

End-to-end simulation of the **mid-wave infrared (MWIR, 3–5 µm) signature** of a Merlin-1D-class LOX/RP-1 rocket engine at sea level:

**NASA CEA → nozzle contour → structured mesh → Ansys Fluent plume CFD → line-of-sight gas radiation → atmosphere + sensor → detection range**

![MWIR image and spectrum](figures/08_mwir_image_spectrum_radcal.png)

## Key results

| Quantity | Value |
|---|---|
| Chamber | 97 bar, 3643 K, O/F 2.36 (CEA) |
| Nozzle | Rao 80 % bell, ε = 16, Dt = 259 mm, De = 1036 mm |
| Mass flow (CFD, frozen exhaust) | **291.6 kg/s** (CEA ideal ≈ 282 kg/s) |
| Mesh independence | all monitored quantities within **< 1 % GCI** (19k / 76k / 304k cells) |
| Side-on radiant intensity, 3–5 µm (no atmosphere) | **≈ 420 kW/sr** |
| Atmospheric band transmittance, sea level, 1 / 10 / 100 km | 0.71 / 0.32 / 0.02 |
| Detection range (SNR 5, clear air, point target) | ~380 km (cooled MWIR camera), ~560 km (IRST class) |
| Geometric line-of-sight limit (observer 10 m, plume at 1 km) | 124 km |

**Takeaway:** in clear air the plume is radiometrically detectable far beyond the horizon — detection is limited by **line of sight, not by signal**. The spectrum shows the classic rocket-plume signature: the centre of the CO₂ 4.3 µm band is self-absorbed by the cooler mixing layer, leaving a *blue spike* (~4.18 µm) and a strong *red wing* (4.4–4.8 µm, CO₂ + CO).

## Pipeline

| Step | Folder | What | Tool |
|---|---|---|---|
| 1 | `01_cea` | Chamber/throat/exit thermochemistry, exhaust composition | NASA CEA (Python) |
| 2 | `02_nozzle` | Rao thrust-optimised bell contour, compared with my own MoC code | Python |
| 3 | `03_mesh` | 4-block structured quad mesh, 3 refinement levels, written directly in Fluent `.msh` format | Python |
| 4 | `04_cfd` | 2D axisymmetric, SST k-ω, frozen 5-species exhaust + air, pressure ramp to 97 bar | Ansys Fluent |
| 5 | `04_cfd` | Grid convergence (Roache GCI) | Python |
| 6 | `05_ir` | Side-on ray tracing through the CFD field, spectral radiance with the RADCAL narrow-band model | Python + Fortran |
| 7 | `05_ir` | Atmospheric transmission (gas + aerosol) and sensor detection range | Python |

### 1–2. Thermochemistry and nozzle
CEA (equilibrium): c* = 1812 m/s, exit Mach 3.51, exit T = 1828 K, exit pressure 0.69 bar (slightly over-expanded at sea level).
Exit mole fractions: H₂O 0.347, CO 0.316, CO₂ 0.190, H₂ 0.147 — these are the radiating species.

![Nozzle contour](figures/01_nozzle_contour.png)

### 3. Mesh
Ansys Meshing failed on this geometry (unstructured mesh gave non-physical solutions and crashed on blocking), so the mesh is generated in Python (`03_mesh/block_mesh.py [coarse|medium|fine]`): four blocks (nozzle, plume core, air above body, air above plume), all quads, wall-clustered, written straight to Fluent ASCII format with correct face orientation.

![Block mesh](figures/03_block_mesh.png)

### 4. CFD
Pressure-based coupled solver, SST k-ω with compressibility correction, frozen chemistry, ideal-gas mixture with mixing-law Cp. Full settings and the start-up sequence that worked: [`04_cfd/FLUENT_SETUP.md`](04_cfd/FLUENT_SETUP.md).

![Temperature field](figures/06_temperature_sst.png)

### 5. Verification — mesh independence
| | coarse | medium | fine | medium–fine |
|---|---|---|---|---|
| ṁ (kg/s) | 291.69 | 291.60 | 291.71 | 0.04 % |
| T on axis, x = 10 m (K) | 1930 | 1917 | 1916 | 0.07 % |
| Plume radius (H₂O 10 %), x = 10 m (m) | 0.876 | 0.870 | 0.867 | 0.27 % |
| T on axis, x = 20 m (K) | 2544 | 2556 | 2537 | 0.72 % |

![Mesh independence](figures/07_mesh_independence.png)

### 6–7. Infrared signature and detection range
- **Radiation model:** RADCAL statistical narrow-band model (CO₂, H₂O, CO; 25 cm⁻¹ resolution; Curtis–Godson for non-uniform paths), taken from the open-source NIST Fire Dynamics Simulator and compiled with a small C-callable wrapper (`05_ir/build_radcal.py`). Check: CO₂ slab, 1000 K, 0.1 atm·m → ε = 0.112 (Leckner chart ≈ 0.11).
- **Image:** parallel side-on lines of sight, 10 cm × 2.5 cm pixels, 2 cm steps, 2020–3320 cm⁻¹.
- **Atmosphere:** horizontal sea-level path, 288 K, 420 ppm CO₂, 50 % RH (RADCAL), plus aerosol extinction (Kim visibility model, 23 km).
- **Sensors (assumed):** NEI = NETD · dL/dT · IFOV²; cooled MWIR camera (20 mK, 0.25 mrad) and IRST-class (15 mK, 0.05 mrad); detection at SNR = 5.

![Detection range](figures/09_detection_range_radcal.png)

## Limitations
- **Frozen chemistry:** no afterburning of CO/H₂ with entrained air — the real mixing layer is hotter and brighter, so the signature here is conservative.
- **Band model, not line-by-line:** RADCAL (25 cm⁻¹) is less accurate than HITEMP line-by-line, above all inside the 4.3 µm band; plume and atmosphere are multiplied as band averages (no hot/cold line correlation). A HITEMP version is planned.
- Nozzle hardware, rocket body, sun/sky background, clutter and weather are not modelled; sea-level horizontal path is a worst case for an ascending vehicle.
- The supersonic core still leaves the 40 m domain (axis Mach ≈ 1.3 at the outlet); the brightest region (first ~25 m) is fully inside.
- Engine parameters are public estimates for a Merlin-1D-*class* engine, not manufacturer data.

## Reproduce
```bash
pip install -r requirements.txt           # numpy scipy pandas matplotlib cea
python 01_cea/cea_merlin1d.py
python 02_nozzle/nozzle_contour.py
python 03_mesh/block_mesh.py medium       # -> plume_blocks_medium.msh (read in Fluent)
# Fluent: see 04_cfd/FLUENT_SETUP.md; export profiles and the full field (already included here)
python 04_cfd/mesh_independence.py
python 05_ir/build_radcal.py              # needs gfortran
python 05_ir/raytrace_mwir.py             # ~20 min
python 05_ir/detection_range.py
```
`docs/dev_log_tr.md` is the full development log (Turkish), including every failed attempt and its fix.

## References
- Gordon, S. & McBride, B. J. (1994). *Computer Program for Calculation of Complex Chemical Equilibrium Compositions and Applications*, NASA RP-1311.
- Rao, G. V. R. (1958). Exhaust nozzle contour for optimum thrust. *Jet Propulsion*, 28(6).
- Menter, F. R. (1994). Two-equation eddy-viscosity turbulence models for engineering applications. *AIAA Journal*, 32(8).
- Roache, P. J. (1994). Perspective: a method for uniform reporting of grid refinement studies. *J. Fluids Eng.*, 116(3).
- Grosshandler, W. L. (1993). *RADCAL: A Narrow-Band Model for Radiation Calculations in a Combustion Environment*, NIST Technical Note 1402.
- Fire Dynamics Simulator source (RADCAL module): https://github.com/firemodels/fds
- Kim, I. I., McArthur, B. & Korevaar, E. (2001). Comparison of laser beam propagation at 785 nm and 1550 nm in fog and haze for optical wireless communications. *Proc. SPIE* 4214.

## Related projects
- [regenerative-cooling-simulator](https://github.com/SirPicklee/regenerative-cooling-simulator) — chamber preset (97 bar) used here.
