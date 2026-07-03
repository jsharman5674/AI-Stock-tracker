import { apiGet, num, pct } from "@/lib/api";

export const dynamic = "force-dynamic";

function Delta({ v }: { v: number | null }) {
  if (v == null) return <span>–</span>;
  return <span className={v >= 0 ? "pos" : "neg"}>{pct(v)}</span>;
}

export default async function CompanyPage({
  params,
}: {
  params: { ticker: string };
}) {
  const d = await apiGet<any>(`/companies/${params.ticker}`);
  const m = d.metrics;
  const s = d.score;

  return (
    <>
      <h1>
        {d.name} <span className="note">{d.ticker} · {d.exchange} · {d.sector}</span>
      </h1>
      <p className="sub">
        AI Stock Score <b>{s.total}/100</b> (data confidence: {s.confidence})
      </p>

      <div className="grid">
        <div className="metric"><div className="k">Share price ({d.currency})</div>
          <div className="v">{num(d.price.last, 2)}</div>
          <div className="note">1y <Delta v={d.price.change_1y} /> · 6m <Delta v={d.price.change_6m} /></div></div>
        <div className="metric"><div className="k">Revenue growth (YoY)</div>
          <div className="v"><Delta v={m.revenue_growth_yoy} /></div></div>
        <div className="metric"><div className="k">EBITDA (m)</div>
          <div className="v">{num(m.ebitda_latest_m, 0)}</div></div>
        <div className="metric"><div className="k">EPS</div>
          <div className="v">{num(m.eps_latest, 2)}</div></div>
        <div className="metric"><div className="k">Free cash flow (m)</div>
          <div className="v">{num(m.free_cash_flow_m, 0)}</div></div>
        <div className="metric"><div className="k">ROE / ROIC</div>
          <div className="v">{pct(m.roe)} / {pct(m.roic)}</div></div>
        <div className="metric"><div className="k">Net debt / EBITDA</div>
          <div className="v">{m.net_debt_to_ebitda == null ? "–" : `${m.net_debt_to_ebitda}x`}</div></div>
        <div className="metric"><div className="k">Insider / institutional own.</div>
          <div className="v">{pct(d.ownership.insider)} / {pct(d.ownership.institutional)}</div></div>
        <div className="metric"><div className="k">Dividend yield</div>
          <div className="v">{pct(m.dividend_yield)}</div></div>
      </div>

      <h2>Score breakdown — every factor explained</h2>
      <div className="panel">
        {s.factors.map((f: any) => (
          <div key={f.factor} style={{ marginBottom: 14 }}>
            <div style={{ display: "flex", justifyContent: "space-between" }}>
              <b style={{ textTransform: "capitalize" }}>
                {f.factor.replace(/_/g, " ")}
              </b>
              <span>
                {f.score}/10 <span className="note">(weight {f.weight})</span>
              </span>
            </div>
            <div className="bar"><div style={{ width: `${f.score * 10}%` }} /></div>
            <div className="note">{f.explanation}</div>
            {f.data_gaps.length > 0 && (
              <div className="note" style={{ color: "var(--amber)" }}>
                Data gaps: {f.data_gaps.join("; ")}
              </div>
            )}
          </div>
        ))}
      </div>

      <h2>Financial statements (annual)</h2>
      <table>
        <thead>
          <tr><th>Year</th><th>Revenue</th><th>EBITDA</th><th>Net income</th>
            <th>EPS</th><th>FCF</th><th>DPS</th><th>Shares (m)</th></tr>
        </thead>
        <tbody>
          {d.financial_statements.map((y: any) => (
            <tr key={y.year}>
              <td>{y.year}</td>
              <td>{num(y.revenue, 0)}</td>
              <td>{num(y.ebitda, 0)}</td>
              <td>{num(y.net_income, 0)}</td>
              <td>{num(y.eps, 2)}</td>
              <td>{num(y.free_cash_flow, 0)}</td>
              <td>{num(y.dividends_per_share, 2)}</td>
              <td>{num(y.shares_outstanding, 0)}</td>
            </tr>
          ))}
        </tbody>
      </table>

      <h2>Announcements (AI grounding sources)</h2>
      {d.announcements.length === 0 && (
        <p className="note">No announcements loaded for this data provider.</p>
      )}
      {d.announcements.map((a: any, i: number) => (
        <div className="panel" key={i}>
          <b>{a.title}</b> <span className="note">{a.date} · {a.type}</span>
          <p style={{ margin: "6px 0 0" }}>{a.summary}</p>
        </div>
      ))}
      <p className="note">
        The AI research report (bull/bear case, risks, moat, management) is at{" "}
        <code>GET /companies/{d.ticker}/analysis</code> — requires an
        Anthropic API key on the backend.
      </p>
    </>
  );
}
