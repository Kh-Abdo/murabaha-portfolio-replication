"""Arabic version of the efficient-frontier figure, for the project web page only.

Same numbers, seed and drawing as figure 6 of make_figures.py; only the text is translated.
It is not part of run_all.py because the paper does not use it. Arabic shaping needs matplotlib 3.11 or later.

Reads: outputs/d6_baseline_results.json, outputs/ap4_d6_results.json
Writes: docs/efficient_frontier_ar.png

Usage (from this folder):  python -P make_web_figure_ar.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_figures as F  # noqa: E402
from make_figures import A, AP4, BASE, COLOR, INK, INK2, P, RF, np, pd, plt  # noqa: E402

LABEL = {"Immobilière": "العقار", "Automobile": "السيارات", "Equipement": "التجهيز + المواد الأولية"}


def main():
    plt.rcParams.update({"font.family": ["Segoe UI", "Tahoma", "DejaVu Sans"]})
    mu, cov, b = BASE["expected_returns"], np.array(BASE["cov_annual"]), BASE["optimal"]
    sig = dict(zip(A, np.sqrt(np.diag(cov))))
    pts = AP4["qp_frontier"]["points"]
    cloud, _ = P.simulate_efficient_frontier(pd.Series(mu)[A], pd.DataFrame(cov, A, A), RF)

    fig, ax = plt.subplots(figsize=(6.0, 3.8))
    ax.scatter(cloud["volatility"] * 100, cloud["return"] * 100, s=2, color="#c9c8c2", lw=0, zorder=1,
               label=f"محافظ ممكنة (مونت كارلو، {len(cloud):,} محفظة)")
    ax.plot([p["volatility"] * 100 for p in pts], [p["target"] * 100 for p in pts], color=INK, lw=1.8, zorder=2,
            label="الحدود الكفؤة المقيَّدة (البرمجة التربيعية)")
    x = np.linspace(0, max(p["volatility"] for p in pts) * 100, 50)
    ax.plot(x, RF * 100 + b["sharpe"] * x, color=INK2, lw=0.9, ls="--", zorder=2,
            label=f"الخط المنطلق من المعدل المرجعي \u2066{RF*100:.1f}%\u2069")
    ax.scatter(b["volatility"] * 100, b["return"] * 100, marker="*", s=180, color=INK, edgecolor="white", lw=0.8,
               zorder=5, label=f"المحفظة المثلى (أعلى نسبة = {b['sharpe']:.2f})")
    for a in A:
        ax.scatter(sig[a] * 100, mu[a] * 100, s=55, color=COLOR[a], edgecolor="white", lw=1.5, zorder=4)
        below = a == "Immobilière"
        ax.annotate(LABEL[a], (sig[a] * 100, mu[a] * 100), xytext=(0, -15) if below else (6, -3),
                    textcoords="offset points", fontsize=8.5, ha="center" if below else "left")
    ax.set_xlim(0, max(sig.values()) * 100 * 1.25)
    ax.set_ylim(0, max(mu.values()) * 100 * 1.1)
    ax.set_xlabel("التقلب السنوي لنمو الأرصدة (%)", fontsize=9.5)
    ax.set_ylabel("النمو السنوي للأرصدة (%)", fontsize=9.5)
    ax.legend(loc="lower right", fontsize=8.5, markerfirst=False, alignment="right")
    out = F.WS / "docs" / "efficient_frontier_ar.png"
    fig.savefig(out, dpi=270)
    print("wrote", out.name, "| cloud", len(cloud))


if __name__ == "__main__":
    main()
