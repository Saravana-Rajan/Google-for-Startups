import type { Metadata } from "next";
import "./globals.css";
import { Providers } from "@/components/providers";

export const metadata: Metadata = {
  title: "Aanya — Autonomous AI Hiring & Onboarding",
  description:
    "Aanya is your fully autonomous AI hiring team — sourcing, screening, interviewing, offering, and onboarding candidates from first touch to Day 1.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body className="min-h-screen bg-background text-foreground antialiased">
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
