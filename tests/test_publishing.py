import unittest

from static.check_teamwork import evaluate


class PublishingChecks(unittest.TestCase):
    def test_empty_takes_precedence_and_contexts_stay_separate(self):
        rows = [["menu.open", "empty", "fuzzy"], ["verb.open", "filled", "fuzzy"],
                ["file.open", "filled", "clear"]]
        for entries in (rows, rows[::-1]):
            self.assertEqual(evaluate("fuzzy-translation-review", dict(fictional=True, entries=entries)),
                             dict(status="review", missing=["menu.open"], pending=["verb.open"]))
        for entries in (rows * 2, [["x", "filled", True]], [["x", "obsolete", "clear"]], []):
            self.assertEqual(evaluate("fuzzy-translation-review", dict(fictional=True, entries=entries)),
                             dict(status="hold"))

    def test_unique_references_and_tail(self):
        data = dict(fictional=True, manifest=[["a", "X"], ["b", "Y"], ["c", "Z"]],
                    spine=[["a", "yes"], ["b", "no"], ["c", "yes"]], approved=["X"])
        check = lambda: evaluate("epub-spine-resolution", data)
        self.assertEqual(check(), dict(status="review", order=["X", "Z"], auxiliary=["Y"], differences=[2]))
        data.update(approved=["X", "Z", "Y"])
        self.assertEqual(check()["differences"], [3])
        data.update(approved=["X", "Z"])
        self.assertEqual(check()["status"], "match")
        data.update(approved=["X", "X"])
        self.assertEqual(check(), dict(status="hold"))
        data.update(approved=["X", "Z"])
        for spine in ([["a", "yes"], ["a", "yes"]], [["a", "yes"], ["a", "no"]],
                      [["a", "no"], ["a", "yes"]], [["b", "no"]], [["a", "yes"], ["z", "no"]], [["a", "true"]]):
            data.update(spine=spine)
            self.assertEqual(check(), dict(status="hold"))
        data.update(spine=[["a", "yes"]])
        for manifest in ([["a", "X"], ["b", "X"]], [["a", "X"], ["a", "Y"]]):
            data.update(manifest=manifest)
            self.assertEqual(check(), dict(status="hold"))
