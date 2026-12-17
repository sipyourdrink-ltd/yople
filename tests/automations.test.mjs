import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync, readdirSync} from 'node:fs';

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
  assert.equal(guides.length,382);
  assert.equal(catalog.size,guides.length);
  assert.equal(Object.keys(assignments).length,1047);
  assert.equal(Object.keys(items).length,165);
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
