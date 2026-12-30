#!/usr/bin/env python3
"""Make one of this repository's MsQuic binaries: the recipe the Build workflow runs, and the one a
person runs to try a change before it is committed.

    python3 build.py TAG SYSTEM [--out DIR] [--ndk DIR] [--work DIR]

TAG is an MsQuic tag (v2.6.5), checked out from Microsoft's repository, microsoft/msquic. SYSTEM is one of:

  android-arm64  built with quictls linked in, for arm64-v8a at API 29 and pages of 4 or 16 KB, with the NDK --ndk names
                 ($ANDROID_NDK_ROOT by default; the workflow installs NDK_VERSION below)
  linux-x64      built with quictls linked in, against this machine's glibc (the workflow builds on
                 Ubuntu 22.04, so glibc 2.35 or later runs it)
  windows-x64    Microsoft's own msquic.dll, from the NuGet package Microsoft.Native.Quic.MsQuic.Schannel
                 at the tag's version, not built: Windows's own TLS, what an application ships
  windows-x64-openssl  Microsoft's OpenSSL build of msquic.dll, from Microsoft.Native.Quic.MsQuic.OpenSSL,
                 not built: it reads a PEM certificate, which Schannel's doesn't, for a server (libwgf's
                 test server, wgf-echo)

It writes to DIR (default out/<SYSTEM>/): the binary, stripped; LICENSE-msquic, and LICENSE-quictls
for a build; and provenance.txt, what it was made from. It prints the binary's SHA-256. The source is
cloned into --work (default work/), once for each tag. Building requires git, cmake, ninja, perl, and
a C compiler (the NDK's for Android). Python's standard library only.
"""
import argparse
import hashlib
import io
import os
import shutil
import struct
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path

SOURCE = 'https://github.com/microsoft/msquic.git'
NDK_VERSION = '27.3.13750724'  # libwgf's (its cmake/android-ndk-version.txt); the workflow installs it
ANDROID_API = 29  # MsQuic calls glob(), which Android has from API 28; 29 is MsQuic's own CI's
PAGE = 16384  # bytes: the largest page of an Android device
CMAKE_OPTIONS = ['-G', 'Ninja', '-DCMAKE_BUILD_TYPE=Release', '-DQUIC_TLS_LIB=quictls', '-DQUIC_BUILD_TOOLS=OFF',
                 '-DQUIC_BUILD_TEST=OFF', '-DQUIC_BUILD_PERF=OFF', '-DQUIC_ENABLE_LOGGING=OFF',
                 '-DQUIC_SKIP_CI_CHECKS=ON']
SYSTEMS = ('android-arm64', 'linux-x64', 'windows-x64', 'windows-x64-openssl')


def run(*command, cwd=None, env=None):
    print('+', ' '.join(str(c) for c in command), flush=True)
    subprocess.run([str(c) for c in command], cwd=cwd, env=env, check=True)


def source(tag, work):
    """MsQuic at the tag, with quictls, cloned into work/ where it isn't there."""
    tree = work / f'msquic-{tag}'
    if not (tree / 'submodules' / 'quictls' / 'LICENSE.txt').exists():
        shutil.rmtree(tree, ignore_errors=True)
        run('git', 'clone', '--quiet', '--depth', '1', '--branch', tag, SOURCE, tree)
        run('git', 'submodule', 'update', '--init', '--depth', '1', 'submodules/quictls', cwd=tree)
    return tree


def commit_of(tree):
    return subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=tree, capture_output=True, text=True,
                          check=True).stdout.strip()


def check_pages(library):
    """Stops unless each part of the library that is loaded (its ELF's PT_LOAD) is aligned for pages of 16 KB, as
    some Android devices have and a store requires; one so aligned is loaded on pages of 4 KB too."""
    data = library.read_bytes()
    table, = struct.unpack_from('<Q', data, 32)
    size, count = struct.unpack_from('<HH', data, 54)
    headers = [struct.unpack_from('<I44xQ', data, table + i * size) for i in range(count)]
    aligned = [align for kind, align in headers if kind == 1]
    if not aligned or min(aligned) < PAGE:
        sys.exit(f'build.py: {library}: loaded parts aligned to {aligned}, not to {PAGE}')


def build(tag, system, out, work, ndk):
    tree = source(tag, work)
    binary = work / f'build-{tag}-{system}'
    shutil.rmtree(binary, ignore_errors=True)
    options, env, strip = list(CMAKE_OPTIONS), dict(os.environ), 'strip'
    if system == 'android-arm64':
        if ndk is None or not (ndk / 'build' / 'cmake' / 'android.toolchain.cmake').exists():
            sys.exit(f'build.py: no NDK (--ndk, or $ANDROID_NDK_ROOT): {ndk}')
        bin_dir = next((ndk / 'toolchains' / 'llvm' / 'prebuilt').iterdir()) / 'bin'
        env.update(ANDROID_NDK_ROOT=str(ndk), ANDROID_NDK_HOME=str(ndk),
                   PATH=str(bin_dir) + os.pathsep + env.get('PATH', ''))
        options += [f'-DCMAKE_TOOLCHAIN_FILE={ndk}/build/cmake/android.toolchain.cmake', f'-DANDROID_NDK={ndk}',
                    '-DANDROID_ABI=arm64-v8a', f'-DANDROID_PLATFORM=android-{ANDROID_API}',
                    '-DANDROID_SUPPORT_FLEXIBLE_PAGE_SIZES=ON']
        strip, built = str(bin_dir / 'llvm-strip'), binary / 'bin' / 'Release' / 'libmsquic.so'
    else:
        built = binary / 'bin' / 'Release' / f'libmsquic.so.{tag.removeprefix("v")}'
    run('cmake', '-S', tree, '-B', binary, *options, env=env)
    run('cmake', '--build', binary, env=env)
    run(strip, '-o', out / 'libmsquic.so', built)
    if system == 'android-arm64':
        check_pages(out / 'libmsquic.so')
    shutil.copy2(tree / 'LICENSE', out / 'LICENSE-msquic')
    shutil.copy2(tree / 'submodules' / 'quictls' / 'LICENSE.txt', out / 'LICENSE-quictls')
    made = [f'MsQuic {tag} ({commit_of(tree)}), quictls {commit_of(tree / "submodules" / "quictls")}']
    if system == 'android-arm64':
        made.append(f'NDK {ndk.name}, arm64-v8a, API {ANDROID_API}, pages of 4 and 16 KB')
    return out / 'libmsquic.so', made


def nuget(tag, out, flavor):
    version = tag.removeprefix('v')
    url = f'https://www.nuget.org/api/v2/package/Microsoft.Native.Quic.MsQuic.{flavor}/{version}'
    print('+ download', url, flush=True)
    with urllib.request.urlopen(url, timeout=300) as response:
        package = response.read()
    with zipfile.ZipFile(io.BytesIO(package)) as archive:
        (out / 'msquic.dll').write_bytes(archive.read('build/native/bin/x64/msquic.dll'))
    return out / 'msquic.dll', [f'NuGet Microsoft.Native.Quic.MsQuic.{flavor} {version} '
                                f'(package SHA-256 {hashlib.sha256(package).hexdigest()})']


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('tag', help='an MsQuic tag, as v2.6.5')
    parser.add_argument('system', choices=SYSTEMS)
    parser.add_argument('--out', type=Path, help='where to write (default out/<SYSTEM>/)')
    parser.add_argument('--ndk', type=Path, default=os.environ.get('ANDROID_NDK_ROOT') or None,
                        help='the NDK, for android-arm64 (default $ANDROID_NDK_ROOT)')
    parser.add_argument('--work', type=Path, default=Path('work'), help='where the source is cloned and built')
    opts = parser.parse_args()
    out = (opts.out or Path('out') / opts.system).resolve()
    out.mkdir(parents=True, exist_ok=True)
    work = opts.work.resolve()
    work.mkdir(parents=True, exist_ok=True)
    if opts.system.startswith('windows-x64'):
        made_file, made = nuget(opts.tag, out, 'OpenSSL' if opts.system.endswith('-openssl') else 'Schannel')
    else:
        made_file, made = build(opts.tag, opts.system, out, work, opts.ndk and opts.ndk.resolve())
    (out / 'provenance.txt').write_text('\n'.join(made) + '\n')
    print(f'{hashlib.sha256(made_file.read_bytes()).hexdigest()}  {made_file}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
