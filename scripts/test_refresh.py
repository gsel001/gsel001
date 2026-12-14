import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import refresh


def response(start, stop, total):
    return dict(total_count=total, incomplete_results=False, items=[
        dict(id=i, user=dict(login="gsel001"), html_url=f"https://github.com/team/app{i%7}/pull/{i}",
             pull_request=dict(merged_at="2026-01-02T00:00:00Z"))
        for i in range(start, stop)
    ])


class ProfileTests(unittest.TestCase):
    def test_paginated_totals_and_new_repositories(self):
        with patch("refresh.api", side_effect=[response(1, 101, 101), response(101, 102, 101)]):
            counts, date = refresh.contributions("2026-01-05")
        self.assertEqual((sum(counts.values()), len(counts), date), (101, 7, "2026-01-02"))
        self.assertIn("team/app6", refresh.stats(counts, date))
        with refresh.Image.open(io.BytesIO(refresh.chart(counts, date))) as gif:
            self.assertGreater(gif.n_frames, 1)
            gif.seek(gif.n_frames-1)
            gif.load()

    def test_incomplete_or_duplicate_data_stops_update(self):
        for bad in [dict(response(1, 2, 1), incomplete_results=True), response(0, 0, 0)]:
            with patch("refresh.api", return_value=bad), self.assertRaises(ValueError):
                refresh.contributions("2026-01-05")
        with patch("refresh.api", return_value=response(1, 2, 2)), self.assertRaises(ValueError):
            refresh.contributions("2026-01-05")

    def test_unavailable_tickets_and_keyboard_copy(self):
        def fixture(path):
            if path.endswith("/omf"):
                return dict(private=False, archived=False, has_issues=True, full_name=refresh.OMF)
            n = int(path.split("/")[-1])
            return dict(html_url=f"https://github.com/{refresh.OMF}/issues/{n}",
                        state="closed" if n==24 else "open", locked=n==2,
                        labels=[] if n==14 else [dict(name="good first issue")])
        with patch("refresh.api", side_effect=fixture):
            active = refresh.available()
        self.assertEqual(active, {1, 6, 17})
        block = refresh.ticket_links(active)
        self.assertNotIn("issues/24", block)
        self.assertNotIn("ticket 06", block)
        self.assertIn("issues/24", refresh.ticket_links(active | {24}))
        self.assertIn(refresh.BOARD, refresh.ticket_links(set()))

    def test_no_churn_and_failure_preserves_files(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "assets").mkdir()
            readme = root / "README.md"
            gif = root / "assets/merges.gif"
            readme.write_text((refresh.ROOT / "README.md").read_text())
            with patch("refresh.contributions", return_value=({"team/new": 2}, "2026-02-01")):
                with patch("refresh.available", return_value={n for n, _, _ in refresh.TICKETS}):
                    refresh.refresh(root)
                    before = readme.read_bytes(), gif.read_bytes()
                    with patch("refresh.chart", side_effect=AssertionError("Unneeded redraw")):
                        refresh.refresh(root)
                with patch("refresh.available", side_effect=TimeoutError), self.assertRaises(TimeoutError):
                    refresh.refresh(root)
            self.assertEqual(before, (readme.read_bytes(), gif.read_bytes()))
            self.assertIn("team/new", readme.read_text())
            self.assertIn("Open your message", readme.read_text())

    def test_malformed_markers(self):
        for text in ("plain text", "<!-- merged:end --><!-- merged:start -->"):
            with self.assertRaises(ValueError):
                refresh.replace(text, "merged", "body")
