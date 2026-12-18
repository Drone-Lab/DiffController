# Controller Runtime Validation - 2026-07-15

The accepted Compose stack passed `check_stack.sh wait` with all four services
healthy. REST and OpenFlow checks passed on the localhost-published ports, and
Docker inspection confirmed `Privileged=false` plus `CapDrop=[ALL]` for every
service.

## Accepted images

| Controller | Accepted image ID | Standard topology smoke |
| --- | --- | --- |
| Ryu 4.34 | `sha256:515a29e9f910e0c5c3eee32e659c0cab08fbb74f4df33ca7601bd85b6da3e43d` | `revision/runs/smoke/ryu-controller-topology-20260715T134221Z/` |
| Floodlight 1.2 | `sha256:0632dce48e444fda9b4c4ead4e1e8ec4669e48792e167ca433b5ee606174c67e` | `revision/runs/smoke/floodlight-controller-topology-20260715T141706Z/` |
| ONOS 2.5.0 | `sha256:aa705ff67cc68c81a8c25e63bd4fd60ae3bb50696f3dc45b682423ba01addfc4` | `revision/runs/smoke/onos-controller-topology-20260715T145847Z/` |
| OpenDaylight 0.6.2-Carbon | `sha256:d2d0f8724acc60f007ae9b4a61c37d5d0c4204138e31b773ab2d41649e26a745` | `revision/runs/smoke/opendaylight-controller-topology-20260715T151612Z/` |

Every topology smoke used the canonical two-switch/four-host Mininet topology,
connected to the controller's OpenFlow 1.3 port, completed all 12 directed host
pings with 0% loss, and returned HTTP 200 from the controller-specific REST
queries. All checksums in those four evidence directories passed verification.

The Floodlight standard v1.2 adapter route smoke is stored in
`revision/runs/smoke/floodlight-adapter-topology-20260715T145735Z/`. Switch,
port, link, and active IPv4 host normalization passed. The complete result
experiment remains gated by meter capability handling and the unavailable
legacy static flow/group API in
`revision/runs/smoke/floodlight-adapter-compatibility-20260715T150215Z/`.

## OpenDaylight corrections

The first ODL container exited because `jar xf` did not preserve executable
bits on Karaf's Unix scripts. The Dockerfile now restores those bits. The next
failure identified `odl-l2switch-switch-all` as nonexistent in Carbon; the
release feature XML names the aggregate feature `odl-l2switch-all`.

The accepted runtime reports these requested features installed:

- `odl-restconf` 1.5.2-Carbon
- `odl-l2switch-all` 0.5.2-Carbon
- `odl-openflowplugin-flow-services-ui` 0.4.2-Carbon
- `odl-mdsal-apidocs` 1.5.2-Carbon
- `odl-dluxapps-applications` 0.5.2-Carbon

The ODL topology smoke observed two OpenFlow inventory nodes, six topology
nodes, ten topology links, HTTP 200 for inventory and topology RESTCONF, and
0% ping loss.

## Inventory files

| File | Records | SHA-256 |
| --- | ---: | --- |
| `images-2026-07-15.tsv` | 4 images plus header | `d2f4eaa14a3d12779b1106a837ffd768f8a43bce1ad557ef4013ec78449976c3` |
| `ryu-pip-freeze-2026-07-15.txt` | 29 | `c8985cc9928aca2d711eb277203b1eb058f8b43946945868be8a5400cd6f45ca` |
| `floodlight-dpkg-query-2026-07-15.txt` | 143 | `0c066ca7722b3a28066b2fe69572c3948798955a17ab81b86df702d027c82d25` |
| `onos-dpkg-query-2026-07-15.txt` | 162 | `827eb534017b0f4789f91c7bbd7f68b54f15132d6fe6ed06b87fc557a2beb346` |
| `opendaylight-dpkg-query-2026-07-15.txt` | 143 | `0c066ca7722b3a28066b2fe69572c3948798955a17ab81b86df702d027c82d25` |
