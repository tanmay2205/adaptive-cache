"""Draw Fig. 1 (framework diagram) as EPS (for upload) and PNG (for the Word manuscript).
Usage: python make_fig1.py OUTDIR
"""
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

out = sys.argv[1]
plt.rcParams["font.family"] = "serif"
plt.rcParams["font.serif"] = ["Times New Roman", "DejaVu Serif"]

W, H = 130, 44
boxes = {
    "trace": (10, 10, "Traces\n(real + synthetic)"),
    "sim": (180, 10, "Simulator\n(Python)"),
    "gate": (350, 10, "Agreement\ngate"),
    "lg": (10, 100, "Load generator\n(open loop)"),
    "node": (180, 100, "Cache nodes\n(Go, 16 shards)"),
    "be": (350, 100, "Backend\n(cost classes)"),
    "tel": (180, 190, "Telemetry log\n(non-blocking)"),
    "ds": (350, 190, "Features + labels\n(past only)"),
    "model": (500, 190, "Learned policy\n+ guard"),
}
fig, ax = plt.subplots(figsize=(7.0, 2.75))
ax.set_xlim(0, 640); ax.set_ylim(244, 0); ax.axis("off")
for x, y, t in boxes.values():
    ax.add_patch(FancyBboxPatch((x, y), W, H, boxstyle="round,pad=0,rounding_size=4",
                                fill=False, lw=0.9, ec="black"))
    ax.text(x + W / 2, y + H / 2, t, ha="center", va="center", fontsize=8.5)

def arrow(pts, dashed=False):
    for (x1, y1), (x2, y2) in zip(pts[:-2], pts[1:-1]):
        ax.plot([x1, x2], [y1, y2], color="black", lw=1, ls="--" if dashed else "-")
    a = FancyArrowPatch(pts[-2], pts[-1], arrowstyle="-|>", mutation_scale=9, lw=1,
                        color="black", linestyle="--" if dashed else "-", shrinkA=0, shrinkB=0)
    ax.add_patch(a)

arrow([(140, 32), (180, 32)])
arrow([(75, 54), (75, 100)])
arrow([(140, 122), (180, 122)])
arrow([(310, 122), (350, 122)])
arrow([(310, 32), (350, 32)])
arrow([(300, 100), (300, 80), (415, 80), (415, 54)])
arrow([(245, 144), (245, 190)])
arrow([(310, 212), (350, 212)])
arrow([(480, 212), (500, 212)])
arrow([(565, 190), (565, 160), (270, 160), (270, 144)], dashed=True)

fig.savefig(f"{out}/Fig1.eps", format="eps", bbox_inches="tight")
fig.savefig(f"{out}/Fig1.png", dpi=600, bbox_inches="tight")
print("ok")
