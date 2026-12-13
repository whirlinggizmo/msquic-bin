# msquic-bin

[MsQuic](https://github.com/microsoft/msquic) binaries for [libwgf](https://github.com/whirlinggizmo/libwgf), which loads MsQuic at run time for native WebTransport sessions. libwgf pins a commit of this repository and each file's SHA-256 (`tools/msquic.py` there), as it pins [sokol-tools-bin](https://github.com/floooh/sokol-tools-bin) for sokol-shdc.

| File | What | From |
|---|---|---|
| `bin/android-arm64/libmsquic.so` | Android, arm64-v8a, API 29 or later | built here from [whirlinggizmo/msquic](https://github.com/whirlinggizmo/msquic) at the tag, with quictls linked in, NDK 27.3.13750724 |
| `bin/linux-x64/libmsquic.so` | Linux, x86-64, glibc 2.35 or later | built here, likewise, with quictls linked in: it requires libc alone |
| `bin/windows-x64/msquic.dll` | Windows, x86-64, Schannel | Microsoft's own, signed, from the NuGet package `Microsoft.Native.Quic.MsQuic.Schannel` at the same version |
| `bin/windows-x64-openssl/msquic.dll` | Windows, x86-64, OpenSSL: reads a PEM certificate, for a server (libwgf's test server, `wgf-echo`); an application ships Schannel's | Microsoft's own, from `Microsoft.Native.Quic.MsQuic.OpenSSL` at the same version |
| `bin/SHA256SUMS` | each file's SHA-256 | |

Every file is made by the **Build** workflow (`.github/workflows/build.yml`), run by hand with an MsQuic tag, which runs `build.py` for each system; `bin/<system>/provenance.txt` and the commit message state what each was made from (MsQuic's and quictls's commits, the NDK, the NuGet package's SHA-256). Nothing here is built or changed by hand.

To try a change before it is committed: run `python3 build.py <tag> <system>` (its `--help` states what it requires), or run the workflow without **commit**, a dry run whose binaries are the run's artifacts and whose summary lists their SHA-256. Run it with **commit** once they pass. libwgf moves to a commit here only after its own tests pass with it. The fork carries Microsoft's tags unchanged; MsQuic itself isn't altered.

## Licenses

MsQuic is under the MIT license (`LICENSE-msquic`); quictls, linked into the Android and Linux builds, under the Apache License 2.0 (`LICENSE-quictls`). An application that ships one of these files ships their notices (libwgf's `THIRD_PARTY_NOTICES.md` has both).
