# Independent production source review — PASS

Scope: the held before/after `kkt.cpp`, `experimental_multigraph_contraction.hpp` and exact two-file patch only. No focused-oracle, compiled-code, execution or performance pass is implied. No project imports, tests, compiler/native work or active-capture reads were performed.

The preserved before files equal the current selected031 production files. Removing only the new unconditional helper/result type and the new caller guard/opt-in branch reconstructs each before file byte-for-byte. The combined unified diff exactly matches the supplied patch. The public compacting helper, original retained helpers, macro-off caller and verifier are unchanged.

The first minimum, ascending selected-ID sequence and successor/component numbering are the original operations. Original physical positions are valid second packed tie indices because the first quotient is a stable subsequence: strictly increasing rank substitution preserves every argmin and mutual-edge equality test, including ties and signed cost extremes. Low32 is consistently interpreted as an original edge position. Original `m<=INT_MAX` keeps it distinct from the sentinel.

The virtual minimum skips first-internal edges before activity counting; its endpoints differ, so each previously sentinel component is counted once. Second selection and component-start loops visit active raw first components in the same order as the old ascending compact IDs. Both second successor endpoints are mapped through the stable first map. Inactive first components never become second singleton components. Markers cannot collide with the unassigned sentinel under the existing int-size domain.

The first two terminal returns carry edges1, empty edges2 and `second_started=false`. The caller appends edges1 and returns without root-after-two writes. A started second round carries its separate edges2, which the caller appends before root-after-two writes and the second terminal check. Final degree scanning rejects first-internal edges before touching unassigned second entries. Composition assigns inactive final components -1; no original edge can join such a component to a different final component, so final emission skips equal endpoints before the range assertions. Remaining records have the exact normalized endpoint IDs, stable original order, costs, external IDs and max_edge_id of the old second quotient. Public input remains const.

Independent static accounting derivation agrees with all four proposed candidate-minus-old rows. Let `a` count first incident vertices, including loop-only vertices. Original first-round nonterminal vertex visits are `3n+C1+2a`; original second-round visits are `4k1` or `5k1+C2`. Candidate visits are `2n+2a`, plus `2C1+2k1` when the second round starts, plus `C2+n` only after its nonterminal component branch. These yield the documented vertex deltas. Actual edge scans are m,2m,2m,4m for the four branches; initialized slots are respectively2n,2n+C1,2n+2C1,2n+2C1+2C2. Final Edge construction removes exactly x1 first-quotient records when the second round starts. Thus the four delta rows are:

| Branch | edge visits | vertex visits | initialized slots | Edge materializations |
| --- | ---: | ---: | ---: | ---: |
| C1<=1 | 0 | 0 | 0 | 0 |
| C1>1,x1=0 | -m | -n-C1 | -C1 | 0 |
| x1>0,C2<=1 | -m-x1 | C1-2k1-n | -2k1 | -x1 |
| x1>0,C2>1 | m-3x1 | C1-3k1 | -2k1 | -x1 |

The six logical contraction input/output/call fields and arc-walk count retain their old values; together with unchanged downstream work this supports the stated61 exact fields, not all65 equality. One physical outer contraction phase replaces two when the second round starts. The virtual-minimum phase runs whenever C1>1, including x1=0, so its phase entry can increase even when no logical second round starts. The two phase scopes are intentional exceptions; no all20 equality claim is warranted.

No production blocker found. Focused coverage still must independently check all terminal geometries, ties/helper-only loops, sparse crossing, separate ordered ID vectors and complete quotient metadata. Full-solver expected-linear claims retain loop-free, distinct-weight, distinct-ID assumptions. The final integration gate must preserve independent full-solver IDs, RNG sequence and input immutability; source review alone does not establish those executed outcomes.
