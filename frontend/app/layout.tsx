import type { Metadata } from "next";
import { GeistSans } from "geist/font/sans";
import "@fontsource/source-serif-4/latin-500.css";
import "./globals.css";
export const metadata: Metadata = {
  title: "LedgerLens — Credit-card complaints",
  description: "Explore consumer-finance complaints. Check every claim.",
};
export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className={GeistSans.variable}>
      <body>{children}</body>
    </html>
  );
}
