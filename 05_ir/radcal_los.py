"""Python access to the RADCAL line-of-sight routine built by build_radcal.py."""
import ctypes, pathlib, sys
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
_lib = ctypes.CDLL(str(HERE / ("libradcal.dll" if sys.platform.startswith("win") else "libradcal.so")))
_dp = np.ctypeslib.ndpointer(dtype=np.float64, flags="C_CONTIGUOUS")
_lib.rc_los.argtypes = [ctypes.c_int, _dp, _dp, _dp, _dp, _dp, _dp,
                        ctypes.c_double, ctypes.c_double, ctypes.c_double,
                        ctypes.POINTER(ctypes.c_int), _dp, _dp, _dp]


def los(T, P_atm, x_co2, x_h2o, x_co, seg_len_m, om=(2000.0, 3333.0), t_back=1.0):
    """Spectral radiance at the observer for a line of sight of segments (observer first).

    Returns (wavenumber [1/cm], radiance [W m-2 sr-1 (cm-1)-1], transmittance of the whole path).
    RADCAL grid: 25 cm-1 between 1100 and 5000 cm-1.
    """
    T, P, c2, h2, co, L = [np.ascontiguousarray(np.atleast_1d(a), dtype=float)
                           for a in (T, P_atm, x_co2, x_h2o, x_co, seg_len_m)]
    n = len(T); nout = ctypes.c_int(0)
    wn, rad, tau = np.zeros(400), np.zeros(400), np.zeros(400)
    _lib.rc_los(n, T, P, P * c2, P * h2, P * co, L, om[0], om[1], t_back,
                ctypes.byref(nout), wn, rad, tau)
    k = nout.value
    return wn[:k].copy(), rad[:k].copy(), tau[:k].copy()


def planck_wn(T, nu):
    """Blackbody spectral radiance, W m-2 sr-1 (cm-1)-1."""
    c1, c2 = 1.191042e-8, 1.4387769
    return c1 * nu**3 / np.expm1(c2 * nu / T)


if __name__ == "__main__":
    # check against Leckner total emissivity: CO2 x=0.1, 1 m, 1000 K, 1 atm -> ~0.11
    wn, rad, _ = los(1000.0, 1.0, 0.1, 0.0, 0.0, 1.0, om=(50.0, 10000.0))
    print("emissivity:", np.trapezoid(rad, wn) / np.trapezoid(planck_wn(1000.0, wn), wn))
