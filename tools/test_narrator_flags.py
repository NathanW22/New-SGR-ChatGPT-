#!/usr/bin/env python3
"""Tests for tools/narrator_flags.py (contract: docs/narrator-flags.md)."""
import copy
import json
import tempfile
import unittest
from pathlib import Path

import narrator_flags as nf

FIXTURE = Path(__file__).resolve().parent.parent / \
    "test" / "fixtures" / "narrator_flags.json"
FLAG = {"cat": "formula", "sev": "high", "engine": "hit settled for 14",
        "expect": "about 5 after armor", "why": "armor ignored",
        "refs": {"loc": "LOC023"}}


class SanitizeTest(unittest.TestCase):
    def test_collection_categories_and_non_object_refs(self):
        kept,dropped=nf.sanitize_emission([dict(FLAG,cat=[]),dict(FLAG,refs=[]),FLAG])
        self.assertEqual(len(kept),1)
        self.assertEqual(len(dropped),2)

    def test_absent_and_malformed_never_raise(self):
        self.assertEqual(nf.sanitize_emission(None), ([], []))
        kept, dropped = nf.sanitize_emission("nope")
        self.assertEqual(kept, [])
        self.assertEqual(dropped[0]["reason"], "flags_not_a_list")
        kept, dropped = nf.sanitize_emission([42, FLAG])
        self.assertEqual(len(kept), 1)  # scene survives a malformed flag
        self.assertEqual(dropped[0]["reason"], "not_an_object")

    def test_turn_cap_keeps_highest_severity(self):
        flags = [dict(FLAG, cat="tone", sev="low", engine="a"),
                 dict(FLAG, cat="state", sev="high", engine="b"),
                 dict(FLAG, cat="missing", sev="med", engine="c")]
        kept, dropped = nf.sanitize_emission(flags)
        self.assertEqual([f["sev"] for f in kept], ["high", "med"])
        self.assertEqual(dropped[0]["reason"], "over_turn_cap")

    def test_why_truncated_engine_not(self):
        kept, _ = nf.sanitize_emission([dict(FLAG, why="word " * 60)])
        self.assertLessEqual(len(kept[0]["why"]), nf.FIELD_CAPS["why"])
        kept, dropped = nf.sanitize_emission([dict(FLAG, engine="x" * 121)])
        self.assertEqual((kept, dropped[0]["reason"]),
                         ([], "engine_too_long"))


class StoreTest(unittest.TestCase):
    def test_dedupe_counts_and_severity_escalates(self):
        occ = [nf.stamp(FLAG, turn=1, day=1, revision=1, version="1.12.1+29"),
               nf.stamp(dict(FLAG, sev="low", why="reworded"),
                        turn=9, day=2, revision=8, version="1.13.0")]
        aggregates = nf.aggregate(occ)
        self.assertEqual(len(aggregates), 1)
        self.assertEqual(aggregates[0]["count"], 2)
        self.assertEqual(aggregates[0]["sev"], "high")
        self.assertEqual(aggregates[0]["first_seen"]["turn"], 1)
        self.assertEqual(aggregates[0]["last_seen"]["version"], "1.13.0")

    def test_append_compact_rotation(self):
        with tempfile.TemporaryDirectory() as tmp:
            for i in range(6):
                flag = dict(FLAG, engine=f"result {i}", sev="low")
                nf.append_flags(tmp, [flag], turn=i, day=1, revision=i,
                                version="1.12.1+29")
            store = Path(tmp) / nf.STORE_NAME
            stats = nf.compact_store(store, max_aggregates=4)
            self.assertEqual(stats["aggregates_kept"], 4)
            self.assertEqual(stats["aggregates_dropped"], 2)
            occurrences, corrupt = nf.read_store(store)
            self.assertEqual((len(occurrences), corrupt), (4, 0))
            # Appending after compaction still dedupes against aggregates.
            nf.append_flags(tmp, [dict(FLAG, engine="result 5", sev="low")],
                            turn=20, day=3, revision=20, version="1.13.0")
            aggregates = nf.aggregate(nf.read_store(store)[0])
            self.assertEqual(max(a["count"] for a in aggregates), 2)


class ExportTest(unittest.TestCase):
    def test_privacy_strip_and_redact(self):
        occ = nf.stamp(dict(FLAG, why="Zztestname was hit"),
                       turn=1, day=1, revision=1, version="1.12.1+29")
        agg = nf.aggregate([occ])[0]
        agg.update(player_name="Zztestname", prose="SECRET PROSE",
                   save_path="/private/path")
        batch = nf.export_batch([agg], redact_terms=["Zztestname"])
        blob = json.dumps(batch) + nf.issue_markdown(batch)
        for absent in ("Zztestname", "SECRET PROSE", "/private/path"):
            self.assertNotIn(absent, blob)
        self.assertIn("[redacted]", blob)
        flag = batch["flags"][0]
        self.assertEqual(flag["status"], "new")
        self.assertIsNone(flag["linked_version"])


class FixtureTest(unittest.TestCase):
    def setUp(self):
        self.fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))

    def test_fixture_valid(self):
        self.assertEqual(nf.check_fixture(self.fixture), [])

    def test_mutations_caught(self):
        mutations = []
        bad = copy.deepcopy(self.fixture)
        bad["examples"][0]["flag"]["cat"] = "tone"  # fingerprint drift
        mutations.append(bad)
        bad = copy.deepcopy(self.fixture)
        bad["dedupe_case"]["expect"]["count"] = 99
        mutations.append(bad)
        bad = copy.deepcopy(self.fixture)
        bad["emission"]["max_per_turn"] = 9
        mutations.append(bad)
        bad = copy.deepcopy(self.fixture)
        bad["export_case"]["expect_absent"] = ["FLG-"]  # id must be present
        mutations.append(bad)
        bad = copy.deepcopy(self.fixture)
        bad["examples"] = bad["examples"][:-1]  # category uncovered
        mutations.append(bad)
        for mutated in mutations:
            self.assertTrue(nf.check_fixture(mutated))


if __name__ == "__main__":
    unittest.main()
