import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync, readdirSync} from 'node:fs';
import {runInNewContext} from 'node:vm';

const root = new URL('../public/automations/', import.meta.url);
const read = file => JSON.parse(readFileSync(file,'utf8'));
const {items,links} = read(new URL('../src/lib/automations.json',import.meta.url));

test('Automation links separate related procedures from standalone checks', () => {
  const ids = new Set(read(new URL('../dist/index.json',import.meta.url)).workflows.map(w => w.id));
  for(const [id, link] of Object.entries(links)) {
    assert.ok(ids.has(id),id);
    assert.ok(Object.hasOwn(items,link.id),link.id);
    assert.ok(['DIRECT','RELATED'].includes(link.scope));
    assert.ok(link.reason.trim());
    if(link.id.startsWith('check-')) {
      assert.equal(link.scope,'DIRECT');
      assert.equal(link.id,'check-'+id);
    }
  }
});

test('Each calculation ships three definitions and a complete kit without active triggers or connections', () => {
  const allowed = new Set(['manualTrigger','code','executeWorkflowTrigger','stickyNote'].map(k=>'n8n-nodes-base.'+k));
  const keys = new Set();
  assert.ok(items.receive);
  for(const [id, task] of Object.entries(items)) {
    assert.match(id,/^[a-z0-9-]+$/);
    assert.equal(id,task.id);
    assert.equal(task.steps[task.step-1],task.instruction);
    assert.ok(task.gate && task.acceptance && task.input && task.output);
    const local = new URL(id+'/',root);
    assert.deepEqual(readdirSync(local).sort(),['n8n.json','yople-'+id+'.recipe.json','zapier.json']);
    const workflow = read(new URL('n8n.json',local));
    assert.equal(workflow.active,false);
    assert.ok(!keys.has(workflow.id));
    keys.add(workflow.id);
    for (const node of workflow.nodes) {
      assert.ok(allowed.has(node.type));
      assert.equal(node.credentials,undefined);
    }
    assert.ok(read(new URL('zapier.json',local))['/workflow.ts']);
    assert.ok(read(new URL('yople-'+id+'.recipe.json',local)).code);
    assert.equal(readFileSync(new URL(id+'.zip',root)).readUInt32LE(0),0x04034b50);
  }
  assert.equal(readdirSync(root).length,2*keys.size);
});

test('Procedure links resolve to an explicit step and every procedure calculation has a guide', () => {
  const guides = read(new URL('../src/lib/procedures.json',import.meta.url));
  const assignments = read(new URL('../src/lib/procedure-links.json',import.meta.url));
  const ids = new Set(read(new URL('../dist/index.json',import.meta.url)).workflows.map(row => row.id));
  const catalog = new Map(guides.map(g => [g.id,g]));
  assert.equal(guides.length,408);
  assert.equal(catalog.size,guides.length);
  assert.equal(Object.keys(assignments).length,1078);
  assert.equal(Object.keys(items).length,169);
  for (const g of guides) {
    assert.match(g.id,/^[a-z0-9-]+$/);
    assert.ok(g.role && g.deliverable && g.human_gate && g.acceptance && g.challenge);
    assert.equal(g.tool,Object.hasOwn(items,g.id));
    assert.ok(g.steps.length>=11 && g.steps.every(s => s.trim()));
    assert.ok(g.sources.length);
    for (const source of g.sources) assert.equal(new URL(source.url).origin,'https://github.com');
  }
  for (const [record,link] of Object.entries(assignments)) {
    assert.ok(ids.has(record),record);
    assert.ok(Number.isInteger(link.step) && catalog.get(link.id)?.steps[link.step-1],record);
  }
  for (const task of Object.values(items)) {
    if (!task.id.startsWith('check-')) assert.deepEqual(catalog.get(task.id).steps,task.steps);
  }
});

test('Every newsroom assignment leads to its guide and the calculators point at the exact review step', () => {
  const assignments = read(new URL('../src/lib/procedure-links.json',import.meta.url));
  const guides = read(new URL('../src/lib/procedures.json',import.meta.url));
  const cards = read(new URL('../data/newsroom.json',import.meta.url));
  const seen = new Set();
  for (const {id} of cards) {
    const link = assignments[id];
    const guide = guides.find(g => g.id === link.id);
    assert.ok(guide.id.startsWith('newsroom-') && guide.steps[link.step-1]);
    seen.add(guide.id);
    if (guide.tool) {
      assert.equal(links[id].scope, 'DIRECT');
      assert.equal(links[id].id, guide.id);
      assert.equal(link.step, items[guide.id].step);
    }
  }
  assert.equal(seen.size, 8);
});

function calculationCheck(id) {
  const flow = read(new URL(id + '/n8n.json', root));
  const code = name => flow.nodes.find(node => node.name === name).parameters.jsCode;
  const evaluate = (source, values = {}) => runInNewContext('(function(){' + source + '})()', values,
    {timeout: 1000, contextCodeGeneration: {strings: false, wasm: false}});
  const examples = evaluate(code('Example cases only'));
  function run(packet) {
    const [result] = evaluate(code('Prepare decision'), {$input: {all: () => [{json: packet}]}});
    assert.equal(result.json.task, id);
    assert.equal(result.json.approved, false);
    return JSON.parse(JSON.stringify(result.json));
  }
  assert.deepEqual(Array.from(examples, item => run(item.json).route), ['review', 'hold', 'hold']);
  return {run, sample: examples[0].json};
}

test('The newsroom budget keeps open reservations, checks the boundary and rejects unsafe totals', () => {
  const {run, sample} = calculationCheck('newsroom-spend-reserve');
  const pending = {id:'review-3', amountMicro:25000, status:'pending'};
  const open = run({...sample,ledger:[...sample.ledger,pending]});
  assert.equal(open.route, 'hold');
  assert.equal(open.details.freeMicro,550000);
  assert.equal(open.details.marginMicro,150000);
  assert.equal(run({...sample,nextMaxMicro:575000}).route,'review');
  for (const nextMaxMicro of [575001,0.5,'200',0,Number.MAX_SAFE_INTEGER]) {
    assert.equal(run({...sample,nextMaxMicro}).route,'hold');
  }
});

test('A stale review holds the pair even if the claim sets match', () => {
  const {run, sample} = calculationCheck('newsroom-bilingual-review');
  const stale = run({...sample,ru:{...sample.ru,checkedRevision:'ru-3'}});
  assert.equal(stale.route,'hold');
  assert.equal(stale.details.ru.stale,true);
  assert.equal(run({...sample,en:{...sample.en,claims:['C2','C2']}}).route,'hold');
});

test('A partial delivery is never an empty slot, and a repeated event cannot fill two slots', () => {
  const {run, sample} = calculationCheck('newsroom-slot-recovery');
  const [first] = sample.deliveries;
  const slot = sample.dueSlots[1];
  assert.deepEqual(run(sample).details.gaps,[slot]);
  assert.equal(run({...sample,deliveries:[first,{...first,slot}]}).route,'hold');
  const issue = run({...sample,deliveries:[first,{slot,event:'second',en:false,ru:false}]});
  assert.equal(issue.route,'hold');
  assert.deepEqual(issue.details.gaps,[]);
  assert.deepEqual(issue.details.unresolved,[slot]);
  for (const asOf of ['2026-02-31T09:00Z','2026-03-12T08:44Z']) {
    assert.equal(run({...sample,asOf}).route,'hold');
  }
});

const academicIds = [
  'research-scope', 'research-prior-art', 'research-rights', 'research-protocol',
  'research-design-review', 'evidence-freeze', 'evidence-rerun', 'evidence-reconcile',
  'evidence-review', 'paper-claims', 'paper-draft', 'paper-text-review',
  'paper-repo-review', 'paper-reconcile', 'paper-human-review'
];

test('The academic guides link to their own supervised procedure and the public field guide', () => {
  const assignments = read(new URL('../src/lib/procedure-links.json',import.meta.url));
  const guides = read(new URL('../src/lib/procedures.json',import.meta.url));
  const source = 'https://github.com/sipyourdrink-ltd/yople/blob/main/docs/academic.md';
  for (const id of academicIds) {
    const guide = guides.find(g => g.id === id);
    const link = assignments[id];
    assert.equal(link.id,id);
    assert.ok(guide.steps[link.step-1]);
    assert.ok(guide.human_gate);
    assert.ok(guide.sources.length && guide.sources.every(s => s.url === source));
    assert.equal(guide.tool,id === 'evidence-rerun');
    assert.equal(Object.hasOwn(links,id),id === 'evidence-rerun');
  }
  assert.equal(links['evidence-rerun'].scope,'DIRECT');
  assert.equal(assignments['evidence-rerun'].step,items['evidence-rerun'].step);
});

test('The paired calculation holds missing units, rejects impossible counts, and preserves direction', () => {
  const {run, sample} = calculationCheck('evidence-rerun');
  assert.deepEqual(run(sample).details,{observed:20,missing:0,baseline:12,candidate:14,deltaPP:10});
  const missing = run({...sample,expected:21});
  assert.equal(missing.route,'hold');
  assert.deepEqual(missing.details,{observed:20,missing:1,baseline:12,candidate:14,deltaPP:null});
  assert.equal(run({...sample,wins:2,losses:4}).details.deltaPP,-10);
  const zero = {expected:20,both:0,neither:0,wins:0,losses:0};
  assert.deepEqual(run(zero).details,{observed:0,missing:20,baseline:0,candidate:0,deltaPP:null});
  assert.equal(run({...zero,expected:1000000,wins:1000000}).details.deltaPP,100);
  assert.equal(run({...zero,expected:1,losses:1}).details.deltaPP,-100);
  assert.equal(run({...zero,neither:20}).details.deltaPP,0);
  for (const invalid of [null,[],{...sample,expected:19},{...zero,expected:0},
    {...sample,wins:'4'},{...sample,wins:4.5},{...sample,wins:-1},
    {...sample,expected:1000001},{...sample,extra:0},{expected:20}]) {
    const result = run(invalid);
    assert.equal(result.route,'hold');
    assert.ok(result.error);
    assert.equal(result.details,undefined);
  }
});
