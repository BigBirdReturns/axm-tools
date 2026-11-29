#!/usr/bin/env python3
"""v3.3 fine-structure ball test (see TEST.md next to this file for the frozen rules).

Question: do small balls come to rest where the FINE geometry of the reconstructed surface puts them, at a level of
detail that smoothed or coarsened copies of the same surface, planes and boxes do not reproduce?

Input: a top-surface height field of one variant, either
  --hfield <hfield.npz>     (keys Z [507x427, metres, z up], js, hole; the v3 physics height field), or
  --field <world_field.npy> (monolithic reference field, lattice origin (-416, -216, -216); v3 column rule).
Output: one JSON file (--out).

Axis map (lattice -> MuJoCo, metres assumed): X = (i+0.5)*0.02, Y = (k+0.5)*0.02, Z = -(y_s+0.5)*0.02 (as v3.2).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import multiprocessing
import os
import time

import numpy as np
from scipy import ndimage

# ---------------------------------------------------------------- constants (frozen in TEST.md)
VOX = 0.02
WI0, WI1, WK0, WK1 = -190, 316, -77, 349
NI, NK = WI1 - WI0 + 1, WK1 - WK0 + 1             # 507 x 427
JS, JEND = -55, 100
CI0, CK0 = -400, -200
RADII = (0.01, 0.02, 0.04)                        # ball radii (m)
DENSITY_MASS_5CM = 0.4                            # mass of a 5 cm ball; mass scales with r^3 (v3.2 density)
C_TORSION, C_ROLL = 0.2, 0.04                     # torsional / rolling friction lengths as fractions of r (v3.2 ratios)
SURF_FRICTION = "1 0 0"                           # surfaces: sliding only; MuJoCo takes the element-wise max
TIMESTEP = 0.001
TIMESTEP_ALT = 0.0005                             # numerical perturbation run
SIM_T = 20.0                                      # W0 dev (30 s horizon): settle p99 6.0 s
REST_WINDOW = 2.0
CHUNK = 32
RELEASE_GAP = 0.01                                # released at rest, centre 1 cm above its resting height
JITTER = 0.002                                    # release-position perturbations: +-2 mm in x and in y
# site rule
EDGE = 5
ROOM_REACH = 50
HMAX = 1.5
STRIDE = 6                                        # 12 cm lattice
FINE_WIN = 3                                      # 3 x 3 columns (6 cm window)
FINE_RANGE = 0.04                                 # local height range >= 4 cm
CLEAR = 4                                         # >= 4 columns from any hole or wall column
# scoring
V_REST, MOVE_REST = 0.02, 0.01
TOL_Z = 0.01                                      # rest-point match, height (m)
TOL_XY_MIN, TOL_XY_FRAC = 0.01, 0.5               # rest-point match, xy: max(1 cm, r/2)
REFERENCE = ["real", "jit-x", "jit+y", "jit-y", "dt_half"]   # real-surface outcome set (5 runs)
HELD_OUT = "jit+x"                                # a second real release, judged against the same outcome set
REAL_MIN_HOLDOUT = 0.60                           # real passes: held-out match rate >= 0.60, pooled and per radius
CONTROL_MAX_RATIO = 0.50                          # control fails: match rate <= 0.5 x real held-out rate, pooled and per radius
BED_BAND = (0.5, 1.0)

GATING = ["plane", "room_box", "bed_box_on_plane", "plane+boxes_relief>=0.10",
          "gauss_2cm", "gauss_4cm", "gauss_8cm", "gauss_16cm", "median_10cm", "median_22cm", "blocks_10cm", "blocks_20cm"]
INFO = ["gauss_1cm"]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


# ---------------------------------------------------------------- height field (v3 rule, as v3.2)
def surface_from_slab(sl):
    sl = np.asarray(sl)
    V = sl.astype(np.float64) / 4294967296.0
    sol = sl[:, 1:, :] >= 2147483648
    has = sol.any(axis=1)
    first = np.argmax(sol, axis=1)
    js = JS + first
    q = first + 1
    Vq = np.take_along_axis(V, q[:, None, :], 1)[:, 0, :]
    Vp = np.take_along_axis(V, (q - 1)[:, None, :], 1)[:, 0, :]
    with np.errstate(invalid="ignore", divide="ignore"):
        t = np.where(Vp == 0.5, 0.0, (0.5 - Vp) / (Vq - Vp))
    ys = (js - 1) + t
    ys = np.where(js == JS, float(JS), ys)
    return js, ys, ~has


def load_height(args, room):
    if args.hfield:
        z = np.load(args.hfield)
        return z["Z"].astype(np.float64), z["js"], z["hole"], {"kind": "hfield", "sha256": sha256(args.hfield)}
    ja = JS - 1
    F = np.load(args.field, mmap_mode="r")
    I0, J0, K0 = -416, -216, -216
    sl = F[WI0 - I0:WI1 + 1 - I0, ja - J0:JEND + 1 - J0, WK0 - K0:WK1 + 1 - K0]
    js, ys, hole = surface_from_slab(sl)
    y_med = float(np.median(ys[room & ~hole])) if args.hole_y is None else args.hole_y
    ys = np.where(hole, y_med + 15, ys)
    return -(ys + 0.5) * VOX, js, hole, {"kind": "monolithic field", "sha256": None}


# ---------------------------------------------------------------- exact MuJoCo hfield triangulation
class Surf:
    def __init__(self, Z):
        self.zmin, self.zmax = float(Z.min()), float(Z.max())
        self.hdata = ((Z - self.zmin) / (self.zmax - self.zmin)).T.astype(np.float32).ravel()
        self.Zq = self.hdata.reshape(NK, NI).T.astype(np.float64) * (self.zmax - self.zmin) + self.zmin
        self._caps = {}

    def h(self, x, y):
        u = x / VOX - 0.5 - WI0
        w = y / VOX - 0.5 - WK0
        i0 = np.clip(np.floor(u).astype(np.int64), 0, NI - 2)
        k0 = np.clip(np.floor(w).astype(np.int64), 0, NK - 2)
        fu, fw = np.clip(u - i0, 0, 1), np.clip(w - k0, 0, 1)
        Zq = self.Zq
        z00, z10, z01, z11 = Zq[i0, k0], Zq[i0 + 1, k0], Zq[i0, k0 + 1], Zq[i0 + 1, k0 + 1]
        return np.where(fu >= fw, z00 + fu * (z10 - z00) + fw * (z11 - z10), z00 + fw * (z01 - z00) + fu * (z11 - z01))

    def cap(self, r):
        if r not in self._caps:
            g = np.arange(-8, 9) * (r / 8)
            ox, oy = np.meshgrid(g, g, indexing="ij")
            m = ox ** 2 + oy ** 2 <= r * r + 1e-12
            self._caps[r] = (ox[m], oy[m], np.sqrt(np.maximum(r * r - ox[m] ** 2 - oy[m] ** 2, 0.0)))
        return self._caps[r]

    def C(self, x, y, r):
        """Resting height of the centre of a ball of radius r over (x, y) (r/8 sub-grid of the disc)."""
        x, y, r = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(y, float)), np.broadcast_to(np.asarray(r, float), np.shape(np.atleast_1d(x)))
        out = np.empty(len(x))
        for rr in np.unique(r):
            sel = np.nonzero(r == rr)[0]
            ox, oy, cp = self.cap(float(rr))
            for s in range(0, len(sel), 2000):
                b = sel[s:s + 2000]
                out[b] = (self.h(x[b, None] + ox[None], y[b, None] + oy[None]) + cp[None]).max(axis=1)
        return out


def hfield_xml(S, name):
    cx = float(((WI0 + 0.5) + (WI1 + 0.5)) / 2 * VOX)
    cy = float(((WK0 + 0.5) + (WK1 + 0.5)) / 2 * VOX)
    asset = (f'<hfield name="{name}" nrow="{NK}" ncol="{NI}" size="{(NI - 1) * VOX / 2!r} {(NK - 1) * VOX / 2!r} '
             f'{S.zmax - S.zmin!r} 0.1"/>')
    geom = (f'<geom type="hfield" hfield="{name}" pos="{cx!r} {cy!r} {S.zmin!r}" contype="2" conaffinity="1" condim="6" '
            f'friction="{SURF_FRICTION}"/>')
    return asset, geom


def box_xml(lo, hi):
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    c, h = [float(t) for t in (lo + hi) / 2], [float(t) for t in (hi - lo) / 2]
    return (f'<geom type="box" pos="{c[0]!r} {c[1]!r} {c[2]!r}" size="{h[0]!r} {h[1]!r} {h[2]!r}" contype="2" '
            f'conaffinity="1" condim="6" friction="{SURF_FRICTION}"/>')


def plane_xml(z):
    return f'<geom type="plane" size="0 0 1" pos="0 0 {float(z)!r}" contype="2" conaffinity="1" condim="6" friction="{SURF_FRICTION}"/>'


# ---------------------------------------------------------------- simulation
_W = {}


def ball_xml(x, y, z, r):
    m = DENSITY_MASS_5CM * (r / 0.05) ** 3
    return (f'<body pos="{x!r} {y!r} {z!r}"><freejoint/><geom type="sphere" size="{r!r}" mass="{m!r}" contype="1" '
            f'conaffinity="2" condim="6" friction="1 {C_TORSION * r!r} {C_ROLL * r!r}"/></body>')


def build_model(key, starts, radii, dt):
    import mujoco
    world, asset, hd = _W[key]
    balls = "".join(ball_xml(x, y, z, r) for (x, y, z), r in zip(starts, radii))
    m = mujoco.MjModel.from_xml_string(
        f'<mujoco><option timestep="{dt!r}" integrator="implicitfast" gravity="0 0 -9.81"/><asset>{asset}</asset>'
        f'<worldbody>{world}{balls}</worldbody></mujoco>')
    if hd is not None:
        m.hfield_data[:] = hd
    return m


def _sim_chunk(a):
    import mujoco
    key, starts, radii, dt = a
    m = build_model(key, starts, radii, dt)
    d = mujoco.MjData(m)
    n = len(starts)
    nsteps = int(round(SIM_T / dt))
    mark = int(round((SIM_T - REST_WINDOW) / dt))
    every = int(round(0.05 / dt))
    last_fast = np.zeros(n)
    qmark = None
    for s in range(1, nsteps + 1):
        mujoco.mj_step(m, d)
        if s % every == 0:
            v = np.linalg.norm(d.qvel.reshape(-1, 6)[:, :3], axis=1)
            last_fast[v > V_REST] = s * dt
        if s == mark:
            qmark = d.qpos.reshape(-1, 7)[:, :3].copy()
    q = d.qpos.reshape(-1, 7)[:, :3].copy()
    v = np.linalg.norm(d.qvel.reshape(-1, 6)[:, :3], axis=1)
    return q, v, np.linalg.norm(q - qmark, axis=1), last_fast


def simulate(pool, key, starts, radii, dt=TIMESTEP):
    st = [tuple(float(t) for t in s) for s in starts]
    rr = [float(r) for r in radii]
    jobs = [(key, st[a:a + CHUNK], rr[a:a + CHUNK], dt) for a in range(0, len(st), CHUNK)]
    res = pool.map(_sim_chunk, jobs) if pool is not None else [_sim_chunk(j) for j in jobs]
    return tuple(np.concatenate([r[i] for r in res]) for i in range(4))


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--hfield"); g.add_argument("--field")
    ap.add_argument("--variant", required=True)
    ap.add_argument("--room", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--hole-y", type=float, default=None)
    ap.add_argument("--sites", choices=("fine", "lattice"), default="fine",
                    help="fine = the frozen fine-structure rule (gating); lattice = v3.2 20 cm relief lattice (informational)")
    args = ap.parse_args()
    T0 = time.time()
    import mujoco
    room = np.load(args.room)[WI0 - CI0:WI1 + 1 - CI0, WK0 - CK0:WK1 + 1 - CK0]
    Z, js, hole, src = load_height(args, room)
    assert Z.shape == (NI, NK)
    Xs = (np.arange(WI0, WI1 + 1) + 0.5) * VOX
    Ys = (np.arange(WK0, WK1 + 1) + 0.5) * VOX
    zfl = float(np.median(Z[room & ~hole]))
    D = Z - zfl
    S = Surf(Z)
    # region (v3.2 rule)
    yy, xx = np.mgrid[-ROOM_REACH:ROOM_REACH + 1, -ROOM_REACH:ROOM_REACH + 1]
    near = ndimage.binary_dilation(room, structure=xx * xx + yy * yy <= ROOM_REACH * ROOM_REACH)
    ok = near & ~hole & (js != JS) & (D < HMAX)
    lab, _ = ndimage.label(ok, structure=np.ones((3, 3), bool))
    keep = np.unique(lab[room & ok]); keep = keep[keep > 0]
    region = np.isin(lab, keep)
    gi = np.arange(NI)[:, None] + WI0; gk = np.arange(NK)[None, :] + WK0
    border = np.zeros((NI, NK), bool); border[EDGE:NI - EDGE, EDGE:NK - EDGE] = True
    fine = ndimage.maximum_filter(S.Zq, FINE_WIN, mode="nearest") - ndimage.minimum_filter(S.Zq, FINE_WIN, mode="nearest")
    clear = ndimage.distance_transform_edt(~(hole | (js == JS))) > CLEAR
    if args.sites == "fine":
        pick = region & border & clear & (gi % STRIDE == 0) & (gk % STRIDE == 0) & (fine >= FINE_RANGE)
    else:
        pick = region & border & (gi % 10 == 0) & (gk % 10 == 0) & (np.abs(D) >= 0.03)
    ci, ck = np.nonzero(pick)
    nsite = len(ci)
    # balls: every site x every radius
    bi = np.repeat(np.arange(nsite), len(RADII))
    R = np.tile(np.array(RADII), nsite)
    X0, Y0 = Xs[ci][bi], Ys[ck][bi]
    C0 = S.C(X0, Y0, R)
    starts = np.stack([X0, Y0, C0 + RELEASE_GAP], 1)
    kind = np.where(D[ci, ck] >= 0.3, "high", np.where(D[ci, ck] >= 0.03, "low_raised", np.where(D[ci, ck] > -0.03, "floor", "below_floor")))[bi]
    # ---------------- control surfaces
    controls = {}
    ri, rk = np.nonzero(room)
    rlo = np.array([(ri.min() + WI0) * VOX, (rk.min() + WK0) * VOX]); rhi = np.array([(ri.max() + WI0 + 1) * VOX, (rk.max() + WK0 + 1) * VOX])
    zlo = float(Z[room & ~hole].min())
    walls = "".join(box_xml(lo, hi) for lo, hi in (
        ([rlo[0] - 0.1, rlo[1] - 0.1, zlo - 0.1], [rlo[0], rhi[1] + 0.1, zlo + 3.0]),
        ([rhi[0], rlo[1] - 0.1, zlo - 0.1], [rhi[0] + 0.1, rhi[1] + 0.1, zlo + 3.0]),
        ([rlo[0], rlo[1] - 0.1, zlo - 0.1], [rhi[0], rlo[1], zlo + 3.0]),
        ([rlo[0], rhi[1], zlo - 0.1], [rhi[0], rhi[1] + 0.1, zlo + 3.0])))
    controls["plane"] = (plane_xml(zfl), "", None, lambda x, y, r: np.full(len(x), zfl) + r, {"z": zfl})
    controls["room_box"] = (plane_xml(zlo) + walls, "", None, lambda x, y, r: np.full(len(x), zlo) + r,
                            {"floor_z": zlo, "xy_lo": rlo.tolist(), "xy_hi": rhi.tolist()})

    def boxes_world(mask, kmax):
        bl, nb = ndimage.label(mask, structure=np.ones((3, 3), bool))
        sz = np.bincount(bl.ravel()); sz[0] = 0
        order = [c for c in np.argsort(-sz) if sz[c] >= 4][:kmax]
        bx = []
        for c in order:
            a, b = np.nonzero(bl == c)
            bx.append(((a.min() + WI0) * VOX, (a.max() + WI0 + 1) * VOX, (b.min() + WK0) * VOX, (b.max() + WK0 + 1) * VOX,
                       float(np.median(Z[bl == c])), int(sz[c])))
        world = plane_xml(zfl) + "".join(box_xml([x0, y0, zfl - 0.05], [x1, y1, max(t, zfl - 0.04)]) for x0, x1, y0, y1, t, _ in bx)

        def top(x, y, r, bx=bx):
            o = np.full(len(x), zfl)
            for x0, x1, y0, y1, t, _ in bx:
                ins = (x >= x0 - r) & (x <= x1 + r) & (y >= y0 - r) & (y <= y1 + r)
                o = np.where(ins, np.maximum(o, t), o)
            return o + r
        return world, top, {"boxes": [list(b) for b in bx]}

    w_, t_, i_ = boxes_world(region & (D >= BED_BAND[0]) & (D <= BED_BAND[1]), 1)
    controls["bed_box_on_plane"] = (w_, "", None, t_, i_)
    w_, t_, i_ = boxes_world(region & (D >= 0.10), 100000)
    controls["plane+boxes_relief>=0.10"] = (w_, "", None, t_, {"n_boxes": len(i_["boxes"])})
    deg = {"gauss_1cm": ndimage.gaussian_filter(Z, 0.5, mode="nearest"),
           "gauss_2cm": ndimage.gaussian_filter(Z, 1, mode="nearest"),
           "gauss_4cm": ndimage.gaussian_filter(Z, 2, mode="nearest"),
           "gauss_8cm": ndimage.gaussian_filter(Z, 4, mode="nearest"),
           "gauss_16cm": ndimage.gaussian_filter(Z, 8, mode="nearest"),
           "median_10cm": ndimage.median_filter(Z, size=5, mode="nearest"),
           "median_22cm": ndimage.median_filter(Z, size=11, mode="nearest")}
    for b, nm in ((5, "blocks_10cm"), (10, "blocks_20cm")):
        Zb = Z.copy()
        for i0 in range(0, NI, b):
            for k0 in range(0, NK, b):
                Zb[i0:i0 + b, k0:k0 + b] = np.median(Z[i0:i0 + b, k0:k0 + b])
        deg[nm] = Zb
    for nm, Zd in deg.items():
        Sd = Surf(Zd)
        a_, g_ = hfield_xml(Sd, "h")
        dev = np.abs(Zd - Z)
        controls[nm] = (g_, a_, Sd.hdata, (lambda x, y, r, Sd=Sd: Sd.C(x, y, r)),
                        {"region_abs_dev_m": {"p50": float(np.percentile(dev[region], 50)), "p90": float(np.percentile(dev[region], 90)),
                                              "max": float(dev[region].max())},
                         "site_abs_dev_m_p50": float(np.median(dev[ci, ck])) if nsite else None})
    a_, g_ = hfield_xml(S, "h")
    _W["real"] = (g_, a_, S.hdata)
    for k_, c_ in controls.items():
        _W[k_] = (c_[0], c_[1], c_[2])
    # mj_ray agreement of the predictor's triangulation
    mh = mujoco.MjModel.from_xml_string(f'<mujoco><asset>{a_}</asset><worldbody>{g_}</worldbody></mujoco>')
    mh.hfield_data[:] = S.hdata
    dh = mujoco.MjData(mh); mujoco.mj_forward(mh, dh)
    rg = np.random.default_rng(20261114)
    px, py = rg.uniform(Xs[2], Xs[-3], 300), rg.uniform(Ys[2], Ys[-3], 300)
    gid = np.zeros(1, np.int32); ray = []
    for a, b in zip(px, py):
        p = np.array([a, b, S.zmax + 1.0]); dv = np.array([0, 0, -1.0])
        try:
            dist = mujoco.mj_ray(mh, dh, p, dv, None, 1, -1, gid)
        except TypeError:
            dist = mujoco.mj_ray(mh, dh, p, dv, None, 1, -1, gid, None)
        ray.append(S.zmax + 1.0 - dist)
    ray_err = float(np.max(np.abs(S.h(px, py) - np.array(ray))))

    pool = multiprocessing.get_context("fork").Pool(args.workers) if args.workers > 1 else None
    inwin = lambda q: np.isfinite(q[:, 2]) & (q[:, 0] >= Xs[EDGE]) & (q[:, 0] <= Xs[-1 - EDGE]) & (q[:, 1] >= Ys[EDGE]) & (q[:, 1] <= Ys[-1 - EDGE])
    runs = {}

    def run(name, key, st, dt=TIMESTEP):
        t = time.time()
        q, v, mv, lf = simulate(pool, key, st, R, dt)
        rest = inwin(q) & (v <= V_REST) & (mv <= MOVE_REST)
        runs[name] = {"q": q, "rest": rest, "settle": lf, "seconds": time.time() - t,
                      "starts_raised": int((st[:, 2] > starts[:, 2] + 1e-12).sum())}
        print(args.variant, name, "rest", int(rest.sum()), "/", len(R), "%.1fs" % (time.time() - t), flush=True)

    run("real", "real", starts)
    for nm, (dx, dy) in (("jit+x", (JITTER, 0)), ("jit-x", (-JITTER, 0)), ("jit+y", (0, JITTER)), ("jit-y", (0, -JITTER))):
        st = starts.copy(); st[:, 0] += dx; st[:, 1] += dy
        st[:, 2] = S.C(st[:, 0], st[:, 1], R) + RELEASE_GAP
        run(nm, "real", st)
    run("dt_half", "real", starts, TIMESTEP_ALT)
    for nm, c_ in controls.items():
        st = starts.copy()
        st[:, 2] = np.maximum(st[:, 2], c_[3](st[:, 0], st[:, 1], R) + RELEASE_GAP)
        run(nm, nm, st)
    if pool is not None:
        pool.close(); pool.join()
    # ---------------- scoring: rest-point match against the real surface's 5-run outcome set
    n = len(R)
    base = runs["real"]["rest"]                      # nominal real ball retained and at rest
    nb = int(base.sum())
    tol_xy = np.maximum(TOL_XY_MIN, TOL_XY_FRAC * R)

    def nearest(name):
        q = runs[name]["q"]
        best = np.full(n, np.inf); bdz = np.full(n, np.inf); ok = np.zeros(n, bool)
        for rf in REFERENCE:
            p = runs[rf]["q"]
            dxy = np.hypot(q[:, 0] - p[:, 0], q[:, 1] - p[:, 1]); dz = np.abs(q[:, 2] - p[:, 2])
            m = runs[rf]["rest"] & (dxy <= tol_xy) & (dz <= TOL_Z)
            ok |= m
            closer = runs[rf]["rest"] & (dxy < best)
            best = np.where(closer, dxy, best); bdz = np.where(closer, dz, bdz)
        return ok & runs[name]["rest"] & base, best, bdz

    def rates(m):
        return (float(m[base].mean()) if nb else None,
                {f"{r * 100:.0f}cm": (float(m[base & (R == r)].mean()) if (base & (R == r)).any() else None) for r in RADII})

    ho, ho_dxy, _ = nearest(HELD_OUT)
    ho_rate, ho_by_r = rates(ho)
    q0 = runs["real"]["q"]
    by_r = lambda m: {f"{r * 100:.0f}cm": int(m[R == r].sum()) for r in RADII}
    out = {"schema": "independent-study/fine-structure-balls@3.3", "variant": args.variant, "sites_rule": args.sites,
           "program_sha256": sha256(os.path.abspath(__file__)), "mujoco": mujoco.__version__, "units": "metres (assumed)",
           "input": src, "floor_z": zfl, "mj_ray_vs_predictor_max_abs_m": ray_err,
           "sites": int(nsite), "balls": int(n), "balls_by_radius": by_r(np.ones(n, bool)),
           "kinds": {k_: int((kind == k_).sum()) for k_ in ("high", "low_raised", "floor", "below_floor")},
           "real": {"nominal_at_rest": nb, "held_out": HELD_OUT, "reference_runs": REFERENCE,
                    "held_out_match_rate": ho_rate, "held_out_match_rate_by_radius": ho_by_r,
                    "held_out_match_by_kind": {k_: [int(ho[base & (kind == k_)].sum()), int((base & (kind == k_)).sum())] for k_ in ("high", "low_raised", "floor", "below_floor")},
                    "held_out_nearest_dxy_m": {"p50": float(np.median(ho_dxy[base])), "p90": float(np.percentile(ho_dxy[base], 90))},
                    "at_rest_by_run": {k_: int(runs[k_]["rest"].sum()) for k_ in REFERENCE + [HELD_OUT]},
                    "settle_s": {"p50": float(np.percentile(runs["real"]["settle"], 50)), "p99": float(np.percentile(runs["real"]["settle"], 99)),
                                 "max": float(runs["real"]["settle"].max())},
                    "moved_xy_m": {"p50": float(np.median(np.hypot(q0[:, 0] - starts[:, 0], q0[:, 1] - starts[:, 1]))),
                                   "p90": float(np.percentile(np.hypot(q0[:, 0] - starts[:, 0], q0[:, 1] - starts[:, 1]), 90))},
                    "dropped_z_m_p50": float(np.median(starts[:, 2] - q0[:, 2]))},
           "controls": {}}
    for nm, c_ in controls.items():
        m, bd, bz = nearest(nm)
        rt, rbr = rates(m)
        ratio = rt / ho_rate if ho_rate else None
        rbr_ratio = {k_: (v_ / ho_by_r[k_] if (v_ is not None and ho_by_r[k_]) else None) for k_, v_ in rbr.items()}
        fails = bool(ratio is not None and ratio <= CONTROL_MAX_RATIO and all(x is not None and x <= CONTROL_MAX_RATIO for x in rbr_ratio.values()))
        out["controls"][nm] = {"gating": nm in GATING, "info": c_[4], "starts_raised": runs[nm]["starts_raised"],
                               "at_rest": int(runs[nm]["rest"].sum()), "match_rate": rt, "match_rate_by_radius": rbr,
                               "ratio_to_real_held_out": ratio, "ratio_by_radius": rbr_ratio,
                               "match_by_kind": {k_: int(m[base & (kind == k_)].sum()) for k_ in ("high", "low_raised", "floor", "below_floor")},
                               "nearest_dxy_m": {"p50": float(np.median(bd[base])), "p90": float(np.percentile(bd[base], 90))},
                               "FAILS_AS_REQUIRED": fails}
    v = {"real_held_out_match_rate": ho_rate, "real_held_out_by_radius": ho_by_r,
         "real_PASS": bool(ho_rate is not None and ho_rate >= REAL_MIN_HOLDOUT and all(x is not None and x >= REAL_MIN_HOLDOUT for x in ho_by_r.values()))}
    v["gating_controls_fail"] = {nm: out["controls"][nm]["FAILS_AS_REQUIRED"] for nm in GATING}
    v["max_gating_ratio"] = max(out["controls"][nm]["ratio_to_real_held_out"] for nm in GATING) if ho_rate else None
    v["TEST_PASS"] = bool(v["real_PASS"] and all(v["gating_controls_fail"].values()))
    out["verdict"] = v
    out["per_ball"] = {"column": np.stack([ci[bi] + WI0, ck[bi] + WK0], 1).tolist(), "r": R.tolist(), "kind": kind.tolist(),
                       "fine_range_m": fine[ci, ck][bi].round(5).tolist(), "start": starts.tolist(),
                       "held_out_match": ho.astype(int).tolist(),
                       "final": {nm: r_["q"].round(5).tolist() for nm, r_ in runs.items()},
                       "rest": {nm: r_["rest"].astype(int).tolist() for nm, r_ in runs.items()},
                       "settle_s_real": runs["real"]["settle"].tolist()}
    out["seconds"] = time.time() - T0
    with open(args.out, "w") as f:
        json.dump(out, f)
    print(json.dumps(v), "balls", n, "seconds %.0f" % out["seconds"], flush=True)
    for nm in GATING + INFO:
        c = out["controls"][nm]
        print(f"  {nm:28s} match {c['match_rate']:.3f} ratio {c['ratio_to_real_held_out']:.3f} by_r {c['ratio_by_radius']}", flush=True)


if __name__ == "__main__":
    main()
