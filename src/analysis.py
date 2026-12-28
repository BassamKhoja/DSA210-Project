"""Exploratory analysis + hypothesis tests on the parsed WhatsApp + Instagram DataFrame.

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
GRADUATION = pd.Timestamp("2024-06-14")   # graduation day: last day of secondary school
UNI_START = pd.Timestamp("2024-09-19")    # first day of university
SCHOOL_END = GRADUATION.normalize() + pd.DateOffset(days=1)  # exclusive bound
LAST_FULL_MONTH = pd.Period("2026-11", "M")  # exports taken early Dec 2026 -> drop partial month

PHASE_ORDER = ["Secondary school", "Summer gap", "University"]
PHASE_COLORS = {"Secondary school": "#4C72B0", "Summer gap": "#BBBBBB", "University": "#DD8452"}
PLATFORM_COLORS = {"whatsapp": "#25A35A", "instagram": "#C13584"}
PLATFORM_NAMES = {"whatsapp": "WhatsApp", "instagram": "Instagram"}
WA_CHATS = ["Close_Friends_1", "Gaming_1", "School_Class_1", "School_Class_2",
            "School_DM_1", "School_DM_2", "Gaming_2", "School_DM_3"]  # by volume
# group_type is set by the parser (school / close friends / gaming friends / university = Instagram)
GROUP_ORDER = ["school", "close_friends", "gaming_friends", "university"]
GROUP_NAMES = {"school": "School chats", "close_friends": "Close friends",
               "gaming_friends": "Gaming friends", "university": "University friends (Instagram)"}
GROUP_COLORS = {"school": "#55A868", "close_friends": "#4C72B0", "gaming_friends": "#DD8452",
                "university": PLATFORM_COLORS["instagram"]}
# one fixed colour per chat or group in every chart: cool = WhatsApp, warm = university (Instagram)
WA_COLORS = dict(zip(WA_CHATS, ["#2467B8", "#12A594", "#5B3FA8", "#6AABF1",
                                "#1B7F3B", "#7CC47B", "#007A99", "#9A86EA"]))
# groups and 1-on-1s inside the university type, in display order
UNI_COLORS = {"University_Main_Friend_Group": "#C13584", "University_1st_Year_Friends": "#F47230",
              "University_Friend_Group_2": "#EE8DB8", "University_Close_1st_Year_Group": "#F2A600",
              "University_DM_1": "#98234D", "University_DM_2": "#E5484D"}
MIN_PROFILE_MESSAGES = 100  # smaller groups get no hour-of-day profile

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


def shade_phases(ax, labels: bool = True) -> None:
    ax.axvspan(GRADUATION, UNI_START, color=PHASE_COLORS["Summer gap"], alpha=0.25, lw=0)
    ax.axvline(GRADUATION, color="k", ls="--", lw=1)
    ax.axvline(UNI_START, color="k", ls="--", lw=1)
    if labels:
        top = ax.get_ylim()[1]
        ax.text(GRADUATION, top * 0.97, " graduation", va="top", ha="right", fontsize=9, rotation=90)
        ax.text(UNI_START, top * 0.97, " university starts", va="top", ha="left", fontsize=9, rotation=90)


def chat_order(df: pd.DataFrame) -> list[str]:
    """WhatsApp chats in their fixed order, then Instagram chats by volume."""
    ig = (df[df["platform"] == "instagram"].groupby("chat_name").size()
          .sort_values(ascending=False).index.tolist())
    return [c for c in WA_CHATS if c in set(df["chat_name"])] + ig


def load() -> pd.DataFrame:
    df = pd.read_pickle(DATA)
    df = df[~df["is_system"] & (df["month"] <= LAST_FULL_MONTH)].copy()
    df["phase"] = pd.Categorical(phase_of(df["timestamp"]), PHASE_ORDER, ordered=True)
    # "night-owl hour": 00:00-05:59 belongs to the previous evening (24-29)
    df["owl_hour"] = df["hour"].where(df["hour"] >= 6, df["hour"] + 24)
    return df


def my_daily(df: pd.DataFrame) -> pd.DataFrame:
    """Messages I sent on every calendar day of the study period (zeros included)."""
    days = pd.date_range(df["date"].min(), df["date"].max(), freq="D")
    daily = df[df["is_me"]].groupby("date").size().reindex(days, fill_value=0).to_frame("n")
    daily["phase"] = phase_of(daily.index.to_series())
    return daily


# --- 1. Overview -------------------------------------------------------------
def overview(df: pd.DataFrame) -> None:
    say("## Dataset overview", "")
    say(f"- Messages (excluding system notices): **{len(df):,}**",
        f"- Sent by me: **{df['is_me'].sum():,}** ({df['is_me'].mean():.1%})",
        f"- Distinct pseudonymised senders: **{df['sender'].nunique()}**",
        f"- Period: **{df['timestamp'].min():%d %b %Y} → {df['timestamp'].max():%d %b %Y}**",
        f"- Media / non-text messages: {df['is_media'].mean():.1%}, deleted: {df['is_deleted'].mean():.1%}", "")
    t = df.groupby("chat_name").agg(
        platform=("platform", "first"), type=("chat_type", "first"), chats=("thread", "nunique"),
        messages=("message_text", "size"), mine=("is_me", "sum"),
        senders=("sender", "nunique"), first=("timestamp", "min"), last=("timestamp", "max"),
        busiest_hour=("hour", lambda h: h.value_counts().idxmax()),
    ).reindex(chat_order(df))
    t["my_share"] = (t["mine"] / t["messages"]).map("{:.1%}".format)
    t["first"] = t["first"].dt.strftime("%Y-%m-%d")
    t["last"] = t["last"].dt.strftime("%Y-%m-%d")
    say(t.to_markdown(), "")


# --- 2. Monthly volume -------------------------------------------------------
def monthly_volume(df: pd.DataFrame) -> pd.DataFrame:
    # one band per WhatsApp chat and per university group; the small university 1-on-1s share a band
    uni_dm = df["group_type"].eq("university") & df["chat_type"].eq("direct")
    dm_band = f"University_DMs ({df.loc[uni_dm, 'chat_name'].nunique()})"
    band = df["chat_name"].mask(uni_dm, dm_band)
    colors = {**WA_COLORS, **{c: col for c, col in UNI_COLORS.items() if "_DM_" not in c},
              dm_band: UNI_COLORS["University_DM_1"]}
    m = df.assign(band=band).groupby(["month", "band"]).size().unstack(fill_value=0)
    assert set(m.columns) <= set(colors), "every chat needs a colour in WA_COLORS or UNI_COLORS"
    m = m.reindex(columns=[c for c in colors if c in m.columns])
    full = pd.period_range(m.index.min(), m.index.max(), freq="M")
    m = m.reindex(full, fill_value=0)
    x = m.index.to_timestamp()

    fig, ax = plt.subplots(figsize=(13, 5.5))
    bands = ax.stackplot(x, m.T.values, colors=[colors[c] for c in m.columns], lw=0.4, edgecolor="white")
    mine = df[df["is_me"]].groupby("month").size().reindex(full, fill_value=0)
    line, = ax.plot(x, mine.values, color="black", lw=2)
    ax.set(title="Monthly messages by chat (WhatsApp + Instagram)",
           ylabel="messages / month", xlabel="")
    ax.margins(x=0)
    shade_phases(ax)
    handles = dict(zip(m.columns, bands))
    by_volume = m.sum().sort_values(ascending=False).index  # legend order, down the columns
    ax.legend([handles[c] for c in by_volume] + [line], [*by_volume, "sent by me"],
              loc="upper center", bbox_to_anchor=(0.5, -0.07), ncol=3, fontsize=9, frameon=False)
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
def find_changepoint(df: pd.DataFrame):
    """Single least-squares change-point on log(1 + mean daily messages I send, per month).

    Exhaustive search over every split (the k=1 case of binary segmentation).
    Returns (change month, monthly series, mean before, mean after).
    """
    monthly = my_daily(df)["n"].resample("MS").mean()
    y = np.log1p(monthly.values)
    sse = {k: ((y[:k] - y[:k].mean()) ** 2).sum() + ((y[k:] - y[k:].mean()) ** 2).sum()
           for k in range(3, len(y) - 3)}  # at least 3 months on each side
    k = min(sse, key=sse.get)
    return monthly.index[k], monthly, monthly.iloc[:k].mean(), monthly.iloc[k:].mean()


def changepoint(df: pd.DataFrame) -> None:
    cp, monthly, before, after = find_changepoint(df)
    say("## Data-driven transition point", "")
    say(f"Least-squares change-point on log(mean daily messages I send, per month): **{cp:%B %Y}**.",
        f"- Before: {before:.1f} msgs/day · After: {after:.1f} msgs/day ({after / before - 1:+.0%})",
        f"- Calendar: graduation {GRADUATION:%d %b %Y}, university start {UNI_START:%d %b %Y} "
        f"→ detected change-point is {(cp - UNI_START).days:+d} days from university start "
        f"(monthly resolution).", "")

    fig, ax = plt.subplots(figsize=(13, 4))
    ax.bar(monthly.index, monthly.values, width=25, color="#4C72B0", alpha=0.8, label="mean msgs/day I send")
    ax.hlines(before, monthly.index[0], cp, color="crimson", lw=2.5, label="regime mean")
    ax.hlines(after, cp, monthly.index[-1], color="crimson", lw=2.5)
    ax.axvline(cp, color="crimson", ls=":", lw=2)
    ax.set(title="Change-point in my own messaging activity (WhatsApp + Instagram)", ylabel="messages / day")
    shade_phases(ax)
    # label on the side away from the graduation/university labels
    left = cp < GRADUATION
    ax.text(cp, ax.get_ylim()[1] * 0.75, f"change-point: {cp:%b %Y} " if left else f" change-point: {cp:%b %Y}",
            color="crimson", ha="right" if left else "left")
    ax.legend(loc="upper right", fontsize=9)
    fig.savefig(FIG / "03_changepoint.png")
    plt.close(fig)


# --- 4. Time-of-day ------------------------------------------------------------
TOD_BINS = [-1, 5, 11, 17, 23]
TOD_LABELS = ["night 00-05", "morning 06-11", "afternoon 12-17", "evening 18-23"]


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
           ylabel="share of my messages", title="When do I text? Hour-of-day profile by life phase (WhatsApp + Instagram)")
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
    bins = pd.cut(me["hour"], TOD_BINS, labels=TOD_LABELS)
    ct = pd.crosstab(me["phase"], bins)
    chi2, p_chi, dof, _ = stats.chi2_contingency(ct)
    cramers_v = np.sqrt(chi2 / (ct.values.sum() * (min(ct.shape) - 1)))
    pct = ct.div(ct.sum(axis=1), axis=0).map("{:.1%}".format)
    say(pct.to_markdown(), "")
    say("**H1 – the distribution of my messages over the day changed after starting university.**",
        f"χ² test of independence (phase × time-of-day bin): χ²={chi2:,.1f}, dof={dof}, "
        f"p={'< 1e-300' if p_chi == 0 else f'{p_chi:.2e}'}, Cramér's V={cramers_v:.3f}.", "")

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


# --- 4b. Group types -------------------------------------------------------------
def group_types(df: pd.DataFrame) -> pd.DataFrame:
    """Compare the four kinds of chat: volume over time, hour-of-day rhythm, my share."""
    say("## Group types", "")
    g = df.groupby("group_type")
    t = g.agg(chats=("thread", "nunique"), messages=("message_text", "size"), mine=("is_me", "sum"),
              senders=("sender", "nunique"), first=("timestamp", "min"), last=("timestamp", "max"))
    t["my_share"] = t["mine"] / t["messages"]
    by_phase = df.groupby(["group_type", "phase"], observed=False).size().unstack(fill_value=0)
    t = t.join(by_phase[PHASE_ORDER].rename(columns=lambda c: f"msgs: {c.lower()}"))
    t["late-night share (00–05)"] = g["hour"].apply(lambda h: (h < 6).mean())
    t["busiest hour"] = g["hour"].agg(lambda h: h.value_counts().idxmax())
    t = t.reindex(GROUP_ORDER)
    out = t.copy()
    out.index = [GROUP_NAMES[i] for i in out.index]
    out["first"] = out["first"].dt.strftime("%Y-%m"); out["last"] = out["last"].dt.strftime("%Y-%m")
    for c in ["my_share", "late-night share (00–05)"]:
        out[c] = out[c].map("{:.1%}".format)
    say("Per group type (all senders unless stated):", "", out.to_markdown(), "")

    # my share of messages per group type, by phase (summer gap left out)
    share = (df[df["phase"] != "Summer gap"].groupby(["group_type", "phase"], observed=True)["is_me"]
             .agg(["mean", "size"]).unstack())
    my_share = share["mean"].where(share["size"] >= 100).reindex(GROUP_ORDER)[["Secondary school", "University"]]
    say("My share of messages by group type and phase:", "",
        my_share.rename(index=GROUP_NAMES).map(lambda v: "–" if pd.isna(v) else f"{v:.1%}").to_markdown(), "")

    # figure 11: monthly volume stacked by group type
    m = df.groupby(["month", "group_type"]).size().unstack(fill_value=0).reindex(columns=GROUP_ORDER, fill_value=0)
    full = pd.period_range(m.index.min(), m.index.max(), freq="M")
    m = m.reindex(full, fill_value=0)
    x = m.index.to_timestamp()
    fig, ax = plt.subplots(figsize=(13, 5))
    ax.stackplot(x, m.T.values, labels=[GROUP_NAMES[c] for c in m.columns],
                 colors=[GROUP_COLORS[c] for c in m.columns], alpha=0.9)
    mine = df[df["is_me"]].groupby("month").size().reindex(full, fill_value=0)
    ax.plot(x, mine.values, color="black", lw=2, label="sent by me")
    ax.set(title="Monthly messages by group type", ylabel="messages / month", xlabel="")
    ax.margins(x=0)
    shade_phases(ax)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.07), ncol=5, fontsize=9, frameon=False)
    fig.savefig(FIG / "11_monthly_by_group_type.png")
    plt.close(fig)

    # figure 12: hour-of-day rhythm and my share, per group type
    fig, axes = plt.subplots(1, 2, figsize=(15, 4.3), gridspec_kw={"width_ratios": [1.8, 1]})
    for gt in GROUP_ORDER:
        prof = df.loc[df["group_type"] == gt, "hour"].value_counts(normalize=True).reindex(range(24), fill_value=0)
        axes[0].plot(prof.index, prof.values, marker="o", ms=3, lw=2, color=GROUP_COLORS[gt], label=GROUP_NAMES[gt])
    axes[0].axvspan(-0.5, 5.5, color="#333", alpha=0.07)
    axes[0].set(xticks=range(24), xlim=(-0.5, 23.5), xlabel="hour of day", ylabel="share of the group type's messages",
                title="Hour-of-day profile (all senders)")
    axes[0].yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1, decimals=0))
    axes[0].legend(fontsize=8)
    xs = np.arange(len(GROUP_ORDER))
    for off, ph in [(-0.2, "Secondary school"), (0.2, "University")]:
        vals = my_share[ph].values
        bars = axes[1].bar(xs + off, np.nan_to_num(vals), 0.4, color=PHASE_COLORS[ph], label=ph)
        axes[1].bar_label(bars, labels=["" if pd.isna(v) else f"{v:.0%}" for v in vals], fontsize=8, padding=2)
    axes[1].set_xticks(xs, [GROUP_NAMES[g].replace(" (", "\n(") for g in GROUP_ORDER], fontsize=8)
    axes[1].set(title="My share of the messages", ylabel="share sent by me")
    axes[1].yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1, decimals=0))
    axes[1].legend(fontsize=8)
    fig.savefig(FIG / "12_group_type_comparison.png")
    plt.close(fig)
    return t


# --- 4c. Inside the university groups ---------------------------------------------
def university_groups(df: pd.DataFrame) -> pd.DataFrame:
    """Compare the friend groups and 1-on-1s inside the university type (all on Instagram)."""
    say("## Inside the university groups", "")
    uni = df[df["group_type"] == "university"]
    order = [c for c in UNI_COLORS if c in set(uni["chat_name"])]
    assert set(order) == set(uni["chat_name"]), "every university label needs a colour in UNI_COLORS"
    g = uni.groupby("chat_name")
    monthly = uni.groupby(["month", "chat_name"]).size().unstack(fill_value=0)
    t = g.agg(chats=("thread", "nunique"), messages=("message_text", "size"), mine=("is_me", "sum"),
              senders=("sender", "nunique"), first=("timestamp", "min"), last=("timestamp", "max")).reindex(order)
    t["my_share"] = t["mine"] / t["messages"]
    t["share of university messages"] = t["messages"] / len(uni)
    t["peak month"] = monthly.idxmax().reindex(order).astype(str)
    t["peak messages"] = monthly.max().reindex(order)
    t["late-night share (00–05)"] = g["hour"].apply(lambda h: (h < 6).mean())
    t["share 22–01"] = g["hour"].apply(lambda h: h.isin([22, 23, 0, 1]).mean())
    t["busiest hour"] = g["hour"].agg(lambda h: h.value_counts().idxmax())
    out = t.copy()
    for c in ["first", "last"]:
        out[c] = out[c].dt.strftime("%Y-%m-%d")
    for c in ["my_share", "share of university messages", "late-night share (00–05)", "share 22–01"]:
        out[c] = out[c].map("{:.1%}".format)
    say("Per group (all senders unless stated):", "", out.to_markdown(), "")
    kind = uni.groupby(uni["chat_type"].eq("direct").map({True: "1-on-1 chats", False: "friend groups"}))["is_me"]
    say("My share: " + ", ".join(f"{k} {v.mean():.1%} ({v.sum():,} of {len(v):,})" for k, v in kind) + ".", "")
    full = pd.period_range(uni["month"].min(), uni["month"].max(), freq="M")
    monthly = monthly.reindex(index=full, columns=order, fill_value=0)
    say("Messages per month:", "", monthly.to_markdown(), "")

    # figure 13: stacked bars, because groups start and stop within a month
    x = np.arange(len(full))
    fig, ax = plt.subplots(figsize=(13, 5))
    bottom = np.zeros(len(full))
    for c in order:
        ax.bar(x, monthly[c], bottom=bottom, width=0.85, color=UNI_COLORS[c], edgecolor="white", lw=0.6, label=c)
        bottom += monthly[c].values
    mine = uni[uni["is_me"]].groupby("month").size().reindex(full, fill_value=0)
    ax.plot(x, mine.values, color="black", lw=2, marker="o", ms=3, label="sent by me")
    ax.set_xticks(x[1::3], [f"{m:%b %Y}" for m in full.to_timestamp()[1::3]])
    ax.set(title="Monthly messages in the university groups (Instagram)", ylabel="messages / month")
    ax.margins(x=0.01)
    ax.grid(axis="x", visible=False)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.08), ncol=4, fontsize=9, frameon=False)
    fig.savefig(FIG / "13_university_groups_monthly.png")
    plt.close(fig)

    # figure 14: one panel per group, against the profile of all university messages
    shown = [c for c in order if t.loc[c, "messages"] >= MIN_PROFILE_MESSAGES]
    left_out = [c for c in order if c not in shown]
    say(f"Hour-of-day profiles: groups with fewer than {MIN_PROFILE_MESSAGES} messages are left out "
        f"({', '.join(left_out) if left_out else 'none are that small'}).", "")
    prof = lambda h: h.value_counts(normalize=True).reindex(range(24), fill_value=0)
    fig, axes = plt.subplots(2, 3, figsize=(14, 6.4), sharex=True, sharey=True)
    for ax, c in zip(axes.flat, shown):
        ax.plot(range(24), prof(uni["hour"]).values, color="#999999", lw=1.5, ls="--", label="all university groups")
        ax.plot(range(24), prof(uni.loc[uni["chat_name"] == c, "hour"]).values, color=UNI_COLORS[c], lw=2.2, label="this group")
        ax.axvspan(-0.5, 5.5, color="#333", alpha=0.07)
        ax.set_title(f"{c} (n = {t.loc[c, 'messages']:,})", fontsize=10)
        ax.set(xticks=range(0, 24, 3), xlim=(-0.5, 23.5))
        ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1, decimals=0))
    axes[0, 0].yaxis.set_major_locator(matplotlib.ticker.MultipleLocator(0.04))
    for ax in axes.flat[len(shown):]:
        ax.set_visible(False)
    for ax in axes[1]:
        ax.set_xlabel("hour of day")
    for ax in axes[:, 0]:
        ax.set_ylabel("share of messages")
    axes[0, 0].legend(fontsize=8, loc="upper center")
    fig.suptitle("Hour-of-day profile of each university group (all senders)", fontsize=13)
    fig.tight_layout()
    fig.savefig(FIG / "14_university_groups_hours.png")
    plt.close(fig)

    # figure 15: my share of the messages in each group
    fig, ax = plt.subplots(figsize=(9, 3.6))
    s = t["my_share"][::-1]
    bars = ax.barh(s.index, s.values, height=0.65, color=[UNI_COLORS[c] for c in s.index])
    ax.bar_label(bars, labels=[f"{v:.0%}" for v in s], padding=4, fontsize=10)
    ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1, decimals=0))
    ax.set(title="My share of the messages in each university group", xlabel="share sent by me", xlim=(0, 0.6))
    ax.grid(axis="y", visible=False)
    fig.savefig(FIG / "15_university_groups_my_share.png")
    plt.close(fig)
    return t


# --- 5. Volume per phase -------------------------------------------------------
def phase_volume(df: pd.DataFrame) -> None:
    say("## Volume by phase", "")
    me = df[df["is_me"]]
    daily = my_daily(df)
    g = daily.groupby("phase")["n"].agg(days="size", mean="mean", median="median",
                                        active_day_share=lambda x: (x > 0).mean()).reindex(PHASE_ORDER)
    say(g.round(2).to_markdown(), "")
    s, u = daily.loc[daily.phase == "Secondary school", "n"], daily.loc[daily.phase == "University", "n"]
    mw = stats.mannwhitneyu(s, u, alternative="two-sided")
    say("**H3 – my daily messaging volume differs between school and university.**",
        f"Mann-Whitney U on messages/day: p={mw.pvalue:.2e} "
        f"(school mean {s.mean():.1f}/day, university mean {u.mean():.1f}/day).", "")

    by_chat = (df[df["phase"] != "Summer gap"].groupby(["chat_name", "phase"], observed=True).size()
               .unstack().reindex(chat_order(df)).fillna(0).astype(int))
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


# --- 6. WhatsApp vs Instagram ----------------------------------------------------
def phase_metrics(df: pd.DataFrame) -> dict:
    """The headline numbers, so they can be compared with and without Instagram."""
    daily = my_daily(df)
    me = df[df["is_me"]]
    s_day, u_day = (daily.loc[daily.phase == p, "n"] for p in ["Secondary school", "University"])
    s_me, u_me = (me[me["phase"] == p] for p in ["Secondary school", "University"])
    cp, *_ = find_changepoint(df)
    return {
        "my msgs/day – school": s_day.mean(),
        "my msgs/day – university": u_day.mean(),
        "change school → university": u_day.mean() / s_day.mean() - 1,
        "active days – university": (u_day > 0).mean(),
        "late-night share (00–05) – school": (s_me["hour"] < 6).mean(),
        "late-night share (00–05) – university": (u_me["hour"] < 6).mean(),
        "morning share (06–11) – university": u_me["hour"].between(6, 11).mean(),
        "detected change-point": f"{cp:%b %Y}",
    }


def platform_comparison(df: pd.DataFrame) -> None:
    say("## WhatsApp vs Instagram", "")
    wa = df[df["platform"] == "whatsapp"]
    full = pd.period_range(df["month"].min(), df["month"].max(), freq="M")
    x = full.to_timestamp()

    # (a) volume over time, by platform
    allm = df.groupby(["month", "platform"]).size().unstack(fill_value=0).reindex(full, fill_value=0)
    mine = df[df["is_me"]].groupby(["month", "platform"]).size().unstack(fill_value=0).reindex(full, fill_value=0)
    fig, axes = plt.subplots(2, 1, figsize=(13, 7), sharex=True)
    for ax, data, title in [(axes[0], allm, "All messages per month (everyone in the chats)"),
                            (axes[1], mine, "Messages I sent per month")]:
        for p in ["whatsapp", "instagram"]:
            ax.plot(x, data[p], lw=2.2, color=PLATFORM_COLORS[p], label=PLATFORM_NAMES[p])
        ax.set(title=title, ylabel="messages / month")
        ax.margins(x=0)
        shade_phases(ax, labels=ax is axes[0])
        ax.legend(loc="upper left")
    fig.suptitle("WhatsApp vs Instagram volume over time", y=1.0, fontsize=13)
    fig.savefig(FIG / "07_platform_volume_over_time.png")
    plt.close(fig)

    uni = df[df["phase"] == "University"]
    ig_share_uni = (uni["platform"] == "instagram").mean()
    ig_share_uni_me = (uni.loc[uni["is_me"], "platform"] == "instagram").mean()
    say(f"Instagram share of university-phase messages: {ig_share_uni:.1%} of all, {ig_share_uni_me:.1%} of mine.", "")

    # (b) totals by platform
    tot = df.groupby("platform").agg(chats=("thread", "nunique"), messages=("message_text", "size"),
                                     sent_by_me=("is_me", "sum"), senders=("sender", "nunique"),
                                     first=("timestamp", "min"), last=("timestamp", "max"))
    tot = tot.reindex(["whatsapp", "instagram"])
    tot.loc["total"] = [df["thread"].nunique(), len(df), df["is_me"].sum(), df["sender"].nunique(),
                        df["timestamp"].min(), df["timestamp"].max()]
    tot["first"] = pd.to_datetime(tot["first"]).dt.strftime("%Y-%m-%d")
    tot["last"] = pd.to_datetime(tot["last"]).dt.strftime("%Y-%m-%d")
    say("Total messages by platform (senders are counted per platform; the same person on both counts once in the total only if the display name matches):",
        "", tot.to_markdown(), "")
    by_phase = df.groupby(["phase", "platform"], observed=True).size().unstack(fill_value=0)
    say("Messages by phase and platform (all senders):", "", by_phase.to_markdown(), "")

    fig, axes = plt.subplots(1, 2, figsize=(12, 4))
    t2 = tot.drop(index="total")
    for ax, col, title in [(axes[0], "messages", "All messages"), (axes[1], "sent_by_me", "Messages I sent")]:
        bars = ax.bar([PLATFORM_NAMES[p] for p in t2.index], t2[col].astype(int),
                      color=[PLATFORM_COLORS[p] for p in t2.index])
        ax.bar_label(bars, labels=[f"{v:,}" for v in t2[col].astype(int)], padding=3)
        ax.set(title=title, ylabel="messages")
        ax.set_ylim(0, t2[col].max() * 1.15)
    fig.suptitle("Total messages by platform", fontsize=13)
    fig.savefig(FIG / "09_total_by_platform.png")
    plt.close(fig)

    # (c) where my messages went: WhatsApp only vs both platforms
    m_wa, m_all = phase_metrics(wa), phase_metrics(df)
    comp = pd.DataFrame({"WhatsApp only": m_wa, "WhatsApp + Instagram": m_all})

    def fmt(name, v):
        if isinstance(v, str):
            return v
        return f"{v:+.0%}" if "change" in name else (f"{v:.1%}" if "share" in name or "days" in name else f"{v:.1f}")
    comp_fmt = comp.apply(lambda col: [fmt(i, v) for i, v in col.items()])
    comp_fmt.index = comp.index
    say("**Where my messages went: WhatsApp only vs WhatsApp + Instagram** (my own messages)", "", comp_fmt.to_markdown(), "")

    me_u = df[df["is_me"] & (df["phase"] == "University")]
    me_u_wa = me_u[me_u["platform"] == "whatsapp"]
    fig, axes = plt.subplots(1, 2, figsize=(14, 4.3), gridspec_kw={"width_ratios": [1, 1.6]})
    bar_df = pd.DataFrame({
        "WhatsApp only": [m_wa["my msgs/day – school"], m_wa["my msgs/day – university"]],
        "WhatsApp + Instagram": [m_all["my msgs/day – school"], m_all["my msgs/day – university"]],
    }, index=["Secondary school", "University"])
    bar_df.plot.bar(ax=axes[0], color=["#25A35A", "#7D3C98"], rot=0, width=0.75)
    for c in axes[0].containers:
        axes[0].bar_label(c, fmt="%.1f", padding=2, fontsize=9)
    axes[0].set(title="Messages I send per day", ylabel="mean msgs/day", xlabel="")
    for sub, lab, col in [(me_u_wa, "WhatsApp only", "#25A35A"), (me_u, "WhatsApp + Instagram", "#7D3C98")]:
        prof = sub["hour"].value_counts(normalize=True).reindex(range(24), fill_value=0)
        axes[1].plot(prof.index, prof.values, marker="o", lw=2, color=col, label=lab)
    axes[1].axvspan(-0.5, 5.5, color="#333", alpha=0.07)
    axes[1].set(xticks=range(24), xlim=(-0.5, 23.5), xlabel="hour of day", ylabel="share of my messages",
                title="University phase: when I text")
    axes[1].yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1, decimals=0))
    axes[1].legend()
    fig.suptitle("Where my messages went: WhatsApp only vs WhatsApp + Instagram", fontsize=13, y=1.02)
    fig.savefig(FIG / "08_university_with_instagram.png")
    plt.close(fig)

    # (d) sanity check: after the parser converts Instagram from US Pacific to Istanbul time, both
    # platforms should be on the same clock, so the best alignment should be at (or near) 0 h.
    overlap = df[df["is_me"] & (df["phase"] == "University")]
    prof = {p: overlap.loc[overlap["platform"] == p, "hour"].value_counts(normalize=True).reindex(range(24), fill_value=0).values
            for p in ["whatsapp", "instagram"]}
    corr = {lag: np.corrcoef(prof["whatsapp"], np.roll(prof["instagram"], lag))[0, 1] for lag in range(-12, 12)}
    best = max(corr, key=corr.get)
    say(f"Clock check (university phase, my messages, Instagram converted Pacific → Istanbul): hour profiles "
        f"of the two platforms correlate r={corr[0]:.2f} with no further shift; best alignment at "
        f"{best:+d} h (r={corr[best]:.2f}).", "")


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
    group_types(df)
    university_groups(df)
    platform_comparison(df)
    (RES / "summary.md").write_text("# Results summary (auto-generated by src/analysis.py)\n\n" + "\n".join(report), encoding="utf-8")
    print(f"\nwrote {RES / 'summary.md'} and figures to {FIG}")


if __name__ == "__main__":
    main()
