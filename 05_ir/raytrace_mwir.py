"""Side-on MWIR (3-5 um) image and radiant-intensity spectrum of the plume.

Input : ../04_cfd/field_medium.csv.gz  (Fluent cell-centred export, medium mesh)
Output: mwir_radcal_medium.npz, ../figures/08_mwir_image_spectrum_radcal.png

Method: the axisymmetric CFD field (downstream of the nozzle exit plane) is interpolated to a
regular (x, r) grid; parallel lines of sight perpendicular to the axis are traced through it in
2 cm steps and the spectral radiance of each is computed with RADCAL (Curtis-Godson, CO2 + H2O + CO).
Nozzle hardware, gas inside the nozzle and any background are not included (cold 1 K background).
Runtime: ~20 min on 2 cores (single process).
"""
import pathlib
import numpy as np, pandas as pd
from scipy.interpolate import griddata, RegularGridInterpolator
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from radcal_los import los

HERE = pathlib.Path(__file__).resolve().parent
XL = 1.164682                                   # nozzle exit plane, m (02_nozzle/nozzle_contour_info.json)

F = pd.read_csv(HERE.parent / "04_cfd" / "field_medium.csv.gz", skipinitialspace=True)
F.columns = [c.strip() for c in F.columns]
sub = F[(F["x-coordinate"] > XL - 0.3) & (F["y-coordinate"] < 6.0)]
xg = np.arange(XL, 40.0 + 1e-9, 0.05); rg = np.arange(0.0, 5.0 + 1e-9, 0.01)
XX, RR = np.meshgrid(xg, rg, indexing="ij")
pts = sub[["x-coordinate", "y-coordinate"]].values
interp = {}
for col, name in [("temperature", "T"), ("absolute-pressure", "P"), ("molef-co2", "co2"),
                  ("molef-h2o", "h2o"), ("molef-co", "co")]:
    g = griddata(pts, sub[col].values, (XX, RR), method="linear")
    g = np.where(np.isnan(g), griddata(pts, sub[col].values, (XX, RR), method="nearest"), g)
    interp[name] = RegularGridInterpolator((xg, rg), g, bounds_error=False, fill_value=None)


def ray(x0, z, dy=0.02, rmax=5.0, xspec_min=1e-5):
    """Segments of the line of sight at axial station x0 and lateral offset z (only where exhaust is present)."""
    if z >= rmax:
        return None
    ymax = np.sqrt(rmax**2 - z**2)
    y = np.arange(-ymax, ymax + 1e-12, dy); yc = 0.5 * (y[1:] + y[:-1])
    q = np.column_stack([np.full_like(yc, x0), np.sqrt(z**2 + yc**2)])
    T = interp["T"](q); P = interp["P"](q) / 101325.0
    c2, h2, co = (np.clip(interp[k](q), 0, 1) for k in ("co2", "h2o", "co"))
    idx = np.where((c2 + h2 + co) > xspec_min)[0]
    if idx.size == 0:
        return None
    s = slice(idx[0], idx[-1] + 1)
    return T[s], P[s], c2[s], h2[s], co[s], np.full(s.stop - s.start, dy)


xs = np.arange(XL + 0.05, 40.0, 0.10)          # pixel centres, m
zs = np.arange(0.0125, 3.0, 0.025)
wn = los(1000.0, 1.0, 0.1, 0.1, 0.0, 1.0)[0]
L = np.zeros((len(xs), len(zs), len(wn)))
for ix, x0 in enumerate(xs):
    for iz, z in enumerate(zs):
        seg = ray(x0, z)
        if seg is None:
            break
        L[ix, iz] = los(*seg)[1]
    if ix % 20 == 0:
        print(f"column {ix}/{len(xs)}")

dA = 0.10 * 0.025
I_spec = 2 * L.sum(axis=(0, 1)) * dA            # W/sr/cm-1, both halves of the image
Lband = np.trapezoid(L, wn, axis=2)
print(f"side-on radiant intensity 2020-3320 cm-1: {2 * Lband.sum() * dA / 1e3:.0f} kW/sr")
np.savez_compressed(HERE / "mwir_radcal_medium.npz", x=xs, z=zs, wn=wn, L=L, I_spec=I_spec)
