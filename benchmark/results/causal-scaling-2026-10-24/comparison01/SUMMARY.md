# Separate-pass reproducibility

Both complete passes use the same source map and build. All 24 identities, including full graph fingerprints, match; all 48 policy processes have complementary launch positions (indices sum to 47), and every AB/BA pair reverses. Each pass retains its own warmups, measurements, ratios and fits. The inter-pass gap was not guarded.

| Quantity | Lower in pass01 | Lower in pass02 | Lower in both | Same direction |
|---|---:|---:|---:|---:|
| instructions_per_N | 24/24 | 24/24 | 24/24 | 24/24 |
| cycles_per_instruction | 0/24 | 0/24 | 0/24 | 24/24 |
| cycles_per_N | 23/24 | 24/24 | 23/24 | 23/24 |
| cpu_ns_per_N | 23/24 | 24/24 | 23/24 | 23/24 |
| wall_ns_per_N | 23/24 | 23/24 | 22/24 | 22/24 |

All six largest inputs improve in cycles, CPU and wall under both launch orders. Their separate ratios are:

| Family | Seed | C/N pass01 | C/N pass02 | CPU/N pass01 | CPU/N pass02 | Wall/N pass01 | Wall/N pass02 |
|---|---|---:|---:|---:|---:|---:|---:|
| Hierarchy | G1 | 0.956196 | 0.978888 | 0.963274 | 0.975920 | 0.962729 | 0.976122 |
| Hierarchy | G2 | 0.957990 | 0.971512 | 0.959833 | 0.971505 | 0.960073 | 0.971691 |
| Shuffled | G1 | 0.956804 | 0.969485 | 0.956363 | 0.965030 | 0.956437 | 0.965327 |
| Shuffled | G2 | 0.967163 | 0.972466 | 0.964442 | 0.959380 | 0.964760 | 0.959533 |
| Random | G1 | 0.986926 | 0.963986 | 0.981399 | 0.963912 | 0.981555 | 0.963837 |
| Random | G2 | 0.956822 | 0.961846 | 0.955337 | 0.957816 | 0.955563 | 0.957779 |

The few sign changes are confined to 1K: random G1 changes from a cycles/CPU/wall loss in pass01 to a gain in pass02; shuffled G1 changes from a wall gain to a 0.6454% wall loss. The largest-case cycle benefit remains positive but varies in magnitude, e.g. hierarchy G1 ratio 0.956196→0.978888 and random G1 0.986926→0.963986. Complementary order makes an explanation based only on always launching one policy first less plausible; it does not isolate policy effects from period drift, allocation state, thermal/frequency behavior or host interference.

The instruction reduction repeats across every input (about 8.6–10.8% in each pass). CPI is higher under fusion throughout, so it offsets part of that instruction reduction. All descriptive I fits select N, and all cycles/CPU/wall fits N lg N, in each pass, policy and span. More directly, reference 16K→1M I/N stays within approximately −1.25% to +2.16% across the separate results, while CPI growth remains approximately +43.27% to +56.83%. That is evidence for rising execution cost per instruction over these sizes; it is not direct evidence of a particular cache or TLB level.

Do not turn the 96 timed calls per pass into 96 independent samples. Two calls share each child process; there are only two separately ordered campaigns and six family/seed curves. No confidence interval or p-value is provided. The stable reference hierarchy G2/16K instruction-repeat anomaly remains about 4% in both passes; total-task instruction counters include kernel activity, so the cause is unresolved.

Exact matched comparisons: [paired effects](paired_effect_reproducibility.csv), [same-policy changes](same_policy_reproducibility.csv), [hashes and counts](comparison.json). Separate summaries: [pass01](../analysis01/SUMMARY.md), [pass02](../analysis02/SUMMARY.md).
