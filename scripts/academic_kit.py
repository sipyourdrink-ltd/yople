"""Rebuild the paired-count kit using the public metadata and inactive adapters.

Run python3 -B scripts/academic_kit.py locally. All example counts are synthetic.
"""
import json

if __package__:
    from .newsroom_kits import ROOT, ASSETS, bundle_with_inputs, write_bundle
else:
    from newsroom_kits import ROOT, ASSETS, bundle_with_inputs, write_bundle

KEY = 'evidence-rerun'
KERNEL = r'''function screen(x) {
  const names = ["expected", "both", "neither", "wins", "losses"];
  if (!x || typeof x !== "object" || Array.isArray(x) ||
      Object.keys(x).length !== names.length ||
      !names.every(name => Object.hasOwn(x, name) && Number.isSafeInteger(x[name]) &&
        x[name] >= 0 && x[name] <= 1000000)) {
    throw new Error("Invalid field");
  }
  const observed = x.both + x.neither + x.wins + x.losses;
  if (x.expected === 0 || observed > x.expected) throw new Error("Invalid field");
  const missing = x.expected - observed;
  return {
    route: missing ? "hold" : "review",
    details: {
      observed,
      missing,
      baseline: x.both + x.losses,
      candidate: x.both + x.wins,
      deltaPP: missing ? null : 100 * (x.wins - x.losses) / x.expected
    }
  };
}'''


def bundle(guide, task):
    sample = dict(expected=20, both=10, neither=4, wins=4, losses=2)
    cases = dict(review=sample, hold=dict(sample, expected=21), invalid=dict(sample, expected=19))
    # Independent hand-calculated expected results for the complete and incomplete panels.
    expected = [dict(observed=20, missing=0, baseline=12, candidate=14, deltaPP=10),
                dict(observed=20, missing=1, baseline=12, candidate=14, deltaPP=None)]
    return bundle_with_inputs(guide, task, KERNEL, cases, expected)


def build(destination):
    guides = json.loads((ROOT / 'src/lib/procedures.json').read_bytes())
    guide = next(row for row in guides if row['id'] == KEY)
    task = json.loads((ROOT / 'src/lib/automations.json').read_bytes())['items'][KEY]
    write_bundle(destination, KEY, bundle(guide, task), (2026, 12, 22))


if __name__ == '__main__':
    build(ASSETS)
