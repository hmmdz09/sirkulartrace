"use client";

import React from "react";
import Link from "next/link";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  Award,
  CheckCircle2,
  Coins,
  Factory,
  FlaskConical,
  Leaf,
  Package,
  Scale,
  ShieldAlert,
} from "lucide-react";
import { ActiveRole, DashboardSummary, DigitalProductPassport, WasteBatch } from "@/lib/api";
import { formatIdr, formatKg, formatNumber, formatPct } from "@/lib/format";
import { useRole } from "@/components/RoleContext";

const SHORT_MAT: Record<string, string> = {
  HDPE: "HDPE",
  PP: "PP",
  LDPE: "LDPE",
  PET: "PET",
  PVC: "PVC",
  Multilayer_Plastic: "Multi",
  Biomassa_Sekam_Bagasse: "Bio",
  Palet_Kayu_Industri: "Kayu",
};

type KpiCardItem = {
  label: string;
  value: string;
  icon: typeof Coins;
  dark?: boolean;
  iconTone?: "emerald" | "amber" | "slate";
};

function KpiGrid({ items }: { items: KpiCardItem[] }) {
  return (
    <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
      {items.map((item) => {
        const Icon = item.icon;
        if (item.dark) {
          return (
            <div
              key={item.label}
              className="gsap-kpi card-hover flex flex-col justify-between rounded-xl bg-[#0F172A] p-5 text-white shadow-[0_6px_20px_rgba(15,23,42,0.14)]"
            >
              <div className="flex items-center justify-between gap-2">
                <span className="text-xs font-semibold text-slate-300">{item.label}</span>
                <span className="flex h-7 w-7 items-center justify-center rounded-full bg-white/15 text-[#34D399]">
                  <Icon className="h-4 w-4" aria-hidden="true" />
                </span>
              </div>
              <p className="num mt-4 text-2xl font-extrabold tracking-tight text-white">
                {item.value}
              </p>
            </div>
          );
        }

        const iconColor =
          item.iconTone === "amber"
            ? "text-[#D97706]"
            : item.iconTone === "emerald"
            ? "text-[#065F46]"
            : "text-[#0F172A]";

        return (
          <div key={item.label} className="gsap-kpi card-surface card-hover flex flex-col justify-between p-5">
            <div className="flex items-center justify-between gap-2">
              <span className="text-xs font-semibold text-slate-600">{item.label}</span>
              <Icon className={`h-5 w-5 shrink-0 ${iconColor}`} aria-hidden="true" />
            </div>
            <p className="num mt-4 text-2xl font-extrabold tracking-tight text-[#0F172A]">
              {item.value}
            </p>
          </div>
        );
      })}
    </section>
  );
}

function RightRingSummaryCard({
  ringPct,
  ringTitle,
  flow,
  ctaHref,
  ctaLabel,
}: {
  ringPct: number;
  ringTitle: string;
  flow: DashboardSummary["ecosystem_flow"];
  ctaHref: string;
  ctaLabel: string;
}) {
  const { role, setRole } = useRole();
  const clampedPct = Math.max(0, Math.min(100, Math.round(ringPct)));
  const ringData = [
    { name: "Tercapai", value: Math.max(1, clampedPct), color: "#0F172A" },
    { name: "Target", value: Math.max(1, 100 - clampedPct), color: "#F59E0B" },
  ];

  const rows: Array<{
    povKey?: ActiveRole;
    label: string;
    value: string;
  }> = [
    {
      povKey: "waste_generator",
      label: "POV 1 · Penghasil",
      value: `${flow.batches_total_count} Batch`,
    },
    {
      povKey: "recycler_processor",
      label: "POV 2 · Pengolah",
      value: `${flow.locked_contracts_count} Kontrak · ${flow.dpps_issued_count} DPP`,
    },
    {
      povKey: "environmental_auditor",
      label: "POV 3 · Audit Massa",
      value: flow.mass_conservation_valid ? "Valid 100%" : "Perlu Cek",
    },
    {
      label: "Guardrail B3",
      value: `${flow.b3_blocked_count} Terisolasi`,
    },
  ];

  return (
    <aside className="gsap-panel card-surface flex h-full flex-col justify-between p-5 lg:col-span-4">
      <div>
        <div className="flex items-center justify-between">
          <h2 className="text-sm font-extrabold text-slate-900">{ringTitle}</h2>
          <span className="text-[11px] font-semibold text-slate-600">3 POV Aktif</span>
        </div>

        <div className="relative mx-auto my-4 flex h-[170px] w-[170px] items-center justify-center">
          <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              <Pie
                data={ringData}
                dataKey="value"
                cx="50%"
                cy="50%"
                startAngle={90}
                endAngle={-270}
                innerRadius={56}
                outerRadius={76}
                stroke="none"
                isAnimationActive={true}
                animationDuration={500}
                animationEasing="ease-out"
              >
                {ringData.map((entry) => (
                  <Cell key={entry.name} fill={entry.color} />
                ))}
              </Pie>
            </PieChart>
          </ResponsiveContainer>
          <span className="num absolute text-2xl font-extrabold text-[#0F172A]">
            {clampedPct}%
          </span>
        </div>

        <div className="divide-y divide-slate-100">
          {rows.map((r) => {
            if (r.povKey) {
              const isCurrent = role === r.povKey;
              return (
                <button
                  key={r.label}
                  type="button"
                  onClick={() => setRole(r.povKey!)}
                  className="flex min-h-[44px] w-full items-center justify-between gap-2 py-2 text-left text-xs transition-colors hover:bg-slate-50"
                >
                  <span
                    className={`font-semibold ${
                      isCurrent ? "font-bold text-[#065F46]" : "text-slate-600"
                    }`}
                  >
                    {r.label}
                  </span>
                  <span className="num font-bold text-slate-900">{r.value}</span>
                </button>
              );
            }
            return (
              <div
                key={r.label}
                className="flex min-h-[44px] items-center justify-between gap-2 py-2 text-xs"
              >
                <span className="font-semibold text-slate-600">{r.label}</span>
                <span className="num font-bold text-[#92400E]">{r.value}</span>
              </div>
            );
          })}
        </div>
      </div>

      <Link
        href={ctaHref}
        className="mt-4 inline-flex min-h-[44px] w-full items-center justify-center rounded-full bg-[#F59E0B] px-5 py-2 text-xs font-extrabold text-[#0F172A] transition-colors hover:bg-[#D97706]"
      >
        {ctaLabel}
      </Link>
    </aside>
  );
}

function CleanBottomSplitCard({
  areaData,
  chainLedger,
}: {
  areaData: Array<{ name: string; masaBersih: number; co2e: number }>;
  chainLedger: DashboardSummary["chain_ledger"];
}) {
  const recentRows = chainLedger.slice(0, 4);

  return (
    <div className="gsap-panel card-surface grid grid-cols-1 gap-5 p-5 md:grid-cols-12">
      {/* Left: Smooth Dual-Wave Area Chart matching clean reference aesthetic */}
      <div className="md:col-span-7">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-sm font-extrabold text-slate-900">Tren Dampak &amp; Serapan</h2>
          <div className="flex items-center gap-3 text-[11px] font-semibold text-slate-600">
            <span className="inline-flex items-center gap-1.5">
              <span className="h-2.5 w-2.5 rounded-full bg-[#F59E0B]" />
              CO2e (kg)
            </span>
            <span className="inline-flex items-center gap-1.5">
              <span className="h-2.5 w-2.5 rounded-full bg-[#0F172A]" />
              Tersalur (kg)
            </span>
          </div>
        </div>

        <div className="mt-2 h-[175px] w-full" role="img" aria-label="Grafik area dampak CO2e dan massa tersalur">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={areaData} margin={{ top: 10, right: 8, left: -16, bottom: 0 }}>
              <defs>
                <linearGradient id="areaAmber" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#F59E0B" stopOpacity={0.65} />
                  <stop offset="95%" stopColor="#F59E0B" stopOpacity={0.05} />
                </linearGradient>
                <linearGradient id="areaSlate" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#0F172A" stopOpacity={0.55} />
                  <stop offset="95%" stopColor="#0F172A" stopOpacity={0.05} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#E2E8F0" />
              <XAxis dataKey="name" tick={{ fill: "#475569", fontSize: 11 }} axisLine={false} tickLine={false} />
              <YAxis tick={{ fill: "#475569", fontSize: 11 }} axisLine={false} tickLine={false} />
              <Tooltip
                formatter={(v: number) => [formatNumber(v, 0), ""]}
                contentStyle={{ borderRadius: "10px", borderColor: "#E2E8F0", fontSize: "12px" }}
              />
              <Area
                type="monotone"
                dataKey="masaBersih"
                name="Tersalur (kg)"
                stroke="#0F172A"
                strokeWidth={2}
                fill="url(#areaSlate)"
                animationDuration={500}
                animationEasing="ease-out"
              />
              <Area
                type="monotone"
                dataKey="co2e"
                name="CO2e (kg)"
                stroke="#F59E0B"
                strokeWidth={2}
                fill="url(#areaAmber)"
                animationDuration={500}
                animationEasing="ease-out"
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Right: Concise Live 3-POV Batch Queue */}
      <div className="border-t border-slate-100 pt-4 md:col-span-5 md:border-l md:border-t-0 md:pl-5 md:pt-0">
        <div className="flex items-center justify-between gap-2 pb-2">
          <h3 className="text-xs font-extrabold text-slate-900">Antrean 3 POV Terbaru</h3>
          <Link href="/batches" className="text-[11px] font-bold text-[#065F46] hover:underline">
            Semua
          </Link>
        </div>

        <div className="divide-y divide-slate-100">
          {recentRows.map((row) => {
            const href = row.is_b3_flagged
              ? "/compliance"
              : row.linked_dpps.length > 0
              ? `/verify/${row.linked_dpps[0].verification_hash}`
              : row.matched_processor_name
              ? `/dpp?batch_id=${row.batch_id}`
              : `/matching?batch_id=${row.batch_id}`;

            const statusBadge = row.is_b3_flagged
              ? { label: "Blok B3", cls: "bg-[#FEF3C7] text-[#92400E]" }
              : row.linked_dpps.length > 0
              ? { label: "DPP Sah", cls: "bg-[#ECFDF5] text-[#065F46]" }
              : row.matched_processor_name
              ? { label: "Terkunci", cls: "bg-slate-100 text-slate-800" }
              : { label: "Tunggu AI", cls: "bg-[#FEF3C7] text-[#92400E]" };

            return (
              <Link
                key={row.batch_id}
                href={href}
                className="flex min-h-[44px] items-center justify-between gap-2 py-2 text-xs transition-colors hover:bg-slate-50"
              >
                <div className="min-w-0">
                  <p className="truncate font-mono font-bold text-slate-900">{row.batch_code}</p>
                  <p className="truncate text-[11px] text-slate-600">
                    {SHORT_MAT[row.material_type] || row.material_type} · {formatKg(row.weight_kg, 0)}
                  </p>
                </div>
                <span className={`shrink-0 rounded-full px-2 py-0.5 text-[10.5px] font-bold ${statusBadge.cls}`}>
                  {statusBadge.label}
                </span>
              </Link>
            );
          })}
        </div>
      </div>
    </div>
  );
}

function CleanChainLedgerSection({ items }: { items: DashboardSummary["chain_ledger"] }) {
  const rows = items.slice(0, 6);

  return (
    <section className="gsap-panel card-surface p-5">
      <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-slate-100">
        <h2 className="text-sm font-extrabold text-slate-900">Rantai Ketertelusuran 3 POV</h2>
        <Link href="/compliance" className="text-xs font-bold text-[#065F46] hover:underline">
          Laporan Lengkap
        </Link>
      </div>

      {rows.length === 0 ? (
        <p className="py-6 text-center text-xs text-slate-600">
          Belum ada batch untuk filter entitas ini.
        </p>
      ) : (
        <div className="mt-2 overflow-x-auto">
          <table className="min-w-full divide-y divide-slate-100 text-left text-xs">
            <thead>
              <tr className="text-[11px] font-bold text-slate-500">
                <th className="py-2.5 pr-4">Batch (POV 1)</th>
                <th className="py-2.5 pr-4">Penghasil</th>
                <th className="py-2.5 pr-4">Mitra &amp; DPP (POV 2)</th>
                <th className="py-2.5 text-right">Audit (POV 3)</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {rows.map((row) => (
                <tr key={row.batch_id} className="gsap-row hover:bg-slate-50/70">
                  <td className="py-3 pr-4 font-mono font-bold text-slate-900 whitespace-nowrap">
                    {row.batch_code}{" "}
                    <span className="font-sans font-semibold text-slate-600">
                      · {SHORT_MAT[row.material_type] || row.material_type} ({formatKg(row.weight_kg, 0)})
                    </span>
                  </td>
                  <td className="py-3 pr-4 text-slate-700">
                    {row.generator_name.replace(" (Simulasi Lab)", "")}
                  </td>
                  <td className="py-3 pr-4">
                    {row.is_b3_flagged ? (
                      <span className="rounded bg-[#FEF3C7] px-2 py-0.5 text-[11px] font-bold text-[#92400E]">
                        Blokir Guardrail B3
                      </span>
                    ) : row.linked_dpps.length > 0 ? (
                      <Link
                        href={`/verify/${row.linked_dpps[0].verification_hash}`}
                        className="font-mono font-bold text-[#065F46] hover:underline"
                      >
                        {row.linked_dpps[0].dpp_code} ·{" "}
                        {row.matched_processor_name?.replace(" (Simulasi Lab)", "")}
                      </Link>
                    ) : row.matched_processor_name ? (
                      <Link
                        href={`/dpp?batch_id=${row.batch_id}`}
                        className="font-semibold text-slate-900 hover:text-[#065F46]"
                      >
                        {row.matched_processor_name.replace(" (Simulasi Lab)", "")} (Terbitkan DPP)
                      </Link>
                    ) : (
                      <Link
                        href={`/matching?batch_id=${row.batch_id}`}
                        className="font-bold text-[#065F46] hover:underline"
                      >
                        Proses AI Matcher
                      </Link>
                    )}
                  </td>
                  <td className="py-3 text-right num font-bold text-[#065F46] whitespace-nowrap">
                    {row.is_b3_flagged
                      ? "Wajib B3"
                      : row.verified_co2e_kg > 0
                      ? `${formatNumber(row.verified_co2e_kg, 1)} kg CO2e`
                      : `Potensi ${formatNumber(row.potential_co2e_kg, 0)} kg`}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}

/* ============================================================================
 * POV 1: PABRIK PENGHASIL LIMBAH
 * ============================================================================ */
export function GeneratorDashboardView({
  summary,
}: {
  summary: DashboardSummary;
  batches: WasteBatch[];
}) {
  const { kpis, ecosystem_flow, material_allocation_trends, chain_ledger } = summary;
  const diversionPct =
    kpis.total_recorded_non_b3_kg > 0
      ? (kpis.total_diverted_weight_kg / kpis.total_recorded_non_b3_kg) * 100
      : 0;

  const barData = material_allocation_trends.slice(0, 7).map((m) => ({
    name: SHORT_MAT[m.material_type] || m.material_type,
    tercatat: Math.round(m.recorded_kg),
    tersalur: Math.round(m.diverted_kg),
  }));

  const areaData = material_allocation_trends.slice(0, 7).map((m) => ({
    name: SHORT_MAT[m.material_type] || m.material_type,
    masaBersih: Math.round(m.diverted_kg),
    co2e: Math.round(m.co2e_avoided_kg),
  }));

  return (
    <div className="space-y-4">
      <KpiGrid
        items={[
          {
            label: "Nilai Sirkular",
            value: formatIdr(kpis.net_circular_economic_value_idr),
            icon: Coins,
            dark: true,
          },
          {
            label: "Input Non-B3",
            value: formatKg(kpis.total_recorded_non_b3_kg, 0),
            icon: Package,
            iconTone: "slate",
          },
          {
            label: "Tersalur Mitra",
            value: formatKg(kpis.total_diverted_weight_kg, 0),
            icon: Factory,
            iconTone: "emerald",
          },
          {
            label: "Blokir B3",
            value: `${kpis.b3_blocked_count} Batch`,
            icon: ShieldAlert,
            iconTone: "amber",
          },
        ]}
      />

      <section className="grid grid-cols-1 gap-4 lg:grid-cols-12">
        <div className="flex flex-col gap-4 lg:col-span-8">
          <div className="card-surface gsap-panel p-5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-4">
                <h2 className="text-sm font-extrabold text-slate-900">Alokasi Material</h2>
                <div className="hidden items-center gap-3 text-[11px] font-semibold text-slate-600 sm:flex">
                  <span className="inline-flex items-center gap-1.5">
                    <span className="h-2.5 w-2.5 rounded-sm bg-[#F59E0B]" />
                    Tercatat (kg)
                  </span>
                  <span className="inline-flex items-center gap-1.5">
                    <span className="h-2.5 w-2.5 rounded-sm bg-[#0F172A]" />
                    Tersalur (kg)
                  </span>
                </div>
              </div>
              <Link
                href="/matching"
                className="inline-flex min-h-[44px] items-center rounded-full bg-[#F59E0B] px-4 py-1.5 text-xs font-extrabold text-[#0F172A] hover:bg-[#D97706]"
              >
                Matching AI
              </Link>
            </div>

            <div className="mt-3 h-[210px] w-full" role="img" aria-label="Grafik alokasi material tercatat vs tersalur">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={barData} margin={{ top: 8, right: 6, left: -12, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#E2E8F0" />
                  <XAxis dataKey="name" interval={0} tick={{ fill: "#475569", fontSize: 11 }} axisLine={false} tickLine={false} />
                  <YAxis tick={{ fill: "#475569", fontSize: 11 }} axisLine={false} tickLine={false} />
                  <Tooltip
                    formatter={(v: number) => [`${formatNumber(v, 0)} kg`, ""]}
                    contentStyle={{ borderRadius: "10px", borderColor: "#E2E8F0", fontSize: "12px" }}
                  />
                  <Bar dataKey="tercatat" name="Tercatat" fill="#F59E0B" radius={[4, 4, 0, 0]} animationDuration={500} animationEasing="ease-out" />
                  <Bar dataKey="tersalur" name="Tersalur" fill="#0F172A" radius={[4, 4, 0, 0]} animationDuration={500} animationEasing="ease-out" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <CleanBottomSplitCard areaData={areaData} chainLedger={chain_ledger} />
        </div>

        <RightRingSummaryCard
          ringPct={diversionPct}
          ringTitle="Rasio Penyaluran"
          flow={ecosystem_flow}
          ctaHref="/batches"
          ctaLabel="Catat Batch Baru"
        />
      </section>

      <CleanChainLedgerSection items={chain_ledger} />
    </div>
  );
}

/* ============================================================================
 * POV 2: MITRA PENGOLAH / DAUR ULANG
 * ============================================================================ */
export function ProcessorDashboardView({
  summary,
}: {
  summary: DashboardSummary;
  batches: WasteBatch[];
  dpps: DigitalProductPassport[];
}) {
  const { kpis, ecosystem_flow, demands_summary, material_allocation_trends, chain_ledger } =
    summary;

  const capMap: Record<string, { name: string; kapasitas: number; tersedia: number }> = {};
  for (const d of demands_summary) {
    const key = d.accepted_material_type;
    if (!capMap[key]) {
      capMap[key] = { name: SHORT_MAT[key] || key, kapasitas: 0, tersedia: 0 };
    }
    capMap[key].kapasitas += Math.round(d.monthly_capacity_kg / 1000);
  }
  for (const m of material_allocation_trends) {
    const key = m.material_type;
    if (!capMap[key]) {
      capMap[key] = { name: SHORT_MAT[key] || key, kapasitas: 0, tersedia: 0 };
    }
    capMap[key].tersedia += Math.round((m.available_kg + m.allocated_dpp_kg) / 1000);
  }
  const barData = Object.values(capMap).slice(0, 6);

  const areaData = material_allocation_trends.slice(0, 7).map((m) => ({
    name: SHORT_MAT[m.material_type] || m.material_type,
    masaBersih: Math.round(m.allocated_dpp_kg),
    co2e: Math.round(m.co2e_avoided_kg),
  }));

  return (
    <div className="space-y-4">
      <KpiGrid
        items={[
          {
            label: "Nilai Kontrak",
            value: formatIdr(kpis.net_circular_economic_value_idr),
            icon: Coins,
            dark: true,
          },
          {
            label: "Stok Siap Olah",
            value: formatKg(kpis.total_available_clean_kg, 0),
            icon: Package,
            iconTone: "emerald",
          },
          {
            label: "Kontrak Aktif",
            value: `${kpis.locked_symbiosis_contracts_count} Batch`,
            icon: CheckCircle2,
            iconTone: "amber",
          },
          {
            label: "Paspor DPP",
            value: `${kpis.total_dpp_issued_count} Terbit`,
            icon: Award,
            iconTone: "emerald",
          },
        ]}
      />

      <section className="grid grid-cols-1 gap-4 lg:grid-cols-12">
        <div className="flex flex-col gap-4 lg:col-span-8">
          <div className="card-surface gsap-panel p-5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-4">
                <h2 className="text-sm font-extrabold text-slate-900">Kapasitas vs Pasokan (Ton)</h2>
                <div className="hidden items-center gap-3 text-[11px] font-semibold text-slate-600 sm:flex">
                  <span className="inline-flex items-center gap-1.5">
                    <span className="h-2.5 w-2.5 rounded-sm bg-[#F59E0B]" />
                    Pasokan (Ton)
                  </span>
                  <span className="inline-flex items-center gap-1.5">
                    <span className="h-2.5 w-2.5 rounded-sm bg-[#0F172A]" />
                    Kapasitas / Bln (Ton)
                  </span>
                </div>
              </div>
              <Link
                href="/matching"
                className="inline-flex min-h-[44px] items-center rounded-full bg-[#F59E0B] px-4 py-1.5 text-xs font-extrabold text-[#0F172A] hover:bg-[#D97706]"
              >
                Seleksi AI
              </Link>
            </div>

            <div className="mt-3 h-[210px] w-full" role="img" aria-label="Grafik kapasitas pabrik pengolah vs pasokan sekunder">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={barData} margin={{ top: 8, right: 6, left: -12, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#E2E8F0" />
                  <XAxis dataKey="name" interval={0} tick={{ fill: "#475569", fontSize: 11 }} axisLine={false} tickLine={false} />
                  <YAxis tick={{ fill: "#475569", fontSize: 11 }} axisLine={false} tickLine={false} />
                  <Tooltip
                    formatter={(v: number) => [`${formatNumber(v, 1)} Ton`, ""]}
                    contentStyle={{ borderRadius: "10px", borderColor: "#E2E8F0", fontSize: "12px" }}
                  />
                  <Bar dataKey="tersedia" name="Pasokan (Ton)" fill="#F59E0B" radius={[4, 4, 0, 0]} animationDuration={500} animationEasing="ease-out" />
                  <Bar dataKey="kapasitas" name="Kapasitas (Ton)" fill="#0F172A" radius={[4, 4, 0, 0]} animationDuration={500} animationEasing="ease-out" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <CleanBottomSplitCard areaData={areaData} chainLedger={chain_ledger} />
        </div>

        <RightRingSummaryCard
          ringPct={kpis.avg_dpp_recycled_pct}
          ringTitle="Rata-rata Konten DPP"
          flow={ecosystem_flow}
          ctaHref="/dpp"
          ctaLabel="Terbitkan Paspor DPP"
        />
      </section>

      <CleanChainLedgerSection items={chain_ledger} />
    </div>
  );
}

/* ============================================================================
 * POV 3: AUDITOR LINGKUNGAN & ESG / PERTEK
 * ============================================================================ */
export function AuditorDashboardView({
  summary,
}: {
  summary: DashboardSummary;
  batches: WasteBatch[];
  dpps: DigitalProductPassport[];
}) {
  const { kpis, ecosystem_flow, latest_lab_runs_summary, material_allocation_trends, chain_ledger } =
    summary;
  const passedLabs = latest_lab_runs_summary.filter((r) => r.status === "PASS").length;

  const totalNonB3 = Math.max(1, kpis.total_recorded_non_b3_kg);
  const auditedVerifiedPct = (kpis.total_allocated_dpp_kg / totalNonB3) * 100;

  const barData = material_allocation_trends.slice(0, 7).map((m) => ({
    name: SHORT_MAT[m.material_type] || m.material_type,
    dpp: Math.round(m.allocated_dpp_kg),
    sisaBersih: Math.round(m.available_kg),
  }));

  const areaData = material_allocation_trends.slice(0, 7).map((m) => ({
    name: SHORT_MAT[m.material_type] || m.material_type,
    masaBersih: Math.round(m.diverted_kg),
    co2e: Math.round(m.co2e_avoided_kg),
  }));

  return (
    <div className="space-y-4">
      <KpiGrid
        items={[
          {
            label: "CO2e Terverifikasi",
            value: `${formatNumber(kpis.verified_dpp_co2e_avoided_kg, 0)} kg`,
            icon: Leaf,
            dark: true,
          },
          {
            label: "Kekekalan Massa",
            value: kpis.mass_conservation_valid ? "Valid 100%" : "Perlu Cek",
            icon: Scale,
            iconTone: "emerald",
          },
          {
            label: "Isolasi B3",
            value: `${kpis.b3_blocked_count} Batch`,
            icon: ShieldAlert,
            iconTone: "amber",
          },
          {
            label: "Uji Lab TKT",
            value: `${passedLabs} / 4 Pass`,
            icon: FlaskConical,
            iconTone: "slate",
          },
        ]}
      />

      <section className="grid grid-cols-1 gap-4 lg:grid-cols-12">
        <div className="flex flex-col gap-4 lg:col-span-8">
          <div className="card-surface gsap-panel p-5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-4">
                <h2 className="text-sm font-extrabold text-slate-900">Neraca Massa Material</h2>
                <div className="hidden items-center gap-3 text-[11px] font-semibold text-slate-600 sm:flex">
                  <span className="inline-flex items-center gap-1.5">
                    <span className="h-2.5 w-2.5 rounded-sm bg-[#F59E0B]" />
                    Stok Tersedia (kg)
                  </span>
                  <span className="inline-flex items-center gap-1.5">
                    <span className="h-2.5 w-2.5 rounded-sm bg-[#0F172A]" />
                    Teralokasi DPP (kg)
                  </span>
                </div>
              </div>
              <Link
                href="/compliance"
                className="inline-flex min-h-[44px] items-center rounded-full bg-[#F59E0B] px-4 py-1.5 text-xs font-extrabold text-[#0F172A] hover:bg-[#D97706]"
              >
                Audit &amp; PDF
              </Link>
            </div>

            <div className="mt-3 h-[210px] w-full" role="img" aria-label="Grafik neraca massa alokasi DPP vs stok tersedia">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={barData} margin={{ top: 8, right: 6, left: -12, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#E2E8F0" />
                  <XAxis dataKey="name" interval={0} tick={{ fill: "#475569", fontSize: 11 }} axisLine={false} tickLine={false} />
                  <YAxis tick={{ fill: "#475569", fontSize: 11 }} axisLine={false} tickLine={false} />
                  <Tooltip
                    formatter={(v: number) => [`${formatNumber(v, 0)} kg`, ""]}
                    contentStyle={{ borderRadius: "10px", borderColor: "#E2E8F0", fontSize: "12px" }}
                  />
                  <Bar dataKey="sisaBersih" name="Stok Tersedia" fill="#F59E0B" radius={[4, 4, 0, 0]} animationDuration={500} animationEasing="ease-out" />
                  <Bar dataKey="dpp" name="Teralokasi DPP" fill="#0F172A" radius={[4, 4, 0, 0]} animationDuration={500} animationEasing="ease-out" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <CleanBottomSplitCard areaData={areaData} chainLedger={chain_ledger} />
        </div>

        <RightRingSummaryCard
          ringPct={auditedVerifiedPct > 0 ? auditedVerifiedPct : 100}
          ringTitle="Realisasi DPP Terverifikasi"
          flow={ecosystem_flow}
          ctaHref="/lab-testing"
          ctaLabel="Konsol Uji Lab TKT"
        />
      </section>

      <CleanChainLedgerSection items={chain_ledger} />
    </div>
  );
}
