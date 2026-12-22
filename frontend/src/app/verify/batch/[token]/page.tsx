"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import {
  Award,
  Building2,
  CheckCircle2,
  Download,
  Factory,
  PackageCheck,
  ShieldAlert,
} from "lucide-react";
import { API_BASE_URL, PublicBatchVerifyResponse, apiRequest } from "@/lib/api";
import {
  formatDateTimeId,
  formatKg,
  formatMaterialLabel,
  formatNumber,
  formatPct,
} from "@/lib/format";
import { DigitalCertificateSeal } from "@/components/DigitalCertificateSeal";
import {
  ErrorState,
  LoadingState,
  SimulationBadge,
} from "@/components/StateViews";

export default function PublicBatchCertificatePage() {
  const params = useParams<{ token: string }>();
  const token = params?.token || "";

  const [result, setResult] = useState<PublicBatchVerifyResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadBatchCertificate = useCallback(async () => {
    if (!token) return;
    setLoading(true);
    setError(null);
    try {
      const data = await apiRequest<PublicBatchVerifyResponse>(
        `/api/verify/batch/${encodeURIComponent(token)}`
      );
      setResult(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Sertifikat batch tidak ditemukan.");
    } finally {
      setLoading(false);
    }
  }, [token]);

  useEffect(() => {
    loadBatchCertificate();
  }, [loadBatchCertificate]);

  if (loading) {
    return <LoadingState message="Memverifikasi Sertifikat Batch & TTD Digital..." />;
  }

  if (error || !result) {
    return (
      <ErrorState
        title="Verifikasi Sertifikat Batch Gagal"
        detail={error || "Token QR batch tidak terdaftar atau tidak valid."}
        onRetry={loadBatchCertificate}
      />
    );
  }

  const { batch, digital_signature } = result;
  const originForQr =
    typeof window !== "undefined" ? window.location.origin : "http://localhost:3000";
  const verifyUrl = `${originForQr}/verify/batch/${batch.qr_token}`;
  const qrImageUrl = `${API_BASE_URL}/api/batches/${batch.id}/qr?format=png&base_url=${encodeURIComponent(originForQr)}`;
  const pdfCertUrl = `${API_BASE_URL}/api/verify/batch/${encodeURIComponent(batch.qr_token)}/certificate/pdf?base_url=${encodeURIComponent(originForQr)}`;

  return (
    <div className="space-y-4">
      <section
        className={`card-surface border-2 bg-white p-5 sm:p-6 ${
          batch.is_b3_flagged ? "border-[#D97706]" : "border-[#065F46]/40"
        }`}
      >
        <div className="flex flex-wrap items-center justify-between gap-2.5">
          <div className="flex flex-wrap items-center gap-2">
            {batch.is_b3_flagged ? (
              <span className="inline-flex items-center gap-1.5 rounded border border-[#D97706] bg-[#FEF3C7] px-2.5 py-1 text-xs font-bold text-[#92400E]">
                <ShieldAlert className="h-4 w-4" aria-hidden="true" />
                BLOKIR GUARDRAIL B3 · PP 22/2021
              </span>
            ) : (
              <span className="inline-flex items-center gap-1.5 rounded bg-[#065F46] px-2.5 py-1 text-xs font-bold text-white">
                <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
                TERVERIFIKASI NON-B3 · {result.hash_algorithm}
              </span>
            )}
            <span className="inline-flex items-center gap-1 rounded border border-[#065F46]/30 bg-[#ECFDF5] px-2.5 py-1 font-mono text-[11px] font-bold text-[#065F46]">
              <Award className="h-3.5 w-3.5" aria-hidden="true" />
              {digital_signature.certificate_no}
            </span>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {result.simulation_disclaimer && <SimulationBadge />}
            <a
              href={pdfCertUrl}
              download={`Sertifikat_${batch.batch_code}_SirkularTrace.pdf`}
              className="inline-flex min-h-[44px] items-center gap-1.5 rounded-lg bg-[#065F46] px-4 py-2 text-xs font-bold text-white hover:bg-[#064E3B]"
            >
              <Download className="h-4 w-4" aria-hidden="true" />
              Unduh Sertifikat (PDF)
            </a>
          </div>
        </div>

        <p className="mt-3 text-[11px] font-bold uppercase tracking-wider text-[#065F46]">
          {digital_signature.certificate_type}
        </p>
        <h1 className="mt-1 text-xl font-extrabold tracking-tight text-slate-900 sm:text-2xl">
          Batch {batch.batch_code} · {formatMaterialLabel(batch.material_type)}
        </h1>
        <p className="mt-1 font-mono text-xs text-slate-600">
          Token {batch.qr_token} · Sumber {batch.intake_source.replace(/_/g, " ")} · Tercatat{" "}
          {formatDateTimeId(batch.created_at)}
        </p>

        {batch.is_b3_flagged && batch.b3_block_reason && (
          <div className="mt-3 rounded-lg border border-[#D97706] bg-[#FEF3C7] px-3.5 py-2.5 text-xs font-semibold text-[#92400E]">
            {batch.b3_block_reason}
          </div>
        )}
      </section>

      <section className="card-surface grid grid-cols-2 divide-x divide-y divide-[#DCE4EE] sm:grid-cols-4 sm:divide-y-0">
        <div className="p-4">
          <span className="text-[11px] font-semibold text-slate-600">Berat Input Batch</span>
          <p className="num mt-1 text-lg font-extrabold text-slate-900">
            {formatKg(batch.weight_kg, 1)}
          </p>
        </div>
        <div className="p-4">
          <span className="text-[11px] font-semibold text-slate-600">Massa Bersih</span>
          <p className="num mt-1 text-lg font-extrabold text-[#065F46]">
            {formatKg(batch.clean_recoverable_kg, 1)}
          </p>
        </div>
        <div className="p-4">
          <span className="text-[11px] font-semibold text-slate-600">Teralokasi DPP</span>
          <p className="num mt-1 text-lg font-extrabold text-slate-900">
            {formatKg(batch.allocated_to_dpp_kg, 1)}
          </p>
        </div>
        <div className="p-4">
          <span className="text-[11px] font-semibold text-slate-600">Potensi CO2e</span>
          <p className="num mt-1 text-lg font-extrabold text-[#065F46]">
            {formatNumber(batch.potential_co2e_avoided_kg, 1)} kg
          </p>
        </div>
      </section>

      <section className="card-surface space-y-3 p-5 text-xs">
        <h2 className="text-sm font-extrabold text-slate-900">
          Status Ketertelusuran Lintas 3 POV
        </h2>

        <div className="rounded-lg border border-[#DCE4EE] bg-[#F8FAFC] p-3.5">
          <div className="flex items-center gap-2 font-bold text-slate-900">
            <Factory className="h-4 w-4 text-[#065F46]" aria-hidden="true" />
            <span>1. Pabrik Penghasil Limbah (POV 1)</span>
          </div>
          <p className="mt-1 font-bold text-slate-900">
            {batch.generator_name.replace(" (Simulasi Lab)", "")} ({batch.generator_city})
          </p>
          <p className="mt-0.5 text-[11px] text-slate-600">
            Pertek: <span className="font-mono font-semibold">{batch.generator_pertek_no}</span> ·
            Kontaminan {formatPct(batch.contamination_pct, 1)} · Kadar Air{" "}
            {formatPct(batch.moisture_pct, 1)} · Bentuk{" "}
            {batch.physical_form.replace(/_/g, " ")}
          </p>
        </div>

        <div className="rounded-lg border border-[#DCE4EE] bg-[#F8FAFC] p-3.5">
          <div className="flex items-center gap-2 font-bold text-slate-900">
            <Building2 className="h-4 w-4 text-[#065F46]" aria-hidden="true" />
            <span>2. Mitra Pengolah (POV 2)</span>
          </div>
          {batch.matched_processor_name ? (
            <p className="mt-1 font-bold text-[#065F46]">
              {batch.matched_processor_name.replace(" (Simulasi Lab)", "")} (
              {batch.matched_processor_city}) · Jarak {batch.distance_km ?? "-"} km · Status:{" "}
              {batch.status}
            </p>
          ) : (
            <p className="mt-1 font-medium text-slate-600">
              {batch.is_b3_flagged
                ? "Diblokir dari pencocokan non-B3 dan dialihkan ke pengawasan limbah B3."
                : `Status saat ini: ${batch.status} (menunggu kunci kontrak mitra pengolah).`}
            </p>
          )}
        </div>

        <div className="rounded-lg border border-[#DCE4EE] bg-[#F8FAFC] p-3.5">
          <div className="flex items-center gap-2 font-bold text-slate-900">
            <PackageCheck className="h-4 w-4 text-[#065F46]" aria-hidden="true" />
            <span>3. Digital Product Passport &amp; Audit Kekekalan Massa (POV 3)</span>
          </div>
          <p className="mt-1 text-slate-700">
            Kekekalan massa:{" "}
            <strong className="text-[#065F46]">
              {batch.mass_balance_valid ? "Tervalidasi" : "Perlu Tinjauan"}
            </strong>{" "}
            (Input {formatKg(batch.weight_kg, 1)} = DPP {formatKg(batch.allocated_to_dpp_kg, 1)} +
            Sisa {formatKg(batch.available_weight_kg, 1)} + Residu{" "}
            {formatKg(batch.residual_weight_kg, 1)})
          </p>

          {batch.linked_dpps.length > 0 && (
            <div className="mt-2 space-y-1.5">
              {batch.linked_dpps.map((d) => (
                <div
                  key={d.dpp_id}
                  className="flex flex-wrap items-center justify-between gap-2 rounded border border-[#065F46]/25 bg-white px-3 py-2"
                >
                  <div>
                    <span className="font-mono font-bold text-[#065F46]">{d.dpp_code}</span> ·{" "}
                    <span className="font-semibold text-slate-900">
                      {d.product_name.replace(" (Simulasi Lab)", "")}
                    </span>
                  </div>
                  <Link
                    href={`/verify/${d.verification_hash}`}
                    className="inline-flex min-h-[44px] items-center rounded-lg bg-[#065F46] px-3 py-1.5 text-[11px] font-bold text-white hover:bg-[#064E3B]"
                  >
                    Buka Sertifikat DPP ({formatKg(d.allocated_weight_kg, 1)})
                  </Link>
                </div>
              ))}
            </div>
          )}
        </div>
      </section>

      <DigitalCertificateSeal
        signature={digital_signature}
        qrImageUrl={qrImageUrl}
        verifyUrl={verifyUrl}
      />
    </div>
  );
}
