# Linux/AMD64 release qualification

## Signed runtime update · 8 December 2026

The patched local candidate uses the verified `390096d` app bundle and the
current Apache-licensed OpenSSL packages from Alpine 3.23. Alpine's signed
AMD64 package index and all five updated APK signatures verified against the
pinned base's signing keys. OpenSSL 3.5.10 includes the upstream fixes for
CVE-2026-107494 and CVE-2026-124709. The runtime uses musl, so the two
glibc exceptions for the deployed image do not apply to this candidate.
[OpenSSL release notes](https://openssl-library.org/news/openssl-3.5-notes/index.html) ·
[Alpine libssl3 package](https://pkgs.alpinelinux.org/package/v3.23/main/x86_64/libssl3)

| Gate | Evidence |
| --- | --- |
| Signed packages | `libssl3 3.5.10-r0`, `libcrypto3 3.5.10-r0`, and BusyBox, busybox-binsh and ssl_client at `1.37.0-r31`. The BusyBox update closes CVE-2026-140044 in the retained package inventory. The final filesystem has no BusyBox executable, shell or ssl_client. |
| AMD64 image | `sha256:a655b8cf3f3fa67fe4a4d6d958d62718b9b13868146b76bbff06813cded74efe`. Two uncached offline assemblies produced the same runtime manifest. The index for the first assembly, including its attestation, is `sha256:c4fc4987e77a8e2499e9a1601ba7499067500cdbd39a0698da182542a6a4b989`. |
| Linkage and privilege | Node `24.22.3` running as UID `65532` loaded `libssl.so.3` and `libcrypto.so.3` and reported OpenSSL `3.5.10`. Shared `libzstd.so.1.6.0` passed a round trip. |
| Runtime scan | Trivy 0.76.2 with its 7 December database reported zero Critical, High, Medium, Low and Unknown vulnerabilities and zero secret findings in this candidate. Before updating the BusyBox packages it reported three High inventory entries for the same CVE. |
| Runtime tests | 17 HTTP checks passed on the patched image with isolated pgvector, including two-account authorization, session revocation, health and readiness. Migration repeatability passed. The 802 tests, Turbopack build and saved benchmark gates below are evidence from November using the same app bundle. |
| Hosted release | PASS. GitHub ran 233 Python tests, 569 TypeScript tests, the production build, SQL isolation checks, and negative controls before publishing the exact index and AMD64 digest to GHCR. Render deployment `dep-dcbgq77f3r2c73864ut0` marked that runtime digest Live on the existing Free service. All 28 production checks passed with synthetic accounts and a non-confidential PDF. The checks covered health, readiness, account consent, sign-in, upload/indexing, a streamed answer with a valid citation, cross-account isolation and cleanup. [GitHub release run](https://github.com/abhi0874/DocRAG/actions/runs/47901891919) · [Render deployment](https://dashboard.render.com/web/srv-dbrf4l0u01pc73b2dneg/deploys/dep-dcbgq77f3r2c73864ut0) |

The maintenance workflow on `main` now targets this exact running image and
matching application source. The existing weekly scan and failure reporting
remain active. The deadline reminder for the previous image was removed from
the schedule. Its image-specific approval is retained in the historical record.
[Updated monitoring run](https://github.com/abhi0874/DocRAG/actions/runs/47903892990)

Use the assembly commands below with the **current** checked-in APK lock,
`APKS` pointing to `~/security-audit-skill/DocRAG/qualification-openssl-20261208/apks/`,
and the same retained `app.tar`. The current local tag uses
`docrag-local-qualification:20261208-patched`. Use the recipe at `38eae4c`
with the November APK copies to reproduce the historical digest.

## Historical qualification · 27 November 2026

**Release gate failed.** The local candidate fixes the Node Zstandard finding. Its OpenSSL library still includes two upstream QUIC availability findings. The root Dockerfile and the active Render release use the earlier runtime. Promotion requires a new qualification of the replacement image.

## Candidate identity and reproduction

| Input or output | Verified value |
| --- | --- |
| Application revision | `390096dcbb30d999e060b32217c2e7e200657084` |
| pnpm lock SHA-256 | `0ae214e54bc65e9874ae42bebe9020064efc625d0ef4432266ddc9c8e7811adc` |
| Linux/musl Next standalone bundle SHA-256 | `8feb925f85e1c0c0db3ad1a2ff3e3b9d953fdc11adfaf1074dd3736617fec733` |
| AMD64 runtime manifest | `sha256:29d97012c62c0a19fa9c16a9b0830974b482c0f295d1acaf13b2b7163bc937e0` |
| Local index with BuildKit attestation | `sha256:4d02540462626a5f9dbed74a3ebd62d9a8abe431a959265499a61a7d182ffd8b` |

The Alpine 3.23 AMD64 base is pinned by manifest. The package lock names all 21 fetched APKs. The build checks their SHA-256 digests and uses Alpine's normal package-signature verification. It copies the runtime libraries, ICU data, CA roots, Node and the package inventory into a shell-free image running as UID/GID 65532. The full inventory is retained for conservative scanner attribution.

Two uncached, offline assemblies from the same reviewed bundle reproduced the runtime digest. The local SLSA provenance statement names that exact digest as its subject. This verifies local assembly and input integrity. An independently signed CI attestation and byte-identical regeneration of a fresh Next build remain unverified.

Set `APKS` to the directory of retained APKs and `PAYLOAD` to the directory containing the verified `app.tar`. The qualification files for this run are under `~/security-audit-skill/DocRAG/qualification-cccd6f5/` in `alpine/image/apks/`, `payload/` and `reports/`. Run from the repository root.

```sh
revision=390096dcbb30d999e060b32217c2e7e200657084
bundle=8feb925f85e1c0c0db3ad1a2ff3e3b9d953fdc11adfaf1074dd3736617fec733
docker buildx build --platform linux/amd64 --network none --no-cache \
  --build-context "apks=$APKS" --build-context "payload=$PAYLOAD" \
  --build-arg "APP_TAR_SHA256=$bundle" --build-arg "SOURCE_COMMIT=$revision" \
  --build-arg "SOURCE_DATE_EPOCH=$(git show -s --format=%ct "$revision")" \
  --provenance=mode=max --metadata-file qualification-metadata.json \
  --output type=image,name=docrag-local-qualification:20261127,push=false,rewrite-timestamp=true \
  docker/qualification
```

Missing APKs can be recovered by filename from Alpine's v3.23 main/x86_64 package repository and checked against the lock. Fail if even one digest differs. To generate a **new** bundle, use the pinned APK toolchain (`--target packages`), registry pnpm 11.25.0, a clean export of the app revision, and its frozen lockfile. Install native dependencies on Linux/AMD64 musl. The pnpm release tarball used in this run has SHA-256 `33dd0748f27e7916c4f1c8b6943461983e3453b06bbda6312a6280130b4881e5`. In qualification, dependency hydration used disabled lifecycle scripts and the build used the lockfile's native platform packages. Run `pnpm build` with approved font assets available. The verified isolated build used a loopback mirror of the public font responses and `CIRCLE_NODE_TOTAL=3` to constrain Next workers. After a successful build, create an empty `runtime-cache/` and archive `.next/standalone`, `.next/static`, `public` and `runtime-cache` using `tar -cf app.tar`. A fresh bundle receives its own checksum, provenance and qualification.

## Findings and acceptance

The production image scan returned 0 Critical, 3 High, 48 Medium, 18 Low and 2 Unknown. The previous Debian development image returned 0/2/35/17/2. The new Alpine image returned 0/0/0/0/0 and zero secret detections using the same November 27 Trivy database. Alpine and Debian use different advisory feeds. The two findings below count against release even with a zero Alpine scanner result.

- **PASS — Zstandard.** Debian fixed its OS library in `1.5.7+dfsg-1+deb13u1`. The stock Node 24.22.3 decoder source still matched the affected upstream 1.5.7 copy. Alpine's signed Node 24.22.3-r0 instead links the distro library. After a compression/decompression round trip, the candidate process mapped `/usr/lib/libzstd.so.1.6.0` with shared Zstd enabled. The compile-time version string still reads 1.5.7. The embedded Acorn, Amaro and Undici versions returned no npm or OSV matches in the checked snapshots. Native bundled components have uneven advisory coverage. [Debian tracker](https://security-tracker.debian.org/tracker/CVE-2026-124851) · [Node security release](https://nodejs.org/en/blog/vulnerability/november-2026-security-releases) · [Node upstream update](https://github.com/nodejs/node/pull/67775) · [Alpine Node dependencies](https://pkgs.alpinelinux.org/package/v3.23/main/x86_64/nodejs) · [Alpine Zstandard](https://pkgs.alpinelinux.org/package/v3.23/main/x86_64/zstd-libs)
- **FAIL — OpenSSL.** `libssl3 3.5.9-r1` is in scope for CVE-2026-107494 (QUIC peer can grow the sending queue) and CVE-2026-124709 (server can retain rejected streams). Both affect availability. The Debian image scanner rated both High. OpenSSL rates both Low. Source review found an HTTP listener behind Render TLS and no application QUIC listener or client. The runtime reports no ngtcp2 or nghttp3 version. Indirect and future use remain relevant. The reviewed Alpine package recipe omits both fixes, and Debian postpones the Trixie update. Upstream fixes are public with 3.5.10 scheduled for 1 December. Verify availability and package contents, update the package lock, then rebuild, rescan and retest the resulting digest. No exception was issued or transferred. [OpenSSL 17 November](https://openssl-library.org/news/secadv/20261117.txt) · [OpenSSL 24 November](https://openssl-library.org/news/secadv/20261124.txt) · [Debian QUIC peer](https://security-tracker.debian.org/tracker/CVE-2026-107494) · [Debian QUIC server](https://security-tracker.debian.org/tracker/CVE-2026-124709)
- **PASS — npm development tools.** Parent-specific overrides resolve esbuild 0.18.20 to 0.25.12 and update the ESLint TypeScript tooling to 8.74.0, which resolves minimatch 11.0.9. npm bulk advisory results went from two Moderate matches over 687 versions to zero over 665. Drizzle generated a migration in scratch. ESLint, TypeScript, Ruff checks and formatting passed.
- **PASS — app, isolation and saved gates.** 233 Python tests and 569 TypeScript tests passed. Both the pinned GNU toolchain and the candidate musl toolchain passed the TypeScript suite with 57.92% line coverage. AMD64 Turbopack built successfully after capping workers following one memory-limited GNU build failure. Migration repeatability, 10 retrieval/isolation assertions and 17 HTTP checks passed. The final image passed its HTTP checks, native temporary-file and Zstandard checks and a one-page PDF extraction. The saved evaluation reported zero drop in recall@5 and faithfulness. Python tests exercised the negative controls. No fresh model generation was used.
- **PASS — historical evidence restoration.** Restored 150/150 historical files from the independently fetched GitHub archive of `47343d86a0dc00b14a57fa0553d5eb67bf30dabb`. Every restored SHA-256 matched the corresponding local audit-baseline blob. This receipt covers the published historical files. Future ignored archives still need a separately retained copy under the benchmark storage policy.
- **PASS within retention — production log review.** The owner selected the Render workspace. Its dashboard showed Hobby, one member and no default log-stream destination. Custom service destinations require a higher plan. A private query requested 29 days and exhausted both pages of available application logs. It returned 199 distinct entries dated 20–27 November, including three structured error-level entries. The review found no raw SDK provider-error payload, prompt/document field or credential signature. No sensitive content or raw logs were retained in this report. Expired entries, previous membership and historical reader activity remain unknown. The live release predates the local raw-error-logging fix. [Render retention](https://render.com/docs/logging) · [Log streaming](https://render.com/docs/log-streams) · [Workspace roles](https://render.com/docs/team-members)
- **BLOCKED — hosted release.** The Render Free image service still reports the production digest ending in `2c7175e`, with automatic deployment off. The candidate preserves its AMD64/port/health contract. The PostgreSQL checks ran against isolated pgvector, with Neon TLS and isolation constraints preserved in source. Hosted Neon and live Gemini were outside this local qualification. GitHub CI still pins Node 24.22.1 and the one-time publisher still verifies the old release digest. Vercel excludes this branch. Any future publication needs a separately reviewed CI/runtime alignment, hosted verification and authorization.
