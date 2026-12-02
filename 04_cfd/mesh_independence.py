"""Grid-convergence study (Roache GCI) from the coarse / medium / fine Fluent profiles.

Refinement ratio r = 2 per direction (cell count x4 per level). Monotonic convergence: observed order p,
GCI_fine = 1.25 |e21/f1| / (r^p - 1). Oscillatory: FS = 3 with assumed p = 2.
Writes mesh_independence_gci.csv.
"""
import pathlib
import numpy as np, pandas as pd

HERE = pathlib.Path(__file__).resolve().parent
MDOT = {"coarse": 291.69361, "medium": 291.59759, "fine": 291.70795}   # Fluent flux reports, inlet, kg/s


def load(level):
    d = pd.read_csv(HERE / f"profiles_{level}.csv", skipinitialspace=True)
    d.columns = [c.strip() for c in d.columns]
    return d


def axis(d):
    return d[d["y-coordinate"] < 1e-9].sort_values("x-coordinate").drop_duplicates("x-coordinate")


def line(d, x):
    return d[np.isclose(d["x-coordinate"], x, atol=1e-6)].sort_values("y-coordinate")


def radius(d, x, frac=0.1):
    """Plume radius where the H2O mole fraction falls to `frac` of its axis value."""
    s = line(d, x); h = s["molef-h2o"].values; y = s["y-coordinate"].values
    i = np.argmax(h < frac * h[0])
    return np.interp(frac * h[0], [h[i], h[i - 1]], [y[i], y[i - 1]])


D = {k: load(k) for k in ("coarse", "medium", "fine")}
Q = {}
for k, d in D.items():
    a = axis(d)
    Q.setdefault("mdot [kg/s]", {})[k] = MDOT[k]
    for x in (10, 20):
        Q.setdefault(f"T_axis x={x} m [K]", {})[k] = np.interp(x, a["x-coordinate"], a["temperature"])
        Q.setdefault(f"Mach_axis x={x} m", {})[k] = np.interp(x, a["x-coordinate"], a["mach-number"])
        Q.setdefault(f"T_max x={x} m [K]", {})[k] = line(d, x)["temperature"].max()
        Q.setdefault(f"r_plume(H2O 10%) x={x} m [m]", {})[k] = radius(d, x)

r, rows = 2.0, []
for q, v in Q.items():
    f3, f2, f1 = v["coarse"], v["medium"], v["fine"]
    e32, e21 = f3 - f2, f2 - f1
    mono = e32 * e21 > 0
    if mono and e21 != 0:
        p = float(np.clip(np.log(abs(e32 / e21)) / np.log(r), 0.5, 4))
        gci = 1.25 * abs(e21 / f1) / (r**p - 1) * 100
    else:
        p, gci = np.nan, 3.0 * abs(e21 / f1) / (r**2 - 1) * 100
    rows.append(dict(quantity=q, coarse=f3, medium=f2, fine=f1, diff_med_fine_pct=100 * abs(e21 / f1),
                     convergence="monotonic" if mono else "oscillatory", order_p=p, GCI_fine_pct=gci))
T = pd.DataFrame(rows)
T.to_csv(HERE / "mesh_independence_gci.csv", index=False)
print(T.round(4).to_string(index=False))
