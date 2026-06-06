function pct(v) { return v === null || v === undefined ? "—" : `${Math.round(v * 100)}%`; }
function cls(m) { return m === "expert" ? "model-expert" : m === "naive-llm" ? "model-naive" : ""; }

export default function Leaderboard({ leaderboard, categories }) {
  return (
    <div className="card">
      <h2>Leaderboard</h2>
      <table>
        <thead>
          <tr>
            <th>Model</th>
            <th className="num">Overall</th>
            {categories.map((c) => <th key={c} className="num">{c}</th>)}
          </tr>
        </thead>
        <tbody>
          {leaderboard.map((r) => (
            <tr key={r.model} className={cls(r.model)}>
              <td>{r.model}</td>
              <td className="num">{pct(r.overall)}</td>
              {categories.map((c) => <td key={c} className="num">{pct(r.by_category?.[c])}</td>)}
            </tr>
          ))}
        </tbody>
      </table>
      <p className="sub" style={{ marginTop: 10 }}>
        <code>expert</code> picks the correct circuit; <code>naive-llm</code> takes the documented
        shortcut on every task that has one — every verdict comes from an ngspice run.
      </p>
    </div>
  );
}
