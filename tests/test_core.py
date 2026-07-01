"""Core test suite. Stdlib unittest only.

Fixture secrets are obviously fake and built by string concatenation so
they can never be mistaken for (or scanned as) real credentials in this
source file.
"""

import datetime as dt
import json
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core import ledger, memory, memory_graph, memory_index, memory_trim
from core import pickups, skills

TODAY = dt.date(2026, 6, 12)


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


def mem_doc(name, description, mtype="project", related=None, last_verified="",
            reinforced=0, body="The fact."):
    lines = ["---", f"name: {name}", f"description: {description}",
             "metadata:", f"  type: {mtype}"]
    if related is not None:
        lines.append(f"related: [{', '.join(related)}]")
    if last_verified:
        lines.append(f"last_verified: {last_verified}")
    if reinforced:
        lines.append(f"reinforced: {reinforced}")
    lines += ["---", "", body, ""]
    return "\n".join(lines)


class TempDirTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="tether-test-")
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def path(self, *parts):
        return os.path.join(self.tmp, *parts)


class FrontmatterTests(TempDirTest):
    def test_full_frontmatter_parses(self):
        text = (
            "---\n"
            "name: oven-calibration\n"
            "description: The home oven runs 15C hot; recipes need adjusting\n"
            "metadata:\n"
            "  type: reference\n"
            "related: [sourdough-hydration.md, starter-feeding.md]\n"
            "last_verified: 2026-05-01\n"
            "reinforced: 2\n"
            "---\n"
            "\n"
            "Body text with a [[starter-feeding]] link.\n"
        )
        meta, body = memory.parse_frontmatter(text)
        self.assertEqual(meta["name"], "oven-calibration")
        self.assertEqual(meta["metadata"]["type"], "reference")
        self.assertEqual(
            meta["related"], ["sourdough-hydration.md", "starter-feeding.md"]
        )
        self.assertEqual(meta["last_verified"], "2026-05-01")
        self.assertEqual(meta["reinforced"], 2)
        self.assertIn("Body text", body)
        self.assertNotIn("---", body)

    def test_block_list_and_no_frontmatter(self):
        meta, _ = memory.parse_frontmatter(
            "---\nname: x\nrelated:\n  - a.md\n  - b.md\n---\nbody\n"
        )
        self.assertEqual(meta["related"], ["a.md", "b.md"])

        meta, body = memory.parse_frontmatter("just a body\n")
        self.assertEqual(meta, {})
        self.assertEqual(body, "just a body\n")

    def test_colon_in_value_and_loader_fields(self):
        path = self.path("m", "note.md")
        write(path, mem_doc("note", "Watch: the gauge reads high at start"))
        m = memory.load_memory(path)
        self.assertEqual(m.description, "Watch: the gauge reads high at start")
        self.assertEqual(m.mtype, "project")
        self.assertEqual(m.reinforced, 0)

    def test_wikilinks_extracted(self):
        path = self.path("m", "a.md")
        write(path, mem_doc("a", "links test", body="See [[b-side]] and [[c-side]]."))
        m = memory.load_memory(path)
        self.assertEqual(m.wikilinks(), ["b-side", "c-side"])


class GrepTests(TempDirTest):
    def test_grep_spans_memory_and_pickups(self):
        mdir, pdir = self.path("memory"), self.path("pickups")
        write(os.path.join(mdir, "fermentation.md"),
              mem_doc("fermentation", "bulk fermentation timing"))
        write(os.path.join(pdir, "garden-irrigation.md"),
              "---\nname: garden-irrigation\nlast_updated: 2026-06-01\n---\n"
              "Status: Active\n\nDrip line fermentation experiment note.\n")
        write(os.path.join(pdir, "_archive", "old.md"),
              "---\nname: old\n---\nStatus: Complete\nfermentation archived\n")

        hits = memory.grep("fermentation", mdir, pickups_dir=pdir)
        files = {os.path.basename(p) for p, _, _ in hits}
        self.assertIn("fermentation.md", files)
        self.assertIn("garden-irrigation.md", files)
        self.assertNotIn("old.md", files, "_archive must be excluded")

    def test_grep_skips_index_files(self):
        mdir = self.path("memory")
        write(os.path.join(mdir, "MEMORY.md"), "- [X](x.md) — fermentation\n")
        hits = memory.grep("fermentation", mdir)
        self.assertEqual(hits, [])


class RecallRankingTests(TempDirTest):
    def test_fresh_and_reinforced_beats_stale(self):
        mdir = self.path("memory")
        write(os.path.join(mdir, "starter-feeding-fresh.md"),
              mem_doc("starter-feeding-fresh", "starter feeding cadence",
                      last_verified="2026-06-01", reinforced=3))
        write(os.path.join(mdir, "starter-feeding-stale.md"),
              mem_doc("starter-feeding-stale", "starter feeding cadence",
                      last_verified="2024-01-01"))
        mems = memory.load_memories(mdir)
        ranked = memory.rank_memories(mems, "starter feeding", today=TODAY)
        self.assertEqual(ranked[0][1].filename, "starter-feeding-fresh.md")
        self.assertGreater(ranked[0][0], ranked[1][0])

    def test_one_hop_neighbors_surface(self):
        mdir = self.path("memory")
        write(os.path.join(mdir, "hydration.md"),
              mem_doc("hydration", "dough hydration targets",
                      related=["flour-stock.md"]))
        write(os.path.join(mdir, "flour-stock.md"),
              mem_doc("flour-stock", "which flours are in the pantry"))
        mems = memory.load_memories(mdir)
        ranked = memory.rank_memories(mems, "hydration", today=TODAY)
        files = [m.filename for _, m in ranked]
        self.assertIn("flour-stock.md", files, "related neighbor should surface")
        self.assertEqual(files[0], "hydration.md")


class GraphTests(TempDirTest):
    def _mems(self):
        mdir = self.path("memory")
        write(os.path.join(mdir, "a.md"),
              mem_doc("a", "node a description here", related=["b.md", "ghost.md"]))
        write(os.path.join(mdir, "b.md"),
              mem_doc("b", "node b description here", body="See [[missing-name]]."))
        write(os.path.join(mdir, "c.md"),
              mem_doc("c", "standalone node description"))
        return memory.load_memories(mdir)

    def test_broken_links_detected(self):
        broken = memory_graph.broken_links(self._mems())
        self.assertIn(("a.md", "ghost.md"), broken)
        self.assertTrue(any(src == "b.md" for src, _ in broken),
                        "unresolvable wikilink should be reported")

    def test_one_way_links_detected(self):
        one_way = memory_graph.one_way_links(self._mems())
        self.assertIn(("a.md", "b.md"), one_way)

    def test_components_cluster_linked_nodes(self):
        comps = memory_graph.connected_components(self._mems())
        self.assertIn(["a.md", "b.md"], comps)
        self.assertIn(["c.md"], comps)


class LedgerTests(TempDirTest):
    def _ev(self, kind, sid, ts):
        return {"event": kind, "session_id": sid, "ts": ts, "workspace": "default"}

    def test_append_validates_and_reads_back(self):
        lpath = self.path("ledger", "events.jsonl")
        ledger.append_event(lpath, self._ev("session_start", "s1",
                                            "2026-06-12T10:00:00Z"))
        with self.assertRaises(ValueError):
            ledger.append_event(lpath, {"event": "bogus", "session_id": "s1"})
        with self.assertRaises(ValueError):
            ledger.append_event(lpath, {"event": "handoff"})
        events, malformed = ledger.read_events(lpath)
        self.assertEqual(len(events), 1)
        self.assertEqual(malformed, 0)

    def test_malformed_lines_counted(self):
        lpath = self.path("ledger", "events.jsonl")
        write(lpath, '{"event": "session_start", "session_id": "s1"}\nnot json\n')
        events, malformed = ledger.read_events(lpath)
        self.assertEqual((len(events), malformed), (1, 1))

    def test_active_sessions(self):
        events = [
            self._ev("session_start", "s1", "2026-06-12T10:00:00Z"),
            self._ev("session_start", "s2", "2026-06-12T10:05:00Z"),
            self._ev("session_end", "s1", "2026-06-12T11:00:00Z"),
        ]
        active = ledger.active_sessions(events)
        self.assertEqual([e["session_id"] for e in active], ["s2"])

    def test_handoff_coverage_flags_meaningful_without_handoff(self):
        events = [
            # meaningful, covered
            self._ev("session_start", "s1", "2026-06-12T10:00:00Z"),
            self._ev("handoff", "s1", "2026-06-12T10:40:00Z"),
            self._ev("session_end", "s1", "2026-06-12T10:45:00Z"),
            # meaningful, NOT covered -> flagged
            self._ev("session_start", "s2", "2026-06-12T11:00:00Z"),
            self._ev("session_end", "s2", "2026-06-12T11:30:00Z"),
            # short bounce -> not meaningful, not flagged
            self._ev("session_start", "s3", "2026-06-12T12:00:00Z"),
            self._ev("session_end", "s3", "2026-06-12T12:02:00Z"),
        ]
        cov = ledger.handoff_coverage(events, meaningful_minutes=10)
        self.assertEqual(cov["ended_sessions"], 3)
        self.assertEqual(cov["meaningful_sessions"], 2)
        self.assertEqual(cov["covered"], 1)
        self.assertEqual([s["session_id"] for s in cov["flagged"]], ["s2"])


class PickupTests(TempDirTest):
    PICKUP = (
        "---\n"
        "name: recipe-box-app\n"
        "last_updated: 2026-06-01\n"
        "---\n"
        "Status: Active\n"
        "\n"
        "## What shipped\n"
        "Import flow for plain-text recipes (importer job 'parse-v2').\n"
        "\n"
        "## Open threads\n"
        "Unit conversion rounding looked off — re-verify upstream.\n"
        "\n"
        "## Next steps\n"
        "Wire the tagging pass.\n"
    )

    def test_load_and_status(self):
        pdir = self.path("pickups")
        write(os.path.join(pdir, "recipe-box-app.md"), self.PICKUP)
        loaded = pickups.load_pickups(pdir)
        self.assertEqual(len(loaded), 1)
        p = loaded[0]
        self.assertEqual((p.name, p.status, p.last_updated),
                         ("recipe-box-app", "Active", "2026-06-01"))

    def test_archive_moves_file(self):
        pdir = self.path("pickups")
        src = os.path.join(pdir, "recipe-box-app.md")
        write(src, self.PICKUP)
        dest = pickups.archive(src)
        self.assertFalse(os.path.exists(src))
        self.assertTrue(os.path.isfile(dest))
        self.assertIn("_archive", dest)
        self.assertEqual(pickups.load_pickups(pdir), [])

    def test_stale_detection_and_touch(self):
        pdir = self.path("pickups")
        src = os.path.join(pdir, "recipe-box-app.md")
        write(src, self.PICKUP)
        stale = pickups.stale_pickups(pdir, today=dt.date(2026, 7, 1))
        self.assertEqual(len(stale), 1)

        pickups.touch_last_updated(src, dt.date(2026, 7, 1))
        self.assertEqual(pickups.load_pickup(src).last_updated, "2026-07-01")
        self.assertEqual(pickups.stale_pickups(pdir, today=dt.date(2026, 7, 1)), [])


class IndexTests(TempDirTest):
    def test_size_cap_warning_and_error(self):
        line = "- [Entry](entry.md) — " + "x" * 100 + "\n"
        almost = line * int((memory_index.SIZE_CAP * 0.9) // len(line))
        report = memory_index.validate_memory_md(almost)
        self.assertTrue(report["warnings"], "should warn approaching the cap")
        self.assertFalse(report["errors"])

        over = line * (memory_index.SIZE_CAP // len(line) + 10)
        report = memory_index.validate_memory_md(over)
        self.assertTrue(report["errors"], "oversize must be an error")

    def test_long_line_warning(self):
        report = memory_index.validate_memory_md("- [A](a.md) — " + "y" * 250 + "\n")
        self.assertTrue(any("chars" in w for w in report["warnings"]))

    def test_drift_detection(self):
        mdir = self.path("memory")
        write(os.path.join(mdir, "present.md"), mem_doc("present", "is on disk"))
        mems = memory.load_memories(mdir)
        drift = memory_index.index_drift("- [Gone](gone.md) — vanished\n", mems)
        self.assertEqual(drift["missing_from_index"], ["present.md"])
        self.assertEqual(drift["missing_from_disk"], ["gone.md"])

    def test_index_json_clusters_and_freshness(self):
        mdir = self.path("memory")
        write(os.path.join(mdir, "a.md"),
              mem_doc("a", "first of pair", related=["b.md"],
                      last_verified="2026-06-01"))
        write(os.path.join(mdir, "b.md"),
              mem_doc("b", "second of pair", related=["a.md"],
                      last_verified="2026-01-01"))
        write(os.path.join(mdir, "solo.md"), mem_doc("solo", "alone"))
        idx = memory_index.generate_index_json(
            memory.load_memories(mdir), generated="2026-06-12T00:00:00Z")
        self.assertEqual(idx["memory_count"], 3)
        self.assertEqual(len(idx["clusters"]), 1)
        self.assertEqual(idx["clusters"][0]["freshest"], "2026-06-01")
        self.assertEqual(idx["clusters"][0]["stalest"], "2026-01-01")
        self.assertEqual(len(idx["singletons"]), 1)


class TrimTests(TempDirTest):
    def test_reinforcement_extends_allowance(self):
        mdir = self.path("memory")
        write(os.path.join(mdir, "old-plain.md"),
              mem_doc("old-plain", "old, never reinforced",
                      last_verified="2025-06-01"))
        write(os.path.join(mdir, "old-reinforced.md"),
              mem_doc("old-reinforced", "old but reinforced",
                      last_verified="2025-06-01", reinforced=3))
        write(os.path.join(mdir, "unstamped.md"),
              mem_doc("unstamped", "no freshness stamp"))
        report = memory_trim.staleness_report(
            memory.load_memories(mdir), today=TODAY, max_age_days=180)
        stale_files = [f for f, _, _ in report["stale"]]
        self.assertIn("old-plain.md", stale_files)
        self.assertNotIn("old-reinforced.md", stale_files)
        self.assertEqual(report["unstamped"], ["unstamped.md"])


class ScrubTests(TempDirTest):
    def test_fake_tokens_detected(self):
        # All fixtures assembled by concatenation; values are nonsense.
        fake_aws = "AK" + "IA" + "ABCDEFGHIJKLMNOP"
        fake_api = "sk" + "-" + "abcdefghijklmnopqrstuvwx"
        fake_gh = "gh" + "p_" + "a" * 36
        fake_path = "/Us" + "ers/" + "somebody"
        fake_assign = "api_key = " + '"' + "0123456789abcdef" + '"'
        text = "\n".join([fake_aws, fake_api, fake_gh, fake_path, fake_assign])
        labels = {label for label, _ in skills.scrub_scan(text)}
        self.assertIn("aws-access-key", labels)
        self.assertIn("api-key-token", labels)
        self.assertIn("github-token", labels)
        self.assertIn("mac-absolute-home", labels)
        self.assertIn("assignment-secret", labels)

    def test_clean_text_passes(self):
        clean = ("Use ~/.tether for state. A risk-assessment task list and "
                 "hexdigest values are fine.")
        self.assertEqual(skills.scrub_scan(clean), [])


class SkillAuditTests(TempDirTest):
    GOOD_SKILL = (
        "---\n"
        "name: demo\n"
        "description: A demonstration skill whose description easily clears "
        "the forty character minimum.\n"
        "---\n"
        "\n"
        "## Neutral Contract\nCommand ID: demo.run\n\n"
        "## Triggers\nWhen asked.\n\n"
        "## Inputs\nNone.\n\n"
        "## Stop Conditions\nWhen done.\n\n"
        "## Logical Capabilities\nfs.read\n\n"
        "## Judgment\nBe sensible.\n\n"
        "## Adapter Notes\nNone.\n"
    )

    def test_clean_skill_passes(self):
        sdir = self.path("skills", "demo")
        write(os.path.join(sdir, "SKILL.md"), self.GOOD_SKILL)
        write(os.path.join(sdir, "capability.json"), json.dumps(
            {"id": "demo.run", "mode": "read", "requires": ["fs.read"]}))
        self.assertEqual(skills.audit_skill(sdir), [])

    def test_structure_issues_detected(self):
        sdir = self.path("skills", "broken")
        write(os.path.join(sdir, "SKILL.md"),
              "---\nname: mismatch\ndescription: too short\n---\n\n## Triggers\nx\n")
        issues = skills.audit_skill(sdir)
        text = "\n".join(issues)
        self.assertIn("!= folder name", text)
        self.assertIn("description is", text)
        self.assertIn("Neutral Contract", text)
        self.assertIn("capability.json missing", text)


if __name__ == "__main__":
    unittest.main()
