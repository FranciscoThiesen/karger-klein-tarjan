# A linear function that wins an N log N fit

**Hypothetical mathematics, not another KKT measurement.** Consider

\[
T(N)=N\left[a+b\frac{N}{N+K}\right],\qquad a,b,K>0.
\]

Because \(aN<T(N)<(a+b)N\), this function is **Θ(N)**. Its cost per item
increases smoothly but stays bounded. No logarithmic factor is hidden in that
bound.

Use one disclosed illustrative parameter set: **a=b=1, K=4,325,376**, with
**N=33n**, and n ranging from 1,024 to 1,048,576. Times have arbitrary units.
These parameters were chosen once, without fitting measured timings.

| n | N | T(N)/N |
|---:|---:|---:|
| 1,024 | 33,792 | 1.007752 |
| 2,048 | 67,584 | 1.015385 |
| 4,096 | 135,168 | 1.030303 |
| 8,192 | 270,336 | 1.058824 |
| 16,384 | 540,672 | 1.111111 |
| 32,768 | 1,081,344 | 1.200000 |
| 65,536 | 2,162,688 | 1.333333 |
| 131,072 | 4,325,376 | 1.500000 |
| 262,144 | 8,650,752 | 1.666667 |
| 524,288 | 17,301,504 | 1.800000 |
| 1,048,576 | 34,603,008 | 1.888889 |

For each of Google Benchmark's six candidate shapes g(N), fit **T≈c·g(N)**,
with zero intercept and \(c=\sum Tg/\sum g^2\). Normalize the RMS residual
by the mean time, as in the measured campaign's library objective:

| Shape | Normalized RMS |
|---|---:|
| 1 | 173.751529% |
| log₂ N | 161.189103% |
| N | 8.238189% |
| **N log₂ N** | **3.055684%** |
| N² | 50.280655% |
| N³ | 73.944931% |

**N log N wins this finite menu despite the exact linear asymptotic bound.**
The objective minimizes absolute squared time errors, so larger times exert
more influence. The selected shape approximates an increasing cost per item
over this window; it does not prove that cost grows without bound.

Adjacent doubling slopes, \(\alpha=\log_2[T(2N)/T(N)]\), exceed one here,
peaking around 1.170. They eventually approach one because T(N)/N approaches
two. A bounded transition between two constant costs can therefore resemble
a logarithmic penalty without an additional logarithmic loop. A working-set
transition is one conceivable mechanism for such a shape, **not a diagnosis
of the actual KKT results**.

The [stdlib script](../../benchmark/packed_minimum/finite_fit_example.py)
reproduces this example. The [complete output](finite-fit-example.json)
retains all eleven exact rational times, slopes, six coefficients and
residuals. This reproduces the fitting arithmetic; it does not invoke Google
Benchmark. Run it from the repository root with
`python3 benchmark/packed_minimum/finite_fit_example.py`.

Our measured 24 curves still select N log N. This example neither relabels
them nor changes the sizes, clocks, model menu or benchmarks. It explains why
source analysis, counted work and further optimization remain necessary to
understand that label.
