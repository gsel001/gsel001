"""Refresh only the marked sections of the profile from public GitHub data."""
import json
import re
import subprocess
from collections import Counter
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from urllib.parse import urlencode

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
START = "2026-01-01"
SEARCH = f"author:gsel001 is:pr is:merged is:public -user:gsel001 merged:{START}.."
OMF = "onemealforward/omf"
BOARD = "https://onemealforward.dev/"
QUEUE = f"https://github.com/{OMF}/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22"
TICKETS = [
    (1, "write", "Write a walkthrough"),
    (2, "translate", "Translate into Spanish"),
    (6, "research", "Research Detroit volunteer channels"),
    (14, "design", "Design a printable handout"),
    (17, "code", "Code search tests"),
    (24, "test", "Test keyboard navigation"),
]
NAMES = {
    OMF: "One Meal Forward",
    "peiikai/LASRecomp": "LAS Recomp",
    "up-for-grabs/up-for-grabs.net": "Up For Grabs",
    "isaaclins/freesnitch": "FreeSnitch",
}


def api(path, **params):
    url = path + "?" + urlencode(params)
    return json.loads(subprocess.check_output(["gh", "api", url], timeout=45))


def contributions(today):
    seen = set()
    counts = Counter()
    latest = ""
    total = None
    for page in range(1, 11):
        data = api("search/issues", q=SEARCH + today, per_page=100, page=page,
                   sort="created", order="asc")
        if total is None:
            total = data["total_count"]
        if (data["incomplete_results"] is not False or total != data["total_count"]
                or not 0 < total <= 1000 or not data["items"]):
            raise ValueError("Empty, changing or incomplete PR search. Keeping the previous profile.")
        for pr in data["items"]:
            match = re.fullmatch(r"https://github\.com/([\w.-]+/[\w.-]+)/pull/\d+", pr["html_url"])
            merged = datetime.fromisoformat(pr["pull_request"]["merged_at"]).date().isoformat()
            if (not match or pr["user"]["login"] != "gsel001" or pr["id"] in seen
                    or match[1].lower().startswith("gsel001/") or not START <= merged <= today):
                raise ValueError("Unexpected PR or duplicate in public results")
            seen.add(pr["id"])
            counts[match[1]] += 1
            latest = max(latest, merged)
        if len(seen) == total:
            return counts, latest
    raise ValueError("Could not collect the full search result")


def available():
    repo = api(f"repos/{OMF}")
    if repo["private"] or repo["archived"] or not repo["has_issues"] or repo["full_name"] != OMF:
        raise ValueError("Volunteer repository unavailable")
    active = set()
    for number, _, _ in TICKETS:
        try:
            issue = api(f"repos/{OMF}/issues/{number}")
        except subprocess.CalledProcessError as error:
            # A removed ticket can disappear while the rest of the board remains healthy.
            try:
                status = str(json.loads(error.output)["status"])
            except (ValueError, KeyError, TypeError) as exc:
                raise RuntimeError(f"Failed to verify issue {number}") from exc
            if status in {"404", "410"}:
                continue
            raise
        if issue.get("state") not in ("open", "closed") or not isinstance(issue.get("locked"), bool):
            raise ValueError(f"Malformed response for issue {number}")
        if issue.get("html_url") != f"https://github.com/{OMF}/issues/{number}":
            raise ValueError(f"Unexpected issue URL for {number}")
        if (issue["state"] == "open" and issue["locked"] is False
                and "good first issue" in {label["name"] for label in issue["labels"]}):
            active.add(number)
    return active


def ticket_links(active):
    links = [f"[![{label}](./assets/{image}.gif)](https://github.com/{OMF}/issues/{number})"
             for number, image, label in TICKETS if number in active]
    if not links:
        return f"[Browse current volunteer opportunities]({BOARD})"
    block = f"Each ticket takes you straight to a task. [See all beginner tasks]({QUEUE})\n\n" + " ".join(links)
    if 24 in active:
        block += f"""

**Try ticket 06 without a mouse.** [Open the board]({BOARD}) and use `Tab` and `Enter` to find a task and open its guide. Can you tell where you are at every step?

<details>
<summary>Share your keyboard test results</summary>

[Comment on issue 24](https://github.com/{OMF}/issues/24) with your browser, the last control you saw highlighted and what happened when you pressed Tab. If it worked, tell us which guide you reached. No code required.

</details>"""
    return block


def chart(counts, latest):
    # Keep the card compact. The search link always includes the complete list.
    rows = sorted(counts.items(), key=lambda v: (-v[1], v[0].lower()))
    rows = [(NAMES.get(repo, repo), n) for repo, n in rows]
    if len(rows) > 5:
        rows = rows[:4] + [("Other projects", sum(n for _, n in rows[4:]))]
    frames = []
    colors = ("#66edd5", "#ffd38b", "#aaceff", "#ffaba1", "#cbb4ff")
    height = max(168, 28 + 35 * len(rows))
    for step in range(12):
        image = Image.new("RGB", (840, height), "#141833")
        draw = ImageDraw.Draw(image)

        def text(x, y, value, size, color="#fff2d1", width=246):
            font = ImageFont.load_default(size)
            while font.getlength(value) > width:
                value = value.rstrip("…")[:-1] + "…"
            draw.text((x, y), value, font=font, fill=color, anchor="lm")

        middle = height // 2
        text(24, middle - 51, "LAST MERGE  " + latest, 18, colors[0])
        text(24, middle, str(sum(counts.values())), 42)
        text(137, middle - 11, "MERGED", 18)
        text(137, middle + 12, "PULL REQUESTS", 16)
        text(24, middle + 52, f"{len(counts)} REPOSITORIES", 19, "#bcc8ed")
        draw.line((288, 18, 288, height - 18), "#434b69", 2)
        for i, (label, count) in enumerate(rows):
            y = round(middle + (i - (len(rows)-1)/2) * 35)
            text(310, y, label, 21, width=203)
            draw.rounded_rectangle((530, y-8, 761, y+8), 4, fill="#363d61")
            length = max(3, round(231 * count / max(counts.values())))
            progress = min(1, max(0, (step-i)/7))
            if progress:
                draw.rounded_rectangle((530, y-8, 530+round(length*progress), y+8), 4, fill=colors[i])
            text(775, y, str(count), 22, colors[i])
        frames.append(image)
    out = BytesIO()
    frames[0].save(out, "GIF", save_all=True, append_images=frames[1:], duration=110)
    return out.getvalue()


def stats(counts, latest):
    total = sum(counts.values())
    link = "https://github.com/search?" + urlencode({"q": SEARCH + latest, "type": "pullrequests"})
    breakdown = ", ".join(f"{repo} ({n})" for repo, n in sorted(counts.items()))
    alt = f"{total} merged PRs across {len(counts)} public repositories. {breakdown}."
    return (f"[![{alt}](./assets/merges.gif)]({link})\n\n"
            f"[Explore my {total} merged PRs]({link}) · Public repositories outside my account "
            f"since Jan 1, 2026 · Latest merge {latest}")


def replace(source, key, value):
    start, end = (f"<!-- {key}:{part} -->" for part in ("start", "end"))
    if source.count(start) != 1 or source.count(end) != 1 or source.index(start) >= source.index(end):
        raise ValueError(f"Missing or ambiguous {key} markers")
    before, rest = source.split(start)
    old, after = rest.split(end)
    return before + start + "\n\n" + value + "\n\n" + end + after, old.strip() != value


def refresh(root=ROOT):
    readme = root / "README.md"
    artwork = root / "assets/merges.gif"
    source = readme.read_text()
    today = datetime.now(timezone.utc).date().isoformat()
    counts, latest = contributions(today)
    active = available()
    updated, changed = replace(source, "merged", stats(counts, latest))
    updated, _ = replace(updated, "tickets", ticket_links(active))
    print(f"{today} UTC: {sum(counts.values())} merged PRs in {len(counts)} repositories. "
          f"Latest merge {latest}. Active tickets {sorted(active)}.")
    for number, _, _ in TICKETS:
        if number not in active:
            print(f"::warning::Ticket #{number} unavailable. Review the volunteer list.")
    if changed or not artwork.exists():
        artwork.write_bytes(chart(counts, latest))
    if updated != source:
        readme.write_text(updated)


if __name__ == "__main__":
    refresh()
