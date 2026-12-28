# From Classroom to Campus: 374k WhatsApp + Instagram Messages

**DSA210 – Introduction to Data Science · Term Project · Bassam Khoja**

I exported 17 group and one-on-one chats from WhatsApp and Instagram: **373,530 messages**, Dec 2022 → Nov 2026, covering my last years of secondary school and my first years of university. Each chat belongs to one of four **group types**:

- **School chats:** two WhatsApp class groups (`School_Class_1`, `School_Class_2`) and three 1-on-1 chats with school friends (`School_DM_1`–`3`)
- **Close friends:** one WhatsApp group (`Close_Friends_1`)
- **Gaming friends:** two WhatsApp groups (`Gaming_1`, `Gaming_2`)
- **University friends:** four friend groups on Instagram (`University_Main_Friend_Group`, `University_1st_Year_Friends`, `University_Friend_Group_2`, `University_Close_1st_Year_Group`) and two 1-on-1 chats (`University_DM_1`–`2`)

The question:

> **How did moving from secondary school to university change *when* and *how much* I talk to people, and *with which group*?**

At school my friends were on WhatsApp. At university my friend groups are on Instagram (and on Snapchat, which is not in the data). So each phase is measured on the platform where my social life was at the time. The platform follows the people, and that move is part of the story.

📓 **Step-by-step walkthrough:** [`analysis_walkthrough.ipynb`](analysis_walkthrough.ipynb) covers parsing, monthly volume, change-point detection, the hypothesis tests, the group-type comparison, the platform comparison and the script mix, with an explanation of each step.

## TL;DR

| | Secondary school | University | |
|---|---:|---:|---|
| **Messages I send per day**, across the platform where my friends were (WhatsApp + Instagram) | **32.8** | **49.9** | **+52%**, p ≈ 2·10⁻¹³ |
| Where my messages went: per day on WhatsApp | 32.8 | 9.8 | −70%: my university friend groups are on Instagram |
| Where my messages went: share sent to university friends (Instagram) | | 80.5% | |
| My messages sent 00:00–05:59 | 7.3% | **20.5%** | ×2.8 |
| My messages sent 06:00–11:59 | 12.1% | **8.0%** | mornings shrink |
| Messages in the two school class groups (all senders) | 20,515 | 10 | the class groups went silent |
| Messages in the three 1-on-1 chats with school friends (both sides) | 9,172 | 161 | nearly stopped: one chat ended before graduation, two had a few later messages |

- **I message more at university.** My messaging across the platform where my friends were goes from 32.8 to 49.9 messages a day, *52% more* than at school.
- **The conversations moved apps with the people.** WhatsApp carries all of my school-phase messages in this data, but only about a fifth of my university ones, and none to my university friend groups, because those are on Instagram. About 80% of what I send at university goes there.
- **I text much later.** A fifth of my university messages are sent between midnight and 6 a.m., compared with 7% at school. Midnight and 1 a.m. are now nearly as busy as the busiest afternoon hour.
- **My social circle moved.** At school, 55% of my messages went to my close friends and 35% to school chats. At university, the school class groups are silent, the 1-on-1 chats with school friends have nearly stopped, the gaming group (started April 2024) has become one of my main chats, and the university friend groups on Instagram carry most of the volume. The gaming and university groups are also the late-night ones.

> ℹ️ None of the Instagram chats has messages before 3 Sep 2024, so the school-phase numbers are WhatsApp only.

---

## 1. Data

The project uses **only my own WhatsApp and Instagram exports**: no external or public data.

| group type | platform | chats | messages | sent by me | my share | period |
|:--|:--|--:|--:|--:|--:|:--|
| School chats ¹ | WhatsApp | 5 | 30,176 | 6,455 | 21.4% | Dec 2022 → Nov 2026 |
| Close friends | WhatsApp | 1 | 127,084 | 15,369 | 12.1% | Dec 2022 → Nov 2026 |
| Gaming friends | WhatsApp | 2 | 62,414 | 6,394 | 10.2% | Apr 2024 → Nov 2026 |
| University friends | Instagram | 9 | 153,856 | 34,157 | 22.2% | Sep 2024 → Nov 2026 |
| **Total** | | **17** | **373,530** | **62,375** | **16.7%** | |

By platform: WhatsApp has 8 chats, 219,674 messages and 28,218 of mine; Instagram has 9 chats, 153,856 messages and 34,157 of mine.

**Chats and groups.** A *chat* is one exported thread; a *group* is a group of friends. Four of the 9 Instagram chats belong to the same friend group, so they are merged into `University_Main_Friend_Group`. That turns 9 chats into 6 units: four friend groups and two 1-on-1s. Merging only changes labels, not message counts.

¹ Two class groups (20,537 messages, 1,867 of mine) and three 1-on-1 chats (9,639 messages, 4,588 of mine). After graduation the class groups have only 22 messages in total: 12 in the summer gap and 10 at university. The 1-on-1 chats have 306 in the summer gap and 161 at university. Their last messages are from June 2025 (`School_DM_1`), October 2026 (`School_DM_2`) and 7 June 2024, a week before graduation (`School_DM_3`).

<details>
<summary>Table per chat or group</summary>

| chat or group | platform | group type | messages | sent by me | my share | active | busiest hour |
|:--|:--|:--|--:|--:|--:|:--|--:|
| Close_Friends_1 | WhatsApp | close friends | 127,084 | 15,369 | 12.1% | 2022-12 → 2026-11 | 19:00 |
| Gaming_1 | WhatsApp | gaming friends | 59,599 | 6,020 | 10.1% | 2024-04 → 2026-11 ² | 22:00 |
| School_Class_1 | WhatsApp | school | 13,384 | 512 | 3.8% | 2023-09 → 2026-11 | 21:00 |
| School_Class_2 | WhatsApp | school | 7,153 | 1,355 | 18.9% | 2022-12 → 2026-11 | 23:00 |
| School_DM_1 | WhatsApp | school (1-on-1) | 4,331 | 1,954 | 45.1% | 2022-12 → 2025-06 | 23:00 |
| School_DM_2 | WhatsApp | school (1-on-1) | 3,158 | 1,522 | 48.2% | 2022-12 → 2026-10 | 20:00 |
| Gaming_2 | WhatsApp | gaming friends | 2,815 | 374 | 13.3% | 2024-05 → 2026-10 | 21:00 |
| School_DM_3 | WhatsApp | school (1-on-1) | 2,150 | 1,112 | 51.7% | 2022-12 → 2024-06 | 14:00 |
| University_Main_Friend_Group (4 chats) | Instagram | university | 104,172 | 22,458 | 21.6% | 2024-11 → 2026-11 | 23:00 |
| University_1st_Year_Friends | Instagram | university | 37,419 | 6,413 | 17.1% | 2024-09 → 2025-12 | 23:00 |
| University_DM_1 | Instagram | university (1-on-1) | 5,215 | 2,622 | 50.3% | 2024-09 → 2026-11 | 01:00 |
| University_DM_2 | Instagram | university (1-on-1) | 3,810 | 2,032 | 53.3% | 2024-09 → 2026-11 | 01:00 |
| University_Friend_Group_2 | Instagram | university | 2,038 | 367 | 18.0% | 2025-03 → 2026-11 | 01:00 |
| University_Close_1st_Year_Group | Instagram | university | 1,202 | 265 | 22.0% | 2024-10 → 2024-12 | 17:00 |

² I created the group on 13 Jan 2023, but the export contains no messages until 7 Apr 2024. The only 2023 lines are WhatsApp's own "encryption" and "group created" notices, which the parser drops on purpose as system lines.
</details>

**Sources**
- **WhatsApp:** *Export chat → Without media* (iOS format, `[d.mm.yyyy, hh:mm:ss] Sender: text`).
- **Instagram:** *Download your information → Messages* (HTML format).
- **Not counted as messages:** system lines such as "X liked a message", calls, people joining or leaving, and group renames (6,460 lines in total).

**Instagram time zone.** Instagram's HTML export writes times in **US Pacific time**, not my local time. Read as-is, my Instagram hour-of-day profile is *anti*-correlated with my WhatsApp profile (r = −0.32): it showed me busy from 3 to 5 a.m. and almost silent from 6 to 9 p.m. I tested several source → destination time-zone pairs. Treating the times as UTC gives negative correlations for every plausible home zone. Treating them as America/Los_Angeles, with daylight saving, and converting to **Europe/Istanbul**, where I lived, gives **r = 0.83**. The parser does that conversion, so every result below uses local Istanbul time.

**Privacy:** the raw exports are **not** in this repo (`data/` is git-ignored).
- **Senders** are pseudonymised (`me`, `P001`…) across both platforms before anything is saved.
- **No real names or chat titles are published.** Every chat or group has a generic label (`School_Class_1`, `Gaming_1`, `University_Main_Friend_Group`, `University_DM_1`…).
- **Which export folders to include,** and the label of each, are listed in two git-ignored configs. [`whatsapp_chats.example.json`](whatsapp_chats.example.json) and [`instagram_chats.example.json`](instagram_chats.example.json) show the format.
- **One-on-one chats** (`School_DM_1`–`3`, `University_DM_1`–`2`) are published only as aggregates (counts, shares, dates and hour-of-day profiles) under neutral labels.
- **Only aggregate tables and charts** are published for every chat, never message text.

**Consent and ethics.** I told the friends in my 1-on-1 chats and the members of the group chats about this project and they were fine with it. Senders are replaced with pseudonyms before anything is saved. No message text, names, chat titles or phone numbers are published, only aggregate counts, times and charts. The raw exports are kept private and are not in the repo. I analyse only metadata (when and how much, plus script type), not what anyone said. Anyone can ask me to remove a chat from the analysis, and I will.

**Life phases** (set at the top of [`src/analysis.py`](src/analysis.py)):

- Secondary school: until graduation on **14 Jun 2024** (inclusive)
- Summer gap: 15 Jun – 18 Sep 2024 (left out of the before/after tests)
- University: from the first day on **19 Sep 2024**

Phases are assigned from each message's **timestamp**. The `group_type` column (added by [`src/parse_chats.py`](src/parse_chats.py)) and the `era` column are labels of the chat and are *not* used to decide phases. No Instagram message falls in the school phase. 11,805 Instagram messages were sent in the two weeks before term (3–18 Sep 2024), so they count as summer-gap messages.

## 2. Monthly volume

![Monthly volume by chat](figures/01_monthly_volume_by_chat.png)

WhatsApp chats are in cool colours, the university groups on Instagram in warm ones. The school class groups (purple and light blue) stop at graduation. The 1-on-1 chats with school friends (`School_DM_1`–`3`: dark green, light green and lavender) nearly stop too, with 161 messages at university. `Close_Friends_1` (blue) dominates the school years. At university, most volume is split between `Gaming_1` (teal) and the university groups: first `University_1st_Year_Friends` (orange), then `University_Main_Friend_Group` (magenta).

![School vs friend groups](figures/02_school_vs_friends_share.png)

## 3. Change-point: September 2024, when university starts (April 2024 is a close second)

I took the mean number of messages *I* send per day in each month (log scale) and searched every possible split point for the one that minimises the squared error of a two-level model (a single change-point, the first step of binary segmentation).

![Change-point](figures/03_changepoint.png)

- **With both platforms, the change-point is in September 2024**, the month university starts, and it is a *rise*: 31.8 → 51.5 messages/day. That is when the first university group on Instagram begins. Volume peaks the month after, in Oct 2024 (137 messages/day).
- **It is a close call.** A split in April 2024, when the `Gaming_1` group starts, fits almost as well (its error is about 1% larger). Without the 1-on-1 chats with school friends, April 2024 comes out first. So my volume rises in two steps, a new gaming group in spring and the university groups in autumn, and a method that looks for only one change has to pick between them. Even the best split leaves most of the month-to-month variation unexplained.
- **On WhatsApp alone, the change-point is October 2024, and it is a *drop*.** That is when my conversations move to the new Instagram groups (section 7).

## 4. Time of day

![Hour profile](figures/04_hour_profile_by_phase.png)

| phase | 00–05 | 06–11 | 12–17 | 18–23 |
|:--|--:|--:|--:|--:|
| Secondary school | 7.3% | 12.1% | 36.4% | 44.2% |
| University | **20.5%** | **8.0%** | 36.7% | 34.8% |

- **School:** activity peaks at 19:00 and 16:00 (after school).
- **University:** very little before 11:00. Midnight and 1 a.m. are nearly as busy as the busiest afternoon hour: 6.8% of my messages in each, against 7.4% at 13:00.

![Weekly rhythm](figures/05_weekday_hour_heatmap.png)

## 5. Hypothesis tests

All tests use only messages **I** sent, from both platforms, and compare secondary school with university (summer gap excluded).

| # | Hypothesis | Test | Result |
|---|---|---|---|
| H1 | The time-of-day distribution of my messages changed | χ² independence, phase × 4 time bins | χ² = 1,845, p < 10⁻³⁰⁰, Cramér's V = 0.18 → **supported** (small-to-moderate effect) |
| H2 | I text *later* at university | One-sided Mann-Whitney U on "owl hour" (00–05 counted as 24–29) | mean 17.4 → 18.5, p ≈ 4·10⁻¹⁴³ → **supported** |
| H3 | My daily message volume differs | Mann-Whitney U on messages/day (incl. zero days) | 32.8 → 49.9 per day, p ≈ 2·10⁻¹³ → **supported**. The comparison is across platforms because my friend groups moved apps (section 7) |
| — | My messages got shorter | Mann-Whitney U on words/message | median 3 → 3, mean 5.5 → 4.3, p ≈ 6·10⁻⁵ → **supported** (small effect) |

The full auto-generated output is in [`results/summary.md`](results/summary.md).

## 6. Four group types

The parser gives every chat a `group_type`: **school** (the class groups `School_Class_1`–`2` and the 1-on-1 chats `School_DM_1`–`3`), **close friends** (`Close_Friends_1`), **gaming friends** (`Gaming_1`–`2`) and **university** (all Instagram chats).

| group type | chats | messages | school phase | summer gap | university phase | my share | 00–05 share | busiest hour |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|
| School chats | 5 | 30,176 | 29,687 | 318 | 171 | 21.4% | 10.3% | 21:00 |
| – class groups only | 2 | 20,537 | 20,515 | 12 | 10 | 9.1% | 9.9% | 21:00 |
| – 1-on-1 chats only | 3 | 9,639 | 9,172 | 306 | 161 | 47.6% | 11.1% | 21:00 |
| Close friends | 1 | 127,084 | 83,017 | 8,480 | 35,587 | 12.1% | 6.2% | 19:00 |
| Gaming friends | 2 | 62,414 | 6,460 | 3,751 | 52,203 | 10.2% | 11.2% | 22:00 |
| University friends (Instagram) | 9 | 153,856 | 0 | 11,805 | 142,051 | 22.2% | 19.8% | 23:00 |

Message counts and hour figures include all senders. The busiest hour is the hour of day with the most messages.

### Volume over time

![Monthly volume by group type](figures/11_monthly_by_group_type.png)

- **School class groups** peak in Dec 2023 and go silent at graduation (20,515 → 10 messages).
- **The 1-on-1 chats with school friends** nearly stop as well: 9,172 messages in the school phase, 306 in the summer gap and 161 at university. The three differ:
  - `School_DM_1`: 131 messages at university, in Feb and Jun 2025, and none after that.
  - `School_DM_2`: 30 at university: 29 in Dec 2024 and Feb 2025, then a single message in Oct 2026.
  - `School_DM_3`: ends on 7 Jun 2024, a week before graduation.
- **The school group type as a whole** goes from 29,687 to 171 messages.
- **Close friends** carry the school years: 55% of *my* school-phase messages go to `Close_Friends_1`. The group stays active at university (35,587 messages) but becomes a smaller part of my week: 10% of my university messages.
- **Gaming friends** start in April 2024 (the close second in section 3), so they have only 2½ months of the school phase (6,460 messages) against 52,203 messages at university. At university they are busier than the close-friends group in 15 of 27 months, peaking in Mar 2026.
- **University friends** arrive at full speed: their biggest month is the first one, Sep 2024 (17,407 messages, almost all in `University_1st_Year_Friends`). They account for 62% of all university-phase messages and about 80% of mine.

### Hour-of-day profile and my share

![Group type comparison](figures/12_group_type_comparison.png)

- **Close friends are the daytime group.** 38% of their messages fall between 08:00 and 15:59 and only 15% between 22:00 and 01:59. Their busiest hour is 19:00, and they quieten after 21:00.
- **Gaming and university groups are the late-night groups.** About 30% of their messages fall between 22:00 and 01:59, and their busiest hours are 22:00 and 23:00. The university groups have the highest after-midnight share (19.8%). School chats also run late in the evening (busiest hour 21:00, 27% between 22:00 and 01:59), but only 10% of their messages come after midnight. So the late-night shift in section 4 is partly *who* I talk to at university, not only *when*.
- **My share of the conversation** (right panel; phase cells with fewer than 100 messages are left out):
  - School chats: 21.1% → 31.6%. In the class groups I mostly read (9.1%); in the 1-on-1 chats I write 48% of the messages. The rise at university only reflects that the 1-on-1 chats are nearly all that is left (161 of 171 messages).
  - Close friends: 11.9% → 11.6%. The same at school and at university.
  - Gaming friends: 29.8% → 7.0%. In spring 2024 the gaming group was small and I wrote a large part of it; at university it is much busier and I write a smaller share.
  - University friends: 22.7%, about twice my share in the close-friends group. This is partly because two of the six units are 1-on-1 chats, where I write about half the messages. In the four friend groups my share ranges from 17% to 22%.

### Inside the university groups

![Monthly volume of the university groups](figures/13_university_groups_monthly.png)

| group | messages | share of university messages | my share | 00–05 share | busiest hour | peak month |
|:--|--:|--:|--:|--:|--:|:--|
| University_Main_Friend_Group (4 chats) | 104,172 | 67.7% | 21.6% | 20.0% | 23:00 | Jul 2026 |
| University_1st_Year_Friends | 37,419 | 24.3% | 17.1% | 16.4% | 23:00 | Sep 2024 |
| University_Friend_Group_2 | 2,038 | 1.3% | 18.0% | 27.5% | 01:00 | Jun 2026 |
| University_Close_1st_Year_Group | 1,202 | 0.8% | 22.0% | 20.5% | 17:00 | Nov 2024 |
| University_DM_1 | 5,215 | 3.4% | 50.3% | 33.3% | 01:00 | Dec 2024 |
| University_DM_2 | 3,810 | 2.5% | 53.3% | 22.8% | 01:00 | Oct 2024 |

- **One group carries most of it.** `University_Main_Friend_Group` holds 68% of all university messages. It starts in Nov 2024 and is the biggest university group in every month since.
- **The first-year groups fade early.** `University_1st_Year_Friends` sent 76% of its messages in Sep and Oct 2024, stayed below 100 a month from Aug 2025 and ended in Dec 2025. `University_Close_1st_Year_Group` lasted five weeks (30 Oct – 4 Dec 2024).
- **`University_Friend_Group_2` is small and recent.** It starts in Mar 2025 and has about 80% of its messages from May 2026 on.

![Hour-of-day profile of each university group](figures/14_university_groups_hours.png)

- **The latest conversations are the 1-on-1s and the small second group.** `University_DM_1` has a third of its messages between midnight and 6 a.m., `University_Friend_Group_2` 28% and `University_DM_2` 23%, and all three are busiest at 1 a.m. The two biggest groups are busiest at 23:00, and `University_1st_Year_Friends` has the smallest after-midnight share (16%).
- No group was left out of this figure: all six have more than the minimum of 100 messages. `University_Close_1st_Year_Group` has only 1,202, so its jagged profile should be read with care.

![My share in each university group](figures/15_university_groups_my_share.png)

- **I write half of a 1-on-1 and about a fifth of a group.** My share is 51.6% across the two 1-on-1 chats and 20.4% across the four friend groups.

## 7. Where the conversations live: WhatsApp at school, Instagram at university

My school friends were on WhatsApp, and my university friend groups are on Instagram. This section shows when the conversations moved and how my messages are split between the two apps.

### Volume over time

![Platform volume over time](figures/07_platform_volume_over_time.png)

None of the Instagram chats has messages before 3 Sep 2024. When university starts, the new Instagram groups take off: my own Instagram messages go from 0 in August to ~2,900 in September and ~3,900 in October. Over the same months my WhatsApp messages fall from ~980 to ~350 and then keep falling. From then on, Instagram carries most of my messages in 24 of the 27 months; the exceptions are Mar, Apr and Jun 2025.

### Total messages by platform

![Total by platform](figures/09_total_by_platform.png)

WhatsApp has more messages overall (219,674 vs 153,856), mostly from other people in the large school-era groups. Instagram holds **more of mine** (34,157 vs 28,218), even though it only covers the university years.

### Where my messages went

![University with Instagram](figures/08_university_with_instagram.png)

| my own messages | WhatsApp only | WhatsApp + Instagram |
|:--|--:|--:|
| msgs/day – school | 32.8 | 32.8 |
| msgs/day – university | 9.8 | **49.9** |
| change school → university | −70% | **+52%** |
| days with ≥ 1 message – university | 58% | **97%** |
| late-night share (00–05) – university | 12.7% | **20.5%** |
| morning share (06–11) – university | 6.0% | 8.0% |
| detected change-point | Oct 2024 (drop) | Sep 2024 (rise) |

- **The main comparison is the right-hand column.** Across the platform where my friends were, I send *52% more* messages a day at university than at school, and I send something on almost every day.
- **The WhatsApp column shows where my messages went.** WhatsApp carries all of my school-phase messages in this data. At university it carries 9.8 of my 49.9 messages a day, about a fifth, and these go almost entirely to my close friends and gaming friends. The October 2024 drop on WhatsApp marks the move to Instagram, where my new friendships are.
- **I text later at university on both platforms together and on WhatsApp alone,** and mornings empty out in both. The late-night share is 20.5% across both platforms and 12.7% on WhatsApp alone, so the conversations on Instagram are the later ones. After the time-zone conversion, the hour profiles of the two platforms correlate at r = 0.83 in the university phase, so the late-night shift isn't produced by one platform alone.

**The platform follows the people.** Going to university gave me new friend groups, those groups use a different app, and most of my messaging moved there with them.

## 8. Language / script mix

![Script share](figures/10_language_share.png)

[`src/language.py`](src/language.py) classifies each text message by Unicode ranges as **Arabic script** (U+0600–06FF and the Arabic supplement / presentation-form blocks), **Latin** (A–Z plus accented Latin), or **mixed**. Media, deleted messages and emoji-only messages are skipped. A χ² test compares the mix in school and at university, for WhatsApp and for both platforms combined, for my messages and for all senders. Instagram can't be compared on its own because it has no school-phase messages. The 4 p-values are Holm-corrected together.

| | Arabic-script share, school | university | Cramér's V | Holm p |
|---|--:|--:|--:|--:|
| **All senders, WhatsApp** | **8.6%** | **0.9%** | 0.17 | < 10⁻³⁰⁰ |
| All senders, both platforms | 8.6% | 1.1% | 0.19 | < 10⁻³⁰⁰ |
| My messages, WhatsApp | 1.2% | 0.7% | 0.03 | 0.001 |
| My messages, both platforms | 1.2% | 1.5% | 0.01 | 0.02 |

- **I write almost entirely in Latin script** (98–99%) in both phases. My Arabic share falls slightly on WhatsApp (1.2% → 0.7%) and rises slightly across both platforms (1.2% → 1.5%). Both tests are below 0.05, but the effect sizes are close to zero (V ≤ 0.03), so in practice nothing changed.
- **What changed is *other people's* Arabic.** In the school-era WhatsApp chats, about 10% of other senders' messages contained Arabic script, mostly between autumn 2023 and spring 2024. At university it is about 1%. This reflects a change in *who* I talk to (school class groups vs friend groups), not in how I write.
- **Script is not language:** Arabic written in Latin letters ("7abibi", "inshallah") counts as Latin, so this measures script, not language.

The full table is in [`results/language_summary.md`](results/language_summary.md).

## Limitations

- **Instagram during school is missing.** I used Instagram only a little during school, and none of that is in the data: I only included university chats, and they start in September 2024. The school numbers are therefore somewhat low, by an amount I can't measure exactly.
- **Snapchat is missing.** My university friend groups also use Snapchat, which is not in the data. The university numbers are therefore a lower bound on how much I message.
- **The Instagram chats were chosen by hand.** I picked my university friend groups and two 1-on-1 chats, so they are not my whole inbox.
- **Time-zone conversion.** The Pacific → Istanbul conversion is inferred from the data (r = −0.32 → 0.83) and from the export's other timestamps, not stated by Instagram. After the conversion, the best alignment is a further 1-hour shift (r = 0.86). That could be a real difference in how I use the two apps, or a small residual offset.
- **Group type and platform overlap.** "University friends" are exactly the Instagram chats, and every other group type is on WhatsApp. Differences between the university type and the others mix *who* the group is with *which app* it uses.
- **Pseudonyms across platforms.** The same friend usually has different display names on WhatsApp and Instagram (often Latin vs Arabic script), so one person can get two pseudonyms. "128 distinct senders" overcounts people.
- **Survivorship:** I only have chats I'm still in. Groups I left are missing.
- **Group chats are mostly other people.** Only 16.7% of all messages are mine, which is why every hypothesis test uses my own messages.
- **Script ≠ language.** Arabizi (Arabic typed in Latin letters) counts as Latin, so the Arabic share is a lower bound on how much Arabic is used.
- **n = 1.** This describes my own habits and does not generalise to other students. The p-values treat messages as independent, which they aren't (they come in bursts), so read them as "this is a large, consistent difference", not as exact probabilities.

## Reproduce

```bash
python -m venv .venv
.venv/Scripts/activate            # Windows (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt

# WhatsApp: unzip each "WhatsApp Chat - <name>.zip" into data/raw/<folder>/_chat.txt,
#           and list the folders in data/whatsapp_chats.json
#           (format: whatsapp_chats.example.json)
# Instagram: copy the chosen folders from your_instagram_activity/messages/inbox/
#            into data/raw/instagram/, and list them in data/instagram_chats.json
#            (format: instagram_chats.example.json; give several folders the same label to merge them)
python src/parse_chats.py         # -> data/processed/messages.pkl (pseudonymised, git-ignored)
python src/analysis.py            # -> figures/01-09 and 11-15, results/summary.md
python src/language.py            # -> figures/10_language_share.png, results/language_summary.md

# or run the whole thing as a notebook (same figures, with explanations):
jupyter nbconvert --to notebook --execute --inplace analysis_walkthrough.ipynb
```

```
analysis_walkthrough.ipynb   step-by-step notebook (reuses the code in src/)
src/parse_chats.py           WhatsApp parsing + merging both platforms + pseudonyms + group types
src/parse_instagram.py       Instagram HTML parsing + Pacific → Istanbul time conversion
src/analysis.py              charts, change-point detection, hypothesis tests, group types, university groups, platform comparison
src/language.py              Arabic vs Latin script mix
figures/                     charts used above
results/summary.md           numbers for sections 1–7
results/language_summary.md  script-mix tests (section 8)
```
