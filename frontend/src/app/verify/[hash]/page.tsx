"use client";

import React, { useCallback, useEffect, useState } from "react";
import { useParams } from "next/navigation";
import {
  ArrowDown,
  Building2,
  Car,
  CheckCircle2,
  Factory,
  PackageCheck,
  Trees,
} from "lucide-react";
import { PublicVerifyResponse, apiRequest } from "@/lib/api";
import {
  formatDateTimeId,
  formatKg,
  formatMaterialLabel,
  formatNumber,
  formatPct,
} from "@/lib/format";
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
    return <LoadingState message="Memverifikasi SHA-256..." />;
  }

  if (error || !result) {
    return (
      <ErrorState
        title="Verifikasi Gagal"
        detail={error || "Hash tidak valid."}
        onRetry={loadVerification}
      />
    );
  }

  const { passport, co2e_calculation_proof } = result;
  const eq = passport.carbon_equivalencies;

  return (
    <div className="space-y-4">
      <section className="card-surface p-5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <span className="inline-flex items-center gap-1.5 rounded bg-[#065F46] px-2.5 py-1 text-xs font-bold text-white">
            <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
            TERVERIFIKASI {result.hash_algorithm}
          </span>
          {result.simulation_disclaimer && <SimulationBadge />}
        </div>

        <h1 className="mt-3 text-xl font-extrabold tracking-tight text-slate-900">
          {passport.product_name}
        </h1>
        <p className="mt-1 font-mono text-xs text-slate-600">
          {passport.dpp_code} · {passport.product_sku} · {formatDateTimeId(passport.created_at)}
        </p>

        <code className="mt-3 block break-all rounded-lg border border-[#DCE4EE] bg-[#F8FAFC] px-3 py-2 font-mono text-[11px] font-semibold text-slate-900">
          {passport.verification_hash}
        </code>
      </section>

      <section className="card-surface grid grid-cols-3 divide-x divide-[#DCE4EE]">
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

      <section className="card-surface p-5 space-y-2.5">
        <h2 className="text-sm font-extrabold text-slate-900">
          Rantai Ketertelusuran 3 POV (Chain of Custody)
        </h2>

        <div className="rounded-lg border border-[#DCE4EE] bg-[#F8FAFC] p-3.5 space-y-2">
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
            {passport.processor_name.replace(" (Simulasi Lab)", "")} ({passport.processor_city})
          </p>
        </div>

        <div className="flex justify-center">
          <ArrowDown className="h-4 w-4 text-[#065F46]" aria-hidden="true" />
        </div>

        <div className="rounded-lg border border-[#DCE4EE] bg-white p-3.5 text-xs">
          <div className="flex items-center gap-2 font-bold text-slate-900">
            <PackageCheck className="h-4 w-4 text-[#065F46]" aria-hidden="true" />
            <span>3. Produk Jadi & Audit Kekekalan Massa (POV 3)</span>
          </div>
          <p className="mt-1 font-bold text-slate-900">
            {passport.product_name} · {formatKg(passport.total_product_weight_kg)}
          </p>
        </div>
      </section>

      <section className="card-surface p-5 space-y-3">
        <h2 className="text-sm font-extrabold text-slate-900">Bukti Emisi & Analogi</h2>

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
    </div>
  );
}
