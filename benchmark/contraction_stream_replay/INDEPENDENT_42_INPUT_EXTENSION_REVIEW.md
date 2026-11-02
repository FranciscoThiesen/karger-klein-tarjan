# Independent 42-input stream extension review

SOURCE PASS, 1 November 2026. The final preparation is 2cf52edfb5e98a436fa8355f24cac38b1081ff6c1dfc80cb120d2ecb72dc5c11. No native/compiler/test/project import or capture read was performed.

The sole C++ change admits all powers of two in the closed 16,384–1,048,576 interval instead of three named sizes. The lower bound precedes n-1 and the upper bound preserves the previously reviewed indexing, integer-product and memory-size bounds. main otherwise reverses exactly to the preserved 18-input version; stream kernels, Replay/Trace/observer and self-test schedule remain unchanged. The original 13-file package and both review files are preserved with their exact original hashes.

The schedule contains exactly 3 families*7 dyadic sizes*2 graph seeds=42 unique cases. Every command's ordered argv, label, 300-second deadline and 12GiB RSS cap matches its indexed case. Seed two reverses the 21 family/size pairs of seed one; seed/order confounding remains explicit rather than treated as independent randomization. Kernel ABBA and alternating placement order are unchanged. There are 20 calls per child: 840 total, 168 warmups and 672 measured. Self-test remains 23 cases/3 terminal/163 calls/10 negatives.

The 42-command held recipe remains unreleased with exactly one null native-binary pin, unchanged guard/owner policy and 7200-second campaign budget. make_recipe.py changes only its docstring; its release behavior and exact-source/binary checks remain as reviewed. All current package/source hashes match. The earlier 18 inputs retain historical fingerprint matching as a subset; the 24 new cases have fresh native full-array/component/ordered-quotient oracles, with no invented prior fingerprint claim.

No correction requested. This is an extension review, not a claim of compiled/native or measured success. Earlier 18-input review remains historical and unchanged.
