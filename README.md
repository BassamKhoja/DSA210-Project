# From Classroom to Campus: 365k WhatsApp + Instagram Messages

**DSA210 – Introduction to Data Science · Term Project · Bassam Khoja**

I exported the WhatsApp and Instagram chats that covered my last years of secondary school and my first years of university: 16 chats, **365,451 messages**, Dec 2022 → Nov 2026. The question:

> **How did moving from secondary school to university change *when* and *how much* I talk to people?**

📓 **Step-by-step walkthrough:** [`analysis_walkthrough.ipynb`](analysis_walkthrough.ipynb) covers parsing, monthly volume, change-point detection, the hypothesis tests, the platform comparison and the script mix, with an explanation of each step.

## TL;DR

| | Secondary school | University | |
|---|---:|---:|---|
| Messages I send per day, **WhatsApp only** | 24.8 | 10.7 | −57% |
| Messages I send per day, **WhatsApp + Instagram** | **24.8** | **50.9** | **+105%**, p ≈ 6·10⁻³⁴ |
| Share of my university messages sent on Instagram | | 79% | |
| My messages sent 00:00–05:59 | 6.2% | **20.4%** | ×3.3 |
| My messages sent 06:00–11:59 | 13.6% | **7.9%** | mornings shrink |
| Messages in school-class groups (all senders) | 20,515 | 13 | the class groups went silent |

- **WhatsApp alone understates my university messaging, because my new university friend groups are on Instagram.** Looking only at WhatsApp, my messaging seems to fall by more than half. Counting the Instagram groups too, I send about *twice* as many messages a day as at school. 79% of what I send at university goes through Instagram.
- **I text much later.** A fifth of my university messages are sent between midnight and 6 a.m., compared with 6% at school. Midnight and 1 a.m. are now nearly as busy as the busiest afternoon hour.
- **My social circle moved** from class groups to a gaming group (`Gaming_1`, ×10) and to new university group chats on Instagram.

> ℹ️ All 9 Instagram chats began in September 2024, when university started, so the school-phase numbers are WhatsApp only.

---

## 1. Data

The project uses **only my own WhatsApp and Instagram exports**: no external or public data.

| platform | chats | messages | sent by me | period |
|:--|--:|--:|--:|:--|
| WhatsApp | 7 | 211,595 | 24,575 | Dec 2022 → Nov 2026 |
| Instagram | 9 | 153,856 | 34,157 | Sep 2024 → Nov 2026 |
| **Total** | **16** | **365,451** | **58,732** | |

<details>
<summary>Per-chat table</summary>

| chat | platform | type | messages | sent by me | active |
|:--|:--|:--|--:|--:|:--|
| Close_Friends_1 | WhatsApp | close friends | 127,084 | 15,369 | 2022-12 → 2026-11 |
| Gaming_1 | WhatsApp | friends / gaming | 59,599 | 6,020 | 2024-04 → 2026-11 ¹ |
| School_Class_1 | WhatsApp | school class | 13,384 | 512 | 2023-09 → 2026-11 |
| School_Class_2 | WhatsApp | school class | 7,153 | 1,355 | 2022-12 → 2026-11 |
| Gaming_2 | WhatsApp | friends / gaming | 2,815 | 374 | 2024-05 → 2026-10 |
| Friend_DM | WhatsApp | 1-on-1 | 1,557 | 945 | 2024-07 → 2026-10 |
| School_Class_3 | WhatsApp | school class | 3 | 0 | (history mostly cleared) |
| IG_group_2 | Instagram | friends | 82,629 | 18,464 | 2025-01 → 2026-09 |
| University_Group_2 ("University_Group_2") | Instagram | friends | 37,419 | 6,413 | 2024-09 → 2025-12 |
| IG_group_3 | Instagram | friends | 9,112 | 2,006 | 2026-09 → 2026-11 |
| IG_group_4 | Instagram | friends | 8,571 | 1,233 | 2024-11 → 2025-03 |
| IG_DM_2 | Instagram | 1-on-1 | 5,215 | 2,622 | 2024-09 → 2026-11 |
| IG_group_5 | Instagram | friends | 3,860 | 755 | 2024-11 → 2025-01 |
| IG_DM_1 | Instagram | 1-on-1 | 3,810 | 2,032 | 2024-09 → 2026-11 |
| IG_group_1 | Instagram | friends | 2,038 | 367 | 2025-03 → 2026-11 |
| University_Group_7 ("University_Group_7") | Instagram | friends | 1,202 | 265 | 2024-10 → 2024-12 |

¹ I created the group on 13 Jan 2023, but the export contains no messages until 7 Apr 2024. The only 2023 lines are WhatsApp's own "encryption" and "group created" notices, which the parser drops on purpose as system lines.
</details>

**Sources**
- **WhatsApp:** *Export chat → Without media* (iOS format, `[d.mm.yyyy, hh:mm:ss] Sender: text`).
- **Instagram:** *Download your information → Messages* (HTML format).
- **Not counted as messages:** system lines such as "X liked a message", calls, people joining or leaving, and group renames (6,465 lines in total).

**Instagram time zone.** Instagram's HTML export writes times in **US Pacific time**, not my local time. Read as-is, my Instagram hour-of-day profile is *anti*-correlated with my WhatsApp profile (r = −0.37): it showed me most active at 4 a.m. and silent at 8 p.m. I tested several source → destination time-zone pairs. Treating the times as UTC gives negative correlations for every plausible home zone. Treating them as America/Los_Angeles, with daylight saving, and converting to **Europe/Istanbul**, where I lived, gives **r = 0.84**. The parser does that conversion, so every result below uses local Istanbul time.

**Privacy:** the raw exports are **not** in this repo (`data/` is git-ignored).
- **Senders** are pseudonymised (`me`, `P001`…) across both platforms before anything is saved.
- **No real names or chat titles of private chats are published.** One-on-one chats and Instagram groups are published under neutral labels (`Friend_DM`, `IG_DM_1`, `IG_group_1`…). Two groups have descriptive labels (`University_Group_2`, `University_Group_7`).
- **Which Instagram folders to include,** and their labels, are listed in a git-ignored config. [`instagram_chats.example.json`](instagram_chats.example.json) shows the format.
- **Only aggregate tables and charts** are published.

**Life phases** (set at the top of [`src/analysis.py`](src/analysis.py)):

- Secondary school: until graduation on **14 Jun 2024** (inclusive)
- Summer gap: 15 Jun – 18 Sep 2024 (left out of the before/after tests)
- University: from the first day on **19 Sep 2024**

Phases are assigned from each message's **timestamp**. The `era` column (`university` for the Instagram chats, `school_to_university` for WhatsApp) is a per-chat label and is *not* used to decide phases. No Instagram message falls in the school phase. 11,805 Instagram messages were sent in the two weeks before term (3–18 Sep 2024), so they count as summer-gap messages.

## 2. Monthly volume

![Monthly volume by chat](figures/01_monthly_volume_by_chat.png)

The school-class groups (green and red) stop at graduation. `Close_Friends_1` dominates the school years. At university, most volume is split between the `Gaming_1` gaming group (orange) and Instagram (pink).

![School vs friend groups](figures/02_school_vs_friends_share.png)

## 3. Finding the transition with no calendar

I took the mean number of messages *I* send per day in each month (log scale) and searched every possible split point for the one that minimises the squared error of a two-level model (a single change-point, the first step of binary segmentation).

![Change-point](figures/03_changepoint.png)

- **With both platforms, the change-point is in April 2024**, and it is a *rise*: 21.4 → 49.8 messages/day. April 2024 is when the `Gaming_1` gaming group starts on WhatsApp. Volume then climbs with the new Instagram groups and peaks in my first university month, Oct 2024 (138 messages/day).
- **WhatsApp alone puts the change-point in October 2024, as a *drop*.** Section 7 shows why: from then on, most of my messages go to the new Instagram groups.

## 4. Time of day

![Hour profile](figures/04_hour_profile_by_phase.png)

| phase | 00–05 | 06–11 | 12–17 | 18–23 |
|:--|--:|--:|--:|--:|
| Secondary school | 6.2% | 13.6% | 37.1% | 43.1% |
| University | **20.4%** | **7.9%** | 36.6% | 35.2% |

- **School:** activity peaks at 19:00 and 16:00 (after school).
- **University:** very little before 11:00. Midnight and 1 a.m. are nearly as busy as the busiest afternoon hour: 6.8% and 6.7% of my messages for the 00 and 01 hours, against 7.3% at 13:00.

![Weekly rhythm](figures/05_weekday_hour_heatmap.png)

## 5. Hypothesis tests

All tests use only messages **I** sent, from both platforms, and compare secondary school with university (summer gap excluded).

| # | Hypothesis | Test | Result |
|---|---|---|---|
| H1 | The time-of-day distribution of my messages changed | χ² independence, phase × 4 time bins | χ² = 1,750, p < 10⁻³⁰⁰, Cramér's V = 0.18 → **supported** (small-to-moderate effect) |
| H2 | I text *later* at university | One-sided Mann-Whitney U on "owl hour" (00–05 counted as 24–29) | mean 17.1 → 18.5, p ≈ 7·10⁻¹⁸⁷ → **supported** |
| H3 | My daily message volume differs | Mann-Whitney U on messages/day (incl. zero days) | 24.8 → 50.9 per day, p ≈ 6·10⁻³⁴ → **supported**, but the direction depends on including Instagram (section 7) |
| — | My messages got shorter | Mann-Whitney U on words/message | median 4 → 3, mean 6.0 → 4.3, p ≈ 2·10⁻¹¹ → **supported** (small effect) |

The full auto-generated output is in [`results/summary.md`](results/summary.md).

## 6. School groups went silent

| chat | school phase | university phase |
|:--|--:|--:|
| School_Class_1 + School_Class_2 + School_Class_3 | 20,515 | 13 |
| Gaming_1 | 5,107 | 52,201 |
| Instagram (9 chats) | 0 | 142,051 |

## 7. WhatsApp vs Instagram

### Volume over time

![Platform volume over time](figures/07_platform_volume_over_time.png)

None of the Instagram chats exists before September 2024. When university starts, the new Instagram groups take off: my own Instagram messages go from 0 in August to ~2,900 in September and ~3,900 in October. Over the same months my WhatsApp messages fall from ~900 to ~350 and then keep falling. From then on, Instagram carries most of my messages in 24 of the 27 months; the exceptions are Mar, Apr and Jun 2025.

### Total messages by platform

![Total by platform](figures/09_total_by_platform.png)

WhatsApp has more messages overall (211,595 vs 153,856), mostly from other people in the large school-era groups. Instagram holds **more of mine** (34,157 vs 24,575), even though it only covers the university years.

### Does adding Instagram change the university picture?

![University with Instagram](figures/08_university_with_instagram.png)

| my own messages | WhatsApp only | WhatsApp + Instagram |
|:--|--:|--:|
| msgs/day – school | 24.8 | 24.8 |
| msgs/day – university | 10.7 | **50.9** |
| change school → university | −57% | **+105%** |
| days with ≥ 1 message – university | 61% | **97%** |
| late-night share (00–05) – university | 13.0% | **20.4%** |
| morning share (06–11) – university | 5.5% | 7.9% |
| detected change-point | Oct 2024 (drop) | Apr 2024 (rise) |

**Yes, for volume. The timing story holds either way.**

- **Volume reverses.** WhatsApp alone says I talk to people *less than half* as much at university. That understates my messaging, because my new university friend groups are on Instagram. Counting them, I send about *twice* as many messages a day as at school, on almost every day. The October 2024 "drop" in the WhatsApp-only analysis reflects where my new friendships happen, not me going quiet.
- **Timing gets stronger.** Both views agree that I text later at university and that mornings empty out. Instagram makes the late-night shift bigger: 20.4% of my messages after midnight, against 13.0% on WhatsApp alone. After the time-zone conversion, the hour profiles of the two platforms correlate at r = 0.84 in the university phase, so the late-night shift isn't produced by one platform alone.

The lesson for the project: **a single platform can give a misleading picture of someone's social life**, because new social circles can form on a different app.

## 8. Language / script mix

![Script share](figures/10_language_share.png)

[`src/language.py`](src/language.py) classifies each text message by Unicode ranges as **Arabic script** (U+0600–06FF and the Arabic supplement / presentation-form blocks), **Latin** (A–Z plus accented Latin), or **mixed**. Media, deleted messages and emoji-only messages are skipped. A χ² test compares the mix in school and at university, for WhatsApp and for both platforms combined, for my messages and for all senders. Instagram can't be compared on its own because it has no school-phase messages. The 4 p-values are Holm-corrected together.

| | Arabic-script share, school | university | Cramér's V | Holm p |
|---|--:|--:|--:|--:|
| **All senders, WhatsApp** | **9.3%** | **0.9%** | 0.18 | < 10⁻³⁰⁰ |
| All senders, both platforms | 9.3% | 1.1% | 0.20 | < 10⁻³⁰⁰ |
| My messages, WhatsApp | 1.6% | 0.6% | 0.05 | 2·10⁻⁹ |
| My messages, both platforms | 1.6% | 1.5% | 0.01 | 0.30 (n.s.) |

- **I write almost entirely in Latin script** (98–99%) in both phases, and my overall Arabic share doesn't change significantly.
- **What changed is *other people's* Arabic.** In the school-era WhatsApp groups, about 10% of other senders' messages contained Arabic script, mostly between autumn 2023 and spring 2024. At university it is about 1%. This reflects a change in *who* I talk to (school class groups vs friend groups), not in how I write.
- **Script is not language:** Arabic written in Latin letters ("7abibi", "inshallah") counts as Latin, so this measures script, not language.

The full table is in [`results/language_summary.md`](results/language_summary.md).

## Limitations

- **Time-zone conversion.** The Pacific → Istanbul conversion is inferred from the data (r = −0.37 → 0.84) and from the export's other timestamps, not stated by Instagram. After the conversion, the best alignment is a further 1-hour shift (r = 0.86). That could be a real difference in how I use the two apps, or a small residual offset.
- **Pseudonyms across platforms.** The same friend usually has different display names on WhatsApp and Instagram (often Latin vs Arabic script), so one person can get two pseudonyms. "128 distinct senders" overcounts people.
- **Survivorship:** I only have chats I'm still in. Groups I left are missing.
- **Group chats are mostly other people.** Only 16.1% of all messages are mine, which is why every hypothesis test uses my own messages.
- **Script ≠ language.** Arabizi (Arabic typed in Latin letters) counts as Latin, so the Arabic share is a lower bound on how much Arabic is used.
- **n = 1.** This describes my own habits and does not generalise to other students. The p-values treat messages as independent, which they aren't (they come in bursts), so read them as "this is a large, consistent difference", not as exact probabilities.

## Reproduce

```bash
python -m venv .venv
.venv/Scripts/activate            # Windows (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt

# WhatsApp: unzip each "WhatsApp Chat - <name>.zip" into data/raw/<folder>/_chat.txt,
#           with the folder names listed in CHAT_LABELS in src/parse_chats.py
# Instagram: copy the chosen folders from your_instagram_activity/messages/inbox/
#            into data/raw/instagram/, and list them in data/instagram_chats.json
#            (format: instagram_chats.example.json)
python src/parse_chats.py         # -> data/processed/messages.pkl (pseudonymised, git-ignored)
python src/analysis.py            # -> figures/01-09, results/summary.md
python src/language.py            # -> figures/10_language_share.png, results/language_summary.md

# or run the whole thing as a notebook (same figures, with explanations):
jupyter nbconvert --to notebook --execute --inplace analysis_walkthrough.ipynb
```

```
analysis_walkthrough.ipynb   step-by-step notebook (reuses the code in src/)
src/parse_chats.py           WhatsApp parsing + merging both platforms + pseudonyms
src/parse_instagram.py       Instagram HTML parsing + Pacific → Istanbul time conversion
src/analysis.py              charts, change-point detection, hypothesis tests, platform comparison
src/language.py              Arabic vs Latin script mix
figures/                     charts used above
results/summary.md           numbers for sections 1–7
results/language_summary.md  script-mix tests (section 8)
```
