"""Parse WhatsApp `_chat.txt` exports into a single pandas DataFrame.

Expected export format (iOS, 24h, day-first):
    [7.04.2024, 01:13:04] Sender Name: message text
Lines that do not start with a timestamp are continuations of the previous message.

Output: data/processed/messages.pkl  (git-ignored: it contains raw message text)

Privacy: sender names are replaced with stable pseudonyms (me / P001, P002, ...)
before anything is written, so no real names leave this script.
"""
from __future__ import annotations

import hashlib
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
OUT_DIR = ROOT / "data" / "processed"

OWNER = "Bassam"  # the phone owner's display name in the exports

# folder name in data/raw -> label used in the analysis
CHAT_LABELS = {
    "Close_Friends_1": "Close_Friends_1",
    "Gaming_1": "Gaming_1",
    "School_Class_1": "School_Class_1",
    "School_Class_2": "School_Class_2",
    "Gaming_2": "Gaming_2",
    "School_Class_3": "School_Class_3",
}

# chat type is used to compare "school" groups with "friend" groups
CHAT_TYPE = {
    "School_Class_3": "school_class",
    "School_Class_2": "school_class",
    "School_Class_1": "school_class",
    "Close_Friends_1": "friends",
    "Gaming_1": "friends_gaming",
    "Gaming_2": "friends_gaming",
}

# coarser grouping used to compare kinds of chat. Every Instagram chat is "university"
# (they are all university-era friendships). Independent of the timestamp-based phase.
GROUP_TYPE = {
    "School_Class_3": "school",
    "School_Class_2": "school",
    "School_Class_1": "school",
    "Close_Friends_1": "close_friends",
    "Gaming_1": "gaming_friends",
    "Gaming_2": "gaming_friends",
}
INSTAGRAM_GROUP_TYPE = "university"

LINE_RE = re.compile(
    r"^‎?\[(\d{1,2})\.(\d{1,2})\.(\d{4}), (\d{1,2}):(\d{2}):(\d{2})\] (.+?): (.*)$"
)

MEDIA_MARKERS = (
    "<attached:", "image omitted", "video omitted", "audio omitted", "sticker omitted",
    "GIF omitted", "document omitted", "Contact card omitted", "<Media omitted>",
)
DELETED_MARKERS = ("This message was deleted", "You deleted this message")
SYSTEM_HINTS = (
    "end-to-end encrypted", "created group", "created this group", " added ", "added you",
    " left", " removed ", "changed the subject", "changed this group", "changed the group",
    "changed their phone number", "joined using", "changed the group description",
    "pinned a message", "turned on disappearing", "turned off disappearing", "is now an admin",
)


def _clean(s: str) -> str:
    return s.replace("‎", "").replace(" ", " ").replace(" ", " ").strip()


def parse_file(path: Path, chat: str) -> list[dict]:
    rows: list[dict] = []
    chat_title = None
    with path.open(encoding="utf-8", errors="replace") as fh:
        for raw in fh:
            line = raw.rstrip("\n").rstrip("\r")
            m = LINE_RE.match(line)
            if m:
                d, mo, y, hh, mm, ss, sender, text = m.groups()
                sender = _clean(sender).lstrip("~").strip()
                if chat_title is None:
                    chat_title = sender  # first line is always the encryption notice from the chat itself
                rows.append({
                    "chat_name": chat,
                    "timestamp": pd.Timestamp(int(y), int(mo), int(d), int(hh), int(mm), int(ss)),
                    "sender_raw": sender,
                    "message_text": text,
                    "_starts_lrm": text.startswith("‎"),
                })
            elif rows:
                rows[-1]["message_text"] += "\n" + line  # continuation of a multi-line message
    is_direct = CHAT_TYPE.get(chat) == "direct"
    for r in rows:
        t = r["message_text"]
        hinted = r["_starts_lrm"] and any(h in t for h in SYSTEM_HINTS)
        if is_direct:
            # in a 1-on-1 chat the contact's name *is* the chat title, so only use the hints
            r["is_system"] = hinted
        else:
            r["is_system"] = r["sender_raw"] == chat_title or hinted
        r["is_media"] = any(mk in t for mk in MEDIA_MARKERS)
        r["is_deleted"] = any(mk in t for mk in DELETED_MARKERS)
        r["message_text"] = _clean(t)
        del r["_starts_lrm"]
    return rows


def pseudonymise(names: pd.Series, owner_names: set[str]) -> pd.Series:
    """Map each real sender name to a stable pseudonym; the owner becomes 'me'.

    Run once over *all* platforms together so the numbering is shared and a name
    that appears on both platforms gets the same pseudonym.
    """
    others = sorted(
        {n for n in names.unique() if n not in owner_names},
        key=lambda n: hashlib.sha256(n.encode()).hexdigest(),
    )
    mapping = {n: f"P{i + 1:03d}" for i, n in enumerate(others)}
    mapping.update({n: "me" for n in owner_names})
    return names.map(mapping)


def parse_whatsapp() -> list[dict]:
    rows: list[dict] = []
    for folder, label in CHAT_LABELS.items():
        f = RAW_DIR / folder / "_chat.txt"
        if not f.exists():
            print(f"warning: missing {f}", file=sys.stderr)
            continue
        rows.extend(parse_file(f, label))
    for r in rows:
        r["platform"] = "whatsapp"
        r["era"] = "school_to_university"  # these chats span the whole transition
    return rows


def build_dataframe(include_instagram: bool = True) -> pd.DataFrame:
    """Parse every source into one DataFrame.

    Columns: timestamp, sender, chat_name, message_text, platform, era, chat_type, group_type,
    is_system / is_media / is_deleted / is_me, plus time features.
    `era` is a per-chat source label; the analysis assigns life phases from the timestamp.
    """
    rows = parse_whatsapp()
    chat_type = dict(CHAT_TYPE)
    if include_instagram:
        import parse_instagram

        ig_rows, ig_types = parse_instagram.parse_all()
        for r in ig_rows:
            r["platform"] = "instagram"
            r["era"] = "university"
        rows.extend(ig_rows)
        chat_type.update(ig_types)

    df = pd.DataFrame(rows)
    if include_instagram:
        ig = df["platform"].eq("instagram")
        df.loc[ig, "timestamp"] = parse_instagram.to_local(df.loc[ig, "timestamp"])
    df["chat_type"] = df["chat_name"].map(chat_type)
    df["group_type"] = df["chat_name"].map(GROUP_TYPE).where(df["platform"] == "whatsapp", INSTAGRAM_GROUP_TYPE)
    assert df["group_type"].notna().all(), "every WhatsApp chat needs a GROUP_TYPE entry"
    owners = {OWNER}
    if include_instagram:
        owners |= parse_instagram.OWNER_NAMES
    df["sender"] = pseudonymise(df["sender_raw"], owners)
    df = df.drop(columns="sender_raw")
    df["is_me"] = df["sender"].eq("me")

    ts = df["timestamp"]
    df["date"] = ts.dt.normalize()
    df["month"] = ts.dt.to_period("M")
    df["hour"] = ts.dt.hour
    df["weekday"] = ts.dt.day_name()
    df["is_weekend"] = ts.dt.dayofweek >= 5
    df["n_chars"] = df["message_text"].str.len().where(~df["is_media"] & ~df["is_system"], 0)
    df["n_words"] = df["message_text"].str.split().str.len().where(~df["is_media"] & ~df["is_system"], 0)
    lead = ["timestamp", "sender", "chat_name", "message_text", "platform", "era", "chat_type", "group_type"]
    df = df[lead + [c for c in df.columns if c not in lead]]
    return df.sort_values("timestamp", kind="stable").reset_index(drop=True)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    df = build_dataframe()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    df.to_pickle(OUT_DIR / "messages.pkl")

    msgs = df[~df["is_system"]]
    print(f"parsed {len(df):,} lines -> {len(msgs):,} messages (excl. system)")
    print(f"range: {df['timestamp'].min()} -> {df['timestamp'].max()}")
    print(msgs.groupby(["platform", "chat_name"]).agg(
        messages=("message_text", "size"), mine=("is_me", "sum"), senders=("sender", "nunique"),
        media=("is_media", "sum"), first=("timestamp", "min"), last=("timestamp", "max"),
    ).sort_values("messages", ascending=False).to_string())
    print("\nsystem lines by platform:", df.groupby("platform")["is_system"].sum().to_dict())
    print("instagram messages with neither text nor media:",
          int(((df.platform == "instagram") & ~df.is_system & ~df.is_media & (df.message_text == "")).sum()))
