# Controller Source Audit - 2026-07-15

All checks below were performed from the revision host on 2026-07-15. The
machine architecture was `linux/amd64`.

## Verified sources

- Ryu 4.34: PyPI returned exactly one release file, `ryu-4.34.tar.gz`, with
  SHA-256 `a31041eb...9ce93e`. Upstream Git tag `v4.34` resolves to commit
  `c776e4cb68600b2ee0a4f38364f4a355502777f1`.
- Floodlight 1.2: GitHub release tag `v1.2` resolves to commit
  `27be59b9730062b9f0a7ddbd8cc411755c306cae`. A full stream of the
  commit archive hashed to `3629cad3...33097f`.
- ONOS 2.5.0: annotated tag object `3a89b29b...6da3df` resolves to commit
  `51996034853e96aea9be1829aeeb44c288225af8`. Docker Hub and the v2
  registry both report manifest digest
  `sha256:45b2562383009451fdb6a256f7c4dcfbea760652bf422a380313b233dd0e9fcd`
  for the official `onosproject/onos:2.5.0` image.
- OpenDaylight 0.6.2-Carbon: Maven Central serves the 433,234,279-byte
  `distribution-karaf` ZIP. Its published SHA-1 is
  `c132e93a84e2ccdf0ae9bf27ab86f5763e58dd0e`; a full independent stream
  hashed to SHA-256 `7f4f5e92...a8ca7`. Carbon SR2 tag object
  `7b99a423...31d7` resolves to commit
  `ffd1930e913586f3b744a2e43fb47732059a358b`.

Run `./verify_sources.sh full` to repeat the archive hash checks. The ODL
check downloads 433 MB without retaining the archive.

## Failed or non-authoritative paths

- `https://nexus.opendaylight.org/content/repositories/...` and the newer
  `/repository/...` form both failed with `OpenSSL SSL_connect:
  SSL_ERROR_SYSCALL` from this host. The same official release artifact is
  available from Maven Central, so the Dockerfile uses Maven Central and
  records both the upstream SHA-1 and an independently computed SHA-256.
- GitHub has no Release object for ONOS tag `2.5.0` (API returned HTTP 404).
  The annotated source tag and the official Docker Hub image are available,
  so no guessed tarball URL is used.
- The Floodlight GitHub Release has no binary asset. The image therefore
  builds the hash-verified source archive with Ant.

## Resolved custom-route dependency

The repository consumes these endpoints:

```text
/wm/statics/FloodlightSwitches/json
/wm/statics/memorycontrollerlinks/json
```

A repository-wide search finds no Floodlight module or JAR that registers
them. The adapter was therefore migrated to the upstream v1.2 switch, port,
link, and host routes documented in `floodlight-v1.2-rest-adapter.md`.
Regression fixtures and the live two-switch/four-host smoke in
`revision/runs/smoke/floodlight-adapter-topology-20260715T145735Z/` passed, so
the absent custom provider is no longer a controller-stack blocker.

The broader result-experiment gate remains blocked for different reasons. Flow
and group conversion now pass live/fixture validation, but the live meter API
returns a guarded capability error and the legacy static-entry route returns
HTTP 404. See
`revision/runs/smoke/floodlight-adapter-compatibility-20260715T150215Z/`.

## Build and startup observations

- The first build attempt on 2026-07-15 failed before Dockerfile execution:
  Docker daemon had no proxy environment and the registry connection was
  refused. After the daemon received the host proxy and was restarted, all
  digest-pinned base-image metadata and layers resolved successfully.
- The first Ryu runtime exited with `ImportError: cannot import name
  'ALREADY_HANDLED' from 'eventlet.wsgi'`. Ryu 4.34 imports that symbol.
  Inspection of the exact wheels confirmed eventlet 0.33.3 lacks it and
  eventlet 0.30.2 contains it. The accepted lock therefore uses eventlet
  0.30.2, dnspython 1.16.0, and greenlet 1.1.3.post0. This is a historical
  compatibility pin for an isolated experiment image, not a production
  dependency recommendation.
- OpenDaylight's release ZIP was extracted with `jar`, which did not preserve
  executable bits on Karaf's Unix scripts. The accepted image restores those
  bits explicitly. Its first feature install then exposed a second issue:
  `odl-l2switch-switch-all` does not exist in Carbon. The verified aggregate
  feature is `odl-l2switch-all`; after that correction, all requested features,
  RESTCONF, OpenFlow, and the standard topology smoke passed.
