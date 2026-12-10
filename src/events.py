"""External events and calendar: do sports, game releases, Ramadan/Eid and university breaks
line up with my messaging? Also: which script (Arabic / Latin) my messages are written in.

Run `python src/build_calendars.py` (once) and `python src/parse_chats.py` first. Writes:
    figures/10_event_windows.png ... figures/14_game_release_window.png
    results/events_tests.csv, results/events_summary.md   (aggregates only)

Every test is run for WhatsApp, Instagram and both combined, and for my own messages and all
messages, unless the subset doesn't exist (e.g. the gaming chats are WhatsApp only). All
p-values in the family are Holm-corrected together. These are associations, not causes.
"""
from __future__ import annotations

import re
import sys
from datetime import timedelta
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analysis as an  # noqa: E402  (reuses load(), phases, colours, figure/result folders)

EXT = an.ROOT / "data" / "external"
GAMING = ["EA_FC_F1_27", "Minecraft"]
PLATFORMS = {"WhatsApp": "whatsapp", "Instagram": "instagram", "Combined": None}
WHO = ["mine", "all"]
EVENT_LABELS = {"f1_race": "F1 race", "barcelona": "Barcelona match", "ucl_knockout": "UCL knockout",
                "euro2024": "Euro 2024", "worldcup2026": "World Cup 2026"}
WINDOW = timedelta(hours=2)
CONTROL_WEEKS = (-3, -2, -1, 1, 2, 3)
MIN_N = 8

results: list[dict] = []


# --- helpers ---------------------------------------------------------------------------
def subset(df: pd.DataFrame, platform: str | None, who: str, chats: list[str] | None = None) -> pd.DataFrame:
    d = df if platform is None else df[df["platform"] == platform]
    if chats:
        d = d[d["chat_name"].isin(chats)]
    return d[d["is_me"]] if who == "mine" else d


def span_of(df: pd.DataFrame, platform: str | None, chats: list[str] | None = None) -> tuple:
    """Period in which a platform / set of chats has data (independent of who sent the messages)."""
    d = subset(df, platform, "all", chats)
    return d["timestamp"].min(), d["timestamp"].max()


def daily_counts(d: pd.DataFrame, start, end) -> pd.Series:
    days = pd.date_range(pd.Timestamp(start).normalize(), pd.Timestamp(end).normalize(), freq="D")
    return d.groupby("date").size().reindex(days, fill_value=0)


def record(family, test, platform, who, n, stat_name, stat, effect_name, effect, p, **detail):
    results.append({"family": family, "test": test, "platform": platform, "who": who, "n": n,
                    "statistic": stat_name, "stat": stat, "effect_size": effect_name, "effect": effect,
                    "p": p, **detail})


def stratified_permutation(groups: list[list[int]], n_perm: int = 10_000, seed: int = 210):
    """groups[i] = [event count, control counts...]. Returns (r, two-sided permutation p).

    For each stratum, s[j] = mean sign(g[j] - g[m]) over the other windows m, i.e. how much window j
    beats the others. r = mean over strata of s[event]. Under H0 the event label is a uniformly random
    window of its stratum, so we resample that label 10,000 times.
    """
    k = max(len(g) for g in groups)
    S = np.full((len(groups), k), np.nan)
    for i, g in enumerate(groups):
        g = np.asarray(g, float)
        S[i, :len(g)] = np.sign(g[:, None] - g[None, :]).sum(axis=1) / (len(g) - 1)
    sizes = np.array([len(g) for g in groups])
    r_obs = S[:, 0].mean()
    rng = np.random.default_rng(seed)
    idx = (rng.random((n_perm, len(groups))) * sizes).astype(int)
    r_null = S[np.arange(len(groups)), idx].mean(axis=1)
    p = (np.sum(np.abs(r_null) >= abs(r_obs) - 1e-12) + 1) / (n_perm + 1)
    return r_obs, p


def mwu(a, b):
    """Mann-Whitney U of a vs b with rank-biserial effect size (+ means a tends to be larger)."""
    res = stats.mannwhitneyu(a, b, alternative="two-sided")
    return res.statistic, 2 * res.statistic / (len(a) * len(b)) - 1, res.pvalue


def chi2_v(table: pd.DataFrame):
    chi2, p, dof, _ = stats.chi2_contingency(table)
    v = np.sqrt(chi2 / (table.values.sum() * (min(table.shape) - 1)))
    return chi2, v, p


def holm(p: np.ndarray) -> np.ndarray:
    p = np.asarray(p, float)
    order = np.argsort(p)
    adj = np.empty_like(p)
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, (len(p) - rank) * p[i])
        adj[i] = min(running, 1.0)
    return adj


def load_calendars() -> dict:
    f1 = pd.read_csv(EXT / "f1_races.csv", parse_dates=["start_istanbul"])
    foot = pd.read_csv(EXT / "football_matches.csv", parse_dates=["start_istanbul"])
    foot = foot[foot["time_known"]]  # 5 La Liga games in Oct-Nov 2026 have no published kick-off yet
    sport = pd.concat([f1[["event_type", "name", "start_istanbul"]], foot[["event_type", "name", "start_istanbul"]]])
    return {
        "sport": sport.sort_values("start_istanbul").reset_index(drop=True),
        "religious": pd.read_csv(EXT / "religious_calendar.csv", parse_dates=["start", "end"]),
        "games": pd.read_csv(EXT / "game_releases.csv", parse_dates=["release_date"]),
        "breaks": pd.read_csv(EXT / "university_breaks.csv", parse_dates=["start", "end"]),
    }


# --- 1. match / race windows -------------------------------------------------------------
def event_windows(df: pd.DataFrame, cal: dict) -> None:
    """Messages in [start, start+2h) vs the same weekday/hour 1-3 weeks before and after.

    Control windows that overlap another event of the same type are dropped. Each event and its
    controls form a stratum. Effect = stratified rank-biserial r: over every (event, control) pair
    in the same stratum, P(event > control) - P(event < control). p = within-stratum permutation
    test of r (under H0 the event window is exchangeable with its controls).

    Why not a Wilcoxon on event vs mean(controls)? A single sparse count is 0 much more often than
    the mean of six counts, so that comparison is biased towards "fewer messages during events".
    """
    sport = cal["sport"]
    combos = [(lab, plat, who, None) for lab, plat in PLATFORMS.items() for who in WHO]
    combos += [("Gaming chats (WhatsApp)", "whatsapp", who, GAMING) for who in WHO]
    for etype, label in EVENT_LABELS.items():
        starts = sport.loc[sport["event_type"] == etype, "start_istanbul"].sort_values().values
        for plat_label, plat, who, chats in combos:
            lo, hi = span_of(df, plat, chats)
            ts = np.sort(subset(df, plat, who, chats)["timestamp"].values)
            def count(t):
                t = pd.Timestamp(t)
                return (np.searchsorted(ts, np.datetime64(t + WINDOW, "ns"))
                        - np.searchsorted(ts, np.datetime64(t, "ns")))
            groups = []  # [event count, control counts...]
            for t in starts:
                t = pd.Timestamp(t)
                if t < lo or t + WINDOW > hi:
                    continue
                cands = [t + timedelta(weeks=k) for k in CONTROL_WEEKS]
                cands = [c for c in cands if lo <= c and c + WINDOW <= hi
                         and not np.any(np.abs(starts - np.datetime64(c, "ns")) < np.timedelta64(2, "h"))]
                if len(cands) < 2:
                    continue
                groups.append([count(t)] + [count(c) for c in cands])
            if len(groups) < MIN_N:
                continue
            r, p = stratified_permutation(groups)
            ev = np.array([g[0] for g in groups], float)
            ctrl = np.array([np.mean(g[1:]) for g in groups])
            record("1 Match/race window", label, plat_label, who, len(groups), "permutation (10k)", r,
                   "stratified rank-biserial r", r, p,
                   event_mean=ev.mean(), control_mean=ctrl.mean(),
                   ratio=ev.mean() / ctrl.mean() if ctrl.mean() else np.nan)


# --- 2. game releases ------------------------------------------------------------------
def release_effect(df: pd.DataFrame, cal: dict) -> dict:
    """Gaming-chat messages per day, 14 days after each release (release day included) vs 14 before."""
    lo, hi = span_of(df, "whatsapp", GAMING)
    curves = {}
    for series, label in [("ea_fc", "EA FC release"), ("ea_f1", "F1 game release")]:
        rel = cal["games"].loc[cal["games"]["series"] == series, "release_date"]
        for who in WHO:
            daily = daily_counts(subset(df, "whatsapp", who, GAMING), lo, hi)
            before, after, used, curve = [], [], [], []
            for r in rel:
                if r - timedelta(days=14) < lo.normalize() or r + timedelta(days=13) > hi.normalize():
                    continue
                win = daily.loc[r - timedelta(days=14): r + timedelta(days=13)]
                before += list(win.iloc[:14]); after += list(win.iloc[14:])
                used.append(f"{r:%Y-%m-%d}"); curve.append(win.values)
            if not used:
                continue
            u, rb, p = mwu(after, before)
            record("2 Game release", label, "Gaming chats (WhatsApp)", who, f"{len(used)} releases × 28 days",
                   "Mann-Whitney U", u, "rank-biserial r", rb, p,
                   event_mean=np.mean(after), control_mean=np.mean(before),
                   ratio=np.mean(after) / np.mean(before) if np.mean(before) else np.nan, releases=", ".join(used))
            curves[(series, who)] = np.mean(curve, axis=0)
    return curves


# --- 3. Ramadan and Eid ------------------------------------------------------------------
def religious_days(cal: dict):
    rel = cal["religious"]
    ram, eid, comp = set(), set(), {}
    for _, r in rel.iterrows():
        days = pd.date_range(r["start"], r["end"], freq="D")
        (ram if r["event"] == "ramadan" else eid).update(days)
    for _, r in rel[rel["event"] == "ramadan"].iterrows():
        fitr = rel[(rel["event"] == "eid_al_fitr") & (rel["start"].dt.year == r["start"].year)].iloc[0]
        cand = list(pd.date_range(r["start"] - timedelta(days=28), r["start"] - timedelta(days=1)))
        cand += list(pd.date_range(fitr["end"] + timedelta(days=1), fitr["end"] + timedelta(days=28)))
        phase = an.phase_of(pd.Series([r["start"]])).iloc[0]
        # same life phase as that Ramadan, and never an Eid/Ramadan day itself
        comp[r["start"].year] = [d for d in cand if an.phase_of(pd.Series([d])).iloc[0] == phase
                                 and d not in ram and d not in eid]
    return ram, eid, comp


def ramadan_effect(df: pd.DataFrame, cal: dict) -> dict:
    ram, eid, comp = religious_days(cal)
    comp_days = set().union(*comp.values())
    profiles = {}
    for plat_label, plat in PLATFORMS.items():
        for who in WHO:
            d = subset(df, plat, who)
            r_msgs = d[d["date"].isin(ram)]
            c_msgs = d[d["date"].isin(comp_days)]
            if len(r_msgs) < 50 or len(c_msgs) < 50:
                continue
            bins = lambda x: pd.cut(x["hour"], an.TOD_BINS, labels=an.TOD_LABELS)  # noqa: E731
            table = pd.DataFrame({"Ramadan": bins(r_msgs).value_counts(), "comparison": bins(c_msgs).value_counts()}).T
            chi2, v, p = chi2_v(table)
            share = lambda x, h: x["hour"].isin(h).mean()  # noqa: E731
            night, day = range(0, 6), range(9, 17)
            record("3 Ramadan", "Hour-of-day profile: Ramadan vs nearby weeks", plat_label, who,
                   len(r_msgs) + len(c_msgs), "χ²", chi2, "Cramér's V", v, p,
                   event_mean=share(r_msgs, night), control_mean=share(c_msgs, night),
                   ramadan_daytime_share=share(r_msgs, day), comparison_daytime_share=share(c_msgs, day))

            # Eid days vs the 7 days either side (Eid days excluded from the neighbours)
            lo, hi = span_of(df, plat)
            daily = daily_counts(d, lo, hi)
            eid_v, nb_v = [], []
            for _, r in cal["religious"][cal["religious"]["event"] != "ramadan"].iterrows():
                if r["start"] - timedelta(days=7) < lo.normalize() or r["end"] + timedelta(days=7) > hi.normalize():
                    continue
                eid_v += list(daily.loc[r["start"]: r["end"]])
                nb = list(pd.date_range(r["start"] - timedelta(days=7), r["start"] - timedelta(days=1)))
                nb += list(pd.date_range(r["end"] + timedelta(days=1), r["end"] + timedelta(days=7)))
                nb_v += [daily.loc[x] for x in nb if x not in eid]
            if len(eid_v) >= MIN_N:
                u, rb, p = mwu(eid_v, nb_v)
                record("3 Ramadan", "Eid days vs ±7 neighbouring days", plat_label, who, f"{len(eid_v)} vs {len(nb_v)} days",
                       "Mann-Whitney U", u, "rank-biserial r", rb, p,
                       event_mean=np.mean(eid_v), control_mean=np.mean(nb_v), ratio=np.mean(eid_v) / np.mean(nb_v))

    me = subset(df, None, "mine")
    for era, years in [("School-era Ramadans (2023, 2024)", [2023, 2024]),
                       ("University-era Ramadans (2025, 2026)", [2025, 2026])]:
        rel = cal["religious"]
        rdays = set()
        for _, r in rel[(rel["event"] == "ramadan") & rel["start"].dt.year.isin(years)].iterrows():
            rdays.update(pd.date_range(r["start"], r["end"]))
        cdays = set().union(*(comp[y] for y in years))
        prof = lambda x: x["hour"].value_counts(normalize=True).reindex(range(24), fill_value=0)  # noqa: E731
        profiles[era] = (prof(me[me["date"].isin(rdays)]), prof(me[me["date"].isin(cdays)]))
    return profiles


# --- 4. university breaks ------------------------------------------------------------------
def break_flags(days: pd.DatetimeIndex, cal: dict) -> np.ndarray:
    flag = np.zeros(len(days), bool)
    for _, b in cal["breaks"].iterrows():
        flag |= (days >= b["start"]) & (days <= b["end"])
    return flag


def ols_hc3(y: np.ndarray, X: np.ndarray):
    """OLS with heteroskedasticity-robust (HC3) standard errors; returns coef, se, p (normal approx)."""
    XtX_inv = np.linalg.inv(X.T @ X)
    beta = XtX_inv @ X.T @ y
    resid = y - X @ beta
    h = np.einsum("ij,jk,ik->i", X, XtX_inv, X)
    meat = (X * (resid / (1 - h))[:, None] ** 2).T @ X
    se = np.sqrt(np.diag(XtX_inv @ meat @ XtX_inv))
    return beta, se, 2 * stats.norm.sf(np.abs(beta / se))


def break_effect(df: pd.DataFrame, cal: dict) -> dict:
    """University era only (19 Sep 2024 onwards): break days vs semester days."""
    uni = df[df["phase"] == "University"]
    days = pd.date_range(an.UNI_START, uni["date"].max(), freq="D")
    is_break = break_flags(days, cal)
    summary = {}
    for who in WHO:
        # regression on the day × platform panel: log(1 + messages) ~ break + instagram + weekend
        panel = []
        for plat in ["whatsapp", "instagram"]:
            n = daily_counts(subset(uni, plat, who), days[0], days[-1]).values
            panel.append(pd.DataFrame({"n": n, "brk": is_break, "ig": plat == "instagram",
                                       "wkend": days.dayofweek >= 5, "platform": plat}))
        panel = pd.concat(panel, ignore_index=True)
        X = np.column_stack([np.ones(len(panel)), panel["brk"], panel["ig"], panel["wkend"]]).astype(float)
        beta, se, p = ols_hc3(np.log1p(panel["n"].values), X)
        record("4 University breaks", "Regression: log(1+daily msgs) ~ break + platform + weekend",
               "Combined (platform as control)", who, f"{len(panel)} day×platform rows",
               "z (HC3)", beta[1] / se[1], "break coefficient → % change", np.expm1(beta[1]), p[1],
               ci_low=np.expm1(beta[1] - 1.96 * se[1]), ci_high=np.expm1(beta[1] + 1.96 * se[1]),
               instagram_coef=np.expm1(beta[2]), weekend_coef=np.expm1(beta[3]))
        summary[(who, "panel")] = panel

        for plat_label, plat in PLATFORMS.items():
            d = subset(uni, plat, who)
            n = daily_counts(d, days[0], days[-1]).values
            u, rb, pv = mwu(n[is_break], n[~is_break])
            record("4 University breaks", "Daily messages: break vs semester", plat_label, who,
                   f"{is_break.sum()} vs {(~is_break).sum()} days", "Mann-Whitney U", u, "rank-biserial r", rb, pv,
                   event_mean=n[is_break].mean(), control_mean=n[~is_break].mean(),
                   ratio=n[is_break].mean() / n[~is_break].mean())
            brk_msg = d["date"].isin(days[is_break])
            table = pd.crosstab(brk_msg, d["hour"] < 6)
            chi2, v, pv = chi2_v(table)
            record("4 University breaks", "Late-night share (00–05): break vs semester", plat_label, who, len(d),
                   "χ²", chi2, "Cramér's V (φ)", v, pv,
                   event_mean=(d.loc[brk_msg, "hour"] < 6).mean(), control_mean=(d.loc[~brk_msg, "hour"] < 6).mean())
            summary[(who, plat_label)] = (n[is_break].mean(), n[~is_break].mean(),
                                          (d.loc[brk_msg, "hour"] < 6).mean(), (d.loc[~brk_msg, "hour"] < 6).mean())
    return summary


# --- 5. language / script mix -------------------------------------------------------------
ARABIC = re.compile(r"[؀-ۿݐ-ݿࢠ-ࣿﭐ-﷿ﹰ-﻿]")
LATIN = re.compile(r"[A-Za-zÀ-ɏ]")
SCRIPTS = ["arabic", "latin", "mixed"]
SCRIPT_COLORS = {"arabic": "#2A9D8F", "latin": "#E9C46A", "mixed": "#8E5AA8"}


def script_of(text: str) -> str:
    a, lat = bool(ARABIC.search(text)), bool(LATIN.search(text))
    return "mixed" if a and lat else "arabic" if a else "latin" if lat else "none"


def add_script(df: pd.DataFrame) -> pd.DataFrame:
    txt = df[~df["is_media"] & ~df["is_deleted"]].copy()
    txt["script"] = txt["message_text"].map(script_of)
    return txt[txt["script"] != "none"]  # emoji / numbers only


def language_mix(df: pd.DataFrame) -> pd.DataFrame:
    txt = add_script(df)
    for plat_label, plat in PLATFORMS.items():
        for who in WHO:
            d = subset(txt, plat, who)
            d = d[d["phase"].isin(["Secondary school", "University"])]
            table = pd.crosstab(d["phase"].astype(str), d["script"]).reindex(columns=SCRIPTS, fill_value=0)
            if table.shape[0] < 2 or (table.sum(axis=1) < 50).any():
                continue
            chi2, v, p = chi2_v(table)
            share = table.div(table.sum(axis=1), axis=0)
            record("5 Language mix", "Script mix: school vs university", plat_label, who, int(table.values.sum()),
                   "χ²", chi2, "Cramér's V", v, p,
                   # Arabic-script share = Arabic-only + mixed messages (same definition as figure 13)
                   event_mean=share.loc["University", ["arabic", "mixed"]].sum(),
                   control_mean=share.loc["Secondary school", ["arabic", "mixed"]].sum(),
                   uni_latin=share.loc["University", "latin"], school_latin=share.loc["Secondary school", "latin"])
    return txt


# --- figures ---------------------------------------------------------------------------
def fig_event_windows(res: pd.DataFrame) -> None:
    r = res[res["family"] == "1 Match/race window"]
    panels = [("Combined", "all", "All messages, all chats"), ("Gaming chats (WhatsApp)", "all", "All messages, gaming chats"),
              ("Combined", "mine", "My messages, all chats")]
    fig, axes = plt.subplots(1, 3, figsize=(16, 4.6))
    for ax, (plat, who, title) in zip(axes, panels):
        s = r[(r["platform"] == plat) & (r["who"] == who)].set_index("test").reindex(list(EVENT_LABELS.values())).dropna(subset=["n"])
        x = np.arange(len(s))
        ax.bar(x - 0.2, s["control_mean"], 0.4, color="#BBBBBB", label="same weekday/hour, other weeks")
        ax.bar(x + 0.2, s["event_mean"], 0.4, color="#C0392B", label="event window (start → +2h)")
        for xi, (_, row) in zip(x, s.iterrows()):
            star = "*" if row["p_holm"] < 0.05 else ""
            ax.text(xi + 0.2, row["event_mean"], f"×{row['ratio']:.2f}{star}", ha="center", va="bottom", fontsize=8)
        short = {"Barcelona match": "Barça", "UCL knockout": "UCL KO", "World Cup 2026": "WC 2026"}
        ax.set_xticks(x, [f"{short.get(t, t)}\n(n={int(n)})" for t, n in zip(s.index, s["n"])], fontsize=8)
        ax.set(title=title, ylabel="mean messages in 2-hour window")
        ax.margins(y=0.12)
    h, lab = axes[0].get_legend_handles_labels()
    fig.legend(h, lab, loc="lower center", ncol=2, fontsize=9, bbox_to_anchor=(0.5, -0.08))
    fig.suptitle("Do I (and my chats) message more during matches and races?   "
                 "×ratio of means, * = Holm-corrected p < 0.05 (rank-based test)", y=1.03)
    fig.savefig(an.FIG / "10_event_windows.png")
    plt.close(fig)


def fig_ramadan(profiles: dict) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(14, 4.2), sharey=True)
    for ax, (era, (ram, comp)) in zip(axes, profiles.items()):
        ax.plot(comp.index, comp.values, "o-", color="#888", lw=1.8, label="nearby non-Ramadan weeks")
        ax.plot(ram.index, ram.values, "o-", color="#1B7F5A", lw=2.2, label="Ramadan")
        ax.axvspan(-0.5, 5.5, color="#333", alpha=0.06)
        ax.set(title=era, xticks=range(0, 24, 2), xlim=(-0.5, 23.5), xlabel="hour of day")
        ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1, decimals=0))
    axes[0].set_ylabel("share of my messages")
    axes[0].legend()
    fig.suptitle("My hour-of-day profile during Ramadan vs nearby weeks (WhatsApp + Instagram)", y=1.02)
    fig.savefig(an.FIG / "11_ramadan_hour_profile.png")
    plt.close(fig)


def fig_breaks(summary: dict) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.2))
    labels = list(PLATFORMS)
    x = np.arange(len(labels))
    vals = [summary[("mine", p)] for p in labels]
    for ax, (i_b, i_s, title, fmt) in zip(axes, [(0, 1, "Messages I send per day", "{:.1f}"),
                                               (2, 3, "Share of my messages sent 00:00–05:59", "{:.0%}")]):
        b = [v[i_b] for v in vals]; s = [v[i_s] for v in vals]
        ax.bar(x - 0.2, s, 0.4, color="#4C72B0", label="semester")
        ax.bar(x + 0.2, b, 0.4, color="#F4A261", label="break")
        for xi, (bv, sv) in enumerate(zip(b, s)):
            ax.text(xi - 0.2, sv, fmt.format(sv), ha="center", va="bottom", fontsize=8)
            ax.text(xi + 0.2, bv, fmt.format(bv), ha="center", va="bottom", fontsize=8)
        ax.set_xticks(x, labels)
        ax.set_title(title)
    axes[1].yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1, decimals=0))
    axes[0].legend()
    fig.suptitle("University era: breaks vs semester (my messages)", y=1.02)
    fig.savefig(an.FIG / "12_breaks_vs_semester.png")
    plt.close(fig)


def fig_language(txt: pd.DataFrame) -> None:
    """Latin script is ~92-99% everywhere, so plot the Arabic-script share (Arabic-only + mixed)."""
    txt = txt.assign(has_arabic=txt["script"].isin(["arabic", "mixed"]))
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

    grp = txt[txt["phase"].isin(["Secondary school", "University"])]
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
    fig.savefig(an.FIG / "13_language_share.png")
    plt.close(fig)


def fig_release(curves: dict) -> None:
    fig, ax = plt.subplots(figsize=(11, 4))
    days = np.arange(-14, 14)
    for (series, who), c in curves.items():
        if who != "all":
            continue
        ax.plot(days, c, "o-", lw=2, label={"ea_fc": "EA FC release", "ea_f1": "F1 game release"}[series])
    ax.axvline(0, color="k", ls="--", lw=1)
    ax.text(0, ax.get_ylim()[1] * 0.95, " release day", va="top")
    ax.set(xlabel="days from release", ylabel="messages per day (all senders)",
           title="Gaming chats (EA_FC_F1_27 + Minecraft) around game releases, averaged over releases")
    ax.legend()
    fig.savefig(an.FIG / "14_game_release_window.png")
    plt.close(fig)


# --- report ------------------------------------------------------------------------------
def finalize() -> pd.DataFrame:
    res = pd.DataFrame(results)
    res["p_holm"] = holm(res["p"].values)
    res["significant (Holm 5%)"] = res["p_holm"] < 0.05
    res.to_csv(an.RES / "events_tests.csv", index=False)

    def fmt_p(p):
        return "< 1e-300" if p == 0 else f"{p:.2g}"
    cols = ["family", "test", "platform", "who", "n", "effect_size", "effect", "event_mean", "control_mean", "p", "p_holm"]
    t = res[cols].copy()
    t["effect"] = t["effect"].map(lambda v: f"{v:+.2f}")
    for c in ["event_mean", "control_mean"]:
        t[c] = t[c].map(lambda v: "" if pd.isna(v) else f"{v:.3g}")
    t["p"] = t["p"].map(fmt_p)
    t["p_holm"] = t["p_holm"].map(fmt_p)
    t = t.rename(columns={"event_mean": "event / break / Ramadan", "control_mean": "comparison"})
    md = ["# External events and calendar: all tests (auto-generated by src/events.py)", "",
          f"{len(res)} tests. p_holm = Holm-corrected over all {len(res)} tests together.",
          "For Ramadan and late-night tests the two value columns are shares of messages sent 00:00–05:59; "
          "for the language tests they are the Arabic-script share (university vs school); otherwise mean messages "
          "per window / day.", "", t.to_markdown(index=False)]
    (an.RES / "events_summary.md").write_text("\n".join(md), encoding="utf-8")
    return res


def run(df: pd.DataFrame | None = None):
    """Run every test and figure; returns (results table, intermediate data for the notebook)."""
    results.clear()
    an.FIG.mkdir(exist_ok=True)
    an.RES.mkdir(exist_ok=True)
    df = an.load() if df is None else df
    cal = load_calendars()
    event_windows(df, cal)
    curves = release_effect(df, cal)
    profiles = ramadan_effect(df, cal)
    breaks = break_effect(df, cal)
    txt = language_mix(df)
    res = finalize()
    fig_event_windows(res)
    fig_ramadan(profiles)
    fig_breaks(breaks)
    fig_language(txt)
    fig_release(curves)
    return res, {"calendars": cal, "release_curves": curves, "ramadan_profiles": profiles,
                 "breaks": breaks, "text": txt}


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    res, _ = run()
    pd.set_option("display.width", 250)
    show = res[["family", "test", "platform", "who", "n", "effect_size", "effect", "event_mean", "control_mean", "p", "p_holm"]]
    print(show.to_string(index=False, float_format=lambda v: f"{v:.3g}"))
    print(f"\n{len(res)} tests, {int((res.p_holm < 0.05).sum())} significant after Holm. "
          f"Wrote {an.RES / 'events_summary.md'} and figures 10-14.")
