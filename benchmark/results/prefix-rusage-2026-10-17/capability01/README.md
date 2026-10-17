# Public per-process instruction/cycle capability

The actual native arm64 build and run passed. All 76 V4/V6 snapshot pairs remain in run.stdout; no pair was removed and no empty-call cost was subtracted. Identity, monotonicity, P-subset bounds, positive work increments and repeated checksums passed. Raw CPU times are Mach ticks; the observed timebase is 125/3 ns per tick.

V6 median retired instructions: empty 6,591; one-million-iteration loop 6,020,692; two-million 12,029,865. This supports using the public counters on this machine; it is not an instruction-exact calibration or a guarantee for every future read. Total counts include task threads and kernel execution, and the workload remains sensitive to context switches and kernel work. P instructions were observed and equal total instructions during the V6 loop checks; that does not pin future KKT execution to a core class.

The check overlapped a logical-work-only KKT diagnostic on an already busy host. It provides no speedup result. A future KKT diagnostic will retain the original clocked call and place snapshots outside it, explicitly counting observer/clock overhead in the larger counter bracket. Production objects can be reused without recompilation.

The actual build command omitted the prospective explicit -lproc; the system link resolved the public function and the completed process proves availability. Exact source/binary/command/output hashes are in build.json and run.json. No sudo, private PMU configuration, injected profiler or scheduling change was used.
