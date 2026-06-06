"use client";

import { useEffect, useState } from "react";

const W = 560, H = 240, M = { l: 44, r: 12, t: 12, b: 30 };

export default function BodeChart({ plotPath }) {
  const [plot, setPlot] = useState(null);
  useEffect(() => {
    fetch(plotPath).then((r) => r.json()).then(setPlot).catch(() => setPlot(false));
  }, [plotPath]);

  if (plot === false) return null;
  if (!plot) return <div className="bode muted" style={{ padding: 16 }}>loading plot…</div>;

  const curves = plot.curves || {};
  const all = Object.values(curves);
  if (!all.length) return null;

  const xs = all.flatMap((c) => c.x).filter((v) => v > 0);
  const ys = all.flatMap((c) => c.y).filter((v) => isFinite(v));
  const xmin = Math.log10(Math.min(...xs)), xmax = Math.log10(Math.max(...xs));
  const ymin = Math.max(-80, Math.min(...ys) - 3), ymax = Math.max(...ys) + 3;
  const px = (f) => M.l + ((Math.log10(f) - xmin) / (xmax - xmin)) * (W - M.l - M.r);
  const py = (db) => M.t + (1 - (db - ymin) / (ymax - ymin)) * (H - M.t - M.b);

  const color = (name) => (name === "correct" ? "#3fb950" : "#f85149");
  const decades = [];
  for (let e = Math.ceil(xmin); e <= Math.floor(xmax); e++) decades.push(10 ** e);

  return (
    <div className="bode">
      <svg viewBox={`0 0 ${W} ${H}`} width="100%" role="img" aria-label="Bode magnitude plot">
        {/* y gridlines */}
        {[0, 0.25, 0.5, 0.75, 1].map((t, i) => {
          const db = ymin + t * (ymax - ymin);
          const y = py(db);
          return (
            <g key={i}>
              <line x1={M.l} y1={y} x2={W - M.r} y2={y} stroke="#2d333b" />
              <text x={M.l - 6} y={y + 3} fill="#8b949e" fontSize="10" textAnchor="end">{db.toFixed(0)}</text>
            </g>
          );
        })}
        {/* x decade ticks */}
        {decades.map((f, i) => (
          <g key={i}>
            <line x1={px(f)} y1={M.t} x2={px(f)} y2={H - M.b} stroke="#21262d" />
            <text x={px(f)} y={H - M.b + 14} fill="#8b949e" fontSize="10" textAnchor="middle">
              {f >= 1000 ? `${f / 1000}k` : f}
            </text>
          </g>
        ))}
        {/* curves */}
        {Object.entries(curves).map(([name, c]) => (
          <polyline key={name} fill="none" stroke={color(name)} strokeWidth="2"
            points={c.x.map((f, i) => `${px(f)},${py(c.y[i])}`).join(" ")} />
        ))}
        <text x={M.l} y={H - 2} fill="#8b949e" fontSize="10">frequency (Hz, log) — magnitude (dB)</text>
      </svg>
      <div className="legend">
        {Object.keys(curves).map((n) => (
          <span key={n}><i style={{ background: color(n) }} />{n}</span>
        ))}
      </div>
    </div>
  );
}
