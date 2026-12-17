import React, { useState } from "react";
import * as Dialog from "@radix-ui/react-dialog";
import { Copy, Check, X, ArrowUpRight, Plug } from "lucide-react";

function CopyValue({ value, label, copied, manual }) {
  const [status, setStatus] = useState(label);
  return <div className="endpoint">
    <code>{value}</code>
    <button className="connect-button" onClick={async()=>{
      try { await navigator.clipboard.writeText(value); setStatus(copied); }
      catch { setStatus(manual); }
    }}>{status === copied ? <Check size={15} aria-hidden/> : <Copy size={15} aria-hidden/>}<span aria-live="polite">{status}</span></button>
  </div>;
}

export default function Connect({labels,quick,guide,lang}) {
  const address = "https://yople.org/mcp";
  return <Dialog.Root>
    <Dialog.Trigger className="connect-button"><Plug size={16} aria-hidden/>{labels.connect}</Dialog.Trigger>
    <Dialog.Portal>
      <Dialog.Overlay className="shade"/>
      <Dialog.Content className="connect-panel">
        <Dialog.Close className="close-btn" aria-label={labels.close}><X size={20}/></Dialog.Close>
        <span className="eyebrow">{labels.notice}</span>
        <Dialog.Title>{labels.title}</Dialog.Title>
        <Dialog.Description>{labels.body}</Dialog.Description>
        <strong>{quick.tabs[1]}</strong>
        <CopyValue value={"claude mcp add --transport http yople " + address} label={quick.actions[1]} copied={quick.copied} manual={labels.manual}/>
        <strong>{quick.tabs[2]}</strong>
        <CopyValue value={address} label={quick.actions[2]} copied={quick.copied} manual={labels.manual}/>
        <p>{labels.try}</p>
        <p><a href="/yople-skill.zip" download>{labels.skill} {lang!=="en" && <small lang="en">(English)</small>} ↓</a></p>
        <a href={guide}>{labels.setup} <ArrowUpRight size={16} aria-hidden/></a>
      </Dialog.Content>
    </Dialog.Portal>
  </Dialog.Root>;
}
