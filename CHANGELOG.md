# QmeQ Changelog

## [Unreleased]

## [1.1.1] - unreleased

### Fixed

- `pip install qmeq` works again on current Python versions (3.9 to 3.14),
  NumPy 2, SciPy, Cython 3 and setuptools, see issue #6
  * Removed the incomplete `[project]` table in `pyproject.toml`, which recent
    setuptools rejects, and moved the package metadata there in full
  * `int_t` is now `np.intp_t` (`np.int_t` was removed in NumPy 2) and the
    matching `intnp` is `np.intp`
  * Import `pi` and `exp` from NumPy, since SciPy no longer re-exports them
  * Cython sources are compiled with Cython 3, keeping the Cython 0.29
    exception semantics for `cdef` functions (no GIL in `nogil` loops)
  * `.pyx` and `.pxd` files are included in the source distribution
- OpenMP is optional. The build checks whether the compiler supports it
  (including Apple clang with Homebrew `libomp`) and otherwise builds without
  it. Set `QMEQ_DISABLE_OPENMP=1` to disable it explicitly
- String comparisons with `is` replaced by `==`
- Corrected reference values and missing `abs()` in `test_specfunc.py`

### Changed

- Wheels are built with cibuildwheel for Python 3.9 to 3.14 on Linux
  (x86_64, aarch64), macOS (x86_64, arm64) and Windows (x86_64), and tested
  on every pull request
- Minimum Python version is 3.9

## [1.1] - 2021-06-04

### Added

- First-order approaches to describe electron-phonon coupling inside a quantum dot
  * Pauli (classical)
  * Lindblad
  * Redfield
  * First order von Neumann (1vN)

- Approaches to describe tunneling from metallic leads
  * Second order Real Time Diagramatic (RTD) approach

- Added BuilderManyBody class for dealing with many-body state input
- Support for Fock state removal when calculating quantum dot eigenstates

### Changed

- Refactored Approach classes:
  * Introduced separate Cython class
  * Introduced KernelHandler class for more convenient dealing with master equation matrix elements

### Fixed

- Add to a coulomb matrix element correctly when before it was not defined/used

### Removed

- Python 2.7 support

## [1.0] - 2017-07-13

### Added

- Quantum dot eigenstate calculations

- Approaches to describe tunneling from metallic leads
  * Pauli (classical)
  * Lindblad
  * Redfield
  * First order von Neumann (1vN)
  * Second order von Neumann (2vN)

[unreleased]: https://github.com/gedaskir/qmeq/compare/1.1...HEAD
[1.1]: https://github.com/gedaskir/qmeq/releases/tag/1.1
[1.0]: https://github.com/gedaskir/qmeq/releases/tag/1.0
