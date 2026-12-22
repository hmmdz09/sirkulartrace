"use client";

import React, { useCallback, useEffect, useRef, useState } from "react";
import { useParams } from "next/navigation";
import { API_BASE_URL, PublicVerifyResponse, apiRequest } from "@/lib/api";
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

export default function PublicDppVerificationPage() {
  const params = useParams<{ hash: string }>();
  const hash = params?.hash || "";

  const [result, setResult] = useState<PublicVerifyResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const stageRef = useRef<HTMLDivElement | null>(null);

  const loadVerification = useCallback(async () => {
    if (!hash) return;
    setLoading(true);
    setError(null);
    try {
      const data = await apiRequest<PublicVerifyResponse>(`/api/verify/${hash}`);
      setResult(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Sertifikat tidak ditemukan.");
    } finally {
      setLoading(false);
    }
  }, [hash]);

  useEffect(() => {
    loadVerification();
  }, [loadVerification]);

  useGsapStagger(stageRef, result ? result.passport.dpp_code : "loading");

  if (loading) {
    return <LoadingState message="Memuat Sertifikat Digital..." />;
  }

  if (error || !result) {
    return (
      <ErrorState
        title="Verifikasi Sertifikat Gagal"
        detail={error || "Hash sertifikat tidak valid."}
        onRetry={loadVerification}
      />
    );
  }

  const { passport, digital_signature } = result;
  const originForQr =
    typeof window !== "undefined" ? window.location.origin : "http://localhost:3000";
  const pdfCertUrl = `${API_BASE_URL}/api/verify/${passport.verification_hash}/certificate/pdf?base_url=${encodeURIComponent(originForQr)}`;

  const sourceList = passport.batch_traces
    .map(
      (tr) =>
        `${tr.batch_code} (${tr.generator_name.replace(" (Simulasi Lab)", "")}, ${formatMaterialLabel(tr.material_type)} ${formatKg(tr.allocated_weight_kg, 0)})`
    )
    .join("; ");

  return (
    <div ref={stageRef}>
      <SimpleCertificateCard
        headerTitle="Keterangan Sertifikat Digital Product Passport"
        statusLabel="Disetujui & Terverifikasi"
        signature={digital_signature}
        pdfUrl={pdfCertUrl}
        pdfFilename={`Sertifikat_${passport.dpp_code}_SirkularTrace.pdf`}
        rows={[
          { label: "No. Sertifikat", value: digital_signature.certificate_no },
          { label: "Kode DPP", value: `${passport.dpp_code} (${passport.product_sku})` },
          { label: "Nama Produk", value: passport.product_name.replace(" (Simulasi Lab)", "") },
          {
            label: "Konten & Berat",
            value: `${formatPct(passport.recycled_content_pct, 1)} Daur Ulang (${formatKg(passport.total_product_weight_kg, 0)})`,
          },
          { label: "Sumber Bahan (POV 1)", value: sourceList },
          {
            label: "Mitra Pengolah (POV 2)",
            value: `${passport.processor_name.replace(" (Simulasi Lab)", "")} (${passport.processor_city})`,
          },
          {
            label: "Dampak Emisi (POV 3)",
            value: `${formatNumber(passport.total_co2e_avoided_kg, 1)} kg CO2e dicegah`,
          },
          {
            label: "Penanda Tangan",
            value: `${digital_signature.signer_name.replace(" (Simulasi Lab)", "")} (${digital_signature.signer_license_no})`,
          },
          { label: "Tanggal Terbit", value: formatDateTimeId(passport.created_at) },
          { label: "Sidik Jari TTD", value: digital_signature.signature_fingerprint },
          {
            label: "Status",
            value: result.simulation_disclaimer
              ? `Disetujui (${result.simulation_disclaimer})`
              : "Disetujui & Terverifikasi Elektronik",
          },
        ]}
      />
    </div>
  );
}
