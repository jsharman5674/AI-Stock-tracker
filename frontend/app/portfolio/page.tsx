"use client";

import { useState } from "react";
import { apiPost, pct } from "@/lib/api";

export default function PortfolioPage() {
  const [result, setResult] = useState<any>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function build() {
    setBusy(true);
    setError("");
    try {
      setResult(await apiPost<any>("/portfolio/build", {}));
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <h1>Portfolio builder</h1>
      <p className="sub">
        Score-tilted allocation over the coverage universe with a quality
        floor, position and sector caps. Shows expected return, risk,
        diversification and dividend yield.
      </p>
      <button onClick={build} disabled={busy}>
        {busy ? "Building…" : "Build suggested portfolio"}
      </button>
      {error && <p className="neg">{error}</p>}

      {result && (
        <>
          <h2>Portfolio characteristics</h2>
          <div className="grid">
            <div className="metric"><div className="k">Expected return (p.a.)</div>
              <div className="v">{pct(result.portfolio.expected_return)}</div></div>
            <div className="metric"><div className="k">Risk (volatility proxy)</div>
              <div className="v">{pct(result.portfolio.risk_volatility)}</div></div>
            <div className="metric"><div className="k">Dividend yield</div>
              <div className="v">{pct(result.portfolio.dividend_yield)}</div></div>
          </div>

          <h2>Holdings</h2>
          <table>
            <thead><tr><th>Ticker</th><th>Name</th><th>Weight</th><th>Score</th>
              <th>Exp. return</th><th>Yield</th><th>Sector</th><th>Country</th></tr></thead>
            <tbody>
              {result.holdings.map((h: any) => (
                <tr key={h.ticker}>
                  <td>{h.ticker}</td><td>{h.name}</td>
                  <td><b>{pct(h.weight)}</b></td>
                  <td>{h.score}</td>
                  <td>{pct(h.expected_return)}</td>
                  <td>{pct(h.dividend_yield)}</td>
                  <td>{h.sector}</td><td>{h.country}</td>
                </tr>
              ))}
            </tbody>
          </table>

          <h2>Diversification</h2>
          <div className="grid">
            <div className="panel">
              <b>By sector</b>
              {Object.entries(result.portfolio.sector_diversification).map(
                ([k, v]: any) => (
                  <div key={k} style={{ marginTop: 8 }}>
                    <div style={{ display: "flex", justifyContent: "space-between" }}>
                      <span>{k}</span><span>{pct(v)}</span>
                    </div>
                    <div className="bar"><div style={{ width: `${v * 100}%` }} /></div>
                  </div>
                ),
              )}
            </div>
            <div className="panel">
              <b>By country</b>
              {Object.entries(result.portfolio.country_diversification).map(
                ([k, v]: any) => (
                  <div key={k} style={{ marginTop: 8 }}>
                    <div style={{ display: "flex", justifyContent: "space-between" }}>
                      <span>{k}</span><span>{pct(v)}</span>
                    </div>
                    <div className="bar"><div style={{ width: `${v * 100}%` }} /></div>
                  </div>
                ),
              )}
            </div>
          </div>

          {result.excluded.length > 0 && (
            <>
              <h2>Excluded</h2>
              {result.excluded.map((e: any) => (
                <p className="note" key={e.ticker}>
                  {e.ticker} (score {e.score}) — {e.reason}
                </p>
              ))}
            </>
          )}
          <p className="note">{result.methodology}</p>
        </>
      )}
    </>
  );
}
