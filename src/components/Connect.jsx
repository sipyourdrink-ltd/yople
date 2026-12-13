import React, { useState } from "react";
import * as Dialog from "@radix-ui/react-dialog";
import { Copy, Check, X, ArrowUpRight, Plug } from "lucide-react";

export default function Connect() {
  const address = "https://yople.org/mcp";
  const [status, setStatus] = useState("Copy URL");
  return <Dialog.Root onOpenChange={()=>setStatus("Copy URL")}>
    <Dialog.Trigger className="connect-button"><Plug size={16} aria-hidden/>Connect</Dialog.Trigger>
    <Dialog.Portal>
      <Dialog.Overlay className="shade"/>
      <Dialog.Content className="connect-panel">
        <Dialog.Close className="close-btn" aria-label="Close"><X size={20}/></Dialog.Close>
        <span className="eyebrow">Read-only · No API key</span>
        <Dialog.Title>Connect your agent</Dialog.Title>
        <Dialog.Description>Choose Streamable HTTP in your MCP client and paste this address.</Dialog.Description>
        <div className="endpoint"><code>{address}</code><button className="connect-button" onClick={async()=>{
          try { await navigator.clipboard.writeText(address); setStatus("Copied"); }
          catch { setStatus("Select the URL to copy"); }
        }}>{status === "Copied" ? <Check size={15} aria-hidden/> : <Copy size={15} aria-hidden/>}<span aria-live="polite">{status}</span></button></div>
        <p>Try “Find a workflow for checking a news lead.” Use public keywords only.</p>
        <a href="/agents">API and offline setup <ArrowUpRight size={16} aria-hidden/></a>
      </Dialog.Content>
    </Dialog.Portal>
  </Dialog.Root>;
}
