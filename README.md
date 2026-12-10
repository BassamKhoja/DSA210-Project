# From Classroom to Campus: 375k WhatsApp + Instagram Messages

**DSA210 – Introduction to Data Science · Term Project · Bassam Khoja**

I exported the WhatsApp and Instagram chats that covered my last years of secondary school and my first years of university: 18 chats, **374,894 messages**, Dec 2022 → Nov 2026. The question:

> **How did moving from secondary school to university change *when* and *how much* I talk to people?**

📓 **Step-by-step walkthrough:** [`analysis_walkthrough.ipynb`](analysis_walkthrough.ipynb) covers parsing, monthly volume, change-point detection, the hypothesis tests, the platform comparison and the external-events analysis, with an explanation of each step.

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
- **Ramadan shows up in my clock.** In all six Ramadan comparisons, the hour-of-day profile shifts away from daytime (my 09:00–16:59 share drops from 38% to 29%; Holm p < 10⁻¹³). Sports show up in the gaming chats, which get busier during F1 races, Barcelona matches and UCL knockouts, but not in my own overall messaging (section 8).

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

**Privacy:** the raw exports are **not** in this repo (`data/` is git-ignored, except the public event calendars in `data/external/`).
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

## 8. External events and calendar

Do things that happen *outside* the chats line up with how much and when we text? I follow football (FC Barcelona) and F1, play EA FC, fast during Ramadan, and my friends travel during university breaks. So I built public event calendars ([`data/external/`](data/external), made by [`src/build_calendars.py`](src/build_calendars.py)) and tested five families of hypotheses in [`src/events.py`](src/events.py). All times are Istanbul local time, the same clock as the messages.

**How the tests work**

- **Every test runs 6 ways:** WhatsApp, Instagram and both combined, each for *my* messages and for *all* messages. Match windows also run on the two gaming chats (`Gaming_1` + `Gaming_2`, WhatsApp only).
- **Multiple testing:** 76 tests in total. **All p-values below are Holm-corrected over all 76 together** (Holm controls the family-wise error rate like Bonferroni, but is less conservative).
- **Effect sizes:** rank-biserial r (−1…+1, 0 = no difference) for count comparisons, Cramér's V for distributions, % change for the regression.
- **These are associations, not causes.** Each family has confounds, which are listed below and in the limitations.

| # | Test | Comparison | Strongest result | Effect | Holm p |
|---|---|---|---|---|---|
| 1 | Match / race windows | start → +2 h vs the same weekday and hour 1–3 weeks earlier or later | Gaming chats, all senders, during **Barcelona** matches: 25.9 vs 12.4 msgs per window | r = +0.22 | 0.006 |
| | | | Gaming chats, **my** messages, during **UCL knockouts**: 6.1 vs 0.9 | r = +0.18 | 0.006 |
| | | | WhatsApp, all senders, during **F1 races**: 54.8 vs 16.9 | r = +0.25 | 0.024 |
| | | | My messages, combined, any sport | \|r\| ≤ 0.04 | ≥ 0.9 (n.s.) |
| 2 | EA FC / F1 game release | gaming chats, 14 days after vs 14 days before | EA FC (3 releases): 29.9 vs 68.3 msgs/day | r = −0.25 | 1 (n.s.) |
| 3 | Ramadan hour profile | Ramadan days vs ±4 weeks around it, same life phase, Eid excluded | My messages, combined: daytime share **37.8% → 29.0%**, 00–05 share 16.0% → 20.2% | V = 0.08 | 4 × 10⁻¹⁴ |
| | | | All messages, combined: 00–05 share 12.9% → 23.5% | V = 0.15 | < 10⁻³⁰⁰ |
| 3 | Eid days | Eid al-Fitr / al-Adha days vs ±7 neighbouring days | My messages, combined: 56.5 vs 37.6 msgs/day | r = +0.22 | 1 (n.s.) |
| 4 | Breaks: volume | regression `log(1+msgs/day) ~ break + platform + weekend` (HC3 SE), university era | All messages: **−22%** on break days (95% CI −33% … −9%) | −22% | 0.10 (n.s.) |
| | | | My messages: +8% (CI −6% … +24%) | +8% | 1 (n.s.) |
| 4 | Breaks: late night | share of messages 00:00–05:59, break vs semester | My messages, combined: **19.1% (break) vs 23.2% (semester)** | φ = 0.05 | 7 × 10⁻²² |
| 5 | Script mix | Arabic-script vs Latin-only text, school vs university | All senders, WhatsApp: Arabic-script share **9.3% → 0.9%** | V = 0.18 | < 10⁻³⁰⁰ |
| | | | My messages, combined: 1.6% → 1.4% | V = 0.01 | 1 (n.s.) |

The full table, with all 76 rows, n, raw and corrected p, is in [`results/events_summary.md`](results/events_summary.md). 19 of the 76 tests are significant after correction.

### 8.1 Matches and races

![Event windows](figures/10_event_windows.png)

- **My overall messaging doesn't change during matches or races.** Across all my chats (WhatsApp, Instagram or both), my effect sizes are small (|r| ≤ 0.11), and none survive correction. The exception is inside the gaming group, where I post more during UCL knockouts.
- **The gaming group does change.** `Gaming_1` is a football and F1 group, and it gets busier during Barcelona games (×2.1), UCL knockouts and F1 races (×6.3 by mean). The F1 effect comes from a few very busy race windows (the group watches races together), so the rank-based effect (r = +0.21, Holm p = 0.05) is much smaller than the ×6 ratio of means suggests.
- **Euro 2024 is the opposite.** The tournament overlapped with graduation and the start of summer, and the chats were quieter during matches. This is a timing confound, not evidence that football makes us quiet.
- **Method:** each event window is compared with up to 6 windows at the same weekday and hour, 1–3 weeks before and after, skipping any that overlap another event of the same type. The test is a within-event permutation test (10,000 shuffles of which window is the "event"). A plain Wilcoxon on *event vs mean of controls* would be biased here: a single sparse 2-hour count is 0 much more often than an average of six, which pushes the result towards "fewer messages during events".

### 8.2 Game releases

![Game releases](figures/14_game_release_window.png)

There is no release effect. Gaming_1 only has messages from April 2024, which leaves 3 EA FC releases (FC 25, 26, 27) and 2 F1 releases (F1 24, F1 25). Activity is spiky on both sides of release day, and nothing survives correction. With n = 3 and n = 2, this test has little power.

### 8.3 Ramadan and Eid

![Ramadan hour profile](figures/11_ramadan_hour_profile.png)

- **In every Ramadan comparison, the daytime share falls.** My 09:00–16:59 share drops from 37.8% to 29.0%. At university, the late morning (10–12) almost disappears and a peak appears at 17:00. At school, more messages fall at 22:00 and around 01:00–03:00 (*suhoor* time). All six profile tests are significant after correction (V = 0.08–0.20).
- **Late night isn't uniformly higher.** It rises on WhatsApp (my 00–05 share: 6% → 18%), but on Instagram it is *lower* during Ramadan (34% → 23%). The comparison weeks around the 2025 and 2026 Ramadans fall partly in the Jan–Feb winter break, when nights are different anyway.
- **Eid days are not detectably different** from the week either side. Volume is somewhat higher (56.5 vs 37.6 of my messages a day), but this rests on 28 days, and Holm p = 1.

### 8.4 University breaks

![Breaks vs semester](figures/12_breaks_vs_semester.png)

- **Breaks are only defined from Sep 2024**, so they don't get mixed up with the school → university switch.
- **Platform is a control.** Instagram has ~4× more of my messages per day than WhatsApp at university, so the regression includes a platform term and a weekend term.
- **Volume:** with those controls, my own volume doesn't change during breaks (+8%, n.s.). All-sender volume is about 22% lower (consistent with friends travelling), but that doesn't survive correction (Holm p = 0.10).
- **Late nights are *less* common in breaks** (19% vs 23% of my messages after midnight; on WhatsApp 8% vs 17%). One reading: the 2 a.m. messaging is a *semester* habit, tied to university schedules, not a holiday one.

### 8.5 Language / script mix

![Script share](figures/13_language_share.png)

- **Classifier:** each text message is put in one of three groups by Unicode ranges: Arabic script (U+0600–06FF and the Arabic supplement / presentation-form blocks), Latin (A–Z plus accented Latin), or mixed. Media, deleted messages and emoji-only messages are skipped.
- **I write almost entirely in Latin script** (~98–99%) in both phases.
- **What changed is *other people's* Arabic.** Arabic script made up 10% of other senders' WhatsApp messages at school, mostly in late 2023 to spring 2024, and is about 1% at university. This is a change in *who* I talk to (school class groups vs friend groups), not in how I write.
- **Arabizi isn't captured.** Arabic written in Latin letters ("7abibi", "inshallah") counts as Latin, so the classifier measures *script*, not *language*.

### 8.6 What can and can't be concluded

- **Associations, not causes.** None of these designs randomise anything. Events cluster with other things that change messaging:
  - Euro 2024 coincides with graduation.
  - Ramadan moves ~11 days earlier each year, so it falls in different months and partly in breaks.
  - Breaks overlap with Instagram's growth.
- **Bursty messages.** Messages are not independent: conversations come in bursts. The window and daily tests (families 1, 2, 4) work at the window or day level, but the hour-profile and script tests (families 3, 5) count messages, so their p-values are far too small in absolute terms. Read their effect sizes (V ≈ 0.05–0.2: small to moderate), not the tiny p-values.

### Sources (external calendars)

| file | content | source | verification |
|---|---|---|---|
| `f1_races.csv` | 115 F1 Grands Prix 2022–2026, race start (UTC → Istanbul) | Jolpica F1 API (Ergast successor) `https://api.jolpi.ca/ergast/f1/<year>.json` | spot-checked against Wikipedia race pages: 2023 Azerbaijan GP 15:00 UTC+4, 2025 Australian GP 15:00 UTC+11 (scheduled) |
| `football_matches.csv` | Barcelona La Liga 2022-23 → 2026-27 | [openfootball/football.json](https://github.com/openfootball/football.json) (`es.1.json`, Spanish local time) | El Clásico 26 Oct 2024 21:00 CEST matches the [Wikipedia season page](https://en.wikipedia.org/wiki/2024%E2%80%9325_Real_Madrid_CF_season) |
| | UCL: Barcelona matches + all knockout matches 2022-23 → 2025-26 | [openfootball/champions-league](https://github.com/openfootball/champions-league) (`cl.txt`, CET/CEST) | finals 2023 and 2025 and the Barça–Inter semi-final (30 Apr 2025, 21:00 CEST) match Wikipedia ([2023 final](https://en.wikipedia.org/wiki/2023_UEFA_Champions_League_final), [2025 final](https://en.wikipedia.org/wiki/2025_UEFA_Champions_League_final), [2024-25 knockout phase](https://en.wikipedia.org/wiki/2024%E2%80%9325_UEFA_Champions_League_knockout_phase)) |
| | Euro 2024 (51 matches) | [openfootball/euro.json](https://github.com/openfootball/euro.json) (German local time) | final 14 Jul 2024 21:00 CEST matches [Wikipedia](https://en.wikipedia.org/wiki/UEFA_Euro_2024_final) |
| | World Cup 2026 (104 matches) | [openfootball/worldcup.json](https://github.com/openfootball/worldcup.json) (explicit UTC offsets) | opening date 11 Jun 2026 matches [Wikipedia](https://en.wikipedia.org/wiki/2026_FIFA_World_Cup) (kick-off time not independently confirmed) |
| `religious_calendar.csv` | Ramadan, Eid al-Fitr (3 days), Eid al-Adha (4 days), 2023–2026 | Diyanet: [2023 official holidays](https://vakithesaplama.diyanet.gov.tr/icerik.php?icerik=155), [Hijri calendar](https://namazvakitleri.diyanet.gov.tr/tr-TR/dini-gunler); [timeanddate Turkey holidays](https://www.timeanddate.com/holidays/turkey/2024) | every Eid date confirmed by two sources (Diyanet or timeanddate + the Diyanet-method calculation from [api.aladhan.com](https://aladhan.com/islamic-calendar-api)). Ramadan 2026 = **19 Feb** per Diyanet (the calculation said 18 Feb). Ramadan 2023 start (23 Mar) rests on the Diyanet-method calculation only. Per-row notes are in the CSV. |
| `game_releases.csv` | EA Sports FC 24–27, F1 23–25 | Wikipedia infoboxes ([FC 25](https://en.wikipedia.org/wiki/EA_Sports_FC_25), [FC 26](https://en.wikipedia.org/wiki/EA_Sports_FC_26), [F1 25](https://en.wikipedia.org/wiki/F1_25) …) | no F1 26 exists: the page redirects to F1 25 |
| `university_breaks.csv` | winter (Jan–Feb) and summer (15 Jun – 30 Sep) breaks 2025 and 2026 | self-reported | applied from Sep 2024 only |

## Limitations

- **Selection bias in the Instagram data.** I chose Instagram chats that matter for my *university* life. Only one of them (`IG_group_E`) has messages from school days, and I didn't include school-era Instagram chats. So Instagram volume in the school phase is understated, and the +105% is best read as an upper bound. The direction of the platform switch is still clear from figure 7: WhatsApp falls at the same time Instagram rises.
- **Time-zone conversion.** The Pacific → Istanbul conversion is inferred from the data (r = −0.34 → 0.81) and from the export's other timestamps, not stated by Instagram. After the conversion, the remaining best alignment is a 1-hour shift (r = 0.85). That could be a real difference in how I use the two apps, or a small residual offset.
- **Pseudonyms across platforms.** The same friend usually has different display names on WhatsApp and Instagram (often Latin vs Arabic script), so one person can get two pseudonyms. "134 distinct senders" overcounts people.
- **Survivorship:** I only have chats I'm still in. Groups I left are missing.
- **Group chats are mostly other people.** Only 16.7% of all messages are mine, which is why every test uses my own messages.
- **Event calendars are incomplete.** The calendars leave out Copa del Rey and Supercopa matches, and Barcelona's 2026-27 Champions League games (openfootball hasn't published them). Five La Liga games in Oct–Nov 2026 have no confirmed kick-off time and are excluded. All of this makes the match effects harder to detect, not easier.
- **"Break" dates are self-reported** and approximate ("roughly Jan–Feb and mid-June to end of September"). Breaks also overlap with platform growth, which is why the break regression controls for platform.
- **Ramadan moves through the seasons** (~11 days earlier each year). Its comparison weeks are partly in the winter break in 2025 and 2026, and partly at exam time in other years. So the Ramadan effect is mixed with term-calendar effects.
- **Script ≠ language.** Arabic typed in Latin letters (Arabizi) is counted as Latin, so the "Arabic share" is a lower bound on how much Arabic is used.
- **76 more tests.** The event tests are Holm-corrected together, but not together with the 3 tests in section 5. Message-level tests (Ramadan profile, late-night share, script mix) treat bursty messages as independent, so their p-values are much too small. Their effect sizes are the meaningful part.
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
python src/build_calendars.py     # -> data/external/*.csv (public calendars, already committed)
python src/events.py              # -> figures/10-14, results/events_summary.md, results/events_tests.csv

# or run the whole thing as a notebook (same figures, with explanations):
jupyter nbconvert --to notebook --execute --inplace analysis_walkthrough.ipynb
```

```
analysis_walkthrough.ipynb   step-by-step notebook (reuses the code in src/)
src/parse_chats.py           WhatsApp parsing + merging both platforms + pseudonyms
src/parse_instagram.py       Instagram HTML parsing + Pacific → Istanbul time conversion
src/analysis.py              charts, change-point detection, hypothesis tests, platform comparison
src/build_calendars.py       downloads / writes the external event calendars (section 8)
src/events.py                event, Ramadan, break and script-mix tests with Holm correction
data/external/               public event calendars (CSV, Istanbul time) — the only committed data
figures/                     charts used above
results/summary.md           numbers for sections 1–7
results/events_summary.md    all 76 event tests (section 8)
```
