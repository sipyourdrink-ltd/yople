import copy
import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from import_batch import run, validate_manifest


class BatchImport(unittest.TestCase):
    def test_identical_text_keeps_different_declarations_visible(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            raw = b"# Read me\n## First\nFollow this example.\n"
            def row(i, evidence, **changes):
                name = f"source-{i}.md"
                (root / name).write_bytes(raw)
                return dict({"path": name, "adapter": "markdown-headings@1",
                             "sha256": hashlib.sha256(raw).hexdigest(),
                             "canonical_url": "https://example.invalid/guide",
                             "revision": "a", "license": "MIT", "rights_decision": "adapt",
                             "rights_evidence": "https://" + evidence}, **changes)
            rows = [row(0, "books.invalid/terms"),
                    row(1, "books.invalid/terms"),
                    row(2, "BOOKS.invalid/license", license="unknown"),
                    row(3, "other.invalid/terms", revision="b"),
                    row(4, "books.invalid:bad/terms"),
                    row(5, "books.invalid/terms", rights_decision="hold")]
            with patch("urllib.request.urlopen", side_effect=AssertionError("Offline only")):
                results = run({"version": 1, "items": rows}, root, root / "staging")["results"]
            self.assertEqual([r["status"] for r in results], ["staged"] + ["duplicate"] * 4 + ["held"])
            self.assertNotIn("review_differences", results[1])
            self.assertEqual(results[2]["review_differences"], ["license", "rights_evidence"])
            self.assertEqual(results[2]["evidence_host_comparison"], "same")
            self.assertEqual(results[3]["evidence_host_comparison"], "different")
            self.assertEqual(results[3]["review_differences"], ["revision", "rights_evidence"])
            self.assertEqual(results[4]["evidence_host_comparison"], "unknown")
            self.assertNotIn("review_differences", results[5])
            self.assertEqual(len(list((root / "staging").iterdir())), 1)
            self.assertNotIn("books.invalid", str(results[2:]))

    def test_actual_inputs_hash_duplicates_holds_losses_and_repeat(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            raw = b'# Checklist\n## Count pieces\nRead the supplied list.\n'
            for name in ('one.md', 'copy.md', 'corrupt.md'):
                (root / name).write_bytes(raw if name != 'corrupt.md' else b'changed')
            def row(name, decision='adapt'):
                return {'path': name, 'sha256': hashlib.sha256(raw).hexdigest(), 'adapter': 'markdown-headings@1',
                        'canonical_url': 'https://example.invalid/'+name, 'revision': 'fictional-v1',
                        'license': 'Apache-2.0', 'rights_decision': decision,
                        'rights_evidence': 'https://example.invalid/LICENSE'}
            manifest = {'version':1, 'items':[row('one.md'), row('copy.md'), row('unread.md','hold'), row('idea.md','original-ideas')]}
            with patch('urllib.request.urlopen', side_effect=AssertionError('No fetching')):
                first = run(manifest, root, root/'staging')
                second = run(manifest, root, root/'staging')
            self.assertEqual(first, second)
            self.assertEqual([r['status'] for r in first['results']], ['staged','duplicate','held','held'])
            self.assertFalse(first['results'][0]['valid_envelope'])
            self.assertEqual(len(list((root/'staging').iterdir())), 1)
            # A declared digest already seen elsewhere cannot hide changed bytes.
            bad = {'version':1,'items':[row('one.md'),row('corrupt.md')]}
            self.assertEqual(run(bad, root, root/'staging')['results'][1]['status'],'error')
            self.assertEqual(first['publication'],'disabled')

    def test_manifest_rejects_unknown_adapters_duplicate_rows_and_unsafe_paths(self):
        base={'version':1,'items':[{'path':'file.md','sha256':'a'*64,'adapter':'markdown-headings@1',
             'canonical_url':'https://example.invalid/file.md','revision':'v1','license':'Apache-2.0',
             'rights_decision':'adapt','rights_evidence':'https://example.invalid/LICENSE'}]}
        for key, value in [('adapter','unreviewed@1'),('sha256','unknown'),('revision',''),('license','  '),('rights_decision','public'),
                           ('canonical_url','https://'),('rights_evidence','https://')]:
            changed=copy.deepcopy(base);changed['items'][0][key]=value
            with self.assertRaises(ValueError): validate_manifest(changed)
        with self.assertRaises(ValueError): validate_manifest({'version':1,'items':base['items']*2})
        with tempfile.TemporaryDirectory() as temp:
            for path in ('../outside.md','/outside.md','a/../file.md','a\\file.md'):
                changed=copy.deepcopy(base);changed['items'][0]['path']=path
                result=run(changed, Path(temp).resolve(),Path(temp)/'staging')
                self.assertEqual(result['results'][0]['status'],'error')
                self.assertFalse((Path(temp)/'staging').exists())
