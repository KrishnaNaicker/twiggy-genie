import type { Metadata, Viewport } from "next";
import { Bricolage_Grotesque, DM_Mono, Instrument_Sans } from "next/font/google";
import type { ReactNode } from "react";

import "./globals.css";

// Bricolage keeps its rupee sign in the extended set.
const head = Bricolage_Grotesque({
  subsets: ["latin", "latin-ext"],
  axes: ["wdth"],
  variable: "--font-head",
});
const text = Instrument_Sans({ subsets: ["latin"], variable: "--font-text" });
const mono = DM_Mono({ subsets: ["latin"], weight: ["400", "500"], variable: "--font-mono" });

export const metadata: Metadata = {
  title: { default: "Genie by Twiggy", template: "%s | Genie" },
  description: "Tell Genie what you're hungry for. It checks every dish against your diet, allergies and budget, and orders only when you say so.",
};

export const viewport: Viewport = {
  themeColor: "#F6F7F2",
  // Shrink the page when a phone's keyboard opens, so the message box stays in view.
  interactiveWidget: "resizes-content",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en" className={`${head.variable} ${text.variable} ${mono.variable}`}>
      <body>{children}</body>
    </html>
  );
}
