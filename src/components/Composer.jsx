import React, { useState } from "react";
import { Download, Plus } from "lucide-react";
import "./Composer.css";

// Every later member receives its predecessor's deliverable. This restricts the
// browser editor to simple paths. The offline composer also accepts branching DAGs.
export default function Composer({ companies, examples }) {
  const get = id => companies.find(c => c.id === id);
  const choices = chain => companies.filter(c => !chain.includes(c.id) &&
    (chain.length ? c.inputs.includes(get(chain.at(-1)).deliverable) :
      companies.some(next => c.id !== next.id && next.inputs.includes(c.deliverable))));
  const [chain, setChain] = useState(() => {
    const first = choices([])[0].id;
    return [first, choices([first])[0].id];
  });
  const [name, setName] = useState("My enterprise");
  const last = get(chain.at(-1));
  const handoffs = chain.slice(1).map((to, i) => {
    const from = chain[i], artifact = get(from).deliverable;
    const match = examples.find(e => e.from === from && e.to === to && e.artifact === artifact);
    return {from, to, artifact, acceptance: match?.acceptance ??
      "A human reviewer must verify the source and accept the result before the receiving team uses it."};
  });
  const valid = name.trim() && chain.length >= 2 && new Set(chain).size === chain.length &&
    handoffs.every(edge => get(edge.to).inputs.includes(edge.artifact) && edge.acceptance.trim());

  function change(index, id) {
    // Rebuild the suffix so changing a supplier never leaves a stale handoff.
    const next = [...chain.slice(0, index), id];
    if (index === 0) next.push(choices(next)[0].id);
    setChain(next);
  }
  function download() {
    if (!valid) return;
    const plan = {id:"custom-enterprise", title:name.trim(), mission:"Prepare " + last.deliverable + " for human review.",
      members:chain, handoffs, deliverable:last.deliverable};
    const link = document.createElement("a");
    link.href = URL.createObjectURL(new Blob([JSON.stringify(plan, null, 2) + "\n"], {type:"application/json"}));
    link.download = "custom-enterprise.json";
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 1000);
  }
  const more = choices(chain);
  return <div className="compose">
    <label>Enterprise name<input value={name} maxLength={100} autoComplete="off" required
      onChange={event => setName(event.target.value)}/></label>
    <p>Changing a company resets the steps after it.</p>
    {chain.map((id, i) => <div key={i}>
      <label>{i === 0 ? "First company" : "Receiving company " + (i + 1)}
        <select value={id} onChange={event => change(i, event.target.value)}>
          {choices(chain.slice(0, i)).map(c => <option key={c.id} value={c.id}>{c.title}</option>)}
        </select>
      </label>
      {handoffs[i] && <div className="handoff">
        <strong>{handoffs[i].artifact}</strong>
        <p>{handoffs[i].acceptance}</p>
      </div>}
    </div>)}
    <p role="status">{chain.length} companies · Final result · <strong>{last.deliverable}</strong></p>
    <div className="controls">
      {more.length > 0 && <button type="button" onClick={() => setChain([...chain, more[0].id])}>
        <Plus size={16} aria-hidden/>Add a company</button>}
      {chain.length > 2 && <button type="button" onClick={() => setChain(chain.slice(0,-1))}>Remove last</button>}
      <button type="button" className="connect-button" onClick={download} disabled={!valid}>
        <Download size={16} aria-hidden/>Download plan JSON
      </button>
    </div>
    <p>To expand the steps, run <code>python3 compose.py custom-enterprise.json</code> in the extracted Yople ZIP. The plan grants no permission to act.</p>
  </div>;
}
