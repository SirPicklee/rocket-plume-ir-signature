"""Merlin-1D-class nozzle contour for CFD.
Throat/exit from CEA sizing; divergent = Rao thrust-optimised parabola (80 % bell),
compared with the parabolic bell of the user's own MoC code (aircraft-nozzle-interactive)."""
import numpy as np, json, sys
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt

Dt, EPS, CR = 0.2589, 16.0, 3.7          # throat dia [m], Ae/At, Ac/At (CR from regen-sim preset ratio 0.25/0.13)
Rt = Dt/2; Re = Rt*np.sqrt(EPS); Rc = Rt*np.sqrt(CR)
TH_N, TH_E = np.radians(27.0), np.radians(9.0)   # Rao 80 % bell, eps = 16 (Huzel & Huang chart, approx.)
L_CYL = 0.30                                      # chamber cylinder kept short (CFD inlet only)

# convergent: chamber cylinder -> 45 deg line -> upstream throat arc (1.5 Rt)
th_c = np.radians(45.0); R1 = 1.5*Rt; Rcc = 0.5*Rt      # throat-upstream arc, chamber-corner arc
a = np.linspace(-np.pi/2 - th_c, -np.pi/2, 60)           # upstream throat arc
xa, ya = R1*np.cos(a), R1*np.sin(a) + R1 + Rt
# chamber-corner arc tangent to cylinder and 45 deg line
yc_corner = Rc - Rcc
x_line_end, y_line_end = xa[0], ya[0]
y_corner_end = yc_corner + Rcc*np.sin(np.pi/2 - th_c)
x_corner_end = x_line_end - (y_corner_end - y_line_end)/np.tan(th_c)
xcc = x_corner_end - Rcc*np.cos(np.pi/2 - th_c)
b = np.linspace(np.pi/2, np.pi/2 - th_c, 30)          # cylinder tangent -> 45 deg line
xb, yb = xcc + Rcc*np.cos(b), yc_corner + Rcc*np.sin(b)
x0 = xb[0] - L_CYL
xcyl, ycyl = np.array([x0, xb[0]]), np.array([Rc, Rc])
xl, yl = np.array([xb[-1], xa[0]]), np.array([yb[-1], ya[0]])

# divergent: downstream throat arc (0.382 Rt) to TH_N, then quadratic Bezier to exit at TH_E
R2 = 0.382*Rt
c = np.linspace(-np.pi/2, TH_N - np.pi/2, 40)
xd, yd = R2*np.cos(c), R2*np.sin(c) + R2 + Rt
Nx, Ny = xd[-1], yd[-1]
Ln = 0.8*((np.sqrt(EPS) - 1)*Rt + R2*(1/np.cos(np.radians(15)) - 1))/np.tan(np.radians(15))
Ex, Ey = Ln, Re
m1, m2 = np.tan(TH_N), np.tan(TH_E)
Qx = (Ey - m2*Ex - Ny + m1*Nx)/(m1 - m2); Qy = Ny + m1*(Qx - Nx)
t = np.linspace(0, 1, 120)[:, None]
B = (1-t)**2*np.array([Nx,Ny]) + 2*(1-t)*t*np.array([Qx,Qy]) + t**2*np.array([Ex,Ey])

X = np.concatenate([xcyl, xb[1:], xl[1:], xa[1:], xd[1:], B[1:,0]])
Y = np.concatenate([ycyl, yb[1:], yl[1:], ya[1:], yd[1:], B[1:,1]])
keep = np.r_[True, np.diff(X) > 1e-9]; X, Y = X[keep], Y[keep]
np.savetxt("nozzle_contour_m.csv", np.c_[X, Y], delimiter=",", header="x_m,r_m", comments="",fmt="%.6f")
np.savetxt("nozzle_contour_mm.txt", np.c_[X*1e3, Y*1e3, 0*X], fmt="%.4f")   # SpaceClaim / curve import (x y z, mm)

# checks
A = np.pi*Y**2; At = A.min()
info = dict(Dt=Dt, De=2*Re, Dc=2*Rc, eps=(Re/Rt)**2, CR=CR, L_div=Ex, L_total=X[-1]-X[0],
            x_throat=float(X[A.argmin()]), theta_n_deg=27.0, theta_e_deg=9.0, n_pts=len(X),
            monotonic_x=bool(np.all(np.diff(X) > 0)))
print(json.dumps(info, indent=1)); json.dump(info, open("nozzle_contour_info.json","w"), indent=1)

# compare with user's MoC bell (same throat, same eps)
fig, ax = plt.subplots(figsize=(10,3.6))
ax.plot(X, Y, "k-", lw=2, label="CFD contour (Rao 80 % bell, θn=27°, θe=9°)")
ax.plot(X, -Y, "k-", lw=2)
try:
    m = np.loadtxt("moc_bell_wall.csv", delimiter=",", skiprows=1)
    ax.plot(m[:,0], m[:,1], "o--", c="tab:orange", ms=3, label="aircraft-nozzle-interactive bell (own MoC code)")
except OSError: pass
ax.axvline(0, c="0.7", lw=0.8); ax.set_aspect("equal"); ax.grid(alpha=.3)
ax.set_xlabel("x [m]"); ax.set_ylabel("r [m]"); ax.legend(loc="lower left", fontsize=8)
ax.set_title(f"Merlin-1D-class nozzle: Dt = {Dt*1e3:.0f} mm, De = {2*Re*1e3:.0f} mm, ε = {EPS:.0f}")
fig.tight_layout(); fig.savefig("01_nozzle_contour.png", dpi=150)
