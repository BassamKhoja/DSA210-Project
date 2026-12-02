# From Classroom to Campus: 212k WhatsApp Messages

**DSA210 – Introduction to Data Science · Term Project · Bassam Khoja**

I exported every WhatsApp chat that covered my last years of secondary school and first years of university: 7 chats, **211,595 messages**, Dec 2022 → Nov 2026. The question:

> **How did moving from secondary school to university change *when* and *how much* I talk to people?**

📓 **Step-by-step walkthrough:** [`analysis_walkthrough.ipynb`](analysis_walkthrough.ipynb) covers parsing, monthly volume, change-point detection and the hypothesis tests, with an explanation of each step.

## TL;DR

| | Secondary school | University | |
|---|---:|---:|---|
| Messages I send per day (mean) | **24.8** | **10.7** | −57%, p ≈ 10⁻³⁹ |
| Days I send at least one message | 89% | 61% | |
| My messages sent 00:00–05:59 | 6.2% | **13.0%** | ×2.1 |
| My messages sent 06:00–11:59 | 13.6% | **5.5%** | mornings almost disappear |
| Messages in school-class groups (all senders) | 20,515 | 13 | the class groups went silent |

- A **change-point search on my own activity finds the break in October 2024**, which starts 12 days after my first day of university (19 Sept 2024). It used no calendar information, so the data finds the transition by itself.
- At university I text **less, but later**. Mornings are nearly empty, and the 00:00 hour alone (7.2%) carries more of my messages than 06:00–10:59 combined (1.3%).
- My social life **moved from class groups into a gaming group** (`Gaming_1`: 5k → 52k messages, ×10).

---

## 1. Data

| chat | type | messages | sent by me | active |
|:--|:--|--:|--:|:--|
| Close_Friends_1 | close friends | 127,084 | 15,369 | 2022-12 → 2026-11 |
| Gaming_1 | friends / gaming | 59,599 | 6,020 | 2024-04 → 2026-11 ¹ |
| School_Class_1 | school class | 13,384 | 512 | 2023-09 → 2026-11 |
| School_Class_2 | school class | 7,153 | 1,355 | 2022-12 → 2026-11 |
| Gaming_2 | friends / gaming | 2,815 | 374 | 2024-05 → 2026-10 |
| Friend_DM | 1-on-1 | 1,557 | 945 | 2024-07 → 2026-10 |
| School_Class_3 | school class | 3 | 0 | (history mostly cleared) |

¹ I created the group on 13 Jan 2023, but the export contains no messages until 7 Apr 2024. The only 2023 lines are WhatsApp's own "encryption" and "group created" notices, which the parser drops on purpose as system lines.

**Source:** WhatsApp → *Export chat → Without media* (iOS format, `[d.mm.yyyy, hh:mm:ss] Sender: text`).

**Privacy:** the raw exports are **not** in this repo (`data/` is git-ignored). The parser replaces every sender name with a pseudonym (`me`, `P001`…) before saving anything. Only aggregate tables and charts are published. The 1-on-1 chat is renamed `Friend_DM`.

**Life phases** (set at the top of [`src/analysis.py`](src/analysis.py)):

- Secondary school: until graduation on **14 Jun 2024** (inclusive)
- Summer gap: 15 Jun – 18 Sep 2024 (left out of the before/after tests)
- University: from the first day on **19 Sep 2024**

## 2. Monthly volume

![Monthly volume by chat](figures/01_monthly_volume_by_chat.png)

The school-class groups (green and red) stop at graduation. Total volume then splits into two regimes. `Close_Friends_1` dominates the school years, and `Gaming_1` (orange) takes over at university. Volume bottoms out in Jan–Feb 2025, during the first university year.

![School vs friend groups](figures/02_school_vs_friends_share.png)

## 3. Finding the transition with no calendar

I took the mean number of messages *I* send per day in each month (log scale) and searched every possible split point for the one that minimises the squared error of a two-level model (a one-break change-point / binary-segmentation step).

![Change-point](figures/03_changepoint.png)

**Detected break: October 2024**, the first full month after university started on 19 Sept. Before it I sent 24.5 messages/day, after it 10.7/day (−56%). The search only sees the message counts, so its agreement with the real calendar is evidence that the drop comes from the transition itself.

## 4. Time of day

![Hour profile](figures/04_hour_profile_by_phase.png)

| phase | 00–05 | 06–11 | 12–17 | 18–23 |
|:--|--:|--:|--:|--:|
| Secondary school | 6.2% | 13.6% | 37.1% | 43.1% |
| University | **13.0%** | **5.5%** | 38.9% | 42.6% |

- **School:** activity peaks at 16:00 (after school) and 19:00.
- **University:** almost nothing before 11:00. The peaks move to 13:00 and 22:00–23:00, and **00:00** (7.2% of my messages) is now busier than every hour from 01:00 to 11:00.

![Weekly rhythm](figures/05_weekday_hour_heatmap.png)

## 5. Hypothesis tests

All tests use only messages **I** sent, and compare secondary school with university (summer gap excluded).

| # | Hypothesis | Test | Result |
|---|---|---|---|
| H1 | The time-of-day distribution of my messages changed | χ² independence, phase × 4 time bins | χ² = 614, p ≈ 9·10⁻¹³³, Cramér's V = 0.17 → **supported** (small-to-moderate effect) |
| H2 | I text *later* at university | One-sided Mann-Whitney U on "owl hour" (00–05 counted as 24–29) | mean 17.1 → 18.3, p ≈ 1·10⁻⁶⁹ → **supported** |
| H3 | My daily message volume differs | Mann-Whitney U on messages/day (incl. zero days) | 24.8 → 10.7 per day, p ≈ 8·10⁻⁴⁰ → **supported** |
| — | My messages got shorter | Mann-Whitney U on words/message | median 4 → 4, p = 0.64 → **no evidence** |

The full auto-generated output is in [`results/summary.md`](results/summary.md).

## 6. Limitations

- **Survivorship:** I only have chats I'm still in. Any group I left, or any new university group I don't use much, is missing, so the "university" picture leans towards old friends.
- **Group chats are mostly other people.** Only 11.6% of all messages are mine, which is why every test uses my own messages.
- **n = 1.** This describes my own habits and does not generalise to other students. The p-values treat messages as independent, which they aren't (they come in bursts), so read them as "this is a large, consistent difference", not as exact probabilities.
- **Time zone:** timestamps are phone-local. If I moved country for university, part of the shift could be a time-zone effect.

## Reproduce

```bash
python -m venv .venv
.venv/Scripts/activate            # Windows (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt

# unzip each "WhatsApp Chat - <name>.zip" into data/raw/<name>/_chat.txt
python src/parse_chats.py         # -> data/processed/messages.pkl (pseudonymised, git-ignored)
python src/analysis.py            # -> figures/*.png, results/summary.md

# or run the whole thing as a notebook (same figures, with explanations):
jupyter nbconvert --to notebook --execute --inplace analysis_walkthrough.ipynb
```

```
analysis_walkthrough.ipynb   step-by-step notebook (reuses the code in src/)
src/parse_chats.py   parsing: timestamps, multi-line messages, system/media/deleted flags, pseudonyms
src/analysis.py      charts, change-point detection, hypothesis tests
figures/             charts used above
results/summary.md   all numbers in this README
```
