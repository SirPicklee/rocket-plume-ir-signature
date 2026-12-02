"""NASA CEA (Python, v3) run for a Merlin-1D-class LOX/RP-1 engine.
Chamber -> throat -> exit (Ae/At = 16), equilibrium and frozen-at-chamber."""
import numpy as np, cea, json

PC_BAR = 97.0      # chamber pressure (regenerative-cooling-simulator preset)
OF     = 2.36      # O/F mass ratio (Merlin-1D class, public estimate)
EPS    = 16.0      # nozzle area ratio (Merlin-1D sea-level, public estimate)

reac_names = ["RP-1", "O2(L)"]
T_reac = np.array([298.15, 90.17])
fuel_w, ox_w = np.array([1.0, 0.0]), np.array([0.0, 1.0])

def run(frozen):
    reac = cea.Mixture(reac_names)
    prod = cea.Mixture(reac_names, products_from_reactants=True)
    s = cea.RocketSolver(prod, reactants=reac); sol = cea.RocketSolution(s)
    w = reac.of_ratio_to_weights(ox_w, fuel_w, OF)
    hc = reac.calc_property(cea.ENTHALPY, w, T_reac) / cea.R
    kw = dict(supar=[EPS], hc=hc, iac=True)
    if frozen: kw["n_frz"] = 1
    s.solve(sol, w, PC_BAR, **kw)
    return sol

out = {}
for tag, fr in [("equilibrium", False), ("frozen", True)]:
    s = run(fr)
    st = ["chamber", "throat", "exit"]
    d = {k: [float(v) for v in getattr(s, a)] for k, a in
         [("P_bar","P"),("T_K","T"),("MW","MW"),("gamma_s","gamma_s"),("Mach","Mach"),
          ("ae_at","ae_at"),("cp_kJkgK","cp"),("Isp_ms","Isp"),("Isp_vac_ms","Isp_vacuum"),
          ("Cf","coefficient_of_thrust"),("rho","density")]}
    d["c_star"] = float(s.c_star[0])
    d["X"] = {k: [float(x) for x in v] for k, v in s.mole_fractions.items() if np.max(v) > 1e-4}
    d["Y"] = {k: [float(x) for x in v] for k, v in s.mass_fractions.items() if np.max(v) > 1e-4}
    out[tag] = d
    print(f"\n=== {tag.upper()}  (stations: {st})")
    for k in ["P_bar","T_K","MW","gamma_s","Mach","ae_at","Isp_ms","Isp_vac_ms","Cf"]:
        print(f"{k:11s}", "  ".join(f"{v:10.4g}" for v in d[k]))
    print(f"c*         {d['c_star']:.1f} m/s")
    print("Mole fractions:")
    for k, v in sorted(d["X"].items(), key=lambda kv: -kv[1][-1]):
        print(f"  {k:10s}", "  ".join(f"{x:9.4f}" for x in v))
json.dump(dict(inputs=dict(Pc_bar=PC_BAR, OF=OF, eps=EPS, reactants=reac_names), **out),
          open("cea_merlin1d_results.json","w"), indent=1)
