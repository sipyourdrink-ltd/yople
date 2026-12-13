"""Additional input variants for the three fictional collection desk checks."""
import unittest

from static.check_teamwork import evaluate


class CollectionTests(unittest.TestCase):
    def test_order_uses_reference_and_adjacent_positions(self):
        def check(observed, reference=None):
            return evaluate("shelf-order-breaks", dict(fictional=True, observed=observed,
                            reference=["A2", "A10", "K", "L"] if reference is None else reference))
        self.assertEqual(check(["K", "A2", "A10"]), {"status": "review", "break_after": [1]})
        self.assertEqual(check(["L", "K", "A10", "A2"])["break_after"], [1, 2, 3])
        self.assertEqual(check(["A2", "L"]), {"status": "match", "break_after": []})
        for observed in (["A2"], ["K", "K"], ["A2", "?"], ["L", 1], "A2", []):
            self.assertEqual(check(observed), {"status": "hold"})
        self.assertEqual(check(["K", "L"], ["L", "K", "K"]), {"status": "hold"})

    def test_accession_scope_and_both_kinds_of_conflict(self):
        def check(drafts, issued=None):
            return evaluate("accession-label-reuse", dict(fictional=True, drafts=drafts,
                            issued=[["X", "01"], ["Y", "9"]] if issued is None else issued))
        self.assertEqual(check([["B", "X", "01"], ["A", "X", "01"]]),
                         {"status": "review", "already_issued": ["A", "B"], "shared_drafts": ["A", "B"]})
        self.assertEqual(check([["A", "Y", "01"], ["B", "X", "1"]])["status"], "match")
        self.assertEqual(check([["A", "X", "8"], ["B", "X", "8"]])["shared_drafts"], ["A", "B"])
        for rows in ([["A", "X", "2"], ["A", "Y", "2"]], [["B", "Z", "3"]], [["B", "Y", 9]]):
            self.assertEqual(check(rows), {"status": "hold"})
        self.assertEqual(check([["A", "X", "2"]], [["X", "2"]] * 2), {"status": "hold"})

    def test_folder_overrides_and_disconnected_evidence(self):
        root = ["R", None, "main"]
        nodes = [["Z", "V", None], ["V", "P", None], ["P", "R", "maps"], root, ["A", "R", None]]

        def check(folders, proposals):
            return evaluate("archive-folder-filing", dict(fictional=True, folders=folders, proposals=proposals))
        self.assertEqual(check(nodes, [["Z", "main"], ["A", "maps"]]),
                         {"status": "review", "differences": [["A", "R", "main"], ["Z", "P", "maps"]]})
        self.assertEqual(check(nodes, [["Z", "maps"], ["A", "main"]])["status"], "match")
        for extra in ([["F", "F", "own"]], [["S", "U", None], ["U", "S", None]],
                      [["F", "absent", "own"]], [["T", None, "second"]], [root]):
            self.assertEqual(check(nodes + extra, [["Z", "maps"]]), {"status": "hold"})
        for proposals in ([["P", "maps"]], [["X", "maps"]], [["Z", "maps"]] * 2, [["Z", None]]):
            self.assertEqual(check(nodes, proposals), {"status": "hold"})
        self.assertEqual(check([["B", "R", None], ["R", None, None]], [["B", "x"]]), {"status": "hold"})
