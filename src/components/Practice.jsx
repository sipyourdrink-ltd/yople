import { useEffect, useState } from "react";
import { ChevronDown, Copy } from "lucide-react";
import "./Practice.css";

export default function Practice({ id, example }) {
  return <Exercise key={id} id={id} example={example} />;
}

function Exercise({ id, example }) {
  const [interactive, setInteractive] = useState(false);
  const [copyStatus, setCopyStatus] = useState("");
  const [panel, setPanel] = useState("closed");
  const [answer, setAnswer] = useState(null);
  const url = `/answers/${encodeURIComponent(id)}.json`;
  const titleId = `practice-${id}`;
  const panelId = `${titleId}-answer`;
  const pending = panel === "pending";

  useEffect(() => setInteractive(true), []);

  useEffect(() => {
    if (!pending) return;
    const controller = new AbortController();
    async function loadAnswer() {
      try {
        const response = await fetch(url, { signal: controller.signal });
        if (!response.ok) throw new Error("Answer unavailable");
        const data = await response.json();
        if (
          data?.id !== id ||
          typeof data.gap !== "string" || !data.gap.trim() ||
          typeof data.check !== "string" || !data.check.trim()
        ) throw new Error("Incomplete or mismatched answer");
        if (controller.signal.aborted) return;
        setAnswer(data);
        setPanel("open");
      } catch {
        if (!controller.signal.aborted) setPanel("error");
      }
    }
    loadAnswer();
    return () => controller.abort();
  }, [pending, url, id]);

  async function copyCase() {
    setCopyStatus("");
    try {
      await navigator.clipboard.writeText(example);
      setCopyStatus("Case copied.");
    } catch {
      setCopyStatus("Couldn’t copy. Select the case text and copy it manually.");
    }
  }

  function toggleAnswer() {
    if (pending) return;
    setPanel(panel === "open" ? "closed" : answer ? "open" : "pending");
  }

  return (
    <section className="practice" aria-labelledby={titleId}>
      <div className="practice__heading">
        <h2 id={titleId}>Try a fictional case</h2>
        {interactive && (
          <button className="practice__copy" type="button" onClick={copyCase}>
            <Copy size={15} aria-hidden="true" /> Copy case
          </button>
        )}
      </div>
      <p className="practice__example">{example}</p>
      <p className="practice__message" role="status">{copyStatus}</p>
      <p className="practice__question">
        What does the evidence support? What would you check before proceeding?
      </p>
      <div className="practice__actions">
        {interactive && (
          <button
            className="practice__toggle"
            type="button"
            aria-expanded={panel === "open"}
            aria-controls={panelId}
            aria-disabled={pending}
            onClick={toggleAnswer}
          >
            {panel === "open" ? "Hide answer" : panel === "error" ? "Try again" : "Check your answer"}
            <ChevronDown size={17} aria-hidden="true" />
          </button>
        )}
        <a href={url}>Answer key (JSON)</a>
      </div>
      <p className="practice__message" role="status">
        {pending && "Loading the answer…"}
        {panel === "error" && "Couldn’t load the answer. Try again or open the JSON link."}
      </p>
      <div id={panelId} aria-live="polite" aria-busy={pending}>
        {panel === "open" && answer && (
          <div className="practice__answer">
            <h3>What the evidence supports</h3>
            <p>{answer.gap}</p>
            <h3>What to check next</h3>
            <p>{answer.check}</p>
          </div>
        )}
      </div>
    </section>
  );
}
