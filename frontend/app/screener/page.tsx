import Link from "next/link";
import { apiGet, pct } from "@/lib/api";

export const dynamic = "force-dynamic";

export default async function ScreenerPage() {
  const data = await apiGet<any>("/screener/price-disconnect");
  return (
    <>
      <h1>Price / fundamentals disconnect</h1>
      <p className="sub">
        Companies whose share price fell while revenue <em>and</em> profit
        grew — {data.criteria}. The explain endpoint asks the AI to account
        for the gap using annual reports and announcements only.
      </p>
      <table>
        <thead>
          <tr><th>Ticker</th><th>Company</th><th>Sector</th>
            <th>Price 1y</th><th>Revenue</th><th>Profit</th></tr>
        </thead>
        <tbody>
          {data.matches.map((m: any) => (
            <tr key={m.ticker} className="click">
              <td><Link href={`/company/${m.ticker}`}>{m.ticker}</Link></td>
              <td>{m.name}</td>
              <td>{m.sector}</td>
              <td className="neg">{pct(m.price_change_1y)}</td>
              <td className="pos">{pct(m.revenue_growth)}</td>
              <td className="pos">{pct(m.profit_growth)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      {data.matches.length === 0 && <p>No matches in the current universe.</p>}
    </>
  );
}
