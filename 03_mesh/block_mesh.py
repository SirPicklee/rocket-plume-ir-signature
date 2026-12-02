"""Structured 4-block quad mesh for the 2D axisymmetric Merlin-1D plume domain -> Fluent ASCII .msh
B1 nozzle interior | B2 plume core (x>XL, r<RB) | B3 air above body (x<XL, r>RB) | B4 air above plume.
Usage: python block_mesh.py [level]   level: coarse | medium | fine (default medium)"""
import numpy as np, sys, json

LEVEL = sys.argv[1] if len(sys.argv) > 1 else "medium"
F = {"coarse": 0.5, "medium": 1.0, "fine": 2.0}[LEVEL]          # refinement factor per direction

c = np.loadtxt("../nozzle_contour_m.csv", delimiter=",", skiprows=1)
CX, CR = c[:, 0], c[:, 1]
X0, XL, RE = CX[0], CX[-1], CR[-1]
RB, XU, XO, RT = RE + 0.010, -5.0, 40.0, 10.0
Rwall = lambda x: np.interp(x, CX, CR)

def geom(L, n, d0):
    """n cells on length L, first cell d0, geometric growth (solve ratio)."""
    if abs(d0 * n - L) < 1e-12: return np.linspace(0, L, n + 1)
    lo, hi = (1.0 + 1e-9, 2.0) if d0 * n < L else (0.5, 1.0 - 1e-9)
    for _ in range(200):
        q = 0.5 * (lo + hi); S = d0 * (q**n - 1) / (q - 1)
        (lo, hi) = (q, hi) if S < L else (lo, q)
    d = d0 * q ** np.arange(n); return np.r_[0, np.cumsum(d)] * L / np.sum(d)

def tanh_end(n, beta):
    """0..1 clustered toward 1 (one-sided tanh): small cells at the wall end."""
    s = np.linspace(0, 1, n + 1); return np.tanh(beta * s) / np.tanh(beta)

# ---- distributions -------------------------------------------------------------------
N1x, N1r = int(300 * F), int(50 * F)          # nozzle: axial, radial
NLip = max(3, int(5 * F))                     # lip (10 mm)
N2x = int(500 * F)                            # plume axial
N3x = int(60 * F)                             # air above body, axial
N34r = int(60 * F)                            # air radial (RB..RT)

xs1 = np.linspace(X0, XL, N1x + 1)            # uniform axial in nozzle
eta = tanh_end(N1r, 1.5)                      # radial 0..1, mild clustering to wall
dx_exit = xs1[-1] - xs1[-2]
xs2 = XL + geom(XO - XL, N2x, dx_exit)        # plume axial, first cell = nozzle last cell
r_exit = RE * eta
r_lip = np.linspace(RE, RB, NLip + 1)
r2 = np.r_[r_exit, r_lip[1:]]                 # B2 radial nodes
dr_top = r2[-1] - r2[-2]
r34 = RB + geom(RT - RB, N34r, dr_top)        # B3/B4 radial
xs3 = (XL - geom(XL - XU, N3x, 4 * dx_exit))[::-1]   # B3 axial XU..XL, clustered toward XL

blocks = {}
X, Y = np.meshgrid(xs1, eta, indexing="ij"); blocks["B1"] = (X, Y * Rwall(X))
X, Y = np.meshgrid(xs2, r2, indexing="ij"); blocks["B2"] = (X, Y)
X, Y = np.meshgrid(xs3, r34, indexing="ij"); blocks["B3"] = (X, Y)
X, Y = np.meshgrid(xs2, r34, indexing="ij"); blocks["B4"] = (X, Y)

# ---- merge nodes ---------------------------------------------------------------------
key2id, nodes = {}, []
def nid(x, y):
    k = (round(x, 9), round(y, 9))
    if k not in key2id: key2id[k] = len(nodes); nodes.append((x, y))
    return key2id[k]
cells = []
for name in ["B1", "B2", "B3", "B4"]:
    X, Y = blocks[name]; ni, nj = X.shape
    ids = np.array([[nid(X[i, j], Y[i, j]) for j in range(nj)] for i in range(ni)])
    for i in range(ni - 1):
        for j in range(nj - 1):
            cells.append((ids[i, j], ids[i + 1, j], ids[i + 1, j + 1], ids[i, j + 1]))   # CCW
nodes = np.array(nodes); cells = np.array(cells)
xy = nodes[cells]
area = 0.5 * np.sum(xy[:, :, 0] * np.roll(xy[:, :, 1], -1, 1) - np.roll(xy[:, :, 0], -1, 1) * xy[:, :, 1], axis=1)
cent = xy.mean(axis=1)

# ---- faces ---------------------------------------------------------------------------
fmap = {}
for ci, cl in enumerate(cells):
    for k in range(4):
        a, b = cl[k], cl[(k + 1) % 4]
        fmap.setdefault(tuple(sorted((a, b))), []).append(ci)
tol = 1e-7
def zone_of(a, b):
    (xa, ya), (xb, yb) = nodes[a], nodes[b]; xm, ym = 0.5 * (xa + xb), 0.5 * (ya + yb)
    if abs(ya) < tol and abs(yb) < tol: return "axis"
    if abs(xa - X0) < tol and abs(xb - X0) < tol: return "inlet"
    if abs(xa - XU) < tol and abs(xb - XU) < tol: return "farfield_upstream"
    if abs(xa - XO) < tol and abs(xb - XO) < tol: return "outlet"
    if abs(ya - RT) < tol and abs(yb - RT) < tol: return "farfield_top"
    if abs(xa - XL) < tol and abs(xb - XL) < tol and ym > RE - tol and ym < RB + tol: return "lip"
    if abs(ya - RB) < tol and abs(yb - RB) < tol and xm < XL: return "body_wall"
    if xm < XL + tol and xm > X0 - tol and ym > 0.1 * RE: return "nozzle_wall"
    return "UNCLASSIFIED"
ZONES = [  # name, fluent type, bc code (dec)
    ("interior-fluid", "interior", 2), ("inlet", "pressure-inlet", 4), ("nozzle_wall", "wall", 3),
    ("lip", "wall", 3), ("body_wall", "wall", 3), ("farfield_upstream", "pressure-inlet", 4),
    ("farfield_top", "pressure-outlet", 5), ("outlet", "pressure-outlet", 5), ("axis", "axis", 37)]
faces = {z[0]: [] for z in ZONES}
bad = []
for (a, b), cs in fmap.items():
    if len(cs) == 2: z = "interior-fluid"
    else:
        z = zone_of(a, b)
        if z == "UNCLASSIFIED": bad.append((a, b)); continue
    # orient: c0 on the right of a->b  (right normal = (dy, -dx))
    c0 = cs[0]; c1 = cs[1] if len(cs) == 2 else -1
    (xa, ya), (xb, yb) = nodes[a], nodes[b]
    nr = np.array([yb - ya, -(xb - xa)]); mid = 0.5 * (nodes[a] + nodes[b])
    if np.dot(nr, cent[c0] - mid) < 0:
        if c1 >= 0: c0, c1 = c1, c0
        else: a, b = b, a
    faces[z].append((a, b, c0, c1))

# ---- write Fluent ASCII ----------------------------------------------------------------
out = f"plume_blocks_{LEVEL}.msh"
nN, nC = len(nodes), len(cells)
with open(out, "w") as f:
    f.write(f'(0 "PlumeIR structured 4-block mesh, level={LEVEL}, cells={nC}")\n(2 2)\n')
    f.write(f"(10 (0 1 {nN:x} 0 2))\n(10 (1 1 {nN:x} 1 2)(\n")
    for x, y in nodes: f.write(f"{x:.10e} {y:.10e}\n")
    f.write("))\n")
    f.write(f"(12 (0 1 {nC:x} 0))\n(12 (2 1 {nC:x} 1 3))\n")
    nF = sum(len(v) for v in faces.values())
    f.write(f"(13 (0 1 {nF:x} 0))\n")
    start, zid = 1, 3
    zone_ids = {}
    for name, ftype, bc in ZONES:
        fl = faces[name]
        if not fl: continue
        end = start + len(fl) - 1
        f.write(f"(13 ({zid:x} {start:x} {end:x} {bc:x} 2)(\n")
        for a, b, c0, c1 in fl:
            f.write(f"{a+1:x} {b+1:x} {c0+1:x} {(c1+1) if c1>=0 else 0:x}\n")
        f.write("))\n")
        zone_ids[name] = (zid, ftype); start = end + 1; zid += 1
    f.write("(45 (2 fluid fluid)())\n")
    for name, (zid, ftype) in zone_ids.items():
        f.write(f"(45 ({zid} {ftype} {name})())\n")

# ---- quality -------------------------------------------------------------------------
def ortho(cl):
    p = nodes[cl]; q = []
    for k in range(4):
        e1 = p[(k+1) % 4] - p[k]; e2 = p[(k-1) % 4] - p[k]
        q.append(abs(np.dot(e1, e2)) / (np.linalg.norm(e1) * np.linalg.norm(e2)))
    return 1 - max(q)        # 1 = right angles
oq = np.array([ortho(cl) for cl in cells])
L = np.linalg.norm(xy - np.roll(xy, -1, 1), axis=2); ar = L.max(1) / L.min(1)
info = dict(level=LEVEL, nodes=int(nN), cells=int(nC), faces=int(sum(len(v) for v in faces.values())),
            total_area_m2=float(area.sum()), min_cell_area=float(area.min()), negative_cells=int((area <= 0).sum()),
            min_angle_quality=float(oq.min()), worst_cell_xy=[float(v) for v in cent[oq.argmin()]],
            max_aspect=float(ar.max()), unclassified_boundary_faces=len(bad),
            zone_faces={k: len(v) for k, v in faces.items()},
            dx_nozzle_mm=float(dx_exit*1e3), first_dr_wall_mm=float((r_exit[-1]-r_exit[-2])*1e3), dr_axis_mm=float(r_exit[1]*1e3),
            xs3_monotonic=bool(np.all(np.diff(xs3)>0)), xs3_ends=[float(xs3[0]), float(xs3[-1])], worst_aspect_xy=[float(v) for v in cent[ar.argmax()]])
json.dump(info, open(f"plume_blocks_{LEVEL}_info.json", "w"), indent=1)
print(json.dumps(info, indent=1))
np.savez(f"plume_blocks_{LEVEL}_nodes.npz", nodes=nodes, cells=cells)
