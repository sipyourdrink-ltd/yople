"""Contract checks for the generated library. Run scripts/build.py first."""
import json
import re
import hashlib
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"


class LibraryTests(unittest.TestCase):
    def test_reader(self):
        html=(DIST/'index.html').read_text()
        self.assertIn('Your people. Human or otherwise.',html)
        self.assertNotIn('For Ye,', html)
        self.assertIn('departments/index.html',html)
        self.assertNotIn('@@',html)
        self.assertIn('1390 workflows, 57 roles and 1402 scenarios',html)
        self.assertIn('application/ld+json',html)

    def test_integrity(self):
        data=json.loads((DIST/'index.json').read_text())
        self.assertEqual(len(data['workflows']),1390)
        self.assertEqual(len(data['roles']),57)
        self.assertEqual(len(data['sops']),22)
        self.assertEqual(len(data['departments']),32)
        self.assertEqual(sum(len(w['scenarios']) for w in data['workflows']),1402)
        for entry in data['workflows']:
            raw=(DIST/entry['path']).read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(),entry['sha256'])
            self.assertNotIn('gap',json.loads(raw))
            page=(DIST/'workflows'/(entry['id']+'.html')).read_text()
            self.assertIn(entry['id'], page)

    def test_every_sop_has_a_nonempty_hosted_page_description(self):
        # The hosted SOP page uses the Purpose section as its description.
        index = json.loads((DIST / 'index.json').read_text())
        for entry in index['sops']:
            with self.subTest(sop=entry['id']):
                sop = json.loads((DIST / entry['path']).read_text())
                purposes = re.findall(r'^## Purpose\n([\s\S]*?)(?=^## |\Z)',
                                      sop['body'], flags=re.MULTILINE)
                self.assertEqual(len(purposes), 1, 'SOP needs one exact ## Purpose section')
                self.assertTrue(purposes[0].strip(), 'SOP Purpose must supply a description')

    def test_offline_and_discovery(self):
        with zipfile.ZipFile(DIST/'yople.zip') as z:
            self.assertIsNone(z.testzip())
            for doc in ("README.md", "ATTRIBUTION.md"):
                for link in re.findall(r"\]\(([^)]+)\)", z.read("Yople/" + doc).decode()):
                    if "://" not in link:
                        self.assertIn("Yople/" + link, z.namelist())
            for path in ('index.html','departments.json','openapi.json','LICENSE','NOTICE','NOTICE-org-kit','verify.py'):
                self.assertEqual(z.read('Yople/'+path),(DIST/path).read_bytes())
        self.assertEqual(json.loads((DIST/'.well-known/api-catalog').read_text())['linkset'][0]['service-desc'][0]['href'].split('/')[-1],'openapi.json')
        for fn in ('llms.txt','llms-full.txt','ai.txt','sitemap.xml','robots.txt','social.png'):
            self.assertGreater((DIST/fn).stat().st_size,50)
