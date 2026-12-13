import React, { useState } from "react";
import * as Dialog from "@radix-ui/react-dialog";
import { Copy, Check, X, ArrowUpRight, Plug } from "lucide-react";

function CopyValue({ value, label }) {
  const [status, setStatus] = useState(label);
  return <div className="endpoint">
    <code>{value}</code>
    <button className="connect-button" onClick={async()=>{
      try { await navigator.clipboard.writeText(value); setStatus("Copied"); }
      catch { setStatus("Select the text to copy"); }
    }}>{status === "Copied" ? <Check size={15} aria-hidden/> : <Copy size={15} aria-hidden/>}<span aria-live="polite">{status}</span></button>
  </div>;
}

export default function Connect() {
  const address = "https://yople.org/mcp";
  return <Dialog.Root>
    <Dialog.Trigger className="connect-button"><Plug size={16} aria-hidden/>Connect</Dialog.Trigger>
    <Dialog.Portal>
      <Dialog.Overlay className="shade"/>
      <Dialog.Content className="connect-panel">
        <Dialog.Close className="close-btn" aria-label="Close"><X size={20}/></Dialog.Close>
        <span className="eyebrow">Read-only · No API key</span>
        <Dialog.Title>Connect your agent</Dialog.Title>
        <Dialog.Description>Add a custom connector in Claude or use Streamable HTTP in another MCP client.</Dialog.Description>
        <CopyValue value={address} label="Copy URL"/>
        <strong>Claude Code</strong>
        <CopyValue value={"claude mcp add --transport http yople " + address} label="Copy command"/>
        <p>Try “Find the Harvest Network graph. Which steps need a person?” Use public keywords only.</p>
        <p><a href="/yople-skill.zip" download>Download the Claude skill ↓</a></p>
        <a href="/agents">API and offline setup <ArrowUpRight size={16} aria-hidden/></a>
      </Dialog.Content>
    </Dialog.Portal>
  </Dialog.Root>;
}
