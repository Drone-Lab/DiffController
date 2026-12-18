# WP3 Five-Dimensional State-Space Summary

This report is recomputed from completed run artifacts. It describes diversity proxies; it is not code/branch coverage and does not classify differential signals as vulnerabilities.

## Definitions

1. **Message types:** union of source and generated OpenFlow message types in each executed strategy.
2. **Field intervals:** distinct `field-path::bin` combinations for non-negative integer or `0x` literals. Fixed bins are `zero`, `u8_nonzero` (1..255), `u16` (256..65,535), `u32` (65,536..2^32-1), `u64` (2^32..2^64-1), and `gt_u64`.
3. **Action sequences:** ordered action labels with repetitions preserved; for example, `BUILD|MOD|MOD` differs from `BUILD|MOD`.
4. **Decoder vectors:** SHA-256 fingerprints of canonical four-controller normalized outcomes (status, exception family, failure location/type, and decoded message type). This dimension is `not_applicable`, not zero, for the disabled arm.
5. **Controller-state delta signatures:** sorted controller/resource/delta-status tuples for cases with an observed non-empty delta. Cases without controller blocks are not treated as zero-delta observations.

## Aggregate Evidence

| Arm | Runs | Cases | Msg types | Field bins | Action seqs | Decoder vectors | State-delta sigs |
|---|---:|---:|---:|---:|---:|---:|---:|
| `full` | 30 | 1800 | 60 | 1038 | 12 | 4927 | 171 |
| `nodecoder` | 30 | 1800 | 60 | 1034 | 10 | N/A | 158 |

## Paired Run Evidence

Decoder-vector counts are shown only for full runs because the paired control deliberately disables Decoder Guider.

| Seed | Full/nodecoder msg | Full/nodecoder bins | Full/nodecoder seq | Full Decoder | Full/nodecoder state sig |
|---:|---:|---:|---:|---:|---:|
| 9401 | 44/43 | 301/286 | 4/4 | 236 | 19/16 |
| 9402 | 42/39 | 259/257 | 4/4 | 201 | 16/18 |
| 9403 | 47/45 | 281/279 | 4/4 | 202 | 16/14 |
| 9404 | 48/48 | 320/289 | 5/4 | 209 | 21/18 |
| 9405 | 42/39 | 261/249 | 4/4 | 286 | 20/17 |
| 9406 | 46/45 | 240/221 | 5/5 | 202 | 20/18 |
| 9407 | 44/43 | 324/266 | 7/6 | 193 | 13/8 |
| 9408 | 43/43 | 310/310 | 3/3 | 177 | 9/9 |
| 9409 | 42/42 | 210/210 | 4/4 | 150 | 9/10 |
| 9410 | 44/43 | 277/289 | 4/4 | 238 | 12/12 |
| 9411 | 42/42 | 219/204 | 5/5 | 212 | 15/10 |
| 9412 | 45/45 | 338/323 | 4/4 | 174 | 10/11 |
| 9413 | 47/48 | 241/230 | 5/5 | 197 | 12/11 |
| 9414 | 42/42 | 284/299 | 5/4 | 246 | 8/8 |
| 9415 | 49/49 | 344/317 | 6/6 | 238 | 11/11 |
| 9417 | 43/43 | 232/232 | 4/4 | 188 | 13/10 |
| 9418 | 44/44 | 193/193 | 6/6 | 163 | 10/7 |
| 9419 | 45/45 | 287/287 | 4/4 | 200 | 10/7 |
| 9420 | 46/46 | 279/279 | 3/3 | 238 | 11/7 |
| 9421 | 42/42 | 324/324 | 5/5 | 215 | 8/7 |
| 9422 | 45/43 | 334/379 | 6/6 | 182 | 13/12 |
| 9425 | 41/41 | 190/190 | 5/5 | 178 | 9/9 |
| 9426 | 40/40 | 201/201 | 5/5 | 273 | 11/11 |
| 9429 | 45/43 | 319/304 | 6/6 | 230 | 14/12 |
| 9430 | 50/45 | 321/258 | 6/5 | 153 | 12/10 |
| 9431 | 42/39 | 288/281 | 4/4 | 194 | 8/10 |
| 9432 | 43/44 | 263/236 | 4/4 | 186 | 13/7 |
| 9433 | 50/47 | 309/268 | 4/4 | 178 | 14/9 |
| 9434 | 46/41 | 263/233 | 7/6 | 203 | 11/10 |
| 9435 | 44/41 | 314/278 | 4/4 | 243 | 11/12 |

## Per-Run Provenance

| Run | Seed | Cases | Msg | Field bins | Seq | Decoder | State sig |
|---|---:|---:|---:|---:|---:|---:|---:|
| `wp3-formal-full-seed-9401-r2` | 9401 | 60 | 44 | 301 | 4 | 236 | 19 |
| `wp3-formal-nodecoder-seed-9401-r1` | 9401 | 60 | 43 | 286 | 4 | N/A | 16 |
| `wp3-formal-full-seed-9402-r1` | 9402 | 60 | 42 | 259 | 4 | 201 | 16 |
| `wp3-formal-nodecoder-seed-9402-r1` | 9402 | 60 | 39 | 257 | 4 | N/A | 18 |
| `wp3-formal-full-seed-9403-r1` | 9403 | 60 | 47 | 281 | 4 | 202 | 16 |
| `wp3-formal-nodecoder-seed-9403-r1` | 9403 | 60 | 45 | 279 | 4 | N/A | 14 |
| `wp3-formal-full-seed-9404-r1` | 9404 | 60 | 48 | 320 | 5 | 209 | 21 |
| `wp3-formal-nodecoder-seed-9404-r1` | 9404 | 60 | 48 | 289 | 4 | N/A | 18 |
| `wp3-formal-full-seed-9405-r1` | 9405 | 60 | 42 | 261 | 4 | 286 | 20 |
| `wp3-formal-nodecoder-seed-9405-r1` | 9405 | 60 | 39 | 249 | 4 | N/A | 17 |
| `wp3-formal-full-seed-9406-r1` | 9406 | 60 | 46 | 240 | 5 | 202 | 20 |
| `wp3-formal-nodecoder-seed-9406-r1` | 9406 | 60 | 45 | 221 | 5 | N/A | 18 |
| `wp3-formal-full-seed-9407-r1` | 9407 | 60 | 44 | 324 | 7 | 193 | 13 |
| `wp3-formal-nodecoder-seed-9407-r1` | 9407 | 60 | 43 | 266 | 6 | N/A | 8 |
| `wp3-formal-full-seed-9408-r1` | 9408 | 60 | 43 | 310 | 3 | 177 | 9 |
| `wp3-formal-nodecoder-seed-9408-r1` | 9408 | 60 | 43 | 310 | 3 | N/A | 9 |
| `wp3-formal-full-seed-9409-r1` | 9409 | 60 | 42 | 210 | 4 | 150 | 9 |
| `wp3-formal-nodecoder-seed-9409-r1` | 9409 | 60 | 42 | 210 | 4 | N/A | 10 |
| `wp3-formal-full-seed-9410-r1` | 9410 | 60 | 44 | 277 | 4 | 238 | 12 |
| `wp3-formal-nodecoder-seed-9410-r1` | 9410 | 60 | 43 | 289 | 4 | N/A | 12 |
| `wp3-formal-full-seed-9411-r1` | 9411 | 60 | 42 | 219 | 5 | 212 | 15 |
| `wp3-formal-nodecoder-seed-9411-r1` | 9411 | 60 | 42 | 204 | 5 | N/A | 10 |
| `wp3-formal-full-seed-9412-r1` | 9412 | 60 | 45 | 338 | 4 | 174 | 10 |
| `wp3-formal-nodecoder-seed-9412-r1` | 9412 | 60 | 45 | 323 | 4 | N/A | 11 |
| `wp3-formal-full-seed-9413-r1` | 9413 | 60 | 47 | 241 | 5 | 197 | 12 |
| `wp3-formal-nodecoder-seed-9413-r1` | 9413 | 60 | 48 | 230 | 5 | N/A | 11 |
| `wp3-formal-full-seed-9414-r1` | 9414 | 60 | 42 | 284 | 5 | 246 | 8 |
| `wp3-formal-nodecoder-seed-9414-r1` | 9414 | 60 | 42 | 299 | 4 | N/A | 8 |
| `wp3-formal-full-seed-9415-r1` | 9415 | 60 | 49 | 344 | 6 | 238 | 11 |
| `wp3-formal-nodecoder-seed-9415-r1` | 9415 | 60 | 49 | 317 | 6 | N/A | 11 |
| `wp3-formal-full-seed-9417-r1` | 9417 | 60 | 43 | 232 | 4 | 188 | 13 |
| `wp3-formal-nodecoder-seed-9417-r1` | 9417 | 60 | 43 | 232 | 4 | N/A | 10 |
| `wp3-formal-full-seed-9418-r1` | 9418 | 60 | 44 | 193 | 6 | 163 | 10 |
| `wp3-formal-nodecoder-seed-9418-r1` | 9418 | 60 | 44 | 193 | 6 | N/A | 7 |
| `wp3-formal-full-seed-9419-r1` | 9419 | 60 | 45 | 287 | 4 | 200 | 10 |
| `wp3-formal-nodecoder-seed-9419-r1` | 9419 | 60 | 45 | 287 | 4 | N/A | 7 |
| `wp3-formal-full-seed-9420-r1` | 9420 | 60 | 46 | 279 | 3 | 238 | 11 |
| `wp3-formal-nodecoder-seed-9420-r1` | 9420 | 60 | 46 | 279 | 3 | N/A | 7 |
| `wp3-formal-full-seed-9421-r1` | 9421 | 60 | 42 | 324 | 5 | 215 | 8 |
| `wp3-formal-nodecoder-seed-9421-r1` | 9421 | 60 | 42 | 324 | 5 | N/A | 7 |
| `wp3-formal-full-seed-9422-r2` | 9422 | 60 | 45 | 334 | 6 | 182 | 13 |
| `wp3-formal-nodecoder-seed-9422-r2` | 9422 | 60 | 43 | 379 | 6 | N/A | 12 |
| `wp3-formal-full-seed-9425-r1` | 9425 | 60 | 41 | 190 | 5 | 178 | 9 |
| `wp3-formal-nodecoder-seed-9425-r1` | 9425 | 60 | 41 | 190 | 5 | N/A | 9 |
| `wp3-formal-full-seed-9426-r1` | 9426 | 60 | 40 | 201 | 5 | 273 | 11 |
| `wp3-formal-nodecoder-seed-9426-r1` | 9426 | 60 | 40 | 201 | 5 | N/A | 11 |
| `wp3-formal-full-seed-9429-r1` | 9429 | 60 | 45 | 319 | 6 | 230 | 14 |
| `wp3-formal-nodecoder-seed-9429-r1` | 9429 | 60 | 43 | 304 | 6 | N/A | 12 |
| `wp3-formal-full-seed-9430-r1` | 9430 | 60 | 50 | 321 | 6 | 153 | 12 |
| `wp3-formal-nodecoder-seed-9430-r1` | 9430 | 60 | 45 | 258 | 5 | N/A | 10 |
| `wp3-formal-full-seed-9431-r2` | 9431 | 60 | 42 | 288 | 4 | 194 | 8 |
| `wp3-formal-nodecoder-seed-9431-r2` | 9431 | 60 | 39 | 281 | 4 | N/A | 10 |
| `wp3-formal-full-seed-9432-r1` | 9432 | 60 | 43 | 263 | 4 | 186 | 13 |
| `wp3-formal-nodecoder-seed-9432-r1` | 9432 | 60 | 44 | 236 | 4 | N/A | 7 |
| `wp3-formal-full-seed-9433-r1` | 9433 | 60 | 50 | 309 | 4 | 178 | 14 |
| `wp3-formal-nodecoder-seed-9433-r1` | 9433 | 60 | 47 | 268 | 4 | N/A | 9 |
| `wp3-formal-full-seed-9434-r1` | 9434 | 60 | 46 | 263 | 7 | 203 | 11 |
| `wp3-formal-nodecoder-seed-9434-r1` | 9434 | 60 | 41 | 233 | 6 | N/A | 10 |
| `wp3-formal-full-seed-9435-r1` | 9435 | 60 | 44 | 314 | 4 | 243 | 11 |
| `wp3-formal-nodecoder-seed-9435-r1` | 9435 | 60 | 41 | 278 | 4 | N/A | 12 |
