import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  // Without this the generated og:image resolves to a relative URL and the
  // link-preview card comes out blank.
  metadataBase: new URL(
    process.env.NEXT_PUBLIC_SITE_URL ??
      (process.env.VERCEL_PROJECT_PRODUCTION_URL
        ? `https://${process.env.VERCEL_PROJECT_PRODUCTION_URL}`
        : "http://localhost:3000"),
  ),
  title: "World Cup 2026 — Predicted Bracket",
  description:
    "Monte Carlo model (Elo → Poisson → 20,000 simulated tournaments) for the 2026 FIFA World Cup bracket challenge.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
