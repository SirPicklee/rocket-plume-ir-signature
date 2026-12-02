"""Build a C-callable shared library of RADCAL (statistical narrow-band gas radiation model).

RADCAL source is taken from the Fire Dynamics Simulator (NIST/VTT, public domain):
    https://github.com/firemodels/fds/blob/master/Source/rcal.f90
Small stub modules replace the FDS modules RADCAL depends on, and a wrapper
(rc_los) exposes one non-homogeneous line of sight (Curtis-Godson) to Python.

Usage:  python build_radcal.py          (needs gfortran on PATH; writes libradcal.so / .dll)
"""
import pathlib, subprocess, sys, urllib.request

HERE = pathlib.Path(__file__).resolve().parent
BUILD = HERE / "radcal_build"
URL = "https://raw.githubusercontent.com/firemodels/fds/master/Source/rcal.f90"

STUBS = r"""
MODULE PRECISION_PARAMETERS
IMPLICIT NONE
INTEGER, PARAMETER :: EB = SELECTED_REAL_KIND(12)
INTEGER, PARAMETER :: FB = SELECTED_REAL_KIND(6)
INTEGER, PARAMETER :: MESSAGE_LENGTH = 512, LABEL_LENGTH = 60
REAL(EB), PARAMETER :: PI = 4._EB*ATAN(1._EB)
REAL(EB), PARAMETER :: TWENTY_EPSILON_EB = 20._EB*EPSILON(1._EB)
REAL(EB), PARAMETER :: SQRTPI = SQRT(4._EB*ATAN(1._EB))
REAL(EB), PARAMETER :: TINY_EB = TINY(1._EB)
REAL(EB), PARAMETER :: TWO_EPSILON_EB = 2._EB*EPSILON(1._EB)
END MODULE PRECISION_PARAMETERS
MODULE GLOBAL_CONSTANTS
USE PRECISION_PARAMETERS
IMPLICIT NONE
LOGICAL :: AEROSOL_AL2O3 = .FALSE.
REAL(EB), PARAMETER :: SIGMA = 5.670374E-8_EB
END MODULE GLOBAL_CONSTANTS
MODULE COMP_FUNCTIONS
IMPLICIT NONE
CONTAINS
SUBROUTINE SHUTDOWN(MESSAGE,PROCESS_0_ONLY)
CHARACTER(*), INTENT(IN) :: MESSAGE
LOGICAL, INTENT(IN), OPTIONAL :: PROCESS_0_ONLY
WRITE(*,*) TRIM(MESSAGE)
STOP 1
END SUBROUTINE SHUTDOWN
END MODULE COMP_FUNCTIONS
MODULE RADCONS
USE PRECISION_PARAMETERS
USE GLOBAL_CONSTANTS, ONLY: SIGMA
IMPLICIT NONE
REAL(EB), PARAMETER :: RPI_SIGMA = SIGMA/PI
END MODULE RADCONS
"""

WRAPPER = r"""
MODULE RC_WRAP
USE ISO_C_BINDING
USE PRECISION_PARAMETERS, ONLY: EB
USE RADCAL_VAR
USE RADCAL_CALC
IMPLICIT NONE
LOGICAL :: READY = .FALSE.
CONTAINS
SUBROUTINE RC_LOS(N, T, PTOT, PCO2, PH2O, PCO, SEGL, OMIN, OMAX, TBACK, NOUT, WN, RAD, TAU) BIND(C, NAME="rc_los")
! One line of sight of N segments, listed from the observer outward.
! T [K], PTOT and partial pressures [atm], SEGL [m]; spectral range OMIN..OMAX [1/cm].
! Returns wavenumbers WN, spectral radiance RAD [W/m2/sr/(1/cm)] at the observer, path transmittance TAU.
INTEGER(C_INT), VALUE :: N
REAL(C_DOUBLE), INTENT(IN) :: T(N), PTOT(N), PCO2(N), PH2O(N), PCO(N), SEGL(N)
REAL(C_DOUBLE), VALUE :: OMIN, OMAX, TBACK
INTEGER(C_INT), INTENT(OUT) :: NOUT
REAL(C_DOUBLE), INTENT(OUT) :: WN(400), RAD(400), TAU(400)
REAL(EB) :: EA, PM, R1, TT
IF (.NOT. READY) THEN
   CALL RCALLOC
   READY = .TRUE.
ENDIF
NPT = N
OMMIN = OMIN; OMMAX = OMAX; TWALL = TBACK
IF (ALLOCATED(INCIDENT_RADIANCE)) DEALLOCATE(INCIDENT_RADIANCE)
IF (ALLOCATED(TTAU)) DEALLOCATE(TTAU)
IF (ALLOCATED(LAMBDA)) DEALLOCATE(LAMBDA)
IF (ALLOCATED(AB)) DEALLOCATE(AB)
IF (ALLOCATED(WAVE_NUMBER)) DEALLOCATE(WAVE_NUMBER)
CALL INIT_RADCAL
IF (ALLOCATED(PARTIAL_PRESSURES_ATM)) DEALLOCATE(PARTIAL_PRESSURES_ATM)
IF (ALLOCATED(TEMP_GAS)) DEALLOCATE(TEMP_GAS)
IF (ALLOCATED(SEGMENT_LENGTH_M)) DEALLOCATE(SEGMENT_LENGTH_M)
IF (ALLOCATED(TOTAL_PRESSURE_ATM)) DEALLOCATE(TOTAL_PRESSURE_ATM)
ALLOCATE(PARTIAL_PRESSURES_ATM(N_RADCAL_SPECIES, N), TEMP_GAS(N), SEGMENT_LENGTH_M(N), TOTAL_PRESSURE_ATM(N))
PARTIAL_PRESSURES_ATM = 0._EB
PARTIAL_PRESSURES_ATM(I_CO2,:) = PCO2
PARTIAL_PRESSURES_ATM(I_H2O,:) = PH2O
PARTIAL_PRESSURES_ATM(I_CO,:)  = PCO
PARTIAL_PRESSURES_ATM(I_N2,:)  = MAX(PTOT - PCO2 - PH2O - PCO, 0._EB)
TEMP_GAS = T; SEGMENT_LENGTH_M = SEGL; TOTAL_PRESSURE_ATM = PTOT
CALL SUB_RADCAL(EA, PM, R1, TT)
NOUT = MIN(NOM, 400)
WN(1:NOUT) = WAVE_NUMBER(1:NOUT)
RAD(1:NOUT) = INCIDENT_RADIANCE(1:NOUT)
TAU(1:NOUT) = TTAU(NPT, 1:NOUT)
END SUBROUTINE RC_LOS
END MODULE RC_WRAP
"""


def main():
    BUILD.mkdir(exist_ok=True)
    src = BUILD / "rcal.f90"
    if not src.exists():
        print("downloading", URL)
        src.write_text(urllib.request.urlopen(URL, timeout=60).read().decode("utf-8", "replace"))
    (BUILD / "stubs.f90").write_text(STUBS)
    (BUILD / "wrap.f90").write_text(WRAPPER)
    lib = "libradcal.dll" if sys.platform.startswith("win") else "libradcal.so"
    cmd = ["gfortran", "-O2", "-fPIC", "-shared", "-ffree-line-length-none",
           "stubs.f90", "rcal.f90", "wrap.f90", "-o", str(HERE / lib)]
    subprocess.run(cmd, cwd=BUILD, check=True)
    print("built", HERE / lib)


if __name__ == "__main__":
    main()
