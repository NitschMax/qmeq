import os
import sys
import shutil
import subprocess
import tempfile
import numpy as np

from setuptools import setup, Extension
from setuptools.command.build_ext import build_ext


FILE_LIST = ['qmeq/approach/c_aprclass.c',
             'qmeq/approach/c_kernel_handler.c',
             # base
             'qmeq/approach/base/c_pauli.c',
             'qmeq/approach/base/c_lindblad.c',
             'qmeq/approach/base/c_redfield.c',
             'qmeq/approach/base/c_neumann1.c',
             'qmeq/approach/base/c_neumann2.c',
             'qmeq/approach/base/c_RTD.c',
             'qmeq/specfunc/c_specfunc.c',
             # elph
             'qmeq/approach/elph/c_pauli.c',
             'qmeq/approach/elph/c_lindblad.c',
             'qmeq/approach/elph/c_redfield.c',
             'qmeq/approach/elph/c_neumann1.c',
             'qmeq/specfunc/c_specfunc_elph.c',
             # wrappers
             'qmeq/wrappers/c_lapack.c',
             'qmeq/wrappers/c_mytypes.c',]

OPENMP_TEST_CODE = """
#include <omp.h>
int main(void) {
    int n = 0;
    #pragma omp parallel reduction(+:n)
    n += 1;
    return omp_get_max_threads() > 0 ? 0 : 1;
}
"""


def macos_libomp_prefixes():
    """Candidate install prefixes of the LLVM OpenMP runtime (libomp) on macOS."""
    prefixes = []
    for var in ('QMEQ_LIBOMP_PREFIX', 'LIBOMP_PREFIX'):
        if os.environ.get(var):
            prefixes.append(os.environ[var])
    brew = shutil.which('brew')
    if brew:
        try:
            out = subprocess.run([brew, '--prefix', 'libomp'], capture_output=True,
                                 text=True, timeout=30)
            if out.returncode == 0 and out.stdout.strip():
                prefixes.append(out.stdout.strip())
        except (OSError, subprocess.SubprocessError):
            pass
    prefixes += ['/opt/homebrew/opt/libomp', '/usr/local/opt/libomp', '/opt/local']
    return [p for p in dict.fromkeys(prefixes) if os.path.isdir(p)]


def openmp_flag_candidates(compiler_type):
    """Yield (compile_args, link_args) pairs that may enable OpenMP."""
    if compiler_type == 'msvc':
        yield ['/openmp'], []
        return
    yield ['-fopenmp'], ['-fopenmp']
    if sys.platform == 'darwin':
        # Apple clang needs the preprocessor flag and an external libomp
        for prefix in macos_libomp_prefixes():
            inc = os.path.join(prefix, 'include')
            lib = os.path.join(prefix, 'lib')
            if os.path.isdir(os.path.join(inc, 'libomp')):
                inc = os.path.join(inc, 'libomp')  # MacPorts layout
            if os.path.isdir(os.path.join(lib, 'libomp')):
                lib = os.path.join(lib, 'libomp')
            yield (['-Xpreprocessor', '-fopenmp', '-I' + inc],
                   ['-L' + lib, '-lomp', '-Wl,-rpath,' + lib])


def check_openmp(compiler, compile_args, link_args):
    """Return True if a small OpenMP program compiles and links with the given flags."""
    tmpdir = tempfile.mkdtemp()
    try:
        src = os.path.join(tmpdir, 'omp_test.c')
        with open(src, 'w') as f:
            f.write(OPENMP_TEST_CODE)
        devnull = open(os.devnull, 'w')
        old_stdout, old_stderr = os.dup(1), os.dup(2)
        try:
            os.dup2(devnull.fileno(), 1)
            os.dup2(devnull.fileno(), 2)
            objs = compiler.compile([src], output_dir=tmpdir, extra_postargs=compile_args)
            compiler.link_executable(objs, os.path.join(tmpdir, 'omp_test'),
                                     extra_postargs=link_args)
        finally:
            os.dup2(old_stdout, 1)
            os.dup2(old_stderr, 2)
            os.close(old_stdout)
            os.close(old_stderr)
            devnull.close()
        return True
    except Exception:
        return False
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


class BuildExtOpenMP(build_ext):
    """
    build_ext that enables OpenMP only if the compiler supports it.

    Set QMEQ_DISABLE_OPENMP=1 to build without OpenMP. Without OpenMP the
    parallel loops simply run serially.
    """

    def build_extensions(self):
        compile_args, link_args = [], []
        if os.environ.get('QMEQ_DISABLE_OPENMP', '0') not in ('', '0'):
            print('QmeQ: OpenMP disabled by QMEQ_DISABLE_OPENMP')
        else:
            for c_args, l_args in openmp_flag_candidates(self.compiler.compiler_type):
                if self.compiler.compiler_type == 'msvc' or \
                        check_openmp(self.compiler, c_args, l_args):
                    compile_args, link_args = c_args, l_args
                    break
            if compile_args:
                print('QmeQ: building with OpenMP: ' + ' '.join(compile_args + link_args))
            else:
                print('QmeQ: WARNING, no OpenMP support found, building without it. '
                      'On macOS install libomp (brew install libomp) for parallel '
                      'execution of the RTD approach.')
        for ext in self.extensions:
            ext.extra_compile_args = list(ext.extra_compile_args or []) + compile_args
            ext.extra_link_args = list(ext.extra_link_args or []) + link_args
        super().build_extensions()


def get_ext_modules():
    """
    Generate C extensions.

    1. By default Cython generates the *.c files from the *.pyx sources.
    2. If Cython is not available, already generated *.c files are used.
    """
    try:
        from Cython.Build import cythonize
    except ImportError:
        cythonize = None
        if not all(os.path.isfile(f) for f in FILE_LIST):
            raise RuntimeError('Cython is required to build QmeQ from source.')
    if '--cython' in sys.argv:  # kept for backwards compatibility
        sys.argv.remove('--cython')

    file_ext = '.c' if cythonize is None else '.pyx'
    ext = []
    for file_no_ext in FILE_LIST:
        file_base = file_no_ext[:-2]
        module_name = file_base.replace('/', '.')
        ext.append(Extension(module_name, [file_base + file_ext],
                             include_dirs=[np.get_include()],
                             define_macros=[('NPY_NO_DEPRECATED_API',
                                             'NPY_1_7_API_VERSION')]))

    if cythonize is None:
        return ext
    return cythonize(ext, compiler_directives={'language_level': 3,
                                               # keep Cython 0.29 semantics for
                                               # cdef functions (no exception
                                               # checks, no GIL in nogil loops)
                                               'legacy_implicit_noexcept': True})


setup(packages=['qmeq',
                'qmeq.approach',
                'qmeq.approach.base',
                'qmeq.approach.elph',
                'qmeq.builder',
                'qmeq.specfunc',
                'qmeq.tests',
                'qmeq.wrappers',],
      package_data={'qmeq.approach':      ['*.pyx', '*.pxd', '*.c', '*.pyd', '*.o', '*.so'],
                    'qmeq.approach.base': ['*.pyx', '*.pxd', '*.c', '*.pyd', '*.o', '*.so'],
                    'qmeq.approach.elph': ['*.pyx', '*.pxd', '*.c', '*.pyd', '*.o', '*.so'],
                    'qmeq.specfunc':      ['*.pyx', '*.pxd', '*.c', '*.pyd', '*.o', '*.so'],
                    'qmeq.wrappers':      ['*.pyx', '*.pxd', '*.c', '*.pyd', '*.o', '*.so'], },
      zip_safe=False,
      cmdclass={'build_ext': BuildExtOpenMP},
      ext_modules=get_ext_modules())
