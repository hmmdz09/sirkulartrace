"use client";

import React, { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Building2,
  ClipboardCheck,
  Factory,
  FileCheck2,
  FlaskConical,
  GitCompareArrows,
  LayoutDashboard,
  Menu,
  Scale,
  ShieldCheck,
  X,
} from "lucide-react";
import { ActiveRole } from "@/lib/api";
import { useGsapRouteTransition } from "@/components/GsapMotion";
import { useRole } from "@/components/RoleContext";
import { SimulationBadge } from "@/components/StateViews";

type NavItem = {
  href: string;
  label: string;
  icon: typeof LayoutDashboard;
};

const NAV_BY_ROLE: Record<ActiveRole, NavItem[]> = {
  waste_generator: [
    { href: "/", label: "Dasbor", icon: LayoutDashboard },
    { href: "/batches", label: "Catat Batch", icon: Scale },
    { href: "/matching", label: "Matching AI", icon: GitCompareArrows },
  ],
  recycler_processor: [
    { href: "/", label: "Dasbor", icon: LayoutDashboard },
    { href: "/matching", label: "Matching AI", icon: GitCompareArrows },
    { href: "/dpp", label: "Paspor DPP", icon: FileCheck2 },
  ],
  environmental_auditor: [
    { href: "/", label: "Dasbor", icon: LayoutDashboard },
    { href: "/compliance", label: "Neraca ESG", icon: ClipboardCheck },
    { href: "/dpp", label: "Paspor DPP", icon: FileCheck2 },
    { href: "/lab-testing", label: "Uji Lab TKT", icon: FlaskConical },
  ],
};

const ROLE_OPTIONS: Array<{ value: ActiveRole; label: string }> = [
  { value: "waste_generator", label: "1. Penghasil Limbah" },
  { value: "recycler_processor", label: "2. Mitra Pengolah" },
  { value: "environmental_auditor", label: "3. Auditor ESG" },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const { role, setRole, syncStatus, lastEvent, dismissLastEvent } = useRole();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const mainContentRef = useRef<HTMLElement | null>(null);

  const isPublicVerifyPage = pathname?.startsWith("/verify/");

  useGsapRouteTransition(mainContentRef, pathname || "/");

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
      <div className="min-h-screen bg-[var(--bg)] p-3 sm:p-6 text-slate-900">
        <a
          href="#konten-utama"
          className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:rounded-lg focus:bg-[#065F46] focus:px-4 focus:py-2 focus:text-sm focus:font-bold focus:text-white"
        >
          Lewati ke konten utama
        </a>
        <div className="mx-auto max-w-xl space-y-4">
          <header className="flex flex-wrap items-center justify-between gap-3 rounded-xl bg-[#0F172A] px-5 py-3 text-white shadow-[0_6px_20px_rgba(15,23,42,0.12)]">
            <Link href="/" className="flex items-center gap-2.5">
              <span className="flex h-8 w-8 items-center justify-center rounded-full border border-[#34D399]/40 bg-[#1E293B]">
                <ShieldCheck className="h-4 w-4 text-[#34D399]" aria-hidden="true" />
              </span>
              <div>
                <span className="block text-sm font-extrabold tracking-tight text-white">
                  SirkularTrace
                </span>
                <span className="block text-[11px] font-medium text-[#34D399]">
                  Verifikasi Sertifikat Digital
                </span>
              </div>
            </Link>
            <Link
              href="/"
              className="inline-flex min-h-[44px] items-center rounded-full bg-white/10 px-4 py-1.5 text-xs font-bold text-white transition-colors hover:bg-white/20"
            >
              Dasbor
            </Link>
          </header>
          <main ref={mainContentRef} id="konten-utama">{children}</main>
        </div>
      </div>
    );
  }

  const navItems = NAV_BY_ROLE[role];
  const RoleBadgeIcon =
    role === "waste_generator"
      ? Factory
      : role === "recycler_processor"
        ? Building2
        : ShieldCheck;

  const roleShortLabel =
    role === "waste_generator"
      ? "POV 1 · Penghasil"
      : role === "recycler_processor"
        ? "POV 2 · Pengolah"
        : "POV 3 · Auditor";

  return (
    <div className="min-h-screen bg-[var(--bg)] p-2 sm:p-4 lg:p-6 text-slate-900">
      <a
        href="#konten-utama"
        className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:rounded-lg focus:bg-[#065F46] focus:px-4 focus:py-2 focus:text-sm focus:font-bold focus:text-white"
      >
        Lewati ke konten utama
      </a>

      <div className="mx-auto flex max-w-[1380px] flex-col overflow-hidden rounded-2xl bg-[var(--canvas)] shadow-[0_12px_36px_rgba(15,23,42,0.08)] lg:min-h-[calc(100vh-3rem)] lg:flex-row">
        {/* Clean Deep-Slate Sidebar matching reference hierarchy */}
        <aside className="flex w-full shrink-0 flex-col bg-[#0F172A] px-4 py-5 text-white lg:w-[236px] lg:py-7">
          <div className="flex items-center justify-between lg:flex-col lg:items-center lg:text-center">
            <Link href="/" className="flex items-center gap-3 lg:flex-col lg:gap-3">
              <div className="flex h-11 w-11 items-center justify-center rounded-full border border-[#34D399]/40 bg-[#1E293B] shadow-inner lg:h-16 lg:w-16">
                <RoleBadgeIcon className="h-5 w-5 text-[#34D399] lg:h-7 lg:w-7" aria-hidden="true" />
              </div>
              <div>
                <div className="text-[17px] font-extrabold tracking-tight text-white">
                  SirkularTrace
                </div>
                <div className="mt-0.5 text-[11.5px] font-semibold text-[#34D399]">
                  {roleShortLabel}
                </div>
              </div>
            </Link>

            <button
              type="button"
              onClick={() => setMobileMenuOpen((prev) => !prev)}
              aria-expanded={mobileMenuOpen}
              aria-controls="menu-navigasi-utama"
              className="inline-flex min-h-[44px] items-center gap-1.5 rounded-lg border border-slate-600 bg-slate-800 px-3 py-2 text-xs font-bold text-white hover:bg-slate-700 lg:hidden"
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
            className={`mt-5 grid-cols-1 gap-1.5 sm:grid-cols-2 lg:mt-8 lg:grid lg:grid-cols-1 ${mobileMenuOpen ? "grid" : "hidden"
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
                  className={`flex min-h-[44px] items-center gap-3 rounded-xl px-3.5 py-2.5 text-[13px] transition-colors ${active
                    ? "bg-[#065F46] font-bold text-white"
                    : "font-medium text-slate-300 hover:bg-white/10 hover:text-white"
                    }`}
                >
                  <Icon
                    className={`h-4 w-4 shrink-0 ${active ? "text-white" : "text-slate-300"
                      }`}
                    aria-hidden="true"
                  />
                  <span className="truncate">{item.label}</span>
                </Link>
              );
            })}
          </nav>

          <div className="mt-auto hidden pt-6 lg:block">
            <div className="rounded-xl border border-white/10 bg-white/5 px-3 py-2.5 text-center">
              <span
                className="inline-flex items-center gap-1.5 text-[11px] font-semibold text-slate-200"
                title="Status koneksi sinkronisasi data antar-POV"
              >
                <span
                  className={`h-2 w-2 rounded-full ${syncStatus === "live"
                    ? "bg-[#34D399]"
                    : syncStatus === "polling"
                      ? "bg-[#F59E0B]"
                      : "bg-slate-400"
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
          </div>
        </aside>

        {/* Clean Main Canvas */}
        <div className="flex min-w-0 flex-1 flex-col gap-4 p-4 sm:p-5 lg:p-6">
          <header className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex flex-wrap items-center gap-2.5">
              <SimulationBadge />
              <span className="text-xs font-medium text-slate-600 lg:hidden">
                · {syncStatus === "live" ? "Live" : syncStatus === "polling" ? "Berkala" : "..."}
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
                className="min-h-[44px] rounded-xl border border-[#7B8CA3] bg-white px-3 py-1.5 text-xs font-bold text-[#0F172A] hover:border-[#065F46]"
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
              className={`flex flex-wrap items-center justify-between gap-2 rounded-xl border px-4 py-2 text-xs ${Boolean(lastEvent.payload?.is_b3_flagged)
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
                      : "Proses AI"}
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

          <main ref={mainContentRef} id="konten-utama" className="min-w-0 flex-1">
            {children}
          </main>
        </div>
      </div>
    </div>
  );
}
