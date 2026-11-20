"""Build and run a fresh paired map-replay capture on native arm64 macOS."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
SOURCES = ["benchmark/page_locality/main.cpp", "benchmark/contraction_stream_replay/stream.cpp",
           "benchmark/contraction_dependency_replay/kernels.cpp", "benchmark/contraction_address_replay/kernel.cpp"]

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    parser.add_argument("build", type=Path)
    args = parser.parse_args()
    args.capture.mkdir(parents=True, exist_ok=False)
    args.build.mkdir(parents=True, exist_ok=False)
    binary = args.build.resolve() / "page-locality"
    sdk = subprocess.check_output(["xcrun", "--show-sdk-path"], text=True).strip()
    compiler = ["/usr/bin/arch", "-arm64", "/usr/bin/clang++"]
    flags = compiler + ["-std=c++17", "-O3", "-march=native", "-Wall", "-Wextra",
                        "-UNDEBUG", "-isysroot", sdk, "-L"+sdk+"/usr/lib"]
    metadata = {"compiler": subprocess.check_output(compiler + ["--version"], text=True).strip(),
                "revision": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
                "protocol_sha256": digest(ROOT / "benchmark/page_locality/PROTOCOL.md"), "commands": [],
                "source_sha256": {}, "records": [], "status": "incomplete"}
    def save():
        (args.capture / "RECEIPT.json").write_text(json.dumps(metadata, indent=2)+"\n")
    save()
    for i, source in enumerate(SOURCES):
        dep = args.build.resolve() / f"{i}.d"
        obj = args.build.resolve() / f"{i}.o"
        cmd = flags + ["-MMD", "-MF", str(dep), "-c", source, "-o", str(obj)]
        metadata["commands"].append(cmd)
        subprocess.run(cmd, cwd=ROOT, check=True)
        paths = dep.read_text().replace("\\\n"," ").split(": ",1)[1].split()
        for p in paths:
            path = (ROOT/p).resolve()
            metadata["source_sha256"][str(path.relative_to(ROOT))] = digest(path)
    cmd = flags + [str(p) for p in sorted(args.build.resolve().glob("*.o"))] + ["-o", str(binary)]
    metadata["commands"].append(cmd)
    subprocess.run(cmd, cwd=ROOT, check=True)
    metadata["binary_sha256"] = digest(binary)
    save()
    for order, seeds in [("forward",[19000013,19000043]),("reverse",[19000043,19000013])]:
        for seed in seeds:
            out = args.capture/f"{order}-{seed}.jsonl"
            with out.open("x") as f:
                subprocess.run([str(binary),str(seed),order],cwd=ROOT,stdout=f,check=True)
            metadata["records"].append({"file":out.name,"sha256":digest(out)})
            save()
    metadata["status"]="complete"
    save()

if __name__=="__main__":
    main()
