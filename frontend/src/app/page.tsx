"use client";

import React, { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import {
  API_BASE_URL,
  DashboardSummary,
  DigitalProductPassport,
  Organization,
  WasteBatch,
  apiRequest,
} from "@/lib/api";
import { useRole } from "@/components/RoleContext";
import { useGsapStagger } from "@/components/GsapMotion";
import { ErrorState, LoadingState } from "@/components/StateViews";
import {
  AuditorDashboardView,
  GeneratorDashboardView,
  ProcessorDashboardView,
} from "@/components/RoleDashboards";

export default function ExecutiveDashboardPage() {
  const { role, selectedOrgId, setSelectedOrgId, dataVersion } = useRole();
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [batches, setBatches] = useState<WasteBatch[]>([]);
  const [dpps, setDpps] = useState<DigitalProductPassport[]>([]);
  const [orgs, setOrgs] = useState<Organization[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const stageRef = useRef<HTMLDivElement | null>(null);

  const fetchDashboard = useCallback(
    async (silent: boolean) => {
      if (!silent) {
        setLoading(true);
      }
      setError(null);
      try {
        const qs = new URLSearchParams();
        qs.set("role", role);
        if (selectedOrgId !== null) {
          qs.set("org_id", String(selectedOrgId));
        }

        const [sumData, batchesData, dppData, orgList] = await Promise.all([
          apiRequest<DashboardSummary>(`/api/dashboard/summary?${qs.toString()}`),
          apiRequest<WasteBatch[]>("/api/batches"),
          apiRequest<DigitalProductPassport[]>("/api/dpp"),
          apiRequest<Organization[]>("/api/organizations"),
        ]);
        setSummary(sumData);
        setBatches(batchesData);
        setDpps(dppData);
        setOrgs(orgList);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Gagal memuat dasbor.");
      } finally {
        if (!silent) {
          setLoading(false);
        }
      }
    },
    [role, selectedOrgId]
  );

  const loadDashboard = useCallback(() => fetchDashboard(false), [fetchDashboard]);

  useEffect(() => {
    void fetchDashboard(false);
  }, [fetchDashboard]);

  useEffect(() => {
    if (dataVersion > 0) {
      void fetchDashboard(true);
    }
  }, [dataVersion, fetchDashboard]);

  useGsapStagger(stageRef, loading ? "loading" : `${role}-${selectedOrgId ?? "all"}`);

  if (loading) {
    return <LoadingState message="Memuat Dasbor SirkularTrace..." />;
  }

  if (error || !summary) {
    return (
      <ErrorState
        title="Gagal memuat Dasbor"
        detail={error || "Data tidak tersedia."}
        onRetry={loadDashboard}
      />
    );
  }

  const roleOrgs = orgs.filter((o) => o.org_type === role);

  const scopedBatches =
    role === "waste_generator" && selectedOrgId !== null
      ? batches.filter((b) => b.generator_id === selectedOrgId)
      : role === "recycler_processor" && selectedOrgId !== null
        ? batches.filter((b) => {
          const accepted = new Set(
            summary.demands_summary.map((d) => d.accepted_material_type)
          );
          return !b.is_b3_flagged && accepted.has(b.material_type);
        })
        : batches;

  const scopedDpps =
    role === "recycler_processor" && selectedOrgId !== null
      ? dpps.filter((d) => d.processor_id === selectedOrgId)
      : role === "waste_generator" && selectedOrgId !== null
        ? dpps.filter((d) =>
          d.batch_traces.some((tr) => scopedBatches.some((b) => b.id === tr.batch_id))
        )
        : dpps;

  const pageHeading =
    role === "waste_generator"
      ? "Dasbor Penghasil Limbah"
      : role === "recycler_processor"
        ? "Dasbor Mitra Pengolah"
        : "Dasbor Auditor ESG";

  return (
    <div ref={stageRef} className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-xl font-extrabold tracking-tight text-slate-900 sm:text-2xl">
          {pageHeading}
        </h1>

        <div className="flex flex-wrap items-center gap-2">
          {role !== "environmental_auditor" && roleOrgs.length > 0 && (
            <div className="flex items-center gap-2">
              <label htmlFor="pilih-entitas-pov" className="sr-only">
                Filter Entitas Organisasi
              </label>
              <select
                id="pilih-entitas-pov"
                value={selectedOrgId ?? ""}
                onChange={(e) =>
                  setSelectedOrgId(e.target.value ? Number(e.target.value) : null)
                }
                className="min-h-[44px] max-w-[235px] rounded-xl border border-[#7B8CA3] bg-white px-3 py-2 text-xs font-semibold text-slate-900"
              >
                <option value="">
                  {role === "waste_generator"
                    ? "Semua Pabrik Penghasil (4)"
                    : "Semua Mitra Pengolah (3)"}
                </option>
                {roleOrgs.map((org) => (
                  <option key={org.id} value={org.id}>
                    {org.name.replace(" (Simulasi Lab)", "")}
                  </option>
                ))}
              </select>
            </div>
          )}

          {role === "waste_generator" && (
            <Link
              href="/batches"
              className="inline-flex min-h-[44px] items-center rounded-xl bg-[#065F46] px-4 py-2 text-xs font-bold text-white transition-colors hover:bg-[#064E3B]"
            >
              + Catat Batch
            </Link>
          )}

          {role === "recycler_processor" && (
            <Link
              href="/dpp"
              className="inline-flex min-h-[44px] items-center rounded-xl bg-[#065F46] px-4 py-2 text-xs font-bold text-white transition-colors hover:bg-[#064E3B]"
            >
              + Terbitkan DPP
            </Link>
          )}

          {role === "environmental_auditor" && (
            <a
              href={`${API_BASE_URL}/api/compliance/export/pdf`}
              className="inline-flex min-h-[44px] items-center rounded-xl bg-[#065F46] px-4 py-2 text-xs font-bold text-white transition-colors hover:bg-[#064E3B]"
            >
              Unduh PDF Pertek
            </a>
          )}
        </div>
      </div>

      {role === "waste_generator" && (
        <GeneratorDashboardView summary={summary} batches={scopedBatches} />
      )}
      {role === "recycler_processor" && (
        <ProcessorDashboardView
          summary={summary}
          batches={scopedBatches}
          dpps={scopedDpps}
        />
      )}
      {role === "environmental_auditor" && (
        <AuditorDashboardView
          summary={summary}
          batches={scopedBatches}
          dpps={scopedDpps}
        />
      )}
    </div>
  );
}
