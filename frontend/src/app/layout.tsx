import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "GrowthGPT — AI-Powered Business Growth Intelligence",
  description:
    "Multi-tenant SaaS growth analytics, CRM OAuth intelligence, and OpenAI revenue copilot.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="dark">
      <body className="min-h-screen bg-[#060913] text-slate-100 antialiased selection:bg-emerald-500/30 selection:text-emerald-200">
        {children}
      </body>
    </html>
  );
}
