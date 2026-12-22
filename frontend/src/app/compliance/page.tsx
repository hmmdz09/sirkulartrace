"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Download, FileSpreadsheet } from "lucide-react";
import { API_BASE_URL, ComplianceSummary, apiRequest } from "@/lib/api";
import { useRole } from "@/components/RoleContext";
import { WorkflowBridgeBar } from "@/components/ThreePovStrip";
import { ErrorState, LoadingState } from "@/components/StateViews";
import { formatKg, formatNumber, formatPct } from "@/lib/format";

export default function ComplianceAndPertekPage() {
  const { dataVersion } = useRole();
  const [data, setData] = useState<ComplianceSummary | null>(null);
  const [tab, setTab] = useState<"ledger" | "factors">("ledger");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchCompliance = useCallback(async (silent: boolean) => {
    if (!silent) {
      setLoading(true);
    }
    setError(null);
    try {
      const res = await apiRequest<ComplianceSummary>("/api/compliance/summary");
      setData(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal memuat laporan ESG.");
    } finally {
      if (!silent) {
        setLoading(false);
      }
    }
  }, []);

  const loadCompliance = useCallback(() => fetchCompliance(false), [fetchCompliance]);

  useEffect(() => {
    void fetchCompliance(false);
  }, [fetchCompliance]);

  useEffect(() => {
    if (dataVersion > 0) {
      void fetchCompliance(true);
    }
  }, [dataVersion, fetchCompliance]);

  if (loading) {
    return <LoadingState message="Memuat Laporan Neraca & ESG..." />;
  }

  if (error || !data) {
    return (
      <ErrorState
        title="Gagal memuat Laporan Neraca & ESG"
        detail={error || "Data kosong."}
        onRetry={loadCompliance}
      />
    );
  }

  const { totals } = data;
  const eq = totals.carbon_equivalencies;

  const massSlices = [
    { name: "Teralokasi DPP", value: totals.allocated_to_dpp_kg, color: "#065F46" },
    { name: "Stok Tersedia", value: totals.non_b3_available_kg, color: "#334155" },
    { name: "Residu Kontam", value: totals.non_b3_residual_kg, color: "#7B8CA3" },
    { name: "Blokir B3", value: totals.b3_flagged_weight_kg, color: "#D97706" },
  ].filter((s) => s.value > 0);

  const totalMassAll = Math.max(1, massSlices.reduce((acc, s) => acc + s.value, 0));

  const topCo2Batches = [...data.batch_ledger]
    .filter((b) => !b.is_b3_flagged && b.potential_co2e_avoided_kg > 0)
    .sort((a, b) => b.potential_co2e_avoided_kg - a.potential_co2e_avoided_kg)
    .slice(0, 5);
  const maxBatchCo2 = Math.max(1, ...topCo2Batches.map((b) => b.potential_co2e_avoided_kg));

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3 px-0.5">
        <div>
          <h1 className="text-xl font-extrabold tracking-tight text-slate-900 sm:text-2xl">
            Laporan Neraca & ESG (Pertek)
          </h1>
          <p className="mt-0.5 text-xs font-medium text-slate-600">
            Audit hukum kekekalan massa, kepatuhan B3 & pengurangan emisi GRK (POV 3)
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <a
            href={`${API_BASE_URL}/api/compliance/export/pdf`}
            className="inline-flex min-h-[44px] items-center gap-1.5 rounded-lg bg-[#065F46] px-4 py-2 text-xs font-bold text-white hover:bg-[#064E3B]"
          >
            <Download className="h-4 w-4" aria-hidden="true" />
            Unduh PDF Pertek
          </a>
          <a
            href={`${API_BASE_URL}/api/compliance/export/csv`}
            className="inline-flex min-h-[44px] items-center gap-1.5 rounded-lg border border-[#7B8CA3] bg-white px-4 py-2 text-xs font-bold text-slate-900 hover:bg-slate-50"
          >
            <FileSpreadsheet className="h-4 w-4" aria-hidden="true" />
            Unduh CSV
          </a>
        </div>
      </div>

      <WorkflowBridgeBar
        currentStep="Tahap 3 (POV 3 · Auditor Lingkungan & ESG)"
        description="Menggabungkan seluruh pencatatan POV 1 dan alokasi DPP POV 2 menjadi bukti kepatuhan Pertek & ESG."
        prevHref="/dpp"
        prevLabel="Cek Paspor DPP (POV 2)"
        nextHref="/lab-testing"
        nextLabel="Lanjut: Uji Lab TKT 3-4"
      />

      {/* Flat Typographic Audit Strip */}
      <section className="card-surface grid grid-cols-1 divide-y divide-[#DCE4EE] sm:grid-cols-2 sm:divide-y-0 lg:grid-cols-4 lg:divide-x">
        <div className="px-4 py-3.5 sm:px-5">
          <p className="text-xs font-semibold text-slate-600">Input Limbah Non-B3</p>
          <p className="num mt-1 text-2xl font-extrabold text-slate-900">
            {formatKg(totals.non_b3_input_weight_kg, 0)}
          </p>
          <p className="mt-1 text-[11.5px] font-medium text-slate-600">
            {totals.non_b3_batches} batch non-B3 tercatat
          </p>
        </div>

        <div className="px-4 py-3.5 sm:px-5">
          <p className="text-xs font-semibold text-slate-600">Teralokasi ke DPP</p>
          <p className="num mt-1 text-2xl font-extrabold text-[#065F46]">
            {formatKg(totals.allocated_to_dpp_kg, 0)}
          </p>
          <p className="mt-1 text-[11.5px] font-semibold text-[#065F46]">
            {totals.mass_conservation_valid ? "Kekekalan massa valid" : "Perlu tinjauan ulang"}
          </p>
        </div>

        <div className="px-4 py-3.5 sm:px-5">
          <p className="text-xs font-semibold text-slate-600">CO2e Terverifikasi DPP</p>
          <p className="num mt-1 text-2xl font-extrabold text-[#065F46]">
            {formatNumber(totals.verified_dpp_co2e_avoided_kg, 1)} kg
          </p>
          <p className="mt-1 text-[11.5px] font-medium text-slate-600">
            Potensi total: {formatNumber(totals.potential_co2e_avoided_kg, 0)} kg CO2e
          </p>
        </div>

        <div className="px-4 py-3.5 sm:px-5">
          <p className="text-xs font-semibold text-slate-600">Isolasi Guardrail B3</p>
          <p className="num mt-1 text-2xl font-extrabold text-[#92400E]">
            {formatKg(totals.b3_flagged_weight_kg, 0)}
          </p>
          <p className="mt-1 text-[11.5px] font-semibold text-[#92400E]">
            {totals.b3_flagged_batches} batch wajib jalur berizin
          </p>
        </div>
      </section>

      {/* Mass Balance Composition & Top CO2e Bars */}
      <section className="grid grid-cols-1 gap-4 lg:grid-cols-12">
        <div className="card-surface p-4 sm:p-5 lg:col-span-5">
          <div className="flex items-center justify-between gap-2 pb-2.5 border-b border-[#DCE4EE]">
            <h2 className="text-sm font-extrabold text-slate-900">
              Komposisi Neraca Massa ({formatKg(totalMassAll, 0)})
            </h2>
            <span className="rounded bg-[#ECFDF5] px-2 py-0.5 text-[11px] font-bold text-[#065F46]">
              {totals.mass_conservation_valid ? "Valid" : "Cek"}
            </span>
          </div>

          <div className="mt-4 flex h-4 w-full overflow-hidden rounded border border-[#DCE4EE] bg-slate-100">
            {massSlices.map((s) => (
              <div
                key={s.name}
                style={{
                  width: `${Math.max(2, (s.value / totalMassAll) * 100)}%`,
                  backgroundColor: s.color,
                }}
                title={`${s.name}: ${formatKg(s.value, 1)}`}
              />
            ))}
          </div>

          <ul className="mt-4 space-y-2 text-xs">
            {massSlices.map((s) => (
              <li
                key={s.name}
                className="flex items-center justify-between rounded-lg border border-[#DCE4EE] bg-[#F8FAFC] px-3 py-2"
              >
                <div className="flex items-center gap-2 min-w-0">
                  <span
                    className="h-2.5 w-2.5 shrink-0 rounded-sm"
                    style={{ backgroundColor: s.color }}
                  />
                  <span className="truncate font-semibold text-slate-800">{s.name}</span>
                </div>
                <span className="num font-bold text-slate-900">{formatKg(s.value, 0)}</span>
              </li>
            ))}
          </ul>
        </div>

        <div className="card-surface p-4 sm:p-5 lg:col-span-7">
          <div className="flex flex-wrap items-center justify-between gap-2 pb-2.5 border-b border-[#DCE4EE]">
            <h2 className="text-sm font-extrabold text-slate-900">
              Kontributor Pengurangan Emisi Teratas
            </h2>
            <span className="num text-xs font-bold text-[#065F46]">
              Setara {formatNumber(eq.equivalent_tree_seedlings_10yr, 0)} bibit pohon (10 thn)
            </span>
          </div>

          <div className="mt-4 space-y-3.5">
            {topCo2Batches.map((b) => {
              const pct = Math.max(8, Math.round((b.potential_co2e_avoided_kg / maxBatchCo2) * 100));
              return (
                <div
                  key={b.batch_id}
                  className="grid grid-cols-[120px_minmax(0,1fr)_96px] items-center gap-3 text-xs"
                >
                  <span className="truncate font-mono font-bold text-slate-900">
                    {b.batch_code}
                  </span>
                  <div className="h-2.5 w-full overflow-hidden rounded bg-slate-100">
                    <div
                      className="h-full rounded bg-[#065F46]"
                      style={{ width: `${pct}%` }}
                    />
                  </div>
                  <span className="num text-right font-bold text-[#065F46]">
                    {formatNumber(b.potential_co2e_avoided_kg, 0)} kg
                  </span>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* Clean Tabbed Ledger */}
      <section className="card-surface overflow-hidden">
        <div
          className="flex flex-wrap items-center justify-between gap-2 border-b border-[#DCE4EE] px-4 sm:px-5"
          role="tablist"
        >
          <div className="flex gap-2">
            <button
              type="button"
              role="tab"
              aria-selected={tab === "ledger"}
              onClick={() => setTab("ledger")}
              className={`min-h-[44px] border-b-2 px-3 py-2.5 text-xs transition-colors ${tab === "ledger"
                  ? "border-[#065F46] font-bold text-[#065F46]"
                  : "border-transparent font-semibold text-slate-600 hover:text-slate-900"
                }`}
            >
              Neraca per Batch ({data.batch_ledger.length})
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={tab === "factors"}
              onClick={() => setTab("factors")}
              className={`min-h-[44px] border-b-2 px-3 py-2.5 text-xs transition-colors ${tab === "factors"
                  ? "border-[#065F46] font-bold text-[#065F46]"
                  : "border-transparent font-semibold text-slate-600 hover:text-slate-900"
                }`}
            >
              Faktor Emisi IPCC · EPA · KLHK
            </button>
          </div>

          <code className="py-2 font-mono text-[11px] font-semibold text-slate-600">
            Input &gt;= Alokasi DPP + Residu
          </code>
        </div>

        <div className="overflow-x-auto p-4 sm:p-5" role="tabpanel">
          {tab === "ledger" ? (
            <table className="min-w-full divide-y divide-[#DCE4EE] text-left text-xs">
              <thead>
                <tr className="text-[11px] font-bold text-slate-600">
                  <th className="py-2.5 pr-4">Kode</th>
                  <th className="py-2.5 pr-4">Pabrik Sumber</th>
                  <th className="py-2.5 pr-4">Material</th>
                  <th className="py-2.5 pr-4 text-right">Input</th>
                  <th className="py-2.5 pr-4 text-right">Residu</th>
                  <th className="py-2.5 pr-4 text-right">Alokasi DPP</th>
                  <th className="py-2.5 pr-4 text-right">Potensi CO2e</th>
                  <th className="py-2.5 text-right">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#DCE4EE]">
                {data.batch_ledger.map((row) => (
                  <tr key={row.batch_id} className={row.is_b3_flagged ? "bg-[#FEF3C7]/40" : ""}>
                    <td className="whitespace-nowrap py-3 pr-4 font-mono font-bold text-slate-900">
                      {row.batch_code}
                    </td>
                    <td
                      className="max-w-[200px] truncate py-3 pr-4 font-medium text-slate-800"
                      title={`${row.generator_name} (${row.generator_pertek_no})`}
                    >
                      {row.generator_name.replace(" (Simulasi Lab)", "")}
                    </td>
                    <td className="whitespace-nowrap py-3 pr-4 text-slate-700">
                      {row.material_type.replaceAll("_", " ")} · {formatPct(row.contamination_pct)}
                    </td>
                    <td className="num whitespace-nowrap py-3 pr-4 text-right font-semibold text-slate-900">
                      {formatKg(row.input_weight_kg, 0)}
                    </td>
                    <td className="num whitespace-nowrap py-3 pr-4 text-right text-slate-600">
                      {formatKg(row.residual_weight_kg, 1)}
                    </td>
                    <td className="num whitespace-nowrap py-3 pr-4 text-right font-bold text-[#065F46]">
                      {formatKg(row.allocated_weight_kg, 0)}
                    </td>
                    <td className="num whitespace-nowrap py-3 pr-4 text-right font-bold text-[#065F46]">
                      {formatNumber(row.potential_co2e_avoided_kg, 1)} kg
                    </td>
                    <td className="whitespace-nowrap py-3 text-right">
                      {row.is_b3_flagged ? (
                        <span className="inline-block rounded border border-[#D97706] bg-[#FEF3C7] px-2 py-0.5 text-[11px] font-bold text-[#92400E]">
                          Blokir B3
                        </span>
                      ) : row.mass_balance_valid ? (
                        <span className="inline-block rounded bg-[#ECFDF5] px-2 py-0.5 text-[11px] font-bold text-[#065F46]">
                          Valid
                        </span>
                      ) : (
                        <span className="inline-block rounded border border-[#B91C1C] bg-[#FEF2F2] px-2 py-0.5 text-[11px] font-bold text-[#991B1B]">
                          Cek Ulang
                        </span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          ) : (
            <table className="min-w-full divide-y divide-[#DCE4EE] text-left text-xs">
              <thead>
                <tr className="text-[11px] font-bold text-slate-600">
                  <th className="py-2.5 pr-4">Material</th>
                  <th className="py-2.5 pr-4 text-right">EF Baseline</th>
                  <th className="py-2.5 pr-4 text-right">EF Sirkular</th>
                  <th className="py-2.5 pr-4 text-right">EF Dicegah</th>
                  <th className="py-2.5">Referensi Metodologi</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#DCE4EE]">
                {data.emission_factors.map((ef) => (
                  <tr key={ef.material_type}>
                    <td className="whitespace-nowrap py-3 pr-4 font-bold text-slate-900">
                      {ef.label_id}
                    </td>
                    <td className="num whitespace-nowrap py-3 pr-4 text-right text-slate-700">
                      {ef.baseline_disposal_virgin_ef.toFixed(2)}
                    </td>
                    <td className="num whitespace-nowrap py-3 pr-4 text-right text-slate-700">
                      {ef.circular_processing_ef.toFixed(2)}
                    </td>
                    <td className="num whitespace-nowrap py-3 pr-4 text-right font-bold text-[#065F46]">
                      {ef.net_avoided_ef.toFixed(2)} kg CO2e/kg
                    </td>
                    <td className="py-3 text-xs text-slate-600">{ef.methodology_reference}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </section>
    </div>
  );
}
