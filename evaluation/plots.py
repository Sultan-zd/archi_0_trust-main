"""Graphiques de l'evaluation (PNG pour le rapport). Couleurs validees pour les daltoniens ; valeurs ecrites sur les barres."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from evaluation.metrics import correct  # noqa: E402
from evaluation.workload import ATTACKS, LABELS  # noqa: E402

COLORS = {"avec_ia": "#2a78d6", "sans_ia": "#eb6834"}
NAMES = {"avec_ia": "Avec IA", "sans_ia": "Sans IA"}
INK, MUTED, GRID = "#0b0b0b", "#52514e", "#e6e5e1"

plt.rcParams.update({
    "font.size": 10, "text.color": INK, "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": MUTED,
    "axes.edgecolor": GRID, "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
    "axes.titleweight": "bold", "axes.titlelocation": "left", "figure.facecolor": "white", "savefig.dpi": 180,
})


def _style(ax, grid_axis="y"):
    ax.grid(axis=grid_axis, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)


def _save(fig, out, name):
    fig.tight_layout()
    fig.savefig(out / name, bbox_inches="tight")
    plt.close(fig)


def _grouped(ax, labels, values_by_mode, horizontal=False, fmt="{:.1f}"):
    width = 0.38
    for k, mode in enumerate(COLORS):
        positions = [i + (k - 0.5) * (width + 0.03) for i in range(len(labels))]
        values = values_by_mode[mode]
        if horizontal:
            bars = ax.barh(positions, values, height=width, color=COLORS[mode], label=NAMES[mode])
        else:
            bars = ax.bar(positions, values, width=width, color=COLORS[mode], label=NAMES[mode])
        ax.bar_label(bars, labels=[fmt.format(v).replace(".", ",") for v in values], padding=3, color=INK, fontsize=9)
    (ax.set_yticks if horizontal else ax.set_xticks)(range(len(labels)), labels)
    ax.legend(frameon=False, loc="upper right" if not horizontal else "lower right")


def draw(rows, summary, out):
    modes = summary["modes"]

    fig, ax = plt.subplots(figsize=(8, 4))
    keys = [("accuracy", "Exactitude"), ("far", "FAR\n(attaques acceptées)"), ("frr", "FRR\n(normales refusées)")]
    _grouped(ax, [k[1] for k in keys], {m: [100 * modes[m][k[0]] for k in keys] for m in COLORS})
    ax.set_title("Indicateurs de décision (%)")
    ax.set_ylim(0, 118)
    _style(ax)
    _save(fig, out, "1_indicateurs.png")

    fig, ax = plt.subplots(figsize=(8, 5))
    _grouped(ax, [LABELS[c] for c in ATTACKS], {m: [100 * modes[m]["blocked_by_category"].get(c, 0) for c in ATTACKS] for m in COLORS}, horizontal=True, fmt="{:.0f}")
    ax.invert_yaxis()
    ax.set_title("Attaques bloquées, par type (%)")
    ax.set_xlim(0, 128)
    _style(ax, "x")
    _save(fig, out, "2_attaques.png")

    fig, axes = plt.subplots(1, 2, figsize=(9, 3.6), sharey=True)
    bins = list(range(0, 105, 5))
    for ax, mode in zip(axes, COLORS):
        data = [r for r in rows if r["mode"] == mode]
        ax.hist([r["risk"] for r in data if not r["attack"]], bins=bins, color="#1baf7a", alpha=0.85, label="Normales")
        ax.hist([r["risk"] for r in data if r["attack"]], bins=bins, histtype="step", linewidth=2, color="#e34948", label="Attaques")
        for threshold in (30, 60):
            ax.axvline(threshold, color=MUTED, linestyle="--", linewidth=1)
        ax.set_title(NAMES[mode])
        ax.set_xlabel("Score de risque (seuils charge:start : 30 MFA, 60 refus)")
        _style(ax)
    axes[0].set_ylabel("Nombre de demandes")
    axes[1].legend(frameon=False)
    _save(fig, out, "3_risque.png")

    fig, ax = plt.subplots(figsize=(8, 4))
    parts = [("latency_ms", "Décision complète"), ("ai_ms", "IA"), ("policy_ms", "Politique (PET)"), ("chain_log_ms", "Écriture blockchain")]
    _grouped(ax, [p[1] for p in parts], {m: [modes[m][p[0]].get("mean", 0) for p in parts] for m in COLORS}, fmt="{:.0f}")
    ax.set_title("Temps moyen par demande (ms)")
    ax.margins(y=0.18)
    _style(ax)
    _save(fig, out, "4_latence.png")

    fig, ax = plt.subplots(figsize=(8, 4))
    for mode in COLORS:
        data = sorted((r for r in rows if r["mode"] == mode), key=lambda r: r["case"])
        done, xs, ys = 0, [], []
        for i, r in enumerate(data, 1):
            done += correct(r)
            if i >= min(100, len(data)) and (i % max(1, len(data) // 200) == 0 or i == len(data)):
                xs.append(i)
                ys.append(100 * done / i)
        ax.plot(xs, ys, color=COLORS[mode], linewidth=2, label=NAMES[mode])
        ax.annotate(f"{ys[-1]:.1f} %".replace(".", ","), (xs[-1], ys[-1]), textcoords="offset points", xytext=(5, -3), color=INK, fontsize=9)
    ax.set_title("Exactitude cumulée au fil des sessions (%)")
    ax.set_xlabel("Nombre de sessions")
    ax.legend(frameon=False)
    _style(ax)
    _save(fig, out, "5_exactitude.png")
