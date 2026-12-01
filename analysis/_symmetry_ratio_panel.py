"""Shared bilateral-edge-share panels, one per threshold basis."""

from __future__ import annotations


def draw(m, ax, frame, axis, panel_label, legend_loc="lower right",
         syn_ticks=None, syn_xmin=2, syn_xmax=101,
         ratio_ticks=None, ratio_xmax=20.2):
    if axis not in ("synapse", "ratio"):
        raise ValueError(f"unknown threshold axis {axis!r}")
    part = frame[frame["axis"] == axis].sort_values("threshold")
    present = [ds for ds in ("FAFB", "MCNS", "BANC")
               if not part[part["volume"] == ds].empty]
    handles = []
    for ds in present:
        s = part[part["volume"] == ds]
        xs = s["threshold"].to_numpy() if axis == "synapse" else \
            s["threshold"].to_numpy() / 10.0
        handles.append(m._line(
            ax, xs, s["bilateral_edge_share"], m.THEME[ds], ds,
            f"series-share-{axis}-{ds}", marker=m.DS_MARKER[ds],
            alpha=0.4))

    ax.set_ylim(0, 1)
    ax.set_yticks([0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax.set_yticklabels(["0", "0.2", "0.4", "0.6", "0.8", "1"])
    ax.tick_params(axis="y", labelsize=7.2, width=0.7, length=3)
    ax.set_ylabel("symmetry score")
    if axis == "synapse":
        xt = syn_ticks or [3, 10, 50, 100]
        ax.set_xlim(syn_xmin, syn_xmax)
        ax.set_xticks(xt)
        ax.set_xticklabels([str(t) for t in xt])
        ax.set_xlabel("synapse-count threshold t")
    else:
        rt = ratio_ticks or [0.1, 5, 10, 15, 20]
        ax.set_xlim(-0.2, ratio_xmax)
        ax.set_xticks(rt)
        ax.set_xticklabels([str(t) for t in rt])
        ax.set_xlabel("adj. ratio threshold r (%)")

    ax.legend(handles=handles, labels=present, frameon=False,
              loc=legend_loc, fontsize=6.0).set_gid("legend")
    ax.text(0.02, 0.98, panel_label, transform=ax.transAxes,
            ha="left", va="top", fontsize=6.0, color="#333333",
            bbox=dict(facecolor="white", edgecolor="none", alpha=0.8, pad=0.4))
    m._despine(ax)
