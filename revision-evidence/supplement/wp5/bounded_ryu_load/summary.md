# WP5 Matched hping3/Ryu Three-Phase Comparison

This run targets only a loopback-published Docker port at a controlled low SYN rate. It does not use `--flood` and does not contact an external target.

- Repeats: `10`
- Rate/count/duration per load phase: `20` pps / `400` packets / `20` seconds
- hping3 command: `/usr/sbin/hping3 -S -p 16653 -c 400 -i u50000 127.0.0.1`

## Matched repeat results

| Repeat | CPU mean delta | OF p95 delta (ms) | REST p95 delta (ms) | Recovery (s) | hping exit |
|---:|---:|---:|---:|---:|---:|
| 1 | 2.576 | -0.732 | -0.007 | 4.009 | 0 |
| 2 | 2.087 | -0.103 | 0.034 | 2.006 | 0 |
| 3 | -1.392 | -0.217 | 0.487 | 2.001 | 0 |
| 4 | -2.894 | 17.295 | 1.225 | 2.005 | 0 |
| 5 | 1.267 | -0.059 | 0.046 | 2.005 | 0 |
| 6 | 2.776 | -0.183 | -0.933 | 2.013 | 0 |
| 7 | -0.013 | -0.144 | -0.411 | 8.017 | 0 |
| 8 | -3.325 | 0.131 | -0.447 | 1.996 | 0 |
| 9 | -0.214 | 0.007 | -0.938 | 2.004 | 0 |
| 10 | 2.657 | -20.041 | -0.169 | 4.008 | 0 |

Recovery is the first configured consecutive recovery-sample window with OpenFlow Echo and REST health, latency within baseline-derived ceilings, and Ryu CPU within its baseline-derived ceiling.
