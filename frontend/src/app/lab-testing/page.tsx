"use client";

import React, { useCallback, useEffect, useState } from "react";
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Download, FileText, Play } from "lucide-react";
import { API_BASE_URL, LabRun, apiRequest } from "@/lib/api";
import { useRole } from "@/components/RoleContext";
import { WorkflowBridgeBar } from "@/components/ThreePovStrip";
import { ErrorState, LoadingState } from "@/components/StateViews";
import { formatNumber, formatPct } from "@/lib/format";

export default function LabTestingPage() {
  const { dataVersion } = useRole();
  const [runs, setRuns] = useState<LabRun[]>([]);
  const [loading, setLoading] = useState(true);
  const [activeRunner, setActiveRunner] = useState<string | null>(null);
  const [activeDetailTab, setActiveDetailTab] = useState<"ml" | "iot" | "math">("ml");
  const [error, setError] = useState<string | null>(null);

  const fetchRuns = useCallback(async (silent: boolean) => {
    if (!silent) {
      setLoading(true);
    }
    setError(null);
    try {
      const list = await apiRequest<LabRun[]>("/api/lab/runs");
      setRuns(list);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal memuat laporan uji lab.");
    } finally {
      if (!silent) {
        setLoading(false);
      }
    }
  }, []);

  const loadRuns = useCallback(() => fetchRuns(false), [fetchRuns]);

  useEffect(() => {
    void fetchRuns(false);
  }, [fetchRuns]);

  useEffect(() => {
    if (dataVersion > 0) {
      void fetchRuns(true);
    }
  }, [dataVersion, fetchRuns]);

  const runSuite = async (endpoint: string, key: string) => {
    setActiveRunner(key);
    setError(null);
    try {
      await apiRequest(endpoint, { method: "POST" });
      await fetchRuns(true);
    } catch (err) {
      setError(err instanceof Error ? err.message : `Eksekusi ${key} gagal.`);
    } finally {
      setActiveRunner(null);
    }
  };

  const findLatestSuite = (prefix: string): LabRun | undefined =>
    runs.find((r) => r.test_suite_name.startsWith(prefix));

  const mlRun = findLatestSuite("Uji 1");
  const mathRun = findLatestSuite("Uji 2");
  const iotRun = findLatestSuite("Uji 3");
  const loadRun = findLatestSuite("Uji 4");

  if (loading && runs.length === 0) {
    return <LoadingState message="Memuat Laporan Uji TKT 3-4..." />;
  }

  const mlMetrics = (mlRun?.summary_metrics || null) as Record<string, any> | null;
  const mathMetrics = (mathRun?.summary_metrics || null) as Record<string, any> | null;
  const iotMetrics = (iotRun?.summary_metrics || null) as Record<string, any> | null;
  const loadMetrics = (loadRun?.summary_metrics || null) as Record<string, any> | null;

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3 px-0.5">
        <div>
          <h1 className="text-xl font-extrabold tracking-tight text-slate-900 sm:text-2xl">
            Konsol Uji Lab TKT 3-4
          </h1>
          <p className="mt-0.5 text-xs font-medium text-slate-600">
            4 benchmark runtime untuk memverifikasi akurasi AI, presisi CO2e, latensi IoT & konkurensi
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            disabled={activeRunner !== null}
            onClick={() => runSuite("/api/lab/run-all", "all")}
            className="inline-flex min-h-[44px] items-center gap-1.5 rounded-lg bg-[#065F46] px-4 py-2 text-xs font-bold text-white hover:bg-[#064E3B] disabled:opacity-60"
          >
            <Play className="h-4 w-4" aria-hidden="true" />
            {activeRunner === "all" ? "Menjalankan..." : "Jalankan Semua Uji"}
          </button>

          <a
            href={`${API_BASE_URL}/api/lab/export/pdf`}
            className="inline-flex min-h-[44px] items-center gap-1.5 rounded-lg border border-[#7B8CA3] bg-white px-4 py-2 text-xs font-bold text-slate-900 hover:bg-slate-50"
          >
            <Download className="h-4 w-4" aria-hidden="true" />
            PDF
          </a>

          <a
            href={`${API_BASE_URL}/api/lab/export/markdown`}
            className="inline-flex min-h-[44px] items-center gap-1.5 rounded-lg border border-[#7B8CA3] bg-white px-4 py-2 text-xs font-bold text-slate-900 hover:bg-slate-50"
          >
            <FileText className="h-4 w-4" aria-hidden="true" />
            Markdown
          </a>
        </div>
      </div>

      <WorkflowBridgeBar
        currentStep="Verifikasi Ilmiah (POV 3 · Auditor & Proposal)"
        description="Memvalidasi mesin AI POV 2 (Uji 1), rumus karbon & massa POV 3 (Uji 2), dan ketahanan ingest POV 1 (Uji 3-4)."
        prevHref="/compliance"
        prevLabel="Kembali ke Neraca & Pertek"
        nextHref="/"
        nextLabel="Kembali ke Dasbor 3 POV"
      />

      {error && <ErrorState title="Kendala Uji Lab" detail={error} onRetry={loadRuns} />}

      {/* Flat Divided Benchmark Strip */}
      <section className="card-surface grid grid-cols-1 divide-y divide-[#DCE4EE] sm:grid-cols-2 sm:divide-y-0 lg:grid-cols-4 lg:divide-x">
        <div className="px-4 py-3.5 sm:px-5">
          <div className="flex items-center justify-between gap-2">
            <span className="text-xs font-semibold text-slate-600">Uji 1 · Hold-Out AI/ML</span>
            <span className="rounded bg-[#ECFDF5] px-1.5 py-0.5 font-mono text-[10.5px] font-bold text-[#065F46]">
              {mlRun?.status || "BELUM"}
            </span>
          </div>
          <p className="num mt-1 text-2xl font-extrabold text-slate-900">
            {mlMetrics ? formatPct(mlMetrics.accuracy * 100, 2) : "-"}
          </p>
          <div className="mt-1.5 flex items-center justify-between text-[11.5px]">
            <span className="text-slate-600">
              {mlMetrics
                ? `F1 ${formatNumber(mlMetrics.macro_f1, 3)} · AUC ${formatNumber(mlMetrics.roc_auc_ovr, 3)}`
                : "180 sampel hold-out"}
            </span>
            <button
              type="button"
              disabled={activeRunner !== null}
              onClick={() => runSuite("/api/lab/run-ml-eval", "ml")}
              className="min-h-[44px] px-2 font-bold text-[#065F46] hover:underline disabled:opacity-50"
            >
              {activeRunner === "ml" ? "..." : "Uji Ulang"}
            </button>
          </div>
        </div>

        <div className="px-4 py-3.5 sm:px-5">
          <div className="flex items-center justify-between gap-2">
            <span className="text-xs font-semibold text-slate-600">Uji 2 · Validasi CO2e</span>
            <span className="rounded bg-[#ECFDF5] px-1.5 py-0.5 font-mono text-[10.5px] font-bold text-[#065F46]">
              {mathRun?.status || "BELUM"}
            </span>
          </div>
          <p className="num mt-1 text-2xl font-extrabold text-[#065F46]">
            {mathMetrics ? `${Number(mathMetrics.mean_relative_error_pct).toFixed(4)}%` : "-"}
          </p>
          <div className="mt-1.5 flex items-center justify-between text-[11.5px]">
            <span className="text-slate-600">
              {mathMetrics
                ? `${mathMetrics.mass_conservation_passed}/${mathMetrics.total_scenarios} skenario valid`
                : "20 skenario massa"}
            </span>
            <button
              type="button"
              disabled={activeRunner !== null}
              onClick={() => runSuite("/api/lab/run-math-validation", "math")}
              className="min-h-[44px] px-2 font-bold text-[#065F46] hover:underline disabled:opacity-50"
            >
              {activeRunner === "math" ? "..." : "Uji Ulang"}
            </button>
          </div>
        </div>

        <div className="px-4 py-3.5 sm:px-5">
          <div className="flex items-center justify-between gap-2">
            <span className="text-xs font-semibold text-slate-600">Uji 3 · Kalibrasi IoT</span>
            <span className="rounded bg-[#ECFDF5] px-1.5 py-0.5 font-mono text-[10.5px] font-bold text-[#065F46]">
              {iotRun?.status || "BELUM"}
            </span>
          </div>
          <p className="num mt-1 text-2xl font-extrabold text-slate-900">
            {iotMetrics ? `${iotMetrics.mean_ingest_latency_ms} ms` : "-"}
          </p>
          <div className="mt-1.5 flex items-center justify-between text-[11.5px]">
            <span className="text-slate-600">
              {iotMetrics
                ? `MAE ${iotMetrics.mae_kg} kg · Eror ${iotMetrics.mean_calibration_error_pct}%`
                : "25 payload HTTP"}
            </span>
            <button
              type="button"
              disabled={activeRunner !== null}
              onClick={() => runSuite("/api/lab/run-iot-benchmark", "iot")}
              className="min-h-[44px] px-2 font-bold text-[#065F46] hover:underline disabled:opacity-50"
            >
              {activeRunner === "iot" ? "..." : "Uji Ulang"}
            </button>
          </div>
        </div>

        <div className="px-4 py-3.5 sm:px-5">
          <div className="flex items-center justify-between gap-2">
            <span className="text-xs font-semibold text-slate-600">Uji 4 · Konkurensi 100x</span>
            <span className="rounded bg-[#ECFDF5] px-1.5 py-0.5 font-mono text-[10.5px] font-bold text-[#065F46]">
              {loadRun?.status || "BELUM"}
            </span>
          </div>
          <p className="num mt-1 text-2xl font-extrabold text-[#065F46]">
            {loadMetrics ? `${loadMetrics.success_rate_pct}%` : "-"}
          </p>
          <div className="mt-1.5 flex items-center justify-between text-[11.5px]">
            <span className="text-slate-600">
              {loadMetrics
                ? `${loadMetrics.throughput_req_per_sec} req/s · p95 ${loadMetrics.latency_p95_ms} ms`
                : "100 request asinkron"}
            </span>
            <button
              type="button"
              disabled={activeRunner !== null}
              onClick={() => runSuite("/api/lab/run-load-test", "load")}
              className="min-h-[44px] px-2 font-bold text-[#065F46] hover:underline disabled:opacity-50"
            >
              {activeRunner === "load" ? "..." : "Uji Ulang"}
            </button>
          </div>
        </div>
      </section>

      {!mlRun && !mathRun && !iotRun && !loadRun ? (
        <div className="card-surface p-10 text-center">
          <p className="text-sm font-bold text-slate-900">
            Belum ada hasil eksekusi pengujian laboratorium.
          </p>
          <button
            type="button"
            disabled={activeRunner !== null}
            onClick={() => runSuite("/api/lab/run-all", "all")}
            className="mt-4 inline-flex min-h-[44px] items-center gap-2 rounded-lg bg-[#065F46] px-5 py-2 text-xs font-bold text-white hover:bg-[#064E3B]"
          >
            <Play className="h-4 w-4" aria-hidden="true" />
            Jalankan Keempat Uji Lab
          </button>
        </div>
      ) : (
        <section className="card-surface overflow-hidden">
          <div
            className="flex flex-wrap items-center justify-between gap-2 border-b border-[#DCE4EE] px-4 sm:px-5"
            role="tablist"
          >
            <div className="flex gap-2">
              <button
                type="button"
                role="tab"
                aria-selected={activeDetailTab === "ml"}
                onClick={() => setActiveDetailTab("ml")}
                className={`min-h-[44px] border-b-2 px-3 py-2.5 text-xs transition-colors ${activeDetailTab === "ml"
                  ? "border-[#065F46] font-bold text-[#065F46]"
                  : "border-transparent font-semibold text-slate-600 hover:text-slate-900"
                  }`}
              >
                Uji 1 · Model AI & Matrix
              </button>
              <button
                type="button"
                role="tab"
                aria-selected={activeDetailTab === "iot"}
                onClick={() => setActiveDetailTab("iot")}
                className={`min-h-[44px] border-b-2 px-3 py-2.5 text-xs transition-colors ${activeDetailTab === "iot"
                  ? "border-[#065F46] font-bold text-[#065F46]"
                  : "border-transparent font-semibold text-slate-600 hover:text-slate-900"
                  }`}
              >
                Uji 3 & 4 · IoT & Beban
              </button>
              <button
                type="button"
                role="tab"
                aria-selected={activeDetailTab === "math"}
                onClick={() => setActiveDetailTab("math")}
                className={`min-h-[44px] border-b-2 px-3 py-2.5 text-xs transition-colors ${activeDetailTab === "math"
                  ? "border-[#065F46] font-bold text-[#065F46]"
                  : "border-transparent font-semibold text-slate-600 hover:text-slate-900"
                  }`}
              >
                Uji 2 · 20 Skenario CO2e
              </button>
            </div>
          </div>

          <div className="p-5" role="tabpanel">
            {activeDetailTab === "ml" && mlMetrics && (
              <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
                <div className="space-y-4 lg:col-span-6">
                  <div className="flex items-center justify-between">
                    <h2 className="text-sm font-extrabold text-slate-900">
                      Confusion Matrix 3x3 (180 Hold-Out)
                    </h2>
                    <span className="font-mono text-xs font-bold text-[#065F46]">
                      Precision {formatNumber(mlMetrics.macro_precision, 3)} · Recall{" "}
                      {formatNumber(mlMetrics.macro_recall, 3)}
                    </span>
                  </div>

                  <div className="overflow-x-auto">
                    <table className="min-w-full border border-[#DCE4EE] text-xs">
                      <thead className="bg-[#F8FAFC] font-bold text-slate-700">
                        <tr>
                          <th className="border border-[#DCE4EE] px-3 py-2.5 text-left">
                            Aktual \ Prediksi
                          </th>
                          {(mlMetrics.class_labels as string[]).map((lbl) => (
                            <th key={lbl} className="border border-[#DCE4EE] px-3 py-2.5 text-center">
                              {lbl === "Layak_Langsung_Olah"
                                ? "Layak"
                                : lbl === "Perlu_PreSorting_Cuci"
                                  ? "Pre-Sort"
                                  : "Tidak Sesuai"}
                            </th>
                          ))}
                        </tr>
                      </thead>
                      <tbody>
                        {(mlMetrics.confusion_matrix as number[][]).map((rowVals, rIdx) => (
                          <tr key={rIdx}>
                            <td className="border border-[#DCE4EE] bg-[#F8FAFC] px-3 py-3 font-bold text-slate-900">
                              {mlMetrics.class_labels[rIdx] === "Layak_Langsung_Olah"
                                ? "Layak"
                                : mlMetrics.class_labels[rIdx] === "Perlu_PreSorting_Cuci"
                                  ? "Pre-Sort"
                                  : "Tidak Sesuai"}
                            </td>
                            {rowVals.map((cell, cIdx) => (
                              <td
                                key={cIdx}
                                className={`num border border-[#DCE4EE] px-4 py-3 text-center font-mono text-sm font-extrabold ${rIdx === cIdx
                                  ? "bg-[#ECFDF5] text-[#065F46]"
                                  : cell > 0
                                    ? "bg-[#FEF3C7] text-[#92400E]"
                                    : "bg-white text-slate-600"
                                  }`}
                              >
                                {cell}
                              </td>
                            ))}
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>

                <div className="space-y-3.5 lg:col-span-6">
                  <h2 className="text-sm font-extrabold text-slate-900">
                    Kontribusi Fitur Model (Feature Importance)
                  </h2>
                  <div className="space-y-3">
                    {(mlMetrics.feature_importances as any[]).slice(0, 6).map((feat) => {
                      const pct = Number(feat.importance_pct) || 0;
                      const barW = Math.max(6, Math.min(100, Math.round(pct * 3)));
                      return (
                        <div
                          key={feat.feature_key}
                          className="grid grid-cols-[190px_minmax(0,1fr)_52px] items-center gap-3 text-xs"
                        >
                          <span className="truncate font-semibold text-slate-800" title={feat.feature_label}>
                            {feat.feature_label}
                          </span>
                          <div className="h-2.5 w-full overflow-hidden rounded bg-slate-100">
                            <div
                              className="h-full rounded bg-[#065F46]"
                              style={{ width: `${barW}%` }}
                            />
                          </div>
                          <span className="num text-right font-bold text-slate-900">{pct}%</span>
                        </div>
                      );
                    })}
                  </div>
                </div>
              </div>
            )}

            {activeDetailTab === "iot" && (
              <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
                <div className="lg:col-span-7">
                  <h2 className="mb-3 text-sm font-extrabold text-slate-900">
                    Kurva Linieritas 25 Sampel Timbangan IoT (1.0 - 50.0 kg)
                  </h2>
                  {iotMetrics ? (
                    <div className="h-64 w-full" role="img" aria-label="Kurva kalibrasi IoT">
                      <ResponsiveContainer width="100%" height="100%">
                        <LineChart data={iotMetrics.samples as any[]}>
                          <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                          <XAxis dataKey="seq" tick={{ fill: "#475569", fontSize: 11 }} />
                          <YAxis tick={{ fill: "#475569", fontSize: 11 }} unit=" kg" />
                          <Tooltip />
                          <Legend wrapperStyle={{ fontSize: "12px" }} />
                          <Line
                            type="monotone"
                            dataKey="reference_weight_kg"
                            name="Referensi (kg)"
                            stroke="#0F172A"
                            strokeWidth={2}
                            dot={false}
                          />
                          <Line
                            type="monotone"
                            dataKey="measured_weight_kg"
                            name="Terukur Sensor (kg)"
                            stroke="#065F46"
                            strokeWidth={2.5}
                            dot={{ r: 2.5 }}
                          />
                        </LineChart>
                      </ResponsiveContainer>
                    </div>
                  ) : (
                    <p className="text-xs text-slate-600">Jalankan Uji 3 terlebih dahulu.</p>
                  )}
                </div>

                <div className="space-y-4 lg:col-span-5">
                  <h2 className="text-sm font-extrabold text-slate-900">
                    Distribusi Latensi Konkurensi (100 Request)
                  </h2>
                  {loadMetrics ? (
                    <div className="space-y-3">
                      {[
                        { label: "Rata-rata", ms: loadMetrics.mean_latency_ms },
                        { label: "Persentil p50", ms: loadMetrics.latency_p50_ms },
                        { label: "Persentil p95", ms: loadMetrics.latency_p95_ms },
                        { label: "Persentil p99", ms: loadMetrics.latency_p99_ms },
                      ].map((item) => {
                        const maxLat = Math.max(1, Number(loadMetrics.latency_p99_ms) || 1);
                        const wPct = Math.max(8, Math.round((Number(item.ms) / maxLat) * 100));
                        return (
                          <div
                            key={item.label}
                            className="grid grid-cols-[110px_minmax(0,1fr)_76px] items-center gap-3 text-xs"
                          >
                            <span className="font-semibold text-slate-700">{item.label}</span>
                            <div className="h-2.5 w-full overflow-hidden rounded bg-slate-100">
                              <div
                                className="h-full rounded bg-[#065F46]"
                                style={{ width: `${wPct}%` }}
                              />
                            </div>
                            <span className="num text-right font-bold text-slate-900">
                              {item.ms} ms
                            </span>
                          </div>
                        );
                      })}
                      <p className="pt-2 text-xs font-semibold text-[#065F46]">
                        Throughput aktual: {loadMetrics.throughput_req_per_sec} req/s (Sukses{" "}
                        {loadMetrics.success_rate_pct}%)
                      </p>
                    </div>
                  ) : (
                    <p className="text-xs text-slate-600">Jalankan Uji 4 terlebih dahulu.</p>
                  )}
                </div>
              </div>
            )}

            {activeDetailTab === "math" && mathMetrics && (
              <div className="overflow-x-auto">
                <table className="min-w-full divide-y divide-[#DCE4EE] text-left text-xs">
                  <thead>
                    <tr className="text-[11px] font-bold text-slate-600">
                      <th className="py-2.5 pr-4">Skenario</th>
                      <th className="py-2.5 pr-4">Material</th>
                      <th className="py-2.5 pr-4 text-right">Berat</th>
                      <th className="py-2.5 pr-4 text-right">Ref. CO2e</th>
                      <th className="py-2.5 pr-4 text-right">Runtime CO2e</th>
                      <th className="py-2.5 pr-4 text-right">Eror (%)</th>
                      <th className="py-2.5 text-right">Massa</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#DCE4EE]">
                    {(mathMetrics.scenarios as any[]).map((s) => (
                      <tr key={s.scenario_code}>
                        <td className="whitespace-nowrap py-2.5 pr-4 font-mono font-bold text-slate-900">
                          {s.scenario_code}
                        </td>
                        <td className="whitespace-nowrap py-2.5 pr-4 text-slate-700">
                          {s.material_type.replaceAll("_", " ")}
                        </td>
                        <td className="num whitespace-nowrap py-2.5 pr-4 text-right">
                          {s.weight_kg} kg
                        </td>
                        <td className="num whitespace-nowrap py-2.5 pr-4 text-right">
                          {s.reference_co2e_kg} kg
                        </td>
                        <td className="num whitespace-nowrap py-2.5 pr-4 text-right font-bold text-[#065F46]">
                          {s.computed_co2e_kg} kg
                        </td>
                        <td className="num whitespace-nowrap py-2.5 pr-4 text-right">
                          {s.relative_error_pct.toFixed(4)}%
                        </td>
                        <td className="whitespace-nowrap py-2.5 text-right font-bold text-[#065F46]">
                          {s.mass_conservation_verified ? "VALID" : "FAIL"}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </section>
      )}
    </div>
  );
}
