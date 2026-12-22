"use client";

import React, { useCallback, useEffect, useState } from "react";
import { useParams } from "next/navigation";
import {
  ArrowDown,
  Award,
  Building2,
  Car,
  CheckCircle2,
  Download,
  Factory,
  PackageCheck,
  Trees,
} from "lucide-react";
import { API_BASE_URL, PublicVerifyResponse, apiRequest } from "@/lib/api";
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

export default function PublicDppVerificationPage() {
  const params = useParams<{ hash: string }>();
  const hash = params?.hash || "";

  const [result, setResult] = useState<PublicVerifyResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadVerification = useCallback(async () => {
    if (!hash) return;
    setLoading(true);
    setError(null);
    try {
      const data = await apiRequest<PublicVerifyResponse>(`/api/verify/${hash}`);
      setResult(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Paspor tidak ditemukan.");
    } finally {
      setLoading(false);
    }
  }, [hash]);

  useEffect(() => {
    loadVerification();
  }, [loadVerification]);

  if (loading) {
    return <LoadingState message="Memverifikasi Sertifikat & Tanda Tangan Digital..." />;
  }

  if (error || !result) {
    return (
      <ErrorState
        title="Verifikasi Sertifikat Gagal"
        detail={error || "Hash sertifikat tidak terdaftar atau tidak valid."}
        onRetry={loadVerification}
      />
    );
  }

  const { passport, co2e_calculation_proof, digital_signature } = result;
  const eq = passport.carbon_equivalencies;
  const originForQr =
    typeof window !== "undefined" ? window.location.origin : "http://localhost:3000";
  const verifyUrl = `${originForQr}/verify/${passport.verification_hash}`;
  const qrImageUrl = `${API_BASE_URL}/api/dpp/${passport.id}/qr?format=png&base_url=${encodeURIComponent(originForQr)}`;
  const pdfCertUrl = `${API_BASE_URL}/api/verify/${passport.verification_hash}/certificate/pdf?base_url=${encodeURIComponent(originForQr)}`;

  return (
    <div className="space-y-4">
      <section className="card-surface border-2 border-[#065F46]/40 bg-white p-5 sm:p-6">
        <div className="flex flex-wrap items-center justify-between gap-2.5">
          <div className="flex flex-wrap items-center gap-2">
            <span className="inline-flex items-center gap-1.5 rounded bg-[#065F46] px-2.5 py-1 text-xs font-bold text-white">
              <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
              SERTIFIKAT SAH · {result.hash_algorithm}
            </span>
            <span className="inline-flex items-center gap-1 rounded border border-[#065F46]/30 bg-[#ECFDF5] px-2.5 py-1 font-mono text-[11px] font-bold text-[#065F46]">
              <Award className="h-3.5 w-3.5" aria-hidden="true" />
              {digital_signature.certificate_no}
            </span>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {result.simulation_disclaimer && <SimulationBadge />}
            <a
              href={pdfCertUrl}
              download={`Sertifikat_${passport.dpp_code}_SirkularTrace.pdf`}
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
          {passport.product_name}
        </h1>
        <p className="mt-1 font-mono text-xs text-slate-600">
          {passport.dpp_code} · SKU {passport.product_sku} · Terbit {formatDateTimeId(passport.created_at)}
        </p>

        <code className="mt-3 block break-all rounded-lg border border-[#DCE4EE] bg-[#F8FAFC] px-3 py-2 font-mono text-[11px] font-semibold text-slate-900">
          SHA-256 Digest: {passport.verification_hash}
        </code>
      </section>

      <section className="card-surface grid grid-cols-1 divide-y divide-[#DCE4EE] sm:grid-cols-3 sm:divide-x sm:divide-y-0">
        <div className="p-4">
          <span className="text-[11px] font-semibold text-slate-600">Konten Daur Ulang</span>
          <p className="num mt-1 text-xl font-extrabold text-[#065F46]">
            {formatPct(passport.recycled_content_pct, 1)}
          </p>
        </div>

        <div className="p-4">
          <span className="text-[11px] font-semibold text-slate-600">CO2e Dicegah</span>
          <p className="num mt-1 text-xl font-extrabold text-[#065F46]">
            {formatNumber(passport.total_co2e_avoided_kg, 1)} kg
          </p>
        </div>

        <div className="p-4">
          <span className="text-[11px] font-semibold text-slate-600">Sumber Batch</span>
          <p className="num mt-1 text-xl font-extrabold text-slate-900">
            {passport.batch_traces.length} Batch
          </p>
        </div>
      </section>

      <section className="card-surface space-y-2.5 p-5">
        <h2 className="text-sm font-extrabold text-slate-900">
          Rantai Ketertelusuran 3 POV (Chain of Custody)
        </h2>

        <div className="space-y-2 rounded-lg border border-[#DCE4EE] bg-[#F8FAFC] p-3.5">
          <div className="flex items-center gap-2 text-xs font-bold text-slate-900">
            <Factory className="h-4 w-4 text-[#065F46]" aria-hidden="true" />
            <span>1. Pabrik Penghasil Limbah (POV 1)</span>
          </div>
          {passport.batch_traces.map((tr) => (
            <div
              key={tr.batch_id}
              className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-[#DCE4EE] bg-white px-3 py-2 text-xs"
            >
              <div>
                <span className="font-mono font-bold text-[#065F46]">{tr.batch_code}</span> ·{" "}
                <span className="font-semibold text-slate-900">
                  {tr.generator_name.replace(" (Simulasi Lab)", "")}
                </span>
                <span className="block text-[11px] text-slate-600">
                  {formatMaterialLabel(tr.material_type)} · {tr.pertek_license_no}
                </span>
              </div>
              <span className="num font-mono font-bold text-slate-900">
                {formatKg(tr.allocated_weight_kg, 1)}
              </span>
            </div>
          ))}
        </div>

        <div className="flex justify-center">
          <ArrowDown className="h-4 w-4 text-[#065F46]" aria-hidden="true" />
        </div>

        <div className="rounded-lg border border-[#065F46]/30 bg-[#ECFDF5] p-3.5 text-xs">
          <div className="flex items-center gap-2 font-bold text-[#065F46]">
            <Building2 className="h-4 w-4" aria-hidden="true" />
            <span>2. Mitra Pengolah Daur Ulang (POV 2)</span>
          </div>
          <p className="mt-1 font-bold text-slate-900">
            {passport.processor_name.replace(" (Simulasi Lab)", "")} ({passport.processor_city}) ·{" "}
            <span className="font-mono text-[11px] text-[#065F46]">
              {passport.processor_pertek_no}
            </span>
          </p>
        </div>

        <div className="flex justify-center">
          <ArrowDown className="h-4 w-4 text-[#065F46]" aria-hidden="true" />
        </div>

        <div className="rounded-lg border border-[#DCE4EE] bg-white p-3.5 text-xs">
          <div className="flex items-center gap-2 font-bold text-slate-900">
            <PackageCheck className="h-4 w-4 text-[#065F46]" aria-hidden="true" />
            <span>3. Produk Jadi &amp; Audit Kekekalan Massa (POV 3)</span>
          </div>
          <p className="mt-1 font-bold text-slate-900">
            {passport.product_name} · {formatKg(passport.total_product_weight_kg)}
          </p>
        </div>
      </section>

      <section className="card-surface space-y-3 p-5">
        <h2 className="text-sm font-extrabold text-slate-900">Bukti Emisi &amp; Analogi</h2>

        <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2">
          <div className="rounded-lg border border-[#DCE4EE] bg-[#F8FAFC] p-3">
            <div className="flex items-center gap-1.5 text-xs font-bold text-[#065F46]">
              <Trees className="h-4 w-4" aria-hidden="true" />
              <span>{formatNumber(eq.equivalent_tree_seedlings_10yr, 1)} Bibit Pohon (10 Thn)</span>
            </div>
            <p className="mt-1 font-mono text-[10.5px] text-slate-600">{eq.tree_formula}</p>
          </div>

          <div className="rounded-lg border border-[#DCE4EE] bg-[#F8FAFC] p-3">
            <div className="flex items-center gap-1.5 text-xs font-bold text-[#065F46]">
              <Car className="h-4 w-4" aria-hidden="true" />
              <span>{formatNumber(eq.equivalent_passenger_car_km_avoided, 0)} km Mobil Dihindari</span>
            </div>
            <p className="mt-1 font-mono text-[10.5px] text-slate-600">{eq.car_km_formula}</p>
          </div>
        </div>

        <div className="space-y-1.5">
          {co2e_calculation_proof.map((item) => (
            <div
              key={item.batch_code}
              className="rounded-lg border border-[#DCE4EE] bg-[#F8FAFC] px-3 py-2 font-mono text-[11px] text-slate-800"
            >
              {item.batch_code}: {item.calculation_expression}
            </div>
          ))}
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
