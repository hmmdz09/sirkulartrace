"use client";

import React, { Suspense, useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Download, QrCode, ShieldCheck, X } from "lucide-react";
import {
  API_BASE_URL,
  DigitalProductPassport,
  Organization,
  WasteBatch,
  apiRequest,
} from "@/lib/api";
import { useRole } from "@/components/RoleContext";
import { WorkflowBridgeBar } from "@/components/ThreePovStrip";
import { EmptyState, ErrorState, LoadingState } from "@/components/StateViews";
import { formatDateTimeId, formatKg, formatNumber, formatPct } from "@/lib/format";

function DppWorkbench() {
  const searchParams = useSearchParams();
  const initialBatchParam = Number(searchParams.get("batch_id") || 0);
  const { role, selectedOrgId, dataVersion } = useRole();

  const [processors, setProcessors] = useState<Organization[]>([]);
  const [eligibleBatches, setEligibleBatches] = useState<WasteBatch[]>([]);
  const [dpps, setDpps] = useState<DigitalProductPassport[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [processorId, setProcessorId] = useState<number>(0);
  const [productName, setProductName] = useState("Panel Polimer Daur Ulang 120x240cm");
  const [productSku, setProductSku] = useState("PNL-GRS-2026-09");
  const [totalProductWeight, setTotalProductWeight] = useState("500");
  const [allocations, setAllocations] = useState<Record<number, string>>({});
  const [issuing, setIssuing] = useState(false);
  const [formMsg, setFormMsg] = useState<{
    type: "ok" | "err";
    text: string;
    issuedHash?: string;
  } | null>(null);

  const [activeQrDpp, setActiveQrDpp] = useState<DigitalProductPassport | null>(null);

  const fetchDppWorkspace = useCallback(
    async (silent: boolean) => {
      if (!silent) {
        setLoading(true);
      }
      setError(null);
      try {
        const [procs, batches, dppList] = await Promise.all([
          apiRequest<Organization[]>("/api/organizations?org_type=recycler_processor"),
          apiRequest<WasteBatch[]>("/api/batches?dpp_eligible_only=true"),
          apiRequest<DigitalProductPassport[]>("/api/dpp"),
        ]);
        setProcessors(procs);
        if (procs.length > 0) {
          const preferred =
            role === "recycler_processor" && selectedOrgId
              ? procs.find((p) => p.id === selectedOrgId)?.id ?? procs[0].id
              : procs[0].id;
          setProcessorId((prev) => (prev === 0 ? preferred : prev));
        }
        const ready = batches.filter((b) => b.available_weight_kg > 0.01);
        setEligibleBatches(ready);

        // Pre-fill allocation when navigated from Matching or Dashboard with ?batch_id=
        if (initialBatchParam > 0) {
          const target = ready.find((b) => b.id === initialBatchParam);
          if (target) {
            const suggestedKg = Math.min(target.available_weight_kg, 500);
            setAllocations((prev) =>
              Object.keys(prev).length === 0
                ? { [target.id]: String(suggestedKg) }
                : prev
            );
            setTotalProductWeight(String(Math.ceil(suggestedKg)));
          }
        }
        setDpps(dppList);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Gagal memuat DPP.");
      } finally {
        if (!silent) {
          setLoading(false);
        }
      }
    },
    [initialBatchParam, role, selectedOrgId]
  );

  const loadDppWorkspace = useCallback(() => fetchDppWorkspace(false), [fetchDppWorkspace]);

  useEffect(() => {
    void fetchDppWorkspace(false);
  }, [fetchDppWorkspace]);

  useEffect(() => {
    if (dataVersion > 0) {
      void fetchDppWorkspace(true);
    }
  }, [dataVersion, fetchDppWorkspace]);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        setActiveQrDpp(null);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, []);

  const selectedEntries = Object.entries(allocations)
    .map(([bId, val]) => ({ batchId: Number(bId), kg: Number(val) }))
    .filter((item) => Number.isFinite(item.kg) && item.kg > 0);

  const sumAllocatedKg = selectedEntries.reduce((acc, cur) => acc + cur.kg, 0);
  const parsedProductWeight = Number(totalProductWeight) || 0;
  const previewRecycledPct =
    parsedProductWeight > 0 ? Math.min(100, (sumAllocatedKg / parsedProductWeight) * 100) : 0;

  const handleIssueDpp = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormMsg(null);

    if (selectedEntries.length === 0) {
      setFormMsg({ type: "err", text: "Isi alokasi berat (> 0 kg) minimal pada 1 batch." });
      return;
    }

    if (parsedProductWeight <= 0) {
      setFormMsg({ type: "err", text: "Berat total produk wajib > 0 kg." });
      return;
    }

    if (sumAllocatedKg > parsedProductWeight + 1e-6) {
      setFormMsg({
        type: "err",
        text: `Alokasi (${formatKg(sumAllocatedKg)}) melebihi berat produk (${formatKg(parsedProductWeight)}).`,
      });
      return;
    }

    for (const entry of selectedEntries) {
      const b = eligibleBatches.find((x) => x.id === entry.batchId);
      if (b && entry.kg > b.available_weight_kg + 1e-6) {
        setFormMsg({
          type: "err",
          text: `${b.batch_code}: alokasi (${formatKg(entry.kg)}) > stok bersih (${formatKg(b.available_weight_kg)}).`,
        });
        return;
      }
    }

    setIssuing(true);
    try {
      const issued = await apiRequest<DigitalProductPassport>("/api/dpp", {
        method: "POST",
        body: JSON.stringify({
          product_name: productName.trim(),
          product_sku: productSku.trim(),
          processor_id: processorId,
          total_product_weight_kg: parsedProductWeight,
          allocations: selectedEntries.map((x) => ({
            batch_id: x.batchId,
            allocated_weight_kg: x.kg,
          })),
          is_simulation_data: false,
        }),
      });
      setFormMsg({
        type: "ok",
        text: `${issued.dpp_code} terbit · Hash ${issued.verification_hash.slice(0, 16)}...`,
        issuedHash: issued.verification_hash,
      });
      setAllocations({});
      await fetchDppWorkspace(true);
    } catch (err) {
      setFormMsg({
        type: "err",
        text: err instanceof Error ? err.message : "Gagal menerbitkan DPP.",
      });
    } finally {
      setIssuing(false);
    }
  };

  if (loading) {
    return <LoadingState message="Memuat Digital Product Passport..." />;
  }

  if (error) {
    return (
      <ErrorState
        title="Gagal memuat Digital Product Passport"
        detail={error}
        onRetry={loadDppWorkspace}
      />
    );
  }

  const originForQr =
    typeof window !== "undefined" ? window.location.origin : "http://localhost:3000";

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2 px-0.5">
        <div>
          <h1 className="text-xl font-extrabold tracking-tight text-slate-900 sm:text-2xl">
            Digital Product Passport (DPP)
          </h1>
          <p className="mt-0.5 text-xs font-medium text-slate-600">
            Alokasi batch terkunci (POV 1 ke POV 2) menjadi paspor produk SHA-256 yang diaudit POV 3
          </p>
        </div>
      </div>

      <WorkflowBridgeBar
        currentStep="Tahap 2 -> Tahap 3 (POV 2 Pengolah -> POV 3 Auditor & Pembeli)"
        description="Hukum kekekalan massa memastikan total alokasi tidak melebihi stok bersih batch sumber."
        prevHref="/matching"
        prevLabel="Kembali ke Kontrak AI"
        nextHref="/compliance"
        nextLabel="Cek Audit Neraca (POV 3)"
      />

      {/* DPP Issuance Form */}
      <section className="card-surface p-4 sm:p-5">
        <form onSubmit={handleIssueDpp} className="space-y-4">
          <div className="grid grid-cols-1 gap-3 md:grid-cols-2 lg:grid-cols-4">
            <div>
              <label htmlFor="dpp-processor" className="block text-xs font-semibold text-slate-700">
                Mitra Pengolah
              </label>
              <select
                id="dpp-processor"
                value={processorId}
                onChange={(e) => setProcessorId(Number(e.target.value))}
                className="mt-1 min-h-[44px] w-full rounded-lg border border-[#7B8CA3] bg-white px-3 py-2 text-xs font-semibold text-slate-900"
              >
                {processors.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.name.replace(" (Simulasi Lab)", "")}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label htmlFor="dpp-product-name" className="block text-xs font-semibold text-slate-700">
                Nama Produk
              </label>
              <input
                id="dpp-product-name"
                type="text"
                required
                value={productName}
                onChange={(e) => setProductName(e.target.value)}
                className="mt-1 min-h-[44px] w-full rounded-lg border border-[#7B8CA3] bg-white px-3 py-2 text-xs font-medium text-slate-900"
              />
            </div>

            <div>
              <label htmlFor="dpp-sku" className="block text-xs font-semibold text-slate-700">
                Kode SKU
              </label>
              <input
                id="dpp-sku"
                type="text"
                required
                value={productSku}
                onChange={(e) => setProductSku(e.target.value)}
                className="mt-1 min-h-[44px] w-full rounded-lg border border-[#7B8CA3] bg-white px-3 py-2 font-mono text-xs text-slate-900"
              />
            </div>

            <div>
              <label htmlFor="dpp-total-weight" className="block text-xs font-semibold text-slate-700">
                Berat Produk (kg)
              </label>
              <input
                id="dpp-total-weight"
                type="number"
                step="0.1"
                min="0.5"
                required
                value={totalProductWeight}
                onChange={(e) => setTotalProductWeight(e.target.value)}
                className="num mt-1 min-h-[44px] w-full rounded-lg border border-[#7B8CA3] bg-white px-3 py-2 text-xs font-semibold text-slate-900"
              />
            </div>
          </div>

          {eligibleBatches.length === 0 ? (
            <EmptyState
              title="Tidak ada batch siap alokasi"
              description="Kunci kontrak simbiosis pada batch non-B3 terlebih dahulu."
              actionLabel="Buka Pencocokan AI"
              actionHref="/matching"
            />
          ) : (
            <div className="overflow-x-auto rounded-lg border border-[#DCE4EE]">
              <table className="min-w-full divide-y divide-[#DCE4EE] text-left text-xs">
                <thead className="bg-[#F8FAFC] text-[11px] font-bold text-slate-600">
                  <tr>
                    <th className="px-3 py-2.5">Batch</th>
                    <th className="px-3 py-2.5">Pabrik Sumber (POV 1)</th>
                    <th className="px-3 py-2.5">Material</th>
                    <th className="px-3 py-2.5 text-right">Stok Bersih</th>
                    <th className="px-3 py-2.5 text-right">Alokasi (kg)</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#DCE4EE] bg-white">
                  {eligibleBatches.map((b) => {
                    const val = allocations[b.id] ?? "";
                    const numVal = Number(val) || 0;
                    const isOver = numVal > b.available_weight_kg + 1e-6;
                    return (
                      <tr
                        key={b.id}
                        className={b.id === initialBatchParam ? "bg-[#ECFDF5]/60" : ""}
                      >
                        <td className="px-3 py-2 font-mono font-bold text-slate-900">
                          {b.batch_code}
                        </td>
                        <td className="px-3 py-2 text-slate-800">
                          {b.generator_name.replace(" (Simulasi Lab)", "")}
                        </td>
                        <td className="px-3 py-2 font-semibold text-slate-900">
                          {b.material_type.replaceAll("_", " ")}
                        </td>
                        <td className="num px-3 py-2 text-right font-bold text-[#065F46]">
                          {formatKg(b.available_weight_kg, 1)}
                        </td>
                        <td className="px-3 py-1.5 text-right">
                          <label htmlFor={`alloc-batch-${b.id}`} className="sr-only">
                            Alokasi kg {b.batch_code}
                          </label>
                          <input
                            id={`alloc-batch-${b.id}`}
                            type="number"
                            step="0.1"
                            min="0"
                            max={b.available_weight_kg}
                            placeholder="0"
                            value={val}
                            onChange={(e) =>
                              setAllocations((prev) => ({
                                ...prev,
                                [b.id]: e.target.value,
                              }))
                            }
                            className={`num min-h-[44px] w-28 rounded-lg border px-2.5 py-2 text-right text-xs font-semibold ${isOver
                                ? "border-[#B91C1C] bg-[#FEF2F2] text-[#991B1B]"
                                : "border-[#7B8CA3] bg-white text-slate-900"
                              }`}
                          />
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}

          <div className="flex flex-col justify-between gap-3 rounded-lg border border-[#DCE4EE] bg-[#F8FAFC] px-4 py-3 sm:flex-row sm:items-center">
            <div className="num text-xs font-semibold text-slate-800">
              Terpilih:{" "}
              <span className="font-extrabold text-[#065F46]">{formatKg(sumAllocatedKg, 1)}</span> /{" "}
              {formatKg(parsedProductWeight, 1)} ({formatPct(previewRecycledPct, 1)} daur ulang ·{" "}
              {selectedEntries.length} batch)
            </div>

            <button
              type="submit"
              disabled={issuing || eligibleBatches.length === 0}
              className="inline-flex min-h-[44px] items-center justify-center gap-2 rounded-lg bg-[#065F46] px-5 py-2 text-xs font-bold text-white hover:bg-[#064E3B] disabled:opacity-60"
            >
              <ShieldCheck className="h-4 w-4" aria-hidden="true" />
              {issuing ? "Menerbitkan..." : "Terbitkan Digital Product Passport"}
            </button>
          </div>

          {formMsg && (
            <div
              role="status"
              className={`flex flex-wrap items-center justify-between gap-2 rounded-lg border px-4 py-2.5 text-xs font-bold ${formMsg.type === "err"
                  ? "border-[#B91C1C] bg-[#FEF2F2] text-[#991B1B]"
                  : "border-[#065F46] bg-[#ECFDF5] text-[#065F46]"
                }`}
            >
              <span>{formMsg.text}</span>
              {formMsg.issuedHash && (
                <div className="flex flex-wrap gap-2">
                  <Link
                    href={`/verify/${formMsg.issuedHash}`}
                    className="rounded-lg bg-[#065F46] px-3 py-1.5 text-xs font-bold text-white hover:bg-[#064E3B]"
                  >
                    Buka Verifikasi QR
                  </Link>
                  <Link
                    href="/compliance"
                    className="rounded-lg border border-[#065F46] bg-white px-3 py-1.5 text-xs font-bold text-[#065F46] hover:bg-emerald-50"
                  >
                    Lihat Audit POV 3
                  </Link>
                </div>
              )}
            </div>
          )}
        </form>
      </section>

      {/* Issued DPP Cards */}
      <section className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        {dpps.map((d) => (
          <article key={d.id} className="card-surface flex flex-col justify-between p-4 sm:p-5">
            <div>
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <span className="rounded bg-[#065F46] px-2 py-0.5 font-mono text-xs font-bold text-white">
                    {d.dpp_code}
                  </span>
                  <span className="font-mono text-xs text-slate-600">{d.product_sku}</span>
                </div>
                {d.is_simulation_data && (
                  <span className="rounded border border-[#D97706] bg-[#FEF3C7] px-2 py-0.5 text-[11px] font-bold text-[#92400E]">
                    Simulasi Lab
                  </span>
                )}
              </div>

              <h2 className="mt-2.5 text-base font-extrabold text-slate-900">{d.product_name}</h2>
              <p className="text-xs text-slate-600">
                {d.processor_name.replace(" (Simulasi Lab)", "")} · {formatDateTimeId(d.created_at)}
              </p>

              <div className="mt-3 grid grid-cols-3 divide-x divide-[#DCE4EE] rounded-lg border border-[#DCE4EE] bg-[#F8FAFC]">
                <div className="p-2.5">
                  <span className="text-[11px] text-slate-600">Daur Ulang</span>
                  <p className="num text-sm font-extrabold text-[#065F46]">
                    {formatPct(d.recycled_content_pct, 1)}
                  </p>
                </div>
                <div className="p-2.5">
                  <span className="text-[11px] text-slate-600">Massa Limbah</span>
                  <p className="num text-sm font-extrabold text-slate-900">
                    {formatKg(d.total_recycled_allocated_kg, 0)}
                  </p>
                </div>
                <div className="p-2.5">
                  <span className="text-[11px] text-slate-600">CO2e Dicegah</span>
                  <p className="num text-sm font-extrabold text-[#065F46]">
                    {formatNumber(d.total_co2e_avoided_kg, 1)} kg
                  </p>
                </div>
              </div>

              <div className="mt-3 space-y-1">
                {d.batch_traces.map((tr) => (
                  <div
                    key={tr.batch_id}
                    className="flex items-center justify-between text-[11.5px] text-slate-700"
                  >
                    <span className="font-mono font-semibold">
                      {tr.batch_code} · {tr.generator_name.replace(" (Simulasi Lab)", "")}
                    </span>
                    <span className="num font-bold">{formatKg(tr.allocated_weight_kg, 0)}</span>
                  </div>
                ))}
              </div>

              <code className="mt-3 block truncate rounded border border-[#DCE4EE] bg-[#F8FAFC] px-2.5 py-1.5 font-mono text-[11px] text-slate-700">
                SHA-256: {d.verification_hash}
              </code>
            </div>

            <div className="mt-4 flex items-center gap-2 border-t border-[#DCE4EE] pt-3">
              <button
                type="button"
                onClick={() => setActiveQrDpp(d)}
                className="inline-flex min-h-[44px] items-center gap-1.5 rounded-lg border border-[#7B8CA3] bg-white px-3.5 py-2 text-xs font-bold text-slate-900 hover:bg-slate-50"
              >
                <QrCode className="h-4 w-4" aria-hidden="true" />
                QR Publik
              </button>
              <Link
                href={`/verify/${d.verification_hash}`}
                className="inline-flex min-h-[44px] flex-1 items-center justify-center rounded-lg bg-[#065F46] px-3.5 py-2 text-xs font-bold text-white hover:bg-[#064E3B]"
              >
                Buka Verifikasi Publik
              </Link>
            </div>
          </article>
        ))}
      </section>

      {activeQrDpp && (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="judul-modal-qr-dpp"
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4"
        >
          <div className="card-surface w-full max-w-sm p-6 shadow-xl">
            <div className="flex items-start justify-between gap-3">
              <div>
                <h2 id="judul-modal-qr-dpp" className="text-base font-extrabold text-slate-900">
                  QR {activeQrDpp.dpp_code}
                </h2>
                <p className="text-xs text-slate-600">{activeQrDpp.product_name}</p>
              </div>
              <button
                type="button"
                aria-label="Tutup dialog QR DPP"
                onClick={() => setActiveQrDpp(null)}
                className="inline-flex min-h-[44px] min-w-[44px] items-center justify-center rounded-lg border border-[#7B8CA3] text-slate-800 hover:bg-slate-100"
              >
                <X className="h-4 w-4" aria-hidden="true" />
              </button>
            </div>

            <div className="mt-4 flex flex-col items-center rounded-lg border border-[#DCE4EE] bg-[#F8FAFC] p-4">
              <img
                src={`${API_BASE_URL}/api/dpp/${activeQrDpp.id}/qr?format=png&base_url=${encodeURIComponent(originForQr)}`}
                alt={`Kode QR ${activeQrDpp.dpp_code}`}
                width={210}
                height={210}
                className="rounded border border-[#DCE4EE] bg-white p-2"
              />
              <p className="mt-2 break-all text-center font-mono text-[10.5px] text-slate-600">
                {originForQr}/verify/{activeQrDpp.verification_hash}
              </p>
            </div>

            <div className="mt-4 space-y-2.5">
              <Link
                href={`/verify/${activeQrDpp.verification_hash}`}
                onClick={() => setActiveQrDpp(null)}
                className="inline-flex min-h-[44px] w-full items-center justify-center gap-1.5 rounded-lg bg-[#065F46] px-3 py-2 text-xs font-bold text-white hover:bg-[#064E3B]"
              >
                Buka Sertifikat &amp; TTD Digital
              </Link>
              <div className="grid grid-cols-2 gap-2.5">
                <a
                  href={`${API_BASE_URL}/api/dpp/${activeQrDpp.id}/qr?format=png&base_url=${encodeURIComponent(originForQr)}`}
                  download={`${activeQrDpp.dpp_code}_Verify_QR.png`}
                  className="inline-flex min-h-[44px] items-center justify-center gap-1.5 rounded-lg border border-[#7B8CA3] bg-white px-3 py-2 text-xs font-bold text-slate-900 hover:bg-slate-50"
                >
                  <Download className="h-4 w-4" aria-hidden="true" />
                  QR PNG
                </a>
                <a
                  href={`${API_BASE_URL}/api/dpp/${activeQrDpp.id}/qr?format=svg&base_url=${encodeURIComponent(originForQr)}`}
                  download={`${activeQrDpp.dpp_code}_Verify_QR.svg`}
                  className="inline-flex min-h-[44px] items-center justify-center gap-1.5 rounded-lg border border-[#7B8CA3] bg-white px-3 py-2 text-xs font-bold text-slate-900 hover:bg-slate-50"
                >
                  <Download className="h-4 w-4" aria-hidden="true" />
                  QR SVG
                </a>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default function DigitalProductPassportPage() {
  return (
    <Suspense fallback={<LoadingState message="Memuat Digital Product Passport..." />}>
      <DppWorkbench />
    </Suspense>
  );
}
