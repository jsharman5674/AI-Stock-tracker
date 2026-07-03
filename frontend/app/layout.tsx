import "./globals.css";
import Link from "next/link";

export const metadata = {
  title: "AI Stock Tracker",
  description: "AI-powered investing research platform",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <nav>
          <Link href="/" className="brand">AI Stock Tracker</Link>
          <Link href="/">Companies</Link>
          <Link href="/screener">Disconnect Screener</Link>
          <Link href="/portfolio">Portfolio Builder</Link>
          <Link href="/alerts">Alerts</Link>
          <Link href="/chat">AI Chat</Link>
        </nav>
        <main>{children}</main>
      </body>
    </html>
  );
}
