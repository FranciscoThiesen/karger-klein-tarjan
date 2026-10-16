# Packed minimum: emitted-code review

The actual uninstrumented build01 object disassemblies confirm the intended
intervention: the packed minimum scan removes the dependent load of the
previously selected edge's weight. It retains conditional branches and doubles
the per-vertex minimum array width. This is emitted-code evidence, not a cache
profile or a performance result.

The reviewed artifacts are the existing
[`codegen01`](../results/packed-minimum-2026-10-16/codegen01/objects.json)
disassemblies. Their receipts record successful native `llvm-objdump` exits
and empty owned groups. The reviewer launched no disassembler or benchmark.

| Policy | KKT object SHA-256 | Disassembly SHA-256 |
|---|---|---|
| Reference | `0d6ea9fa18b20ec5e1710d7481a21b65241713ca0815084d21be734bc855ede4` | `0a3401572944b236614ed6f88f6b93a556b858922fdf185af7f7aa85969914f9` |
| Packed | `a82409060a963bfd64709b3ea9b1ef526b2174b4a9c988fff133898ad1cd134c` | `418a7836a35c33f1b1037d3213346a18e7e1defbfcfe60753f3fc0259e5a6629` |
| Old depth | `c7a682264e5b049734c6e26c9f4440d51859a8b90e8e5471ad3b41461517dd70` | `85bc88716364afcb000710edb8b628b710fca2fef297377fa3a75a83d35404f9` |

## Reference dependency chain

The false policy starts at object address `0x23ac`. For the first endpoint,
the scan loads the minimum index at `0x2474`, tests absence, forms an address
from that loaded index at `0x2484`, then loads the old cost at `0x2488`:

```asm
ldrsw x13, [x23, x12, lsl #2]  // minimum[vertex]
cmn   w13, #1                  // absent?
b.eq  ...
ldr   w14, [x11]               // current edge cost
add   x13, x19, x13, lsl #4    // edges + selected_index * sizeof(Edge)
ldr   w13, [x13, #8]           // selected edge cost
cmp   w14, w13
```

The second endpoint repeats the chain at `0x249c`, `0x24ac`, and `0x24b0`.
The old cost load cannot form its address until the minimum-index load has
completed. The outer edge traversal itself advances sequentially by 16 bytes.

## Packed comparison

The true policy starts at `0x2220`. At `0x22d8–0x22e0` it loads the current
weight once, biases its sign bit and combines it with the input position.
It then loads one 64-bit endpoint state word and compares directly:

```asm
ldr   w11, [x10, #4]           // current edge cost
eor   w11, w11, #0x80000000
orr   x11, x9, x11, lsl #32    // ordered cost + input position
ldursw x12, [x10, #-4]         // first endpoint
ldr   x13, [x22, x12, lsl #3] // packed minimum[vertex]
cmp   x11, x13
b.hs  ...
str   x11, [x22, x12, lsl #3]
```

The second endpoint has the same direct state comparison. There is no
`edges[minimum_index].cost` load in this loop. Branches remain at `0x22f0`,
`0x2304` or `0x2318` according to the first endpoint's path; stores remain
conditional. The emitted minimum scan is scalar, not a SIMD reduction.

State allocation shifts n by two bits in the reference (`0x23e8`) and three
bits in packed (`0x2278`): 4n versus 8n bytes. State loads/stores likewise use
32-bit versus 64-bit widths and index scales two versus three. Later selected
edge emission and component construction still decode indices and access edge
endpoints; the intervention removes one specific dependency from the scan,
not every indirect access from contraction.

## Refactor control and interpretation

The original helper starts at `0x2220` in the old-depth object. Its minimum
scan (`0x22c0–0x2330`) has the same instruction sequence as the false template
scan (`0x244c–0x24bc`), shifted by `0x18c`. This is useful local evidence that
the false scan did not gain a new lookup. It does not establish identical
whole-object code, layout, linking, or runtime. The fresh old-depth control
remains necessary; its timing is pending at this review stage.

The packed change also removes explicit absent-index tests, changes comparison
and store widths, and adds key construction. A speedup cannot therefore be
attributed exclusively to one removed load or to measured cache misses. Phase
and end-to-end timing must determine whether this complete representation
change reduces the observed growth in time per edge despite its larger state.
