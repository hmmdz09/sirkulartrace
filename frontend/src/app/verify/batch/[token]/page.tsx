"use client";

import React, { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { API_BASE_URL, PublicBatchVerifyResponse, apiRequest } from "@/lib/api";
import {
  formatDateTimeId,
  formatKg,
  formatMaterialLabel,
  formatNumber,
  formatPct,
} from "@/lib/format";
import { SimpleCertificateCard } from "@/components/DigitalCertificateSeal";
import { useGsapStagger } from "@/components/GsapMotion";
import { ErrorState, LoadingState } from "@/components/StateViews";

export default function PublicBatchCertificatePage() {
  const params = useParams<{ token: string }>();
  const token = params?.token || "";

  const [result, setResult] = useState<PublicBatchVerifyResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const stageRef = useRef<HTMLDivElement | null>(null);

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

  useGsapStagger(stageRef, result ? result.batch.batch_code : "loading");

  if (loading) {
    return <LoadingState message="Memuat Sertifikat Batch..." />;
  }

  if (error || !result) {
    return (
      <ErrorState
        title="Verifikasi Sertifikat Gagal"
        detail={error || "Token QR batch tidak valid."}
        onRetry={loadBatchCertificate}
      />
    );
  }

  const { batch, digital_signature } = result;
  const originForQr =
    typeof window !== "undefined" ? window.location.origin : "http://localhost:3000";
  const pdfCertUrl = `${API_BASE_URL}/api/verify/batch/${encodeURIComponent(batch.qr_token)}/certificate/pdf?base_url=${encodeURIComponent(originForQr)}`;
  const primaryDpp = batch.linked_dpps[0] ?? null;

  return (
    <div ref={stageRef}>
      <SimpleCertificateCard
        headerTitle="Keterangan Sertifikat Batch Limbah"
        statusLabel={batch.is_b3_flagged ? "Isolasi Guardrail B3" : "Disetujui & Terverifikasi"}
        isWarning={batch.is_b3_flagged}
        signature={digital_signature}
        pdfUrl={pdfCertUrl}
        pdfFilename={`Sertifikat_${batch.batch_code}_SirkularTrace.pdf`}
        secondaryAction={
          primaryDpp ? (
            <Link
              href={`/verify/${primaryDpp.verification_hash}`}
              className="inline-flex min-h-[44px] items-center rounded-full bg-[#F59E0B] px-5 py-2 text-xs font-extrabold text-[#0F172A] transition-colors hover:bg-[#D97706]"
            >
              Sertifikat DPP ({primaryDpp.dpp_code})
            </Link>
          ) : undefined
        }
        rows={[
          { label: "No. Sertifikat", value: digital_signature.certificate_no },
          { label: "Kode Batch", value: `${batch.batch_code} (${batch.qr_token})` },
          {
            label: "Material & Berat",
            value: `${formatMaterialLabel(batch.material_type)} · ${formatKg(batch.weight_kg, 1)}`,
          },
          {
            label: "Kualitas",
            value: `Kontaminan ${formatPct(batch.contamination_pct, 1)} · Kadar Air ${formatPct(batch.moisture_pct, 1)}`,
          },
          {
            label: "Pabrik Sumber (POV 1)",
            value: `${batch.generator_name.replace(" (Simulasi Lab)", "")} (${batch.generator_city})`,
          },
          {
            label: "Kepatuhan K3/B3",
            value: batch.is_b3_flagged
              ? batch.b3_block_reason || "Diblokir Guardrail B3 (PP 22/2021)"
              : "Lolos Jalur Sirkular Non-B3",
          },
          {
            label: "Mitra Pengolah (POV 2)",
            value: batch.matched_processor_name
              ? `${batch.matched_processor_name.replace(" (Simulasi Lab)", "")} (${batch.status})`
              : `Status: ${batch.status}`,
          },
          {
            label: "Neraca Massa (POV 3)",
            value: `Bersih ${formatKg(batch.clean_recoverable_kg, 1)} · Residu ${formatKg(batch.residual_weight_kg, 1)} · Potensi ${formatNumber(batch.potential_co2e_avoided_kg, 1)} kg CO2e`,
          },
          {
            label: "Penanda Tangan",
            value: `${digital_signature.signer_name.replace(" (Simulasi Lab)", "")} (${batch.generator_pertek_no})`,
          },
          { label: "Tanggal Tercatat", value: formatDateTimeId(batch.created_at) },
          { label: "Sidik Jari TTD", value: digital_signature.signature_fingerprint },
          {
            label: "Status",
            value: result.simulation_disclaimer
              ? `${batch.is_b3_flagged ? "Dialihkan Jalur B3" : "Disetujui"} (${result.simulation_disclaimer})`
              : batch.is_b3_flagged
              ? "Dialihkan ke Pengelolaan B3"
              : "Disetujui & Terverifikasi Elektronik",
          },
        ]}
      />
    </div>
  );
}
