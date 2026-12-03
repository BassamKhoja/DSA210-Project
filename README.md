# From Classroom to Campus: 375k WhatsApp + Instagram Messages

**DSA210 – Introduction to Data Science · Term Project · Bassam Khoja**

I exported the WhatsApp and Instagram chats that covered my last years of secondary school and my first years of university: 18 chats, **374,894 messages**, Dec 2022 → Nov 2026. The question:

> **How did moving from secondary school to university change *when* and *how much* I talk to people?**

📓 **Step-by-step walkthrough:** [`analysis_walkthrough.ipynb`](analysis_walkthrough.ipynb) covers parsing, monthly volume, change-point detection, the hypothesis tests and the platform comparison, with an explanation of each step.

## TL;DR

| | Secondary school | University | |
|---|---:|---:|---|
| Messages I send per day, **WhatsApp only** | 24.8 | 10.7 | −57% |
| Messages I send per day, **WhatsApp + Instagram** | **26.2** | **53.7** | **+105%**, p ≈ 10⁻³¹ |
| Share of my university messages sent on Instagram | | 80% | |
| My messages sent 00:00–05:59 | 6.2% | **21.5%** | ×3.5 |
| My messages sent 06:00–11:59 | 13.5% | **7.6%** | mornings shrink |
| Messages in school-class groups (all senders) | 20,515 | 13 | the class groups went silent |

- **I didn't go quiet at university, I changed platforms.** Looking only at WhatsApp, my messaging seems to fall by more than half. With Instagram added it *doubles*. WhatsApp drops in Sep–Oct 2024 at exactly the moment Instagram takes off, and 80% of what I send at university goes through Instagram.
- **I text much later.** Over a fifth of my university messages are sent between midnight and 6 a.m., compared with 6% at school. 00:00–01:59 is now as busy as early afternoon.
- **My social circle moved** from class groups to a gaming group (`Gaming_1`, ×10) and to new university group chats on Instagram.

> ⚠️ The Instagram chats were chosen as *university* friendships, and only one of them goes back to school days. So the "+105%" is an upper bound. Section 7 and the limitations section explain why.

---

## 1. Data

| platform | chats | messages | sent by me | period |
|:--|--:|--:|--:|:--|
| WhatsApp | 7 | 211,595 | 24,575 | Dec 2022 → Nov 2026 |
| Instagram | 11 | 163,299 | 37,967 | Dec 2023 → Nov 2026 |
| **Total** | **18** | **374,894** | **62,542** | |

<details>
<summary>Per-chat breakdown</summary>

| chat | platform | type | messages | sent by me | active |
|:--|:--|:--|--:|--:|:--|
| Close_Friends_1 | WhatsApp | close friends | 127,084 | 15,369 | 2022-12 → 2026-11 |
| Gaming_1 | WhatsApp | friends / gaming | 59,599 | 6,020 | 2024-04 → 2026-11 ¹ |
| School_Class_1 | WhatsApp | school class | 13,384 | 512 | 2023-09 → 2026-11 |
| School_Class_2 | WhatsApp | school class | 7,153 | 1,355 | 2022-12 → 2026-11 |
| Gaming_2 | WhatsApp | friends / gaming | 2,815 | 374 | 2024-05 → 2026-10 |
| Friend_DM | WhatsApp | 1-on-1 | 1,557 | 945 | 2024-07 → 2026-10 |
| School_Class_3 | WhatsApp | school class | 3 | 0 | (history mostly cleared) |
| IG_group_A | Instagram | friends | 82,629 | 18,464 | 2025-01 → 2026-09 |
| IG_group_2 | Instagram | friends | 37,419 | 6,413 | 2024-09 → 2025-12 |
| IG_group_B | Instagram | friends | 9,112 | 2,006 | 2026-09 → 2026-11 |
| IG_group_C | Instagram | friends | 8,571 | 1,233 | 2024-11 → 2025-03 |
| IG_group_E | Instagram | friends | 6,009 | 1,976 | 2023-12 → 2026-11 |
| IG_DM_3 | Instagram | 1-on-1 | 5,215 | 2,622 | 2024-09 → 2026-11 |
| IG_group_D | Instagram | friends | 3,860 | 755 | 2024-11 → 2025-01 |
| IG_DM_1 | Instagram | 1-on-1 | 3,810 | 2,032 | 2024-09 → 2026-11 |
| IG_DM_2 | Instagram | 1-on-1 | 3,434 | 1,834 | 2026-02 → 2026-07 |
| IG_group_1 | Instagram | friends | 2,038 | 367 | 2025-03 → 2026-11 |
| IG_group_3 | Instagram | friends | 1,202 | 265 | 2024-10 → 2024-12 |

¹ I created the group on 13 Jan 2023, but the export contains no messages until 7 Apr 2024. The only 2023 lines are WhatsApp's own "encryption" and "group created" notices, which the parser drops on purpose as system lines.
</details>

**Sources**
- **WhatsApp:** *Export chat → Without media* (iOS format, `[d.mm.yyyy, hh:mm:ss] Sender: text`).
- **Instagram:** *Download your information → Messages* (HTML format).
- **Not counted as messages:** system lines such as "X liked a message", calls, people joining or leaving, and group renames (6,772 lines in total).

**Instagram time zone.** Instagram's HTML export writes times in **US Pacific time**, not my local time. Read as-is, my Instagram hour-of-day profile is *anti*-correlated with my WhatsApp profile (r = −0.34): it showed me most active at 4 a.m. and silent at 8 p.m. I tested several source → destination time-zone pairs. Treating the times as UTC gives negative correlations for every plausible home zone. Treating them as America/Los_Angeles, with daylight saving, and converting to **Europe/Istanbul**, where I lived, gives **r = 0.81**. The parser does that conversion, so every result below uses local Istanbul time.

**Privacy:** the raw exports are **not** in this repo (`data/` is git-ignored).
- **Senders** are pseudonymised (`me`, `P001`…) across both platforms before anything is saved.
- **Chats named after a person, and two groups with offensive names,** are published under neutral labels (`IG_DM_1`, `IG_group_1`…).
- **Which Instagram folders to include,** and their labels, are listed in a git-ignored config. [`instagram_chats.example.json`](instagram_chats.example.json) shows the format.
- **Only aggregate tables and charts** are published.

**Life phases** (set at the top of [`src/analysis.py`](src/analysis.py)):

- Secondary school: until graduation on **14 Jun 2024** (inclusive)
- Summer gap: 15 Jun – 18 Sep 2024 (left out of the before/after tests)
- University: from the first day on **19 Sep 2024**

Phases are assigned from each message's **timestamp**. The `era` column (`university` for the Instagram chats, `school_to_university` for WhatsApp) is a per-chat label and is *not* used to decide phases. 16,765 Instagram messages were sent before 19 Sep 2024, so they count as school or summer messages.

## 2. Monthly volume

![Monthly volume by chat](figures/01_monthly_volume_by_chat.png)

The school-class groups (green and red) stop at graduation. `Close_Friends_1` dominates the school years. At university, most volume is split between the `Gaming_1` gaming group (orange) and Instagram (pink).

![School vs friend groups](figures/02_school_vs_friends_share.png)

## 3. Finding the transition with no calendar

I took the mean number of messages *I* send per day in each month (log scale) and searched every possible split point for the one that minimises the squared error of a two-level model (a one-break change-point / binary-segmentation step).

![Change-point](figures/03_changepoint.png)

- **With both platforms, the break is in April 2024**, and it is a *rise*: 22.5 → 53.1 messages/day. The jump starts in my last months of school, carries through the summer, and peaks in my first university month, Oct 2024 (139 messages/day).
- **WhatsApp alone puts the break in October 2024, as a *drop*.** Section 7 shows that this drop was the platform switch.

## 4. Time of day

![Hour profile](figures/04_hour_profile_by_phase.png)

| phase | 00–05 | 06–11 | 12–17 | 18–23 |
|:--|--:|--:|--:|--:|
| Secondary school | 6.2% | 13.5% | 36.4% | 43.9% |
| University | **21.5%** | **7.6%** | 36.3% | 34.5% |

- **School:** activity peaks at 16:00 (after school) and 19:00.
- **University:** very little before 11:00. Midnight to 2 a.m. is as busy as early afternoon: 7.0%, 7.0% and 5.4% of my messages for the 00, 01 and 02 hours, against 7.3% at 13:00.

![Weekly rhythm](figures/05_weekday_hour_heatmap.png)

## 5. Hypothesis tests

All tests use only messages **I** sent, from both platforms, and compare secondary school with university (summer gap excluded).

| # | Hypothesis | Test | Result |
|---|---|---|---|
| H1 | The time-of-day distribution of my messages changed | χ² independence, phase × 4 time bins | χ² = 2,116, p < 10⁻³⁰⁰, Cramér's V = 0.19 → **supported** (small-to-moderate effect) |
| H2 | I text *later* at university | One-sided Mann-Whitney U on "owl hour" (00–05 counted as 24–29) | mean 17.2 → 18.7, p ≈ 10⁻²¹⁷ → **supported** |
| H3 | My daily message volume differs | Mann-Whitney U on messages/day (incl. zero days) | 26.2 → 53.7 per day, p ≈ 5·10⁻³² → **supported**, but the direction depends on including Instagram (section 7) |
| — | My messages got shorter | Mann-Whitney U on words/message | median 4 → 3, mean 5.9 → 4.3, p ≈ 10⁻⁶ → **supported** (small effect) |

The full auto-generated output is in [`results/summary.md`](results/summary.md).

## 6. School groups went silent

| chat | school phase | university phase |
|:--|--:|--:|
| School_Class_1 + School_Class_2 + School_Class_3 | 20,515 | 13 |
| Gaming_1 | 5,107 | 52,201 |
| Instagram (11 chats) | 3,336 | 146,534 |

## 7. WhatsApp vs Instagram

### Volume over time

![Platform volume over time](figures/07_platform_volume_over_time.png)

Before graduation, Instagram is almost absent: one group chat with a few hundred messages a month. In September 2024, the month university starts, Instagram explodes: my own Instagram messages go from ~60 in August to ~3,000 in September and ~4,000 in October. Over the same months my WhatsApp messages fall from ~900 to ~350 and then keep falling. From then on, Instagram carries most of my messages in 24 of the 27 months; the exceptions are Mar, Apr and Jun 2025.

### Total messages by platform

![Total by platform](figures/09_total_by_platform.png)

WhatsApp has more messages overall (211,595 vs 163,299), mostly from other people in the large school-era groups. Instagram holds **more of mine** (37,967 vs 24,575), even though it only really covers the university years.

### Does adding Instagram change the university picture?

![University with Instagram](figures/08_university_with_instagram.png)

| my own messages | WhatsApp only | WhatsApp + Instagram |
|:--|--:|--:|
| msgs/day – school | 24.8 | 26.2 |
| msgs/day – university | 10.7 | **53.7** |
| change school → university | −57% | **+105%** |
| days with ≥ 1 message – university | 61% | **97%** |
| late-night share (00–05) – university | 13.0% | **21.5%** |
| morning share (06–11) – university | 5.5% | 7.6% |
| detected change-point | Oct 2024 (drop) | Apr 2024 (rise) |

**Yes, for volume. The timing story holds either way.**

- **Volume reverses.** WhatsApp alone says I talk to people *less than half* as much at university. With both platforms, I talk *about twice* as much and almost every day. The October 2024 "drop" in the WhatsApp-only analysis was me moving my conversations to Instagram, not going quiet.
- **Timing gets stronger.** Both views agree that I text later at university and that mornings empty out. Instagram makes the late-night shift bigger: 21.5% of my messages after midnight, against 13.0% on WhatsApp alone. After the time-zone conversion, the hour profiles of the two platforms correlate at r = 0.81 in the university phase, so the late-night shift isn't produced by one platform alone.

The lesson for the project: **a single platform can give a misleading picture of someone's social life**, because conversations move between apps as social circles change.

## Limitations

- **Selection bias in the Instagram data.** I chose Instagram chats that matter for my *university* life. Only one of them (`IG_group_E`) has messages from school days, and I didn't include school-era Instagram chats. So Instagram volume in the school phase is understated, and the +105% is best read as an upper bound. The direction of the platform switch is still clear from figure 7: WhatsApp falls at the same time Instagram rises.
- **Time-zone conversion.** The Pacific → Istanbul conversion is inferred from the data (r = −0.34 → 0.81) and from the export's other timestamps, not stated by Instagram. After the conversion, the remaining best alignment is a 1-hour shift (r = 0.85). That could be a real difference in how I use the two apps, or a small residual offset.
- **Pseudonyms across platforms.** The same friend usually has different display names on WhatsApp and Instagram (often Latin vs Arabic script), so one person can get two pseudonyms. "134 distinct senders" overcounts people.
- **Survivorship:** I only have chats I'm still in. Groups I left are missing.
- **Group chats are mostly other people.** Only 16.7% of all messages are mine, which is why every test uses my own messages.
- **n = 1.** This describes my own habits and does not generalise to other students. The p-values treat messages as independent, which they aren't (they come in bursts), so read them as "this is a large, consistent difference", not as exact probabilities.

## Reproduce

```bash
python -m venv .venv
.venv/Scripts/activate            # Windows (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt

# WhatsApp: unzip each "WhatsApp Chat - <name>.zip" into data/raw/<name>/_chat.txt
# Instagram: copy the chosen folders from your_instagram_activity/messages/inbox/
#            into data/raw/instagram/, and list them in data/instagram_chats.json
#            (format: instagram_chats.example.json)
python src/parse_chats.py         # -> data/processed/messages.pkl (pseudonymised, git-ignored)
python src/analysis.py            # -> figures/*.png, results/summary.md

# or run the whole thing as a notebook (same figures, with explanations):
jupyter nbconvert --to notebook --execute --inplace analysis_walkthrough.ipynb
```

```
analysis_walkthrough.ipynb   step-by-step notebook (reuses the code in src/)
src/parse_chats.py           WhatsApp parsing + merging both platforms + pseudonyms
src/parse_instagram.py       Instagram HTML parsing + Pacific → Istanbul time conversion
src/analysis.py              charts, change-point detection, hypothesis tests, platform comparison
figures/                     charts used above
results/summary.md           all numbers in this README
```
