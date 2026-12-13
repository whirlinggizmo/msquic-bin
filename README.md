# msquic-bin

[MsQuic](https://github.com/microsoft/msquic) binaries for [libwgf](https://github.com/whirlinggizmo/libwgf), which loads MsQuic at run time for native WebTransport sessions. libwgf pins a commit of this repository and each file's SHA-256 (`tools/msquic.py` there), as it pins [sokol-tools-bin](https://github.com/floooh/sokol-tools-bin) for sokol-shdc.

| File | What | From |
|---|---|---|
| `bin/android-arm64/libmsquic.so` | Android, arm64-v8a, API 29 or later | built here from [whirlinggizmo/msquic](https://github.com/whirlinggizmo/msquic) at the tag, with quictls linked in, NDK 27.3.13750724 |
| `bin/linux-x64/libmsquic.so` | Linux, x86-64, glibc 2.35 or later | built here, likewise, with quictls linked in: it requires libc alone |
| `bin/windows-x64/msquic.dll` | Windows, x86-64, Schannel | Microsoft's own, signed, from the NuGet package `Microsoft.Native.Quic.MsQuic.Schannel` at the same version |
| `bin/SHA256SUMS` | each file's SHA-256 | |

Every file is made by the **Build** workflow (`.github/workflows/build.yml`), run by hand with an MsQuic tag; it commits them here, and the commit message states the tag, quictls's commit, and the NDK. Nothing here is built or changed by hand. The fork carries Microsoft's tags unchanged; MsQuic itself isn't altered.

## Licenses

MsQuic is under the MIT license (`LICENSE-msquic`); quictls, linked into the Android and Linux builds, under the Apache License 2.0 (`LICENSE-quictls`). An application that ships one of these files ships their notices (libwgf's `THIRD_PARTY_NOTICES.md` has both).
