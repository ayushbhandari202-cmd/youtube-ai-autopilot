from __future__ import annotations

import re
from pathlib import Path

from .models import VideoMetadata


def parse_copy_paste_pack(text: str) -> VideoMetadata:
    """Parse the channel's MD copy-paste pack into upload metadata.

    Understands the pack shapes this channel already produces: fenced code
    blocks in order (title, description, tags), or labelled sections
    (Title / Description / Tags / Pinned comment) in English or Hinglish.
    """
    blocks = re.findall(r"```(?:\w+)?\n(.*?)```", text, flags=re.S)
    blocks = [b.strip() for b in blocks if b.strip()]

    def section(*names: str) -> str:
        for name in names:
            m = re.search(
                rf"(?:^|\n)#{{0,3}}\s*{name}\s*:?\s*\n(.*?)(?=\n#{{1,3}}\s|\Z)",
                text, flags=re.I | re.S,
            )
            if m and m.group(1).strip():
                return m.group(1).strip().strip("`").strip()
        return ""

    title = section("title")
    description = section("description", "desc")
    tags_raw = section("tags", "keywords")
    pinned = section("pinned comment", "pinned")

    if blocks:
        if not title:
            title = blocks[0].splitlines()[0].strip()
        if not description and len(blocks) > 1:
            description = blocks[1]
        if not tags_raw and len(blocks) > 2:
            tags_raw = blocks[2]
        if not pinned and len(blocks) > 3:
            pinned = blocks[3]

    tags = [t.strip().lstrip("#") for t in re.split(r"[,\n]", tags_raw) if t.strip()]
    # Hashtags inside the description also become searchable tags.
    for tag in re.findall(r"#(\w+)", description):
        if tag.lower() not in [t.lower() for t in tags]:
            tags.append(tag)
    return VideoMetadata(
        title=title[:100], description=description, tags=tags[:30], pinned_comment=pinned
    )


def parse_pack_file(path: str | Path) -> VideoMetadata:
    return parse_copy_paste_pack(Path(path).read_text(encoding="utf-8"))
