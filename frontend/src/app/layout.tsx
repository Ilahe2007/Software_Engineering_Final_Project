import type { Metadata } from "next";
import { IBM_Plex_Mono, IBM_Plex_Sans } from "next/font/google";
import type { ReactNode } from "react";
import { ToastProvider } from "../components/shared/feedback";
import { ButtonMotion } from "../components/shared/button-motion";
import "./globals.css";

const plexSans = IBM_Plex_Sans({
  subsets: ["latin"],
  weight: ["400", "500", "600"],
  variable: "--font-plex-sans",
});

const plexMono = IBM_Plex_Mono({
  subsets: ["latin"],
  weight: ["400", "500"],
  variable: "--font-plex-mono",
});

export const metadata: Metadata = {
  title: { default: "UniSpace", template: "%s | UniSpace" },
  description: "Find and book campus rooms with UniSpace.",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en" className={`${plexSans.variable} ${plexMono.variable}`}>
      <body className="bg-paper font-sans text-ink antialiased">
        <ButtonMotion />
        <ToastProvider>{children}</ToastProvider>
      </body>
    </html>
  );
}
