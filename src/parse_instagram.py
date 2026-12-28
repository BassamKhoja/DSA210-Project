"""Parse an Instagram data export (HTML format) into rows shaped like the WhatsApp ones.

Input:  data/raw/instagram/<inbox folder>/message_*.html   (git-ignored)
        data/instagram_chats.json  -> which folders to include + their public labels (git-ignored)
        Several folders may share one label: their messages are merged into one friend group.

Each message in the HTML export is one block:
    <div class="pam _3-95 _2ph- _a6-g uiBoxWhite noborder">
      <h2 ...>Sender</h2>
      <div class="_3-95 _a6-p"> text / media / <ul class="_a6-q"> reactions </ul> </div>
      <div class="_3-94 _a6-o">Jul 21, 2026 3:41 pm</div>
    </div>
Timestamps have minute resolution and the export lists newest first.
"""
from __future__ import annotations

import html
import json
import re
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw" / "instagram"
CONFIG = ROOT / "data" / "instagram_chats.json"

OWNER_NAMES = {"بسام"}  # my Instagram display name (the only sender present in every chat)

# The HTML export writes times in US Pacific time, not in my local time. Evidence (see README):
# read as-is, my Instagram hour profile is anti-correlated with WhatsApp's (r = -0.32); read as
# Pacific and converted to Istanbul it matches closely. WhatsApp timestamps are already phone-local.
SOURCE_TZ = "America/Los_Angeles"
LOCAL_TZ = "Europe/Istanbul"  # where I lived during university (UTC+3, no daylight saving)

BLOCK_START = '<div class="pam _3-95 _2ph- _a6-g uiBoxWhite noborder">'
BLOCK_RE = re.compile(
    r'<h2[^>]*>(?P<sender>.*?)</h2><div class="_3-95 _a6-p">(?P<body>.*)'
    r'<div class="_3-94 _a6-o">(?P<ts>[^<]+)</div>',
    re.S,
)
REACTIONS_RE = re.compile(r'<ul class="_a6-q">.*?</ul>', re.S)
MEDIA_TAG_RE = re.compile(r"<(img|video|audio|a)\b")

# Instagram writes its own events into the thread as messages; they are not messages anyone typed.
SYSTEM_RE = re.compile(
    r"(?i)(liked a message$|^reacted .+ to (your|a) message$| reacted .+ to a message$"
    r"|started an audio call$|started a video chat$|^audio call ended|^video chat ended"
    r"|missed an audio call|missed a video chat|joined the (audio call|video chat)"
    r"|left the group\.?$|from the group\.?$|to the group\.?$|changed the group photo"
    r"|named the group|changed the theme|set the nickname|set your nickname|cleared the nickname"
    r"|this poll is no longer available|is now an admin|created the group"
    r"|changed the group name|turned on disappearing|turned off disappearing)"
)
DELETED_RE = re.compile(r"(?i)unsent a message")
ATTACHMENT_RE = re.compile(r"(?i)sent an attachment\.?$")


def load_config() -> dict:
    if not CONFIG.exists():
        raise FileNotFoundError(f"{CONFIG} not found; copy instagram_chats.example.json there and edit it")
    return json.loads(CONFIG.read_text(encoding="utf-8"))["chats"]


def _text_of(body: str) -> str:
    t = re.sub(r"<[^>]+>", " ", body)
    return re.sub(r"\s+", " ", html.unescape(t)).replace("‎", "").strip()


def parse_folder(folder: Path, label: str) -> tuple[list[dict], int]:
    """Return (rows, n_unparsed_blocks) for one conversation folder."""
    rows, bad = [], 0
    for page in sorted(folder.glob("message_*.html")):
        doc = page.read_text(encoding="utf-8")
        for chunk in doc.split(BLOCK_START)[1:]:
            m = BLOCK_RE.search(chunk)
            if not m:
                bad += 1  # page headers (participants list, group photo, invite link): not messages
                continue
            body = REACTIONS_RE.sub("", m["body"])
            text = _text_of(body)
            # empty blocks are content Instagram didn't export (expired story replies, removed posts):
            # something was sent, so count it as a non-text message like media
            has_media = bool(MEDIA_TAG_RE.search(body)) or bool(ATTACHMENT_RE.search(text)) or not text
            rows.append({
                "chat_name": label,
                "timestamp": datetime.strptime(m["ts"].strip(), "%b %d, %Y %I:%M %p"),
                "sender_raw": html.unescape(m["sender"]).replace("‎", "").strip(),
                "message_text": text,
                "is_system": bool(SYSTEM_RE.search(text)),
                "is_media": has_media,
                "is_deleted": bool(DELETED_RE.search(text)),
            })
    return rows, bad


def to_local(ts):
    """Convert naive Pacific-time timestamps (pandas Series) to naive Istanbul local time."""
    import numpy as np

    aware = ts.dt.tz_localize(SOURCE_TZ,
                              ambiguous=np.zeros(len(ts), dtype=bool),  # fall-back hour: take standard time
                              nonexistent="shift_forward")              # spring-forward gap: no real times
    return aware.dt.tz_convert(LOCAL_TZ).dt.tz_localize(None)


def parse_all() -> tuple[list[dict], dict]:
    """Parse every configured conversation. Returns (rows, {label: chat_type}).

    Folders with the same label are concatenated into one group. `thread` numbers the export
    chats inside each label (University_X#1, #2, ...), so they can still be counted.
    Pseudonyms and the sort by timestamp are applied later, to all rows together, so a person
    keeps one pseudonym across merged chats.
    """
    cfg = load_config()
    rows, types, n_threads, unparsed = [], {}, {}, 0
    for folder, meta in cfg.items():
        path = RAW_DIR / folder
        if not path.exists():
            print(f"warning: no export found for {meta['label']}")
            continue
        label = meta["label"]
        assert types.get(label, meta["type"]) == meta["type"], f"{label}: merged chats need the same type"
        types[label] = meta["type"]
        n_threads[label] = n_threads.get(label, 0) + 1
        r, bad = parse_folder(path, label)
        for row in r:
            row["thread"] = f"{label}#{n_threads[label]}"
        rows.extend(r)
        unparsed += bad
    print(f"instagram: {len(rows):,} blocks parsed from {sum(n_threads.values())} chats "
          f"({len(types)} groups after merging), {unparsed} unparseable blocks skipped")
    return rows, types
