"use client";

import React, { Suspense, useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { GitCompareArrows, Lock, MapPin, ShieldAlert } from "lucide-react";
import { SymbiosisMatch, WasteBatch, apiRequest } from "@/lib/api";
import { useRole } from "@/components/RoleContext";
import { WorkflowBridgeBar } from "@/components/ThreePovStrip";
import { EmptyState, ErrorState, LoadingState } from "@/components/StateViews";
import {
  formatIdr,
  formatKg,
  formatMaterialLabel,
  formatNumber,
  formatPct,
  formatSuitabilityLabel,
} from "@/lib/format";

function MatchingWorkbench() {
  const searchParams = useSearchParams();
  const initialBatchParam = Number(searchParams.get("batch_id") || 0);
  const { dataVersion } = useRole();

  const [batches, setBatches] = useState<WasteBatch[]>([]);
  const [selectedBatchId, setSelectedBatchId] = useState<number>(initialBatchParam);
  const [matches, setMatches] = useState<SymbiosisMatch[]>([]);
  const [loadingBatches, setLoadingBatches] = useState(true);
  const [runningAi, setRunningAi] = useState(false);
  const [lockingMatchId, setLockingMatchId] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<{
    text: string;
    lockedBatchId?: number;
  } | null>(null);

  const fetchBatches = useCallback(
    async (silent: boolean) => {
      if (!silent) {
        setLoadingBatches(true);
      }
      setError(null);
      try {
        const allBatches = await apiRequest<WasteBatch[]>("/api/batches");
        setBatches(allBatches);
        const nonB3 = allBatches.filter((b) => !b.is_b3_flagged);
        if (nonB3.length > 0) {
          const targetExists = nonB3.some((b) => b.id === initialBatchParam);
          const chosenId = targetExists ? initialBatchParam : nonB3[0].id;
          setSelectedBatchId((prev) =>
            prev && nonB3.some((b) => b.id === prev) ? prev : chosenId
          );
        }
      } catch (err) {
        setError(err instanceof Error ? err.message : "Gagal memuat batch.");
      } finally {
        if (!silent) {
          setLoadingBatches(false);
        }
      }
    },
    [initialBatchParam]
  );

  const loadBatches = useCallback(() => fetchBatches(false), [fetchBatches]);

  const loadExistingMatches = useCallback(async (batchId: number) => {
    if (!batchId) return;
    try {
      const existing = await apiRequest<SymbiosisMatch[]>(`/api/matching/batch/${batchId}`);
      setMatches(existing);
    } catch {
      setMatches([]);
    }
  }, []);

  useEffect(() => {
    void fetchBatches(false);
  }, [fetchBatches]);

  useEffect(() => {
    if (selectedBatchId > 0) {
      void loadExistingMatches(selectedBatchId);
    }
  }, [selectedBatchId, loadExistingMatches]);

  useEffect(() => {
    if (dataVersion > 0) {
      void fetchBatches(true);
      if (selectedBatchId > 0) {
        void loadExistingMatches(selectedBatchId);
      }
    }
  }, [dataVersion, fetchBatches, loadExistingMatches, selectedBatchId]);

  const handleRunRecommendation = async () => {
    if (!selectedBatchId) return;
    setRunningAi(true);
    setFeedback(null);
    setError(null);
    try {
      const evaluated = await apiRequest<SymbiosisMatch[]>(
        `/api/matching/recommend/${selectedBatchId}`,
        { method: "POST" }
      );
      setMatches(evaluated);
      setFeedback({ text: `${evaluated.length} jalur pengolah dievaluasi oleh RandomForest & Haversine.` });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal menjalankan evaluasi AI.");
    } finally {
      setRunningAi(false);
    }
  };

  const handleLockContract = async (matchId: number) => {
    setLockingMatchId(matchId);
    setFeedback(null);
    try {
      const locked = await apiRequest<SymbiosisMatch>("/api/matching/lock", {
        method: "POST",
        body: JSON.stringify({
          match_id: matchId,
          advance_to_status: "Dicocokkan",
        }),
      });
      setFeedback({
        text: `Kontrak terkunci: ${locked.batch_code} siap diolah oleh ${locked.processor_name}.`,
        lockedBatchId: locked.batch_id,
      });
      await fetchBatches(true);
      await loadExistingMatches(selectedBatchId);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal mengunci kontrak.");
    } finally {
      setLockingMatchId(null);
    }
  };

  if (loadingBatches) {
    return <LoadingState message="Memuat Pencocokan AI & Mitra Pengolah..." />;
  }

  const eligibleBatches = batches.filter((b) => !b.is_b3_flagged);
  const blockedB3Count = batches.length - eligibleBatches.length;
  const activeBatch = eligibleBatches.find((b) => b.id === selectedBatchId) || null;

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2 px-0.5">
        <div>
          <h1 className="text-xl font-extrabold tracking-tight text-slate-900 sm:text-2xl">
            Pencocokan AI & Kontrak Mitra Pengolah
          </h1>
          <p className="mt-0.5 text-xs font-medium text-slate-600">
            Menjodohkan batch POV 1 ke mitra POV 2 berdasar kelayakan RandomForest, jarak Haversine & margin bersih
          </p>
        </div>

        {blockedB3Count > 0 && (
          <span className="inline-flex items-center gap-1 rounded border border-[#D97706] bg-[#FEF3C7] px-2.5 py-1 text-[11px] font-bold text-[#92400E]">
            <ShieldAlert className="h-3.5 w-3.5" aria-hidden="true" />
            {blockedB3Count} batch B3 disaring
          </span>
        )}
      </div>

      <WorkflowBridgeBar
        currentStep="Penghubung POV 1 -> POV 2"
        description="Mengunci kontrak memindahkan tanggung jawab batch dari Pabrik Penghasil ke Mitra Pengolah agar siap diterbitkan DPP."
        prevHref="/batches"
        prevLabel="Kembali ke Batch (POV 1)"
        nextHref={activeBatch ? `/dpp?batch_id=${activeBatch.id}` : "/dpp"}
        nextLabel="Lanjut Terbitkan DPP (POV 2)"
      />

      {error && (
        <ErrorState
          title="Kendala Pencocokan AI"
          detail={error}
          onRetry={loadBatches}
        />
      )}

      {/* Compact Batch Selection */}
      <section className="card-surface p-4 sm:p-5">
        <div className="grid grid-cols-1 items-end gap-3 lg:grid-cols-12">
          <div className="lg:col-span-8">
            <label htmlFor="pilih-batch-simbiosis" className="block text-xs font-semibold text-slate-700">
              Pilih Batch Non-B3 (dari POV 1)
            </label>
            <select
              id="pilih-batch-simbiosis"
              value={selectedBatchId}
              onChange={(e) => {
                setSelectedBatchId(Number(e.target.value));
                setFeedback(null);
              }}
              className="mt-1 min-h-[44px] w-full rounded-lg border border-[#7B8CA3] bg-white px-3 py-2 text-xs font-semibold text-slate-900"
            >
              {eligibleBatches.map((b) => (
                <option key={b.id} value={b.id}>
                  {b.batch_code} · {b.material_type} ({formatKg(b.weight_kg, 0)}) · Kontam{" "}
                  {formatPct(b.contamination_pct)} · {b.generator_name.replace(" (Simulasi Lab)", "")}
                </option>
              ))}
            </select>
          </div>

          <div className="lg:col-span-4">
            <button
              type="button"
              disabled={!activeBatch || runningAi}
              onClick={handleRunRecommendation}
              className="inline-flex min-h-[44px] w-full items-center justify-center gap-2 rounded-lg bg-[#065F46] px-4 py-2 text-xs font-bold text-white hover:bg-[#064E3B] disabled:opacity-60"
            >
              <GitCompareArrows className="h-4 w-4" aria-hidden="true" />
              {runningAi ? "Mengevaluasi..." : "Hitung Rekomendasi AI"}
            </button>
          </div>
        </div>

        {activeBatch && (
          <div className="mt-3 grid grid-cols-2 divide-y sm:divide-y-0 sm:divide-x divide-[#DCE4EE] rounded-lg border border-[#DCE4EE] bg-[#F8FAFC] sm:grid-cols-4">
            <div className="px-3 py-2 text-xs">
              <span className="text-[11px] text-slate-600">Material</span>
              <p className="font-bold text-slate-900">
                {formatMaterialLabel(activeBatch.material_type).split(" (")[0]}
              </p>
            </div>
            <div className="px-3 py-2 text-xs">
              <span className="text-[11px] text-slate-600">Input / Tersedia</span>
              <p className="num font-bold text-slate-900">
                {formatKg(activeBatch.weight_kg, 0)} / {formatKg(activeBatch.available_weight_kg, 0)}
              </p>
            </div>
            <div className="px-3 py-2 text-xs">
              <span className="text-[11px] text-slate-600">Kontam · Air</span>
              <p className="num font-bold text-slate-900">
                {formatPct(activeBatch.contamination_pct)} · {formatPct(activeBatch.moisture_pct)}
              </p>
            </div>
            <div className="px-3 py-2 text-xs">
              <span className="text-[11px] text-slate-600">Status</span>
              <p className="font-bold text-[#065F46]">
                {activeBatch.status.replaceAll("_", " ")}
              </p>
            </div>
          </div>
        )}

        {feedback && (
          <div
            role="status"
            className="mt-3 flex flex-wrap items-center justify-between gap-2 rounded-lg border border-[#065F46] bg-[#ECFDF5] px-3.5 py-2.5 text-xs font-bold text-[#065F46]"
          >
            <span>{feedback.text}</span>
            {feedback.lockedBatchId && (
              <Link
                href={`/dpp?batch_id=${feedback.lockedBatchId}`}
                className="rounded-lg bg-[#065F46] px-3 py-1.5 text-xs font-bold text-white hover:bg-[#064E3B]"
              >
                Lanjut Terbitkan DPP (POV 2)
              </Link>
            )}
          </div>
        )}
      </section>

      {/* Ranked Match Results */}
      {matches.length === 0 ? (
        <EmptyState
          title="Belum ada evaluasi AI untuk batch ini"
          description="Klik Hitung Rekomendasi AI untuk mengevaluasi kecocokan ke seluruh mitra pengolah."
          actionLabel="Hitung Rekomendasi AI"
          onAction={handleRunRecommendation}
        />
      ) : (
        <div className="space-y-3">
          {matches.map((m, idx) => {
            const econ = m.explanation.economics_breakdown;
            const isRejected = m.suitability_class === "Tidak_Sesuai_Risiko_Kontaminasi";
            const isPreSort = m.suitability_class === "Perlu_PreSorting_Cuci";

            return (
              <article
                key={m.id}
                className={`card-surface p-4 sm:p-5 ${m.is_locked ? "border-[#065F46]" : isRejected ? "opacity-85" : ""
                  }`}
              >
                <div className="flex flex-col justify-between gap-3 border-b border-[#DCE4EE] pb-3 lg:flex-row lg:items-center">
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="rounded bg-slate-900 px-2 py-0.5 font-mono text-xs font-bold text-white">
                        #{idx + 1}
                      </span>
                      <span
                        className={`rounded px-2 py-0.5 text-[11px] font-bold ${isRejected
                          ? "border border-[#B91C1C] bg-[#FEF2F2] text-[#991B1B]"
                          : isPreSort
                            ? "border border-[#D97706] bg-[#FEF3C7] text-[#92400E]"
                            : "bg-[#ECFDF5] text-[#065F46]"
                          }`}
                      >
                        {formatSuitabilityLabel(m.suitability_class)}
                      </span>
                      <span className="num text-xs font-semibold text-slate-600">
                        Conf {formatPct(m.ml_confidence * 100, 1)}
                      </span>
                      {m.is_locked && (
                        <span className="rounded bg-[#065F46] px-2 py-0.5 text-[11px] font-bold text-white">
                          Terkunci
                        </span>
                      )}
                    </div>

                    <h2 className="mt-1.5 text-base font-extrabold text-slate-900">
                      {m.processor_name.replace(" (Simulasi Lab)", "")}
                    </h2>
                    <p className="mt-0.5 flex items-center gap-1.5 text-xs text-slate-600">
                      <MapPin className="h-3.5 w-3.5" aria-hidden="true" />
                      <span>
                        {m.processor_city} · {formatNumber(m.distance_km, 1)} km ·{" "}
                        {m.accepted_material_type.replaceAll("_", " ")}
                      </span>
                    </p>
                  </div>

                  <div className="flex flex-wrap items-center gap-4">
                    <div>
                      <span className="block text-[11px] font-semibold text-slate-600">Skor</span>
                      <span className="num text-xl font-extrabold text-[#065F46]">
                        {formatNumber(m.symbiosis_score, 1)}
                      </span>
                    </div>

                    <div>
                      <span className="block text-[11px] font-semibold text-slate-600">
                        Nilai Bersih
                      </span>
                      <span
                        className={`num text-base font-extrabold ${m.net_economic_value_idr >= 0 ? "text-slate-900" : "text-[#991B1B]"
                          }`}
                      >
                        {formatIdr(m.net_economic_value_idr)}
                      </span>
                    </div>

                    <button
                      type="button"
                      disabled={isRejected || m.is_locked || lockingMatchId === m.id}
                      onClick={() => handleLockContract(m.id)}
                      className="inline-flex min-h-[44px] items-center gap-1.5 rounded-lg bg-[#065F46] px-4 py-2 text-xs font-bold text-white hover:bg-[#064E3B] disabled:bg-slate-200 disabled:text-slate-700"
                    >
                      <Lock className="h-3.5 w-3.5" aria-hidden="true" />
                      {m.is_locked
                        ? "Terkunci"
                        : isRejected
                          ? "Ditolak"
                          : lockingMatchId === m.id
                            ? "Proses..."
                            : "Kunci Kontrak"}
                    </button>
                  </div>
                </div>

                <div className="mt-3 grid grid-cols-1 gap-3 lg:grid-cols-12">
                  <ul className="divide-y divide-[#DCE4EE] rounded-lg border border-[#DCE4EE] bg-[#F8FAFC] px-3 py-1 lg:col-span-7">
                    {m.explanation.feature_drivers.map((drv, dIdx) => (
                      <li key={dIdx} className="flex items-start justify-between gap-3 py-2 text-xs">
                        <div>
                          <span className="font-bold text-slate-900">{drv.factor}</span>
                          <p className="text-[11px] text-slate-600">{drv.detail}</p>
                        </div>
                        <span
                          className={`shrink-0 text-[11px] font-bold ${drv.impact === "Positif"
                            ? "text-[#065F46]"
                            : drv.impact === "Negatif"
                              ? "text-[#991B1B]"
                              : "text-[#92400E]"
                            }`}
                        >
                          {drv.impact}
                        </span>
                      </li>
                    ))}
                  </ul>

                  <div className="rounded-lg border border-[#DCE4EE] bg-[#F8FAFC] p-3 text-xs lg:col-span-5">
                    <dl className="num space-y-1.5 text-[11.5px]">
                      <div className="flex justify-between">
                        <dt className="text-slate-600">
                          Kotor ({formatKg(econ.clean_recoverable_mass_kg, 0)})
                        </dt>
                        <dd className="font-semibold text-slate-900">
                          {formatIdr(econ.gross_material_value_idr)}
                        </dd>
                      </div>
                      <div className="flex justify-between">
                        <dt className="text-slate-600">Ongkos Logistik</dt>
                        <dd className="text-[#991B1B]">
                          - {formatIdr(econ.estimated_logistics_cost_idr)}
                        </dd>
                      </div>
                      <div className="flex justify-between">
                        <dt className="text-slate-600">Biaya Pra-olah</dt>
                        <dd className="text-[#92400E]">
                          - {formatIdr(econ.presorting_washing_penalty_idr)}
                        </dd>
                      </div>
                      <div className="flex justify-between border-t border-[#DCE4EE] pt-1.5 font-bold">
                        <dt className="text-slate-900">CO2e Dicegah</dt>
                        <dd className="text-[#065F46]">
                          {formatNumber(m.co2e_avoided_kg, 1)} kg CO2e
                        </dd>
                      </div>
                    </dl>
                  </div>
                </div>
              </article>
            );
          })}
        </div>
      )}
    </div>
  );
}

export default function MatchingPage() {
  return (
    <Suspense fallback={<LoadingState message="Menyiapkan AI Symbiosis..." />}>
      <MatchingWorkbench />
    </Suspense>
  );
}
