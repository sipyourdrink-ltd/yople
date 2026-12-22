"""Guard the original inspection cases, separate keys and handoffs."""
import json
from pathlib import Path
import unittest
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return json.loads((ROOT / name).read_bytes())


class InspectionTest(unittest.TestCase):
    def test_catalog(self):
        cards = read("data/inspection.json")
        ids = {row["id"] for row in cards}
        self.assertEqual(len(cards), len(ids))
        references = read("inspection/references.json")
        transfer = read("inspection/transfer.json")
        answers = read("inspection/keys.json")
        for registered in (references, transfer, answers):
            self.assertEqual(set(registered), ids)
        old = {r["id"]: r for r in read("dist/index.json")["workflows"] if r["id"] not in ids}
        decisions = set()
        for doc in cards:
            key = doc["id"]
            with self.subTest(key=key):
                self.assertIn(doc["nearest_id"], old)
                self.assertTrue(doc["delta"].strip())
                self.assertNotIn(doc["brief"]["deliverable"], decisions)
                decisions.add(doc["brief"]["deliverable"])
                self.assertTrue(doc["case"].strip())
                self.assertNotIn("answer", doc)
                steps = doc["stages"]
                self.assertGreaterEqual(len(steps), 3)
                self.assertNotEqual(steps[-2]["role"], steps[-1]["role"])
                self.assertEqual(doc["completion_nodes"], [steps[-1]["id"]])
                self.assertEqual([r["url"] for r in references[key]], doc["references"])
                for ref in references[key]:
                    parsed = urlsplit(ref["url"])
                    self.assertEqual(parsed.scheme, "https")
                    self.assertTrue(parsed.hostname and ref["supports"] and ref["publisher"])
                    self.assertIsNone(parsed.username)
                self.assertEqual(set(answers[key]), {"check","gap"})
                self.assertEqual(set(transfer[key]), {"context_a","context_b"})
                self.assertEqual(len(set(transfer[key].values())), 2)
                published = read(f"dist/workflows/{key}.json")
                self.assertNotIn("answer", published)
                self.assertNotIn("check", published)
                self.assertEqual(published["case"], doc["case"])
                self.assertEqual(read(f"dist/answers/{key}.json"),dict(id=key,**answers[key]))
