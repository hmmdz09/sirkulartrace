import type { Metadata } from "next";
import "@fontsource-variable/inter";
import "./globals.css";
import { RoleProvider } from "@/components/RoleContext";
import { AppShell } from "@/components/AppShell";

export const metadata: Metadata = {
  title: "SirkularTrace · Prototipe Industrial Symbiosis & DPP",
  description:
    "Prototipe SirkularTrace TKT 3-4: ketertelusuran limbah industri, pencocokan AI, neraca karbon Pertek/ESG, dan Digital Product Passport.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="id" className="h-full antialiased">
      <body className="min-h-full font-sans text-slate-900">
        <RoleProvider>
          <AppShell>{children}</AppShell>
        </RoleProvider>
      </body>
    </html>
  );
}
