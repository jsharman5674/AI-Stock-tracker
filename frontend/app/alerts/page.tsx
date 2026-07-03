import Link from "next/link";
import { apiGet } from "@/lib/api";

export const dynamic = "force-dynamic";

export default async function AlertsPage() {
  const data = await apiGet<any>("/alerts");
  return (
    <>
      <h1>Alerts</h1>
      <p className="sub">
        Rules firing across the universe: director buying, insider selling,
        guidance changes, dividend changes, large price moves, attractive
        valuations.
      </p>
      <table>
        <thead><tr><th>Ticker</th><th>Type</th><th>Severity</th><th>Detail</th></tr></thead>
        <tbody>
          {data.alerts.map((a: any, i: number) => (
            <tr key={i}>
              <td><Link href={`/company/${a.ticker}`}>{a.ticker}</Link></td>
              <td>{a.type.replace(/_/g, " ")}</td>
              <td className={a.severity === "warning" ? "neg" : "pos"}>{a.severity}</td>
              <td>{a.message}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <h2>Not yet active</h2>
      {data.inactive_alert_types.map((t: any) => (
        <p className="note" key={t.type}>
          <b>{t.type.replace(/_/g, " ")}</b>: {t.reason}
        </p>
      ))}
    </>
  );
}
