"""Draw the exact hot-line footprints and measured ratios for the map replay."""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "benchmark/results/page-locality-2026-11-19"
OUT = ROOT / "docs/complexity-proof/figures"
layout = json.loads((DATA/"layout-audit.jsonl").read_text().splitlines()[0])
stats = json.loads((DATA/"analysis.json").read_text())["followup_capture"]
plt.rcParams.update({"font.family":"DejaVu Sans", "svg.fonttype":"none",
                     "svg.hashsalt":"page-offsets-v1", "font.size":10})
fig = plt.figure(figsize=(7.1,7.7),layout="constrained")
axes = fig.subplots(3,1, gridspec_kw={"height_ratios":[1.05,1.05,1.1]})
fig.suptitle("Same pages. Different offsets.",fontsize=22,ha="left",x=0.12,weight="bold",color="#203946")
teal, copper = "#167D82","#A85130"
for axis, field, title, color in zip(axes[:2],["within_page_hot_lines","rotated_hot_lines"],
        ["A   Group hot entries at the start of each page","B   Rotate each group within its original page"],[copper,teal]):
    flags = [[int(x) for x in page] for page in layout[field]]
    axis.imshow(flags,cmap=ListedColormap(["#F1F2EF",color]),aspect="auto",
                interpolation="nearest",extent=[-.5,127.5,15.5,-.5])
    axis.set_yticks([0,5,10,15])
    axis.set_ylabel("Map page")
    axis.set_xticks([0,32,64,96,127])
    axis.set_title(title,loc="left",fontsize=12,pad=6,weight="bold")
    axis.tick_params(axis="both",length=2,color="#84939C")
    for spine in axis.spines.values(): spine.set_visible(False)
axes[1].set_xlabel("Cache-line offset within a 16 KiB page")
axis=axes[2]
axis.axvline(1,color="#84939C",ls="--",lw=1)
for idx,(kernel, color) in enumerate([("map_only",teal),("stream","#74848E")]):
    vals=[c["rotated_vs_within_page"][kernel]["cpu_ns"][0] for c in stats]
    for i,v in enumerate(vals):
        axis.scatter(v,idx+(i-1.5)*.06,s=35,color=color)
    axis.text(.66 if idx==0 else .72,idx,f"{min(vals):.3f}–{max(vals):.3f}",va="center",ha="center",
              color=color,weight="bold",fontsize=10)
axis.set_title("CPU time after rotation, relative to A",loc="left",fontsize=12,weight="bold")
axis.set_xlim(.2,1.12);axis.set_ylim(1.4,-.45);axis.set_yticks([0,1],["Read map","Predecoded values"])
axis.set_xticks([.25,.50,.75,1]);axis.set_xlabel("Paired median ratio  ·  1 = unchanged")
axis.grid(axis="x",color="#E3E8E6",lw=.8);axis.set_axisbelow(True)
axis.spines[["top","left","right"]].set_visible(False)
for ext in ["svg","png"]:
    target = OUT/f"page-offset-frontier.{ext}"
    fig.savefig(target,dpi=165,metadata=({"Date":None} if ext=="svg" else {}))
    if ext=="svg":
        target.write_text("\n".join(line.rstrip() for line in target.read_text().splitlines())+"\n")
