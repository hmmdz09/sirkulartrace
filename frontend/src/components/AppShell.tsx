"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  ClipboardCheck,
  FileCheck2,
  FlaskConical,
  GitCompareArrows,
  LayoutDashboard,
  Menu,
  Scale,
  X,
} from "lucide-react";
import { ActiveRole } from "@/lib/api";
import { useRole } from "@/components/RoleContext";
import { SimulationBadge } from "@/components/StateViews";

type NavItem = {
  href: string;
  label: string;
  icon: typeof LayoutDashboard;
};

const NAV_BY_ROLE: Record<ActiveRole, NavItem[]> = {
  waste_generator: [
    { href: "/", label: "Alur & Dasbor Pabrik", icon: LayoutDashboard },
    { href: "/batches", label: "Catat Batch & IoT", icon: Scale },
    { href: "/matching", label: "Kirim ke Mitra AI", icon: GitCompareArrows },
  ],
  recycler_processor: [
    { href: "/", label: "Alur & Dasbor Pengolah", icon: LayoutDashboard },
    { href: "/matching", label: "Seleksi Pasokan AI", icon: GitCompareArrows },
    { href: "/dpp", label: "Terbitkan Paspor DPP", icon: FileCheck2 },
  ],
  environmental_auditor: [
    { href: "/", label: "Alur & Dasbor Audit", icon: LayoutDashboard },
    { href: "/compliance", label: "Neraca & Pertek PDF", icon: ClipboardCheck },
    { href: "/dpp", label: "Verifikasi DPP", icon: FileCheck2 },
    { href: "/lab-testing", label: "Uji Lab TKT 3-4", icon: FlaskConical },
  ],
};

const ROLE_OPTIONS: Array<{ value: ActiveRole; label: string }> = [
  { value: "waste_generator", label: "1. Penghasil Limbah" },
  { value: "recycler_processor", label: "2. Mitra Pengolah" },
  { value: "environmental_auditor", label: "3. Auditor ESG/Pertek" },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const { role, setRole, syncStatus, lastEvent, dismissLastEvent } = useRole();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const isPublicVerifyPage = pathname?.startsWith("/verify/");

  useEffect(() => {
    setMobileMenuOpen(false);
  }, [pathname]);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        setMobileMenuOpen(false);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, []);

  if (isPublicVerifyPage) {
    return (
      <div className="min-h-screen bg-[var(--bg)] p-4 sm:p-6 text-slate-900">
        <a
          href="#konten-utama"
          className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:rounded-lg focus:bg-[#065F46] focus:px-4 focus:py-2 focus:text-sm focus:font-bold focus:text-white"
        >
          Lewati ke konten utama
        </a>
        <div className="mx-auto max-w-3xl space-y-4">
          <header className="card-surface flex flex-wrap items-center justify-between gap-3 px-5 py-3">
            <Link href="/" className="flex items-center gap-2">
              <span className="text-[17px] font-extrabold tracking-tight text-[#065F46]">
                SirkularTrace
              </span>
              <span className="text-xs font-medium text-slate-600">· Verifikasi Publik DPP</span>
            </Link>
            <Link
              href="/dpp"
              className="inline-flex min-h-[44px] items-center rounded-lg border border-[#7B8CA3] bg-white px-4 py-1.5 text-xs font-bold text-slate-900 hover:bg-slate-50"
            >
              Registri DPP
            </Link>
          </header>
          <main id="konten-utama">{children}</main>
        </div>
      </div>
    );
  }

  const navItems = NAV_BY_ROLE[role];

  return (
    <div className="min-h-screen bg-[var(--bg)] p-3 lg:p-4 text-slate-900">
      <a
        href="#konten-utama"
        className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:rounded-lg focus:bg-[#065F46] focus:px-4 focus:py-2 focus:text-sm focus:font-bold focus:text-white"
      >
        Lewati ke konten utama
      </a>

      <div className="mx-auto flex max-w-[1440px] flex-col gap-3.5 lg:flex-row">
        {/* Compact Operational Navigation Rail */}
        <aside className="card-surface flex w-full shrink-0 flex-col justify-between self-start p-3.5 lg:sticky lg:top-4 lg:w-[218px]">
          <div>
            <div className="flex items-center justify-between gap-2 px-1 py-1">
              <Link href="/" className="flex items-center gap-2.5">
                <svg
                  viewBox="0 0 40 40"
                  className="h-8 w-8 shrink-0"
                  role="img"
                  aria-label="SirkularTrace"
                >
                  <rect x="2" y="2" width="36" height="36" rx="8" fill="#ECFDF5" />
                  <path
                    d="M20 9a11 11 0 1 1-9.6 5.6"
                    fill="none"
                    stroke="#065F46"
                    strokeWidth="3.2"
                    strokeLinecap="round"
                  />
                  <path
                    d="M14 14l-4.5 1.2L10.8 19.5"
                    fill="none"
                    stroke="#065F46"
                    strokeWidth="2.6"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                  />
                  <circle cx="20" cy="20" r="3.4" fill="#D97706" />
                </svg>
                <div>
                  <div className="text-[17px] leading-none font-extrabold tracking-tight text-[#065F46]">
                    SirkularTrace
                  </div>
                  <div className="mt-1 text-[11px] font-semibold text-slate-600">
                    {role === "waste_generator"
                      ? "POV 1 · Penghasil"
                      : role === "recycler_processor"
                        ? "POV 2 · Pengolah"
                        : "POV 3 · Auditor"}
                  </div>
                </div>
              </Link>

              <button
                type="button"
                onClick={() => setMobileMenuOpen((prev) => !prev)}
                aria-expanded={mobileMenuOpen}
                aria-controls="menu-navigasi-utama"
                className="inline-flex min-h-[44px] items-center gap-1.5 rounded-lg border border-[#7B8CA3] bg-white px-3 py-2 text-xs font-bold text-slate-900 hover:bg-slate-50 lg:hidden"
              >
                {mobileMenuOpen ? (
                  <X className="h-4 w-4" aria-hidden="true" />
                ) : (
                  <Menu className="h-4 w-4" aria-hidden="true" />
                )}
                <span>Menu</span>
              </button>
            </div>

            <nav
              id="menu-navigasi-utama"
              aria-label="Menu Utama"
              className={`mt-4 grid-cols-1 gap-1 sm:grid-cols-2 lg:grid lg:grid-cols-1 ${mobileMenuOpen ? "grid" : "hidden"
                }`}
            >
              {navItems.map((item) => {
                const Icon = item.icon;
                const active =
                  item.href === "/" ? pathname === "/" : pathname?.startsWith(item.href);
                return (
                  <Link
                    key={item.href}
                    href={item.href}
                    aria-current={active ? "page" : undefined}
                    className={`flex min-h-[44px] items-center gap-2.5 rounded-lg px-3 py-2 text-[13px] transition-colors ${active
                        ? "bg-[#ECFDF5] font-bold text-[#065F46] border border-[#065F46]/25"
                        : "font-medium text-slate-700 hover:bg-slate-100 hover:text-slate-900 border border-transparent"
                      }`}
                  >
                    <Icon
                      className={`h-4 w-4 shrink-0 ${active ? "text-[#065F46]" : "text-slate-600"
                        }`}
                      aria-hidden="true"
                    />
                    <span className="truncate">{item.label}</span>
                  </Link>
                );
              })}
            </nav>
          </div>

          <div className="mt-5 hidden border-t border-[#DCE4EE] pt-3 lg:block">
            <p className="text-[11px] font-semibold text-slate-600">Urutan Alur Sirkular</p>
            <ol className="mt-1.5 space-y-1 text-[11px] text-slate-700">
              <li className={role === "waste_generator" ? "font-bold text-[#065F46]" : ""}>
                1. Catat Batch (Penghasil)
              </li>
              <li className={role === "recycler_processor" ? "font-bold text-[#065F46]" : ""}>
                2. Olah & Terbit DPP (Pengolah)
              </li>
              <li className={role === "environmental_auditor" ? "font-bold text-[#065F46]" : ""}>
                3. Audit & Pertek (Auditor)
              </li>
            </ol>
          </div>
        </aside>

        {/* Main Workspace */}
        <div className="flex min-w-0 flex-1 flex-col gap-3.5">
          <header className="card-surface flex flex-wrap items-center justify-between gap-3 px-4 py-2.5">
            <div className="flex flex-wrap items-center gap-2.5">
              <SimulationBadge />
              <span className="hidden h-4 w-px bg-slate-300 sm:inline-block" />
              <span className="text-xs font-medium text-slate-600">
                Klaster Surabaya · Gresik · Sidoarjo
              </span>
              <span className="hidden h-4 w-px bg-slate-300 sm:inline-block" />
              <span
                className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[11px] font-bold ${syncStatus === "live"
                    ? "border-[#065F46]/30 bg-[#ECFDF5] text-[#065F46]"
                    : syncStatus === "polling"
                      ? "border-[#D97706] bg-[#FEF3C7] text-[#92400E]"
                      : "border-slate-300 bg-slate-100 text-slate-700"
                  }`}
                title="Status koneksi sinkronisasi data antar-POV"
              >
                <span
                  className={`h-2 w-2 rounded-full ${syncStatus === "live"
                      ? "bg-[#065F46]"
                      : syncStatus === "polling"
                        ? "bg-[#D97706]"
                        : "bg-slate-500"
                    }`}
                  aria-hidden="true"
                />
                {syncStatus === "live"
                  ? "Sinkron Langsung"
                  : syncStatus === "polling"
                    ? "Sinkron Berkala"
                    : "Menghubungkan"}
              </span>
            </div>

            <div className="flex items-center gap-2">
              <label
                htmlFor="pemilih-peran-demo"
                className="text-xs font-semibold text-slate-700"
              >
                POV Aktif
              </label>
              <select
                id="pemilih-peran-demo"
                value={role}
                onChange={(e) => setRole(e.target.value as ActiveRole)}
                className="min-h-[44px] rounded-lg border border-[#7B8CA3] bg-white px-3 py-1.5 text-xs font-bold text-[#065F46] hover:border-[#065F46]"
              >
                {ROLE_OPTIONS.map((opt) => (
                  <option key={opt.value} value={opt.value}>
                    {opt.label}
                  </option>
                ))}
              </select>
            </div>
          </header>

          {lastEvent && (
            <div
              role="status"
              aria-live="polite"
              className={`flex flex-wrap items-center justify-between gap-2 rounded-xl border px-4 py-2.5 text-xs ${Boolean(lastEvent.payload?.is_b3_flagged)
                  ? "border-[#D97706] bg-[#FEF3C7] text-[#92400E]"
                  : "border-[#065F46]/30 bg-[#ECFDF5] text-[#065F46]"
                }`}
            >
              <div className="min-w-0 flex-1">
                <span className="font-extrabold">{lastEvent.title}</span>
                <span className="mx-1.5" aria-hidden="true">·</span>
                <span className="font-medium">{lastEvent.detail}</span>
              </div>

              <div className="flex items-center gap-2">
                {lastEvent.event_type === "batch_created" &&
                  typeof lastEvent.payload?.batch_id === "number" ? (
                  <Link
                    href={
                      Boolean(lastEvent.payload?.is_b3_flagged) || role === "environmental_auditor"
                        ? "/compliance"
                        : `/matching?batch_id=${lastEvent.payload.batch_id}`
                    }
                    className="inline-flex min-h-[44px] items-center rounded-lg border border-current/30 bg-white px-3 py-1.5 text-xs font-bold text-slate-900 hover:bg-slate-50"
                  >
                    {Boolean(lastEvent.payload?.is_b3_flagged) || role === "environmental_auditor"
                      ? "Buka Audit"
                      : "Proses di AI Match"}
                  </Link>
                ) : lastEvent.event_type === "match_locked" &&
                  typeof lastEvent.payload?.batch_id === "number" ? (
                  <Link
                    href={
                      role === "environmental_auditor"
                        ? "/compliance"
                        : `/dpp?batch_id=${lastEvent.payload.batch_id}`
                    }
                    className="inline-flex min-h-[44px] items-center rounded-lg border border-current/30 bg-white px-3 py-1.5 text-xs font-bold text-slate-900 hover:bg-slate-50"
                  >
                    {role === "environmental_auditor" ? "Buka Audit" : "Terbitkan DPP"}
                  </Link>
                ) : lastEvent.event_type === "dpp_issued" &&
                  typeof lastEvent.payload?.verification_hash === "string" ? (
                  <Link
                    href={`/verify/${lastEvent.payload.verification_hash}`}
                    className="inline-flex min-h-[44px] items-center rounded-lg border border-current/30 bg-white px-3 py-1.5 text-xs font-bold text-slate-900 hover:bg-slate-50"
                  >
                    Verifikasi Publik
                  </Link>
                ) : null}

                <button
                  type="button"
                  onClick={dismissLastEvent}
                  aria-label="Tutup notifikasi sinkronisasi"
                  className="inline-flex min-h-[44px] min-w-[44px] items-center justify-center rounded-lg border border-current/25 bg-white text-slate-800 hover:bg-slate-50"
                >
                  <X className="h-4 w-4" aria-hidden="true" />
                </button>
              </div>
            </div>
          )}

          <main id="konten-utama" className="min-w-0 flex-1">
            {children}
          </main>
        </div>
      </div>
    </div>
  );
}
