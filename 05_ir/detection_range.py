"""Atmospheric transmission and detection range for the simulated plume.

Input : mwir_radcal_medium.npz (from raytrace_mwir.py)
Atmosphere: horizontal sea-level path, 288 K, 1 atm, 420 ppm CO2, 50 % RH (RADCAL gas transmittance)
            + aerosol extinction from the Kim et al. visibility model (V = 23 km).
Sensors (assumed): NEI = NETD * dL/dT(300 K, 3-5 um) * IFOV^2; detection at SNR = 5, point target,
                   no background clutter, no Earth-curvature limit (horizon reported separately).
Note: multiplying band-averaged (25 cm-1) plume radiance by band-averaged atmospheric transmittance
ignores hot/cold line correlation, which matters most near 4.3 um.
"""
import pathlib
import numpy as np
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from radcal_los import los, planck_wn

HERE = pathlib.Path(__file__).resolve().parent
d = np.load(HERE / "mwir_radcal_medium.npz")
wn, I_spec = d["wn"], d["I_spec"]
lam = 1e4 / wn

T_atm, x_co2, x_h2o = 288.15, 420e-6, 0.5 * 1705 / 101325
R_km = np.unique(np.concatenate([np.geomspace(0.5, 1000, 60), [1, 5, 10, 20, 50, 100]]))
tau_gas = np.array([los(T_atm, 1.0, x_co2, x_h2o, 0.0, R * 1e3)[2] for R in R_km])
beta_aer = 3.912 / 23.0 * (lam / 0.55) ** (-1.3)                 # 1/km
tau = tau_gas * np.exp(-np.outer(R_km, beta_aer))

I_app = np.trapezoid(I_spec * tau, wn, axis=1)                   # W/sr after the atmosphere
E = I_app / (R_km * 1e3) ** 2                                    # W/m2 at the sensor


def dLdT(T=300.0, dT=0.5):
    return (np.trapezoid(planck_wn(T + dT, wn), wn) - np.trapezoid(planck_wn(T - dT, wn), wn)) / (2 * dT)


sensors = {"cooled MWIR camera (NETD 20 mK, IFOV 0.25 mrad)": (0.020, 0.25e-3),
           "IRST class (NETD 15 mK, IFOV 0.05 mrad)": (0.015, 0.05e-3)}
SNR = 5.0
for name, (netd, ifov) in sensors.items():
    nei = netd * dLdT() * ifov**2
    f = np.log(E / (SNR * nei)); j = np.where(f >= 0)[0].max()
    R = np.exp(np.interp(0, [f[j + 1], f[j]], [np.log(R_km[j + 1]), np.log(R_km[j])])) if j + 1 < len(R_km) else R_km[-1]
    print(f"{name}: NEI {nei:.1e} W/m2 -> detection range {R:.0f} km")
for h in (1.0, 10.0):
    print(f"geometric horizon, observer 10 m, plume at {h:.0f} km: {3.57 * (np.sqrt(10) + np.sqrt(h * 1e3)):.0f} km")
