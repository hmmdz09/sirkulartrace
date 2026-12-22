"use client";

import React from "react";
import Link from "next/link";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { DashboardSummary, DigitalProductPassport, WasteBatch } from "@/lib/api";
import { formatIdr, formatKg, formatNumber, formatPct } from "@/lib/format";

const SHORT_MAT: Record<string, string> = {
  HDPE: "HDPE",
  PP: "PP",
  LDPE: "LDPE",
  PET: "PET",
  PVC: "PVC",
  Multilayer_Plastic: "Multilayer",
  Biomassa_Sekam_Bagasse: "Biomassa",
  Palet_Kayu_Industri: "Palet Kayu",
};

type ChainItem = DashboardSummary["chain_ledger"][number];

function ThreePovChainTable({
  items,
  perspective,
}: {
  items: ChainItem[];
  perspective: "generator" | "processor" | "auditor";
}) {
  const titleByRole = {
    generator: "Alur Batch Pabrik ke Mitra Pengolah & Audit DPP",
    processor: "Sumber Pasokan Pabrik, Kontrak AI & Status Paspor DPP",
    auditor: "Jejak End-to-End 3 POV: Penghasil -> Pengolah -> DPP & CO2e",
  }[perspective];

  const rows = items.slice(0, 7);

  return (
    <section className="card-surface p-4 sm:p-5">
      <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-[#DCE4EE]">
        <div>
          <h2 className="text-sm font-extrabold text-slate-900">{titleByRole}</h2>
          <p className="text-xs text-slate-600">
            Menampilkan {rows.length} dari {items.length} batch beserta status lintas peran
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2 text-xs">
          {perspective === "generator" && (
            <Link
              href="/batches"
              className="inline-flex min-h-[44px] items-center rounded-lg border border-[#7B8CA3] bg-white px-3 py-2 font-bold text-slate-900 hover:bg-slate-50"
            >
              Catat / Timbang Batch
            </Link>
          )}
          {perspective === "processor" && (
            <Link
              href="/dpp"
              className="inline-flex min-h-[44px] items-center rounded-lg bg-[#065F46] px-3 py-2 font-bold text-white hover:bg-[#064E3B]"
            >
              Terbitkan DPP
            </Link>
          )}
          {perspective === "auditor" && (
            <Link
              href="/compliance"
              className="inline-flex min-h-[44px] items-center rounded-lg border border-[#7B8CA3] bg-white px-3 py-2 font-bold text-slate-900 hover:bg-slate-50"
            >
              Audit Lengkap & PDF
            </Link>
          )}
        </div>
      </div>

      {rows.length === 0 ? (
        <p className="py-6 text-center text-xs font-medium text-slate-600">
          Belum ada batch untuk filter entitas yang dipilih.
        </p>
      ) : (
        <div className="mt-2 overflow-x-auto">
          <table className="min-w-full divide-y divide-[#DCE4EE] text-left text-xs">
            <thead>
              <tr className="text-[11px] font-bold text-slate-600">
                <th className="py-2.5 pr-4">1. Penghasil Limbah (POV 1)</th>
                <th className="py-2.5 pr-4">2. Mitra Pengolah & DPP (POV 2)</th>
                <th className="py-2.5 text-right">3. Audit ESG / B3 (POV 3)</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#DCE4EE]">
              {rows.map((row) => (
                <tr key={row.batch_id} className={row.is_b3_flagged ? "bg-[#FEF3C7]/40" : ""}>
                  {/* POV 1 Column */}
                  <td className="py-3 pr-4 align-top">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-mono font-bold text-slate-900">
                        {row.batch_code}
                      </span>
                      <span className="rounded bg-slate-100 px-1.5 py-0.5 text-[11px] font-semibold text-slate-800">
                        {SHORT_MAT[row.material_type] || row.material_type}
                      </span>
                      <span className="num font-bold text-slate-900">
                        {formatKg(row.weight_kg, 0)}
                      </span>
                    </div>
                    <p className="mt-0.5 text-[11.5px] font-medium text-slate-700">
                      {row.generator_name.replace(" (Simulasi Lab)", "")} ·{" "}
                      {row.intake_source === "IoT_Weighing_Webhook" ? "Timbangan IoT" : "Manual"}
                    </p>
                  </td>

                  {/* POV 2 Column */}
                  <td className="py-3 pr-4 align-top">
                    {row.is_b3_flagged ? (
                      <span className="inline-block rounded border border-[#D97706] bg-[#FEF3C7] px-2 py-0.5 text-[11px] font-bold text-[#92400E]">
                        Diblokir Guardrail B3 (Dilarang masuk Pengolah / DPP)
                      </span>
                    ) : row.matched_processor_name ? (
                      <div>
                        <div className="font-semibold text-slate-900">
                          {row.matched_processor_name.replace(" (Simulasi Lab)", "")}
                          {row.distance_km !== null && (
                            <span className="num ml-1.5 font-normal text-slate-600">
                              ({formatNumber(row.distance_km, 1)} km)
                            </span>
                          )}
                        </div>
                        {row.linked_dpps.length > 0 ? (
                          <div className="mt-1 flex flex-wrap gap-1.5">
                            {row.linked_dpps.map((d) => (
                              <Link
                                key={d.dpp_id}
                                href={`/verify/${d.verification_hash}`}
                                className="inline-flex items-center rounded border border-[#065F46]/30 bg-[#ECFDF5] px-2 py-0.5 font-mono text-[11px] font-bold text-[#065F46] hover:bg-emerald-100"
                              >
                                {d.dpp_code} ({formatKg(d.allocated_weight_kg, 0)})
                              </Link>
                            ))}
                          </div>
                        ) : (
                          <div className="mt-1 flex items-center gap-2 text-[11px]">
                            <span className="font-medium text-slate-600">
                              Tersedia {formatKg(row.available_clean_kg, 0)} siap olah
                            </span>
                            <Link
                              href={`/dpp?batch_id=${row.batch_id}`}
                              className="font-bold text-[#065F46] hover:underline"
                            >
                              Terbitkan DPP
                            </Link>
                          </div>
                        )}
                      </div>
                    ) : (
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="text-[11.5px] font-medium text-slate-600">
                          Menunggu kontrak simbiosis AI
                        </span>
                        <Link
                          href={`/matching?batch_id=${row.batch_id}`}
                          className="rounded border border-[#065F46] bg-[#ECFDF5] px-2 py-0.5 text-[11px] font-bold text-[#065F46] hover:bg-emerald-100"
                        >
                          Match AI
                        </Link>
                      </div>
                    )}
                  </td>

                  {/* POV 3 Column */}
                  <td className="py-3 text-right align-top">
                    {row.is_b3_flagged ? (
                      <div>
                        <span className="font-bold text-[#92400E]">Wajib Jalur B3</span>
                        <p className="text-[11px] text-[#92400E]">0 kg CO2e sirkular</p>
                      </div>
                    ) : (
                      <div>
                        <p className="num font-bold text-[#065F46]">
                          {row.verified_co2e_kg > 0
                            ? `${formatNumber(row.verified_co2e_kg, 1)} kg CO2e DPP`
                            : `Potensi ${formatNumber(row.potential_co2e_kg, 0)} kg CO2e`}
                        </p>
                        <p className="num text-[11px] font-medium text-slate-600">
                          {row.mass_balance_valid ? "Kekekalan Valid" : "Cek Massa"} · Residu{" "}
                          {formatKg(row.residual_kg, 1)}
                        </p>
                      </div>
                    )}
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

function MetricStrip({
  items,
}: {
  items: Array<{ label: string; value: string; note: string; accent?: "emerald" | "amber" | "slate" }>;
}) {
  return (
    <section className="card-surface grid grid-cols-1 divide-y divide-[#DCE4EE] sm:grid-cols-2 sm:divide-y-0 lg:grid-cols-4 lg:divide-x">
      {items.map((item) => {
        const valClass =
          item.accent === "emerald"
            ? "text-[#065F46]"
            : item.accent === "amber"
            ? "text-[#92400E]"
            : "text-slate-900";
        return (
          <div key={item.label} className="px-4 py-3.5 sm:px-5">
            <p className="text-xs font-semibold text-slate-600">{item.label}</p>
            <p className={`num mt-1 text-2xl font-extrabold tracking-tight ${valClass}`}>
              {item.value}
            </p>
            <p className="mt-1 text-[11.5px] font-medium text-slate-600">{item.note}</p>
          </div>
        );
      })}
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
  const { kpis, recent_iot_summary, chain_ledger } = summary;
  const chartMaterials = summary.material_allocation_trends.map((m) => ({
    ...m,
    shortName: SHORT_MAT[m.material_type] || m.material_type,
  }));

  const diversionRatePct =
    kpis.total_recorded_non_b3_kg > 0
      ? Math.round((kpis.total_diverted_weight_kg / kpis.total_recorded_non_b3_kg) * 100)
      : 0;

  return (
    <div className="space-y-4">
      <MetricStrip
        items={[
          {
            label: "Timbulan Non-B3 Pabrik",
            value: formatKg(kpis.total_recorded_non_b3_kg, 0),
            note: `${kpis.total_batches_count} batch tercatat`,
          },
          {
            label: "Tersalur ke Mitra Pengolah",
            value: formatKg(kpis.total_diverted_weight_kg, 0),
            note: `${diversionRatePct}% teralihkan dari TPA`,
            accent: "emerald",
          },
          {
            label: "Pendapatan Sirkular Bersih",
            value: formatIdr(kpis.net_circular_economic_value_idr),
            note: `${kpis.locked_symbiosis_contracts_count} kontrak simbiosis aktif`,
            accent: "emerald",
          },
          {
            label: "Isolasi Guardrail K3/B3",
            value: `${kpis.b3_blocked_count} Batch`,
            note: `${formatKg(kpis.b3_blocked_weight_kg, 0)} dipisah ke jalur berizin`,
            accent: kpis.b3_blocked_count > 0 ? "amber" : "slate",
          },
        ]}
      />

      <ThreePovChainTable items={chain_ledger} perspective="generator" />

      <section className="grid grid-cols-1 gap-4 lg:grid-cols-12">
        <div className="card-surface p-4 sm:p-5 lg:col-span-7">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-sm font-extrabold text-slate-900">
                Material mana yang sudah tersalur vs tercatat (kg)?
              </h2>
              <p className="text-xs text-slate-600">
                Perbandingan massa input non-B3 terhadap realisasi pengiriman ke pengolah
              </p>
            </div>
            <Link href="/matching" className="text-xs font-bold text-[#065F46] hover:underline">
              Buka Matcher AI
            </Link>
          </div>

          <div
            className="mt-3 h-[210px] w-full"
            role="img"
            aria-label="Grafik batang timbulan vs tersalur per material"
          >
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartMaterials} margin={{ top: 10, right: 8, left: 0, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="shortName" interval={0} tick={{ fill: "#475569", fontSize: 11 }} />
                <YAxis tick={{ fill: "#475569", fontSize: 11 }} unit=" kg" />
                <Tooltip
                  formatter={(v: number) => [`${formatNumber(v, 0)} kg`, ""]}
                  contentStyle={{ borderRadius: "8px", borderColor: "#CBD8EA", fontSize: "12px" }}
                />
                <Bar dataKey="recorded_kg" name="Tercatat" fill="#7B8CA3" radius={[4, 4, 0, 0]} />
                <Bar dataKey="diverted_kg" name="Tersalur" fill="#065F46" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card-surface p-4 sm:p-5 lg:col-span-5">
          <div className="flex items-center justify-between gap-2 pb-2.5 border-b border-[#DCE4EE]">
            <h2 className="text-sm font-extrabold text-slate-900">Timbangan IoT Terakhir</h2>
            <Link href="/batches" className="text-xs font-bold text-[#065F46] hover:underline">
              Simulator IoT
            </Link>
          </div>

          <div className="mt-2.5 divide-y divide-[#DCE4EE]">
            {recent_iot_summary.slice(0, 5).map((log) => (
              <div
                key={log.id}
                className="flex items-center justify-between gap-3 py-2.5 text-xs"
              >
                <div className="min-w-0">
                  <span className="font-mono font-bold text-slate-900">{log.device_id}</span>
                  <span className="ml-2 text-[11px] text-slate-600">
                    {formatNumber(log.ingest_latency_ms, 1)} ms
                  </span>
                </div>
                <div className="flex shrink-0 items-center gap-2.5">
                  <span className="num font-bold text-slate-900">
                    {formatKg(log.measured_weight_kg, 1)}
                  </span>
                  <span
                    className={`rounded px-2 py-0.5 text-[11px] font-bold ${
                      log.converted_batch_id
                        ? "bg-[#ECFDF5] text-[#065F46]"
                        : "bg-slate-100 text-slate-700"
                    }`}
                  >
                    {log.converted_batch_id ? "Batch OK" : "Log Baru"}
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>
    </div>
  );
}

/* ============================================================================
 * POV 2: MITRA PENGOLAH / DAUR ULANG
 * ============================================================================ */
export function ProcessorDashboardView({
  summary,
  dpps,
}: {
  summary: DashboardSummary;
  batches: WasteBatch[];
  dpps: DigitalProductPassport[];
}) {
  const { kpis, demands_summary, chain_ledger } = summary;

  const capacityByMat: Record<string, { material: string; kapasitas: number; tersedia: number }> = {};
  for (const d of demands_summary) {
    const key = d.accepted_material_type;
    if (!capacityByMat[key]) {
      capacityByMat[key] = {
        material: SHORT_MAT[key] || key,
        kapasitas: 0,
        tersedia: 0,
      };
    }
    capacityByMat[key].kapasitas += d.monthly_capacity_kg;
  }
  for (const m of summary.material_allocation_trends) {
    const key = m.material_type;
    if (!capacityByMat[key]) {
      capacityByMat[key] = {
        material: SHORT_MAT[key] || key,
        kapasitas: 0,
        tersedia: 0,
      };
    }
    capacityByMat[key].tersedia += m.available_kg + m.allocated_dpp_kg;
  }
  const capacityChartData = Object.values(capacityByMat).slice(0, 6);

  return (
    <div className="space-y-4">
      <MetricStrip
        items={[
          {
            label: "Stok Bahan Baku Siap Olah",
            value: formatKg(kpis.total_available_clean_kg, 0),
            note: "Massa bersih tersedia untuk DPP",
            accent: "emerald",
          },
          {
            label: "Kapasitas Lini Aktif / Bulan",
            value: formatKg(kpis.total_monthly_capacity_kg, 0),
            note: `${demands_summary.length} spesifikasi permintaan aktif`,
          },
          {
            label: "Nilai Ekonomi Kontrak",
            value: formatIdr(kpis.net_circular_economic_value_idr),
            note: `${kpis.locked_symbiosis_contracts_count} kontrak simbiosis terkunci`,
          },
          {
            label: "Paspor DPP Terbit",
            value: `${kpis.total_dpp_issued_count} DPP`,
            note: `Rata-rata ${formatPct(kpis.avg_dpp_recycled_pct, 1)} konten daur ulang`,
            accent: "emerald",
          },
        ]}
      />

      <ThreePovChainTable items={chain_ledger} perspective="processor" />

      <section className="grid grid-cols-1 gap-4 lg:grid-cols-12">
        <div className="card-surface p-4 sm:p-5 lg:col-span-7">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-sm font-extrabold text-slate-900">
                Kapasitas bulanan vs pasokan bahan baku sekunder (kg)
              </h2>
              <p className="text-xs text-slate-600">
                Menunjukkan ruang serapan lini pabrik pengolah per material
              </p>
            </div>
            <Link href="/matching" className="text-xs font-bold text-[#065F46] hover:underline">
              Seleksi Pasokan
            </Link>
          </div>

          <div
            className="mt-3 h-[210px] w-full"
            role="img"
            aria-label="Grafik kapasitas pengolah vs pasokan sekunder"
          >
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={capacityChartData} margin={{ top: 10, right: 8, left: 0, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="material" interval={0} tick={{ fill: "#475569", fontSize: 11 }} />
                <YAxis tick={{ fill: "#475569", fontSize: 11 }} unit=" kg" />
                <Tooltip
                  formatter={(v: number) => [`${formatNumber(v, 0)} kg`, ""]}
                  contentStyle={{ borderRadius: "8px", borderColor: "#CBD8EA", fontSize: "12px" }}
                />
                <Bar dataKey="kapasitas" name="Kapasitas / Bln" fill="#7B8CA3" radius={[4, 4, 0, 0]} />
                <Bar dataKey="tersedia" name="Pasokan Sekunder" fill="#065F46" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card-surface p-4 sm:p-5 lg:col-span-5">
          <div className="flex items-center justify-between gap-2 pb-2.5 border-b border-[#DCE4EE]">
            <h2 className="text-sm font-extrabold text-slate-900">
              Paspor DPP Terbit ({dpps.length})
            </h2>
            <Link href="/dpp" className="text-xs font-bold text-[#065F46] hover:underline">
              Terbitkan Baru
            </Link>
          </div>

          <div className="mt-2.5 divide-y divide-[#DCE4EE]">
            {dpps.slice(0, 4).map((d) => (
              <div
                key={d.id}
                className="flex items-center justify-between gap-3 py-2.5 text-xs"
              >
                <div className="min-w-0">
                  <span className="font-mono font-bold text-[#065F46]">{d.dpp_code}</span>
                  <p className="truncate font-semibold text-slate-900">{d.product_name}</p>
                </div>
                <div className="flex shrink-0 items-center gap-2.5">
                  <span className="num rounded bg-[#ECFDF5] px-2 py-0.5 text-[11px] font-bold text-[#065F46]">
                    {formatPct(d.recycled_content_pct, 0)}
                  </span>
                  <Link
                    href={`/verify/${d.verification_hash}`}
                    className="font-bold text-[#065F46] hover:underline"
                  >
                    Verifikasi
                  </Link>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>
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
  const { kpis, latest_lab_runs_summary, chain_ledger } = summary;
  const passedLabs = latest_lab_runs_summary.filter((r) => r.status === "PASS").length;

  const massSlices = [
    { name: "Teralokasi DPP", value: kpis.total_allocated_dpp_kg, color: "#065F46" },
    { name: "Stok Bersih", value: kpis.total_available_clean_kg, color: "#334155" },
    { name: "Residu Kontam", value: kpis.total_residual_kg, color: "#7B8CA3" },
    { name: "Blokir B3", value: kpis.b3_blocked_weight_kg, color: "#D97706" },
  ].filter((s) => s.value > 0);
  const totalAuditedMass = Math.max(
    1,
    massSlices.reduce((acc, s) => acc + s.value, 0)
  );

  return (
    <div className="space-y-4">
      <MetricStrip
        items={[
          {
            label: "Audit Kekekalan Massa",
            value: kpis.mass_conservation_valid ? "VALID 100%" : "CEK ULANG",
            note: `${formatKg(kpis.total_recorded_non_b3_kg, 0)} non-B3 diaudit`,
            accent: "emerald",
          },
          {
            label: "Emisi GRK Terverifikasi DPP",
            value: `${formatNumber(kpis.verified_dpp_co2e_avoided_kg, 1)} kg`,
            note: `Potensi total: ${formatNumber(kpis.potential_all_batches_co2e_kg, 0)} kg CO2e`,
            accent: "emerald",
          },
          {
            label: "Kepatuhan B3 (PP 22/2021)",
            value: `${kpis.b3_blocked_count} Terisolasi`,
            note: "0 kg limbah B3 lolos ke produk DPP",
            accent: kpis.b3_blocked_count > 0 ? "amber" : "slate",
          },
          {
            label: "Verifikasi Lab TKT 3-4",
            value: `${passedLabs} / 4 PASS`,
            note: "Evaluasi ML, CO2e, IoT & Konkurensi",
          },
        ]}
      />

      <ThreePovChainTable items={chain_ledger} perspective="auditor" />

      <section className="grid grid-cols-1 gap-4 lg:grid-cols-12">
        <div className="card-surface p-4 sm:p-5 lg:col-span-6">
          <div className="flex items-center justify-between gap-2 pb-2.5 border-b border-[#DCE4EE]">
            <h2 className="text-sm font-extrabold text-slate-900">
              Neraca Massa Global ({formatKg(totalAuditedMass, 0)})
            </h2>
            <Link href="/compliance" className="text-xs font-bold text-[#065F46] hover:underline">
              Ekspor Pertek PDF/CSV
            </Link>
          </div>

          {/* Single crisp segmented mass balance bar instead of redundant chart */}
          <div className="mt-4 flex h-4 w-full overflow-hidden rounded border border-[#DCE4EE] bg-slate-100">
            {massSlices.map((s) => (
              <div
                key={s.name}
                style={{
                  width: `${Math.max(2, (s.value / totalAuditedMass) * 100)}%`,
                  backgroundColor: s.color,
                }}
                title={`${s.name}: ${formatKg(s.value, 1)}`}
              />
            ))}
          </div>

          <div className="mt-3.5 grid grid-cols-2 gap-2.5">
            {massSlices.map((s) => (
              <div
                key={s.name}
                className="flex items-center justify-between rounded-lg border border-[#DCE4EE] bg-[#F8FAFC] px-3 py-2 text-xs"
              >
                <div className="flex items-center gap-2 min-w-0">
                  <span
                    className="h-2.5 w-2.5 shrink-0 rounded-sm"
                    style={{ backgroundColor: s.color }}
                  />
                  <span className="truncate font-semibold text-slate-800">{s.name}</span>
                </div>
                <span className="num font-bold text-slate-900">{formatKg(s.value, 0)}</span>
              </div>
            ))}
          </div>
        </div>

        <div className="card-surface p-4 sm:p-5 lg:col-span-6">
          <div className="flex items-center justify-between gap-2 pb-2.5 border-b border-[#DCE4EE]">
            <h2 className="text-sm font-extrabold text-slate-900">Status Bukti Uji Lab TKT 3-4</h2>
            <Link href="/lab-testing" className="text-xs font-bold text-[#065F46] hover:underline">
              Jalankan Uji Lab
            </Link>
          </div>

          <div className="mt-2.5 divide-y divide-[#DCE4EE]">
            {latest_lab_runs_summary.length === 0 ? (
              <p className="py-4 text-xs text-slate-600">
                Belum ada riwayat uji lab pada basis data sesi ini.
              </p>
            ) : (
              latest_lab_runs_summary.map((run) => (
                <div
                  key={run.run_code}
                  className="flex items-center justify-between gap-2 py-2.5 text-xs"
                >
                  <div className="min-w-0">
                    <span className="font-mono font-bold text-slate-900">{run.run_code}</span>
                    <span className="ml-2 font-medium text-slate-700">{run.headline}</span>
                  </div>
                  <span className="rounded bg-[#ECFDF5] px-2 py-0.5 font-mono text-[11px] font-bold text-[#065F46]">
                    {run.status}
                  </span>
                </div>
              ))
            )}
          </div>
        </div>
      </section>
    </div>
  );
}
