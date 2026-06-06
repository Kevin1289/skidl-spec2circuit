"use client";

import { useState } from "react";
import dynamic from "next/dynamic";

const BodeChart = dynamic(() => import("./BodeChart"), { ssr: false });

function Candidate({ c }) {
  const [open, setOpen] = useState(false);
  return (
    <div className="candidate">
      <div className="head" onClick={() => setOpen((o) => !o)}>
        <span className={`pill ${c.passed ? "pass" : "fail"}`}>{c.passed ? "PASS" : "FAIL"}</span>
        <span className="name">{c.name}</span>
        {c.failure_class && <span className="pill cat">{c.failure_class}</span>}
        <span className="muted" style={{ marginLeft: "auto", fontSize: 12 }}>{open ? "▾" : "▸"} netlist</span>
      </div>
      {c.description && <div className="why">{c.description}</div>}
      {open && c.netlist_code && <pre>{c.netlist_code}</pre>}
      {open && <div className="detailtext">verifier: {c.detail}</div>}
    </div>
  );
}

export default function TaskDetail({ task }) {
  if (!task) return <div className="card muted">Select a task.</div>;
  const schematic = task.assets?.schematic;
  const plot = task.assets?.plot;
  return (
    <div className="card">
      <div style={{ display: "flex", gap: 8, alignItems: "center", marginBottom: 6 }}>
        <span className="pill cat">{task.category}</span>
        <span className="pill cat">{task.difficulty}</span>
      </div>
      <h2 style={{ marginTop: 0 }}>{task.id}</h2>
      <p style={{ marginTop: 0 }}>{task.prompt}</p>
      <p className="sub">target: <code>{JSON.stringify(task.spec)}</code> · golden: <code>{task.golden_summary}</code></p>

      {schematic && (
        <div className="schematic" style={{ marginBottom: 12 }}>
          <img src={schematic} alt={`${task.id} schematic`} />
        </div>
      )}
      {plot && <BodeChart plotPath={plot} />}

      <h3 style={{ fontSize: 14, marginBottom: 4, marginTop: 14 }}>Candidates</h3>
      {task.candidates.map((c) => <Candidate key={c.name} c={c} />)}
    </div>
  );
}
