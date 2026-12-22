"""Read the standalone exercises through the same adapters as a local import."""
import hashlib
import json
import unittest
from pathlib import Path

from import_record import convert
from portable_record import serialize
from scripts.library import encode


ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "examples" / "evidence-review"
CASES = {
    "consolidated-copy-review",
    "patch-retention-review",
    "pinned-consumer-retirement",
    "receipt-claim-scope",
    "service-window-reconciliation",
}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


class EvidenceExercises(unittest.TestCase):
    def test_envelopes_and_round_trips(self):
        self.assertEqual({p.stem for p in FOLDER.glob("*.json")}, CASES)
        hashes = {
            key: digest((FOLDER / "workflows" / f"{key}.json").read_bytes())
            for key in CASES
        }
        for key in sorted(CASES):
            with self.subTest(key=key):
                payload = (FOLDER / f"{key}.json").read_bytes()
                report = convert(payload, "portable-json@1")
                self.assertEqual(report["publication"], "disabled")
                record = report["record"]
                self.assertEqual(record["id"], key)
                self.assertEqual(record["snapshot"], digest(encode(hashes)))
                self.assertEqual(record["sha256"], hashes[key])
                self.assertEqual(digest(encode(record["data"]) + b"\n"), hashes[key])
                self.assertEqual(record["provenance"]["record_path"], f"workflows/{key}.json")
                for fmt in ("md", "json"):
                    raw = serialize(record, fmt).encode()
                    self.assertEqual(convert(raw, f"portable-{fmt}@1")["record"], record)

    def test_copy_review_requires_both_evidence_branches(self):
        payload = (FOLDER / "consolidated-copy-review.json").read_bytes()
        report = convert(payload, "portable-json@1")
        stages = {s["id"]: s for s in report["record"]["data"]["stages"]}
        self.assertEqual(stages["recover"]["depends_on"], ["map"])
        self.assertEqual(stages["trace"]["depends_on"], ["map"])
        self.assertEqual(set(stages["review"]["depends_on"]), {"recover", "trace"})
        reviewers = {stages[s]["role"] for s in ("recover", "trace", "review")}
        self.assertEqual(len(reviewers), 3)
        self.assertEqual(report["publication"], "disabled")

    def test_local_roles_gates_and_plan(self):
        for key in sorted(CASES):
            with self.subTest(key=key):
                record = json.loads((FOLDER / f"{key}.json").read_bytes())["data"]
                self.assertEqual(record["mode"], "reference-only")
                plan = {k: record[k] for k in ("brief", "stages", "completion_nodes")}
                self.assertEqual(record["plan_hash"], digest(encode(plan)))
                nearest = ROOT / "data" / "workflows" / (record["nearest_id"] + ".json")
                self.assertTrue(nearest.is_file())
                seen = set()
                parents = set()
                for stage in plan["stages"]:
                    self.assertNotIn(stage["id"], seen)
                    self.assertTrue(set(stage["depends_on"]) <= seen)
                    seen.add(stage["id"])
                    parents.update(stage["depends_on"])
                    role = ROOT / "data" / "roles" / (stage["role"] + ".json")
                    required = set(json.loads(role.read_bytes())["approval_gates"])
                    required.update({"deletion", "production-change", "external-send"})
                    self.assertTrue(required <= set(stage["approval_gates"]))
                self.assertEqual(seen - parents, {"review"})
                self.assertEqual(plan["completion_nodes"], ["review"])
