# Independent prefix source-installer review

SOURCE PASS for install.py SHA-256 `95fe6d1d48b3a406e2e0c41efd7bb73e785abcef9d7a3f5fd650397e339d7a19`. No installer import/execution, Git mutation, prepared test or native benchmark was performed by this reviewer. This review used source reads and small hash checks only.

The exact92ff6eb3e4cc33e1d082f0b05f1985465314aa23 parent is explicit in both package bindings and worktree creation. Both pinned manifest hashes match the current reviewed candidate and harness. Every declared candidate/runner source and harness review document is verified before mutation. The complete preparation inventories are copied to distinct candidate/runner provenance directories and compared again; originals are rechecked at completion.

The worktree/output must not exist, and `git worktree add -b` requests the exact new branch without forcing or replacing an existing branch. The base repository may be at another HEAD because the target commit is explicit and its object/installed HEAD are checked. The reviewed patch hash fixes one changed verifier source and one added private header. All before/after snapshots are checked against the new worktree, and the tracked production diff is required to contain only verifier_v2.cpp before adding documentation/ignore rules.

Operational focused source and complete before/after trees occupy the paths required by the frozen gate. All12 operational harness files are copied and hash-checked. Untouched provenance copies retain the proofs, source oracle, patches, manifests and review notes without overwriting operational files. No REVISION/PARENT_POLICY substitution occurs.

The appended gitignore rules are confined to this experiment's correctness directories and exclude only native objects, dSYM directories and the exact focused/suite binary-name patterns. Raw stdout/stderr, receipts, source snapshots and evidence JSON remain includable; core build outputs already live below the inherited ignored .build directory.

The narrow failure-evidence gap found in initial command() was fixed before this binding. Each attempted Git command now retains argv/cwd/start/end, timeout, actual exit status or explicit null on launch/wait failure, exception metadata, and available normal/TimeoutExpired output bytes. Failures rethrow and leave install.json marked failed; partial worktree, output and copied files remain for inspection rather than being removed or overwritten. Preflight binding/exclusivity failures occur before mutations. This is a small source installer, not the owned native benchmark controller, and makes no process-group or runtime-correctness claim.

Root's actual installation, pure tests, build/codegen/correctness and capture gates remain pending. A pass here authorizes no different parent, package or candidate scope.
