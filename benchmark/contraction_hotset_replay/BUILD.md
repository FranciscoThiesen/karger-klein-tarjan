# Build and validation commands

Run from the new worktree root. Build products remain ignored under `.build/`.

```sh
mkdir -p .build/contraction-hotset-replay
/usr/bin/arch -arm64 /usr/bin/clang++ -std=c++17 -O3 -march=native -Wall -Wextra -UNDEBUG -isysroot /Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk -L/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk/usr/lib benchmark/contraction_hotset_replay/main.cpp benchmark/contraction_stream_replay/stream.cpp benchmark/contraction_dependency_replay/kernels.cpp benchmark/contraction_address_replay/kernel.cpp -o .build/contraction-hotset-replay/native
/usr/bin/arch -arm64 /opt/homebrew/opt/llvm/bin/clang++ --driver-mode=g++ -std=c++17 -O1 -g -fsanitize=address,undefined -fno-sanitize-recover=all -fno-omit-frame-pointer -UNDEBUG -isysroot /Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk -L/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk/usr/lib benchmark/contraction_hotset_replay/main.cpp benchmark/contraction_stream_replay/stream.cpp benchmark/contraction_dependency_replay/kernels.cpp benchmark/contraction_address_replay/kernel.cpp -o .build/contraction-hotset-replay/sanitizer
/usr/bin/arch -arm64 .build/contraction-hotset-replay/native --self-test
/usr/bin/arch -arm64 .build/contraction-hotset-replay/sanitizer --self-test
/usr/bin/otool -tvV .build/contraction-hotset-replay/native
```

The two timed kernel translation units are unchanged from the stream/dependency experiments, compiled separately without LTO. Native and sanitizer self-test stdout/stderr are retained in `validation/`; binaries and full disassembly remain local. Every performance child uses the native binary, never the sanitizer.

The existing supervisor is `benchmark/continuous_clock_guard/guarded_recipe.py`. Its absolute frozen owner path points to `kkt-fused-boruvka-rounds`, even when this entrypoint is invoked from the new worktree. The released recipe binds the new absolute executable/source paths and records that original child cwd. Use fresh output directories; never overwrite a previous capture.
