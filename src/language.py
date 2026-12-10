"""Language / script mix: is each text message written in Arabic script, Latin script, or both?

Uses only data/processed/messages.pkl (my own WhatsApp and Instagram exports), no other data.
Run after `python src/parse_chats.py`:

    python src/language.py      -> figures/10_language_share.png, results/language_summary.md

Each test compares secondary school with university, for WhatsApp, Instagram and both
combined, and for my messages and for all senders; a comparison is skipped when a phase has
fewer than 50 text messages (Instagram has no school-phase chats). The tests that run are
Holm-corrected together.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analysis as an  # noqa: E402  (reuses load(), phases, colours, figure/result folders)

ARABIC = re.compile(r"[؀-ۿݐ-ݿࢠ-ࣿﭐ-﷿ﹰ-﻿]")
LATIN = re.compile(r"[A-Za-zÀ-ɏ]")
SCRIPTS = ["arabic", "latin", "mixed"]
PLATFORMS = {"WhatsApp": "whatsapp", "Instagram": "instagram", "Combined": None}
PHASES = ["Secondary school", "University"]


def script_of(text: str) -> str:
    """'arabic', 'latin', 'mixed' (both scripts) or 'none' (emoji, numbers, punctuation only)."""
    a, lat = bool(ARABIC.search(text)), bool(LATIN.search(text))
    return "mixed" if a and lat else "arabic" if a else "latin" if lat else "none"


def add_script(df: pd.DataFrame) -> pd.DataFrame:
    """Text messages only (no media / deleted / emoji-only), with a `script` and `has_arabic` column."""
    txt = df[~df["is_media"] & ~df["is_deleted"]].copy()
    txt["script"] = txt["message_text"].map(script_of)
    txt = txt[txt["script"] != "none"]
    txt["has_arabic"] = txt["script"].isin(["arabic", "mixed"])
    return txt


def subset(d: pd.DataFrame, platform: str | None, who: str) -> pd.DataFrame:
    d = d if platform is None else d[d["platform"] == platform]
    return d[d["is_me"]] if who == "mine" else d


def holm(p) -> np.ndarray:
    p = np.asarray(p, float)
    adj, running = np.empty_like(p), 0.0
    for rank, i in enumerate(np.argsort(p)):
        running = max(running, (len(p) - rank) * p[i])
        adj[i] = min(running, 1.0)
    return adj


def script_tests(txt: pd.DataFrame) -> pd.DataFrame:
    """χ² test of the arabic / latin / mixed mix, school vs university, with Cramér's V."""
    rows = []
    for plat_label, plat in PLATFORMS.items():
        for who in ["mine", "all"]:
            d = subset(txt, plat, who)
            d = d[d["phase"].isin(PHASES)]
            table = pd.crosstab(d["phase"].astype(str), d["script"]).reindex(index=PHASES, columns=SCRIPTS, fill_value=0)
            if (table.sum(axis=1) < 50).any():
                continue
            chi2, p, _, _ = stats.chi2_contingency(table)
            v = np.sqrt(chi2 / (table.values.sum() * (min(table.shape) - 1)))
            share = table.div(table.sum(axis=1), axis=0)
            rows.append({"platform": plat_label, "who": who, "n": int(table.values.sum()),
                         "arabic_share_school": share.loc[PHASES[0], ["arabic", "mixed"]].sum(),
                         "arabic_share_university": share.loc[PHASES[1], ["arabic", "mixed"]].sum(),
                         "latin_share_school": share.loc[PHASES[0], "latin"],
                         "latin_share_university": share.loc[PHASES[1], "latin"],
                         "chi2": chi2, "cramers_v": v, "p": p})
    res = pd.DataFrame(rows)
    res["p_holm"] = holm(res["p"])
    return res


def fig_language(txt: pd.DataFrame) -> None:
    """Latin script dominates everywhere, so plot the Arabic-script share (Arabic-only + mixed)."""
    fig, axes = plt.subplots(1, 2, figsize=(16, 4.4), gridspec_kw={"width_ratios": [2.2, 1]})
    for plat in ["whatsapp", "instagram"]:
        for who, ls in [("all", "--"), ("mine", "-")]:
            d = subset(txt, plat, who)
            m = d.groupby("month").agg(share=("has_arabic", "mean"), n=("has_arabic", "size"))
            m = m[m["n"] >= 30]  # skip months with too few text messages to give a share
            axes[0].plot(m.index.to_timestamp(), m["share"], ls, color=an.PLATFORM_COLORS[plat], lw=1.8,
                         label=f"{an.PLATFORM_NAMES[plat]}, {'my messages' if who == 'mine' else 'all senders'}")
    axes[0].set(title="Share of text messages containing Arabic script, per month", ylabel="share")
    axes[0].yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1, decimals=0))
    an.shade_phases(axes[0], labels=False)
    axes[0].legend(fontsize=8, loc="upper right")

    grp = txt[txt["phase"].isin(PHASES)]
    tab = (grp.groupby([grp["platform"].map(an.PLATFORM_NAMES), grp["phase"].astype(str), "is_me"])["has_arabic"]
           .mean().unstack())
    labels = [f"{p}\n{ph.replace('Secondary school', 'School')}" for p, ph in tab.index]
    x = np.arange(len(tab))
    axes[1].bar(x - 0.2, tab[False], 0.4, color="#999", label="other senders")
    axes[1].bar(x + 0.2, tab[True], 0.4, color="#2A9D8F", label="me")
    for xi, (o, m) in enumerate(zip(tab[False], tab[True])):
        axes[1].text(xi - 0.2, o, f"{o:.1%}", ha="center", va="bottom", fontsize=7)
        axes[1].text(xi + 0.2, m, f"{m:.1%}", ha="center", va="bottom", fontsize=7)
    axes[1].set_xticks(x, labels, fontsize=8)
    axes[1].set(title="Arabic-script share by platform and phase")
    axes[1].yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1, decimals=0))
    axes[1].legend(fontsize=8)
    fig.savefig(an.FIG / "10_language_share.png")
    plt.close(fig)


def write_summary(res: pd.DataFrame) -> None:
    t = res.copy()
    for c in ["arabic_share_school", "arabic_share_university", "latin_share_school", "latin_share_university"]:
        t[c] = t[c].map(lambda v: f"{v:.1%}")
    t["chi2"] = t["chi2"].map(lambda v: f"{v:.1f}")
    t["cramers_v"] = t["cramers_v"].map(lambda v: f"{v:.3f}")
    for c in ["p", "p_holm"]:
        t[c] = t[c].map(lambda v: "< 1e-300" if v == 0 else f"{v:.2g}")
    md = ["# Language / script mix (auto-generated by src/language.py)", "",
          "Arabic share = messages containing Arabic script (Arabic-only or mixed). "
          f"p_holm = Holm-corrected over these {len(res)} tests.", "", t.to_markdown(index=False)]
    (an.RES / "language_summary.md").write_text("\n".join(md), encoding="utf-8")


def run(df: pd.DataFrame | None = None):
    an.FIG.mkdir(exist_ok=True)
    an.RES.mkdir(exist_ok=True)
    df = an.load() if df is None else df
    txt = add_script(df)
    res = script_tests(txt)
    write_summary(res)
    fig_language(txt)
    return res, txt


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    res, _ = run()
    print(res.to_string(index=False, float_format=lambda v: f"{v:.4g}"))
