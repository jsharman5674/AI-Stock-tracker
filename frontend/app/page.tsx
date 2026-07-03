import Link from "next/link";
import { apiGet, num } from "@/lib/api";

export const dynamic = "force-dynamic";

type Row = {
  ticker: string; name: string; exchange: string; sector: string;
  country: string; price: number; market_cap: number;
  score: number; confidence: string;
};

function ScoreBadge({ score }: { score: number }) {
  const cls = score >= 65 ? "score-hi" : score >= 45 ? "score-mid" : "score-lo";
  return <span className={`badge ${cls}`}>{score.toFixed(0)}</span>;
}

export default async function Home() {
  let rows: Row[] = [];
  let error = "";
  try {
    rows = await apiGet<Row[]>("/companies");
  } catch (e) {
    error = String(e);
  }
  return (
    <>
      <h1>Coverage universe</h1>
      <p className="sub">
        Ranked by the 10-factor AI Stock Score. Click a company for its full
        dashboard, score breakdown and AI research report.
      </p>
      {error && (
        <div className="panel">
          Backend not reachable ({error}). Start it with{" "}
          <code>uvicorn app.main:app</code> in <code>backend/</code>.
        </div>
      )}
      <table>
        <thead>
          <tr>
            <th>Score</th><th>Ticker</th><th>Company</th><th>Sector</th>
            <th>Country</th><th>Price</th><th>Mkt cap (m)</th><th>Data</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.ticker} className="click">
              <td><ScoreBadge score={r.score} /></td>
              <td><Link href={`/company/${r.ticker}`}>{r.ticker}</Link></td>
              <td><Link href={`/company/${r.ticker}`}>{r.name}</Link></td>
              <td>{r.sector}</td>
              <td>{r.country}</td>
              <td>{num(r.price, 2)}</td>
              <td>{num(r.market_cap, 0)}</td>
              <td className="note">{r.confidence}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </>
  );
}
