"""Exploratory analysis + hypothesis tests on the parsed WhatsApp DataFrame.

Run `python src/parse_chats.py` first. This script writes:
    figures/*.png          charts used in the README
    results/summary.md     tables and test results (aggregates only, no message text)
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed" / "messages.pkl"
FIG = ROOT / "figures"
RES = ROOT / "results"

# --- Life phases ------------------------------------------------------------
# Edit these if your real dates differ; every chart and test uses them.
GRADUATION = pd.Timestamp("2024-06-14")   # graduation day: last day of secondary school (Grade 12)
UNI_START = pd.Timestamp("2024-09-19")    # first day of university
SCHOOL_END = GRADUATION.normalize() + pd.DateOffset(days=1)  # exclusive bound
LAST_FULL_MONTH = pd.Period("2026-11", "M")  # export taken early Dec 2026 -> drop partial month

PHASE_ORDER = ["Secondary school", "Summer gap", "University"]
PHASE_COLORS = {"Secondary school": "#4C72B0", "Summer gap": "#BBBBBB", "University": "#DD8452"}
CHAT_ORDER = ["Close_Friends_1", "Gaming_1", "School_Class_1", "School_Class_2",
              "Gaming_2", "Friend_DM", "School_Class_3"]

sns.set_theme(style="whitegrid", context="notebook")
plt.rcParams.update({"figure.dpi": 120, "savefig.bbox": "tight"})

report: list[str] = []


def say(*lines: str) -> None:
    for line in lines:
        print(line)
        report.append(line)


def phase_of(ts: pd.Series) -> pd.Series:
    return pd.Series(
        # whole graduation day counts as school; summer gap runs until the day before uni starts
        np.select([ts < SCHOOL_END, ts < UNI_START], PHASE_ORDER[:2], PHASE_ORDER[2]),
        index=ts.index,
    )


def shade_phases(ax) -> None:
    ax.axvspan(GRADUATION, UNI_START, color=PHASE_COLORS["Summer gap"], alpha=0.25, lw=0)
    ax.axvline(GRADUATION, color="k", ls="--", lw=1)
    ax.axvline(UNI_START, color="k", ls="--", lw=1)
    top = ax.get_ylim()[1]
    ax.text(GRADUATION, top * 0.97, " graduation", va="top", ha="right", fontsize=9, rotation=90)
    ax.text(UNI_START, top * 0.97, " university starts", va="top", ha="left", fontsize=9, rotation=90)


def load() -> pd.DataFrame:
    df = pd.read_pickle(DATA)
    df = df[~df["is_system"] & (df["month"] <= LAST_FULL_MONTH)].copy()
    df["phase"] = pd.Categorical(phase_of(df["timestamp"]), PHASE_ORDER, ordered=True)
    # "night-owl hour": 00:00-05:59 belongs to the previous evening (24-29)
    df["owl_hour"] = df["hour"].where(df["hour"] >= 6, df["hour"] + 24)
    return df


# --- 1. Overview -------------------------------------------------------------
def overview(df: pd.DataFrame) -> None:
    say("## Dataset overview", "")
    say(f"- Messages (excluding system notices): **{len(df):,}**",
        f"- Sent by me: **{df['is_me'].sum():,}** ({df['is_me'].mean():.1%})",
        f"- Distinct pseudonymised senders: **{df['sender'].nunique()}**",
        f"- Period: **{df['timestamp'].min():%d %b %Y} → {df['timestamp'].max():%d %b %Y}**",
        f"- Media messages: {df['is_media'].mean():.1%}, deleted: {df['is_deleted'].mean():.1%}", "")
    t = df.groupby("chat").agg(
        type=("chat_type", "first"), messages=("text", "size"), mine=("is_me", "sum"),
        senders=("sender", "nunique"), first=("timestamp", "min"), last=("timestamp", "max"),
    ).reindex(CHAT_ORDER).dropna(subset=["messages"])
    t["my_share"] = (t["mine"] / t["messages"]).map("{:.1%}".format)
    t["first"] = t["first"].dt.strftime("%Y-%m-%d")
    t["last"] = t["last"].dt.strftime("%Y-%m-%d")
    say(t.to_markdown(), "")


# --- 2. Monthly volume -------------------------------------------------------
def monthly_volume(df: pd.DataFrame) -> pd.DataFrame:
    m = df.groupby(["month", "chat"]).size().unstack(fill_value=0)
    m = m.reindex(columns=[c for c in CHAT_ORDER if c in m.columns])
    full = pd.period_range(m.index.min(), m.index.max(), freq="M")
    m = m.reindex(full, fill_value=0)
    x = m.index.to_timestamp()

    fig, ax = plt.subplots(figsize=(13, 5.5))
    ax.stackplot(x, m.T.values, labels=m.columns, alpha=0.9,
                 colors=sns.color_palette("tab10", len(m.columns)))
    mine = df[df["is_me"]].groupby("month").size().reindex(full, fill_value=0)
    ax.plot(x, mine.values, color="black", lw=2, label="sent by me")
    ax.set(title="Monthly WhatsApp messages by chat", ylabel="messages / month", xlabel="")
    ax.margins(x=0)
    shade_phases(ax)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.07), ncol=8, fontsize=9, frameon=False)
    fig.savefig(FIG / "01_monthly_volume_by_chat.png")
    plt.close(fig)

    # share of school-class chats vs friend chats over time
    kind = df.assign(kind=np.where(df["chat_type"] == "school_class", "School class groups", "Friends / gaming / DM"))
    share = kind.groupby(["month", "kind"]).size().unstack(fill_value=0).reindex(full, fill_value=0)
    share = share.div(share.sum(axis=1).replace(0, np.nan), axis=0)
    fig, ax = plt.subplots(figsize=(13, 3.8))
    ax.stackplot(x, share.T.values, labels=share.columns, colors=["#55A868", "#4C72B0"], alpha=0.85)
    ax.set(title="Where my conversations happen: school-class groups vs friend groups",
           ylabel="share of messages", ylim=(0, 1))
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1))
    ax.margins(x=0)
    shade_phases(ax)
    ax.legend(loc="lower left", fontsize=9)
    fig.savefig(FIG / "02_school_vs_friends_share.png")
    plt.close(fig)
    return m


# --- 3. Change-point detection -------------------------------------------------
def changepoint(df: pd.DataFrame) -> None:
    """Find the single month that best splits log(daily volume) into two regimes.

    Exhaustive least-squares search over every split (the k=1 case of binary
    segmentation). Uses *my own* messages so a noisy group doesn't dominate.
    """
    daily = df[df["is_me"]].groupby("date").size()
    days = pd.date_range(df["date"].min(), df["date"].max(), freq="D")
    daily = daily.reindex(days, fill_value=0)
    monthly = daily.resample("MS").mean()
    y = np.log1p(monthly.values)

    best = None
    for k in range(3, len(y) - 3):
        sse = ((y[:k] - y[:k].mean()) ** 2).sum() + ((y[k:] - y[k:].mean()) ** 2).sum()
        if best is None or sse < best[0]:
            best = (sse, k)
    k = best[1]
    cp = monthly.index[k]
    before, after = monthly.iloc[:k], monthly.iloc[k:]

    say("## Data-driven transition point", "")
    say(f"Least-squares change-point on log(mean daily messages I send, per month): **{cp:%B %Y}**.",
        f"- Before: {before.mean():.1f} msgs/day · After: {after.mean():.1f} msgs/day "
        f"({after.mean() / before.mean() - 1:+.0%})",
        f"- Calendar: graduation {GRADUATION:%d %b %Y}, university start {UNI_START:%d %b %Y} "
        f"→ detected break begins {(cp - UNI_START).days:+d} days from university start "
        f"(monthly resolution).", "")

    fig, ax = plt.subplots(figsize=(13, 4))
    ax.bar(monthly.index, monthly.values, width=25, color="#4C72B0", alpha=0.8, label="mean msgs/day I send")
    ax.hlines(before.mean(), monthly.index[0], cp, color="crimson", lw=2.5, label="regime mean")
    ax.hlines(after.mean(), cp, monthly.index[-1], color="crimson", lw=2.5)
    ax.axvline(cp, color="crimson", ls=":", lw=2)
    ax.text(cp, ax.get_ylim()[1] * 0.9, f"  detected break: {cp:%b %Y}", color="crimson")
    ax.set(title="Change-point in my own messaging activity", ylabel="messages / day")
    shade_phases(ax)
    ax.legend(loc="upper right", fontsize=9)
    fig.savefig(FIG / "03_changepoint.png")
    plt.close(fig)


# --- 4. Time-of-day ------------------------------------------------------------
def time_of_day(df: pd.DataFrame) -> None:
    me = df[df["is_me"] & (df["phase"] != "Summer gap")].copy()
    me["phase"] = me["phase"].cat.remove_unused_categories()

    # hour distribution (normalised so phases of different length are comparable)
    dist = (me.groupby("phase", observed=True)["hour"].value_counts(normalize=True)
              .unstack(0).reindex(range(24)).fillna(0))
    fig, ax = plt.subplots(figsize=(12, 4.5))
    for p in dist.columns:
        ax.plot(dist.index, dist[p], marker="o", lw=2, color=PHASE_COLORS[p], label=p)
    ax.axvspan(-0.5, 5.5, color="#333", alpha=0.07)
    ax.text(2.5, ax.get_ylim()[1] * 0.95, "late night", ha="center", fontsize=9)
    ax.set(xticks=range(24), xlim=(-0.5, 23.5), xlabel="hour of day",
           ylabel="share of my messages", title="When do I text? Hour-of-day profile by life phase")
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1, decimals=0))
    ax.legend()
    fig.savefig(FIG / "04_hour_profile_by_phase.png")
    plt.close(fig)
    say("Hourly share of my messages (%):", "",
        (dist * 100).round(1).T.to_markdown(), "")

    # weekday x hour heatmaps
    days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    fig, axes = plt.subplots(1, 2, figsize=(15, 4.2), sharey=True)
    for ax, p in zip(axes, me["phase"].cat.categories):
        sub = me[me["phase"] == p]
        h = sub.groupby(["weekday", "hour"]).size().unstack(fill_value=0).reindex(index=days, columns=range(24), fill_value=0)
        h = h / h.values.sum()
        sns.heatmap(h, ax=ax, cmap="mako_r", cbar=False, vmin=0)
        ax.set(title=f"{p}", xlabel="hour", ylabel="")
    fig.suptitle("Weekly rhythm of my messages (share of phase total)", y=1.02)
    fig.savefig(FIG / "05_weekday_hour_heatmap.png")
    plt.close(fig)

    # --- hypothesis tests ---
    s = me[me["phase"] == "Secondary school"]
    u = me[me["phase"] == "University"]
    say("## Time-of-day results", "")
    bins = pd.cut(me["hour"], [-1, 5, 11, 17, 23], labels=["night 00-05", "morning 06-11", "afternoon 12-17", "evening 18-23"])
    ct = pd.crosstab(me["phase"], bins)
    chi2, p_chi, dof, _ = stats.chi2_contingency(ct)
    cramers_v = np.sqrt(chi2 / (ct.values.sum() * (min(ct.shape) - 1)))
    pct = ct.div(ct.sum(axis=1), axis=0).map("{:.1%}".format)
    say(pct.to_markdown(), "")
    say("**H1 – the distribution of my messages over the day changed after starting university.**",
        f"χ² test of independence (phase × time-of-day bin): χ²={chi2:,.1f}, dof={dof}, "
        f"p={p_chi:.2e}, Cramér's V={cramers_v:.3f}.", "")

    mw = stats.mannwhitneyu(u["owl_hour"], s["owl_hour"], alternative="greater")
    say("**H2 – I text later at night at university** (hours 00–05 counted as 24–29, i.e. part of the previous evening).",
        f"Median 'owl hour': school {s['owl_hour'].median():.0f}:00 vs university {u['owl_hour'].median():.0f}:00 "
        f"(mean {s['owl_hour'].mean():.2f} vs {u['owl_hour'].mean():.2f}). "
        f"One-sided Mann-Whitney U: p={mw.pvalue:.2e}.",
        f"Late-night share (00–05): school {(s['hour'] < 6).mean():.1%} vs university {(u['hour'] < 6).mean():.1%}.", "")

    # weekday vs weekend gap: school timetable should create a bigger difference
    def wk_gap(sub):
        d = sub.groupby(["date", "is_weekend"]).size().reset_index(name="n")
        return d.groupby("is_weekend")["n"].mean()
    gs, gu = wk_gap(s), wk_gap(u)
    say("**Weekday vs weekend (mean msgs on active days)**",
        f"- School: weekday {gs.get(False, np.nan):.1f}, weekend {gs.get(True, np.nan):.1f}",
        f"- University: weekday {gu.get(False, np.nan):.1f}, weekend {gu.get(True, np.nan):.1f}", "")


# --- 5. Volume per phase -------------------------------------------------------
def phase_volume(df: pd.DataFrame) -> None:
    say("## Volume by phase", "")
    me = df[df["is_me"]]
    days = pd.date_range(df["date"].min(), df["date"].max(), freq="D")
    daily = me.groupby("date").size().reindex(days, fill_value=0).to_frame("n")
    daily["phase"] = phase_of(daily.index.to_series())
    g = daily.groupby("phase")["n"].agg(days="size", mean="mean", median="median",
                                        active_day_share=lambda x: (x > 0).mean()).reindex(PHASE_ORDER)
    say(g.round(2).to_markdown(), "")
    s, u = daily.loc[daily.phase == "Secondary school", "n"], daily.loc[daily.phase == "University", "n"]
    mw = stats.mannwhitneyu(s, u, alternative="two-sided")
    say("**H3 – my daily messaging volume differs between school and university.**",
        f"Mann-Whitney U on messages/day: p={mw.pvalue:.2e} "
        f"(school mean {s.mean():.1f}/day, university mean {u.mean():.1f}/day).", "")

    by_chat = (df[df["phase"] != "Summer gap"].groupby(["chat", "phase"], observed=True).size()
               .unstack().reindex(CHAT_ORDER).fillna(0).astype(int))
    by_chat["University / school"] = (by_chat["University"] / by_chat["Secondary school"].replace(0, np.nan)).round(2)
    say("Messages per chat by phase (all senders):", "", by_chat.to_markdown(), "")

    # message length
    txt = me[~me["is_media"] & (me["n_words"] > 0) & (me["phase"] != "Summer gap")]
    fig, ax = plt.subplots(figsize=(8, 4))
    sns.boxplot(data=txt, x="phase", y="n_words", order=["Secondary school", "University"],
                palette=PHASE_COLORS, showfliers=False, ax=ax, hue="phase", legend=False)
    ax.set(title="Words per message I send", xlabel="", ylabel="words")
    fig.savefig(FIG / "06_message_length.png")
    plt.close(fig)
    ws, wu = (txt.loc[txt.phase == p, "n_words"] for p in ["Secondary school", "University"])
    say(f"Words per text message: school median {ws.median():.0f} (mean {ws.mean():.2f}), "
        f"university median {wu.median():.0f} (mean {wu.mean():.2f}); "
        f"Mann-Whitney p={stats.mannwhitneyu(ws, wu).pvalue:.2e}.", "")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")  # Windows consoles/redirects default to cp1252
    FIG.mkdir(exist_ok=True)
    RES.mkdir(exist_ok=True)
    df = load()
    overview(df)
    monthly_volume(df)
    changepoint(df)
    phase_volume(df)
    time_of_day(df)
    (RES / "summary.md").write_text("# Results summary (auto-generated by src/analysis.py)\n\n" + "\n".join(report), encoding="utf-8")
    print(f"\nwrote {RES / 'summary.md'} and figures to {FIG}")


if __name__ == "__main__":
    main()
