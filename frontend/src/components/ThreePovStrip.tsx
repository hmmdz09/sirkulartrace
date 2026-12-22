"use client";

import React from "react";
import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { ActiveRole, DashboardSummary } from "@/lib/api";
import { formatKg, formatNumber } from "@/lib/format";
import { useRole } from "@/components/RoleContext";

type FlowData = DashboardSummary["ecosystem_flow"];

export function ThreePovStrip({ flow }: { flow: FlowData }) {
  const { role, setRole } = useRole();

  const stages: Array<{
    key: ActiveRole;
    step: string;
    title: string;
    primaryStat: string;
    secondaryStat: string;
  }> = [
    {
      key: "waste_generator",
      step: "POV 1",
      title: "Pabrik Penghasil Limbah",
      primaryStat: `${formatKg(flow.non_b3_recorded_kg, 0)} non-B3`,
      secondaryStat: `${flow.pending_match_count} tunggu match · ${flow.b3_blocked_count} B3 tertahan`,
    },
    {
      key: "recycler_processor",
      step: "POV 2",
      title: "Mitra Pengolah / Daur Ulang",
      primaryStat: `${flow.locked_contracts_count} kontrak · ${flow.dpps_issued_count} DPP`,
      secondaryStat: `${formatKg(flow.allocated_dpp_kg, 0)} terserap (${flow.matched_ready_dpp_count} batch siap DPP)`,
    },
    {
      key: "environmental_auditor",
      step: "POV 3",
      title: "Auditor Lingkungan & ESG",
      primaryStat: `${flow.mass_conservation_valid ? "Massa VALID" : "Periksa"} · ${formatNumber(flow.verified_co2e_kg, 0)} kg CO2e`,
      secondaryStat: `0 kg B3 di DPP · ${flow.lab_passed_count}/${flow.lab_total_count} Uji Lab`,
    },
  ];

  return (
    <section
      aria-label="Alur Hubungan 3 POV SirkularTrace"
      className="card-surface p-3.5 sm:p-4"
    >
      <div className="mb-2.5 flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-xs font-bold text-slate-700">
          Hubungan Langsung 3 POV pada Data yang Sama (Klik tahap untuk ganti peran)
        </h2>
        <span className="text-[11px] font-medium text-slate-600">
          Data POV 1 otomatis masuk ke antrean POV 2 dan audit POV 3
        </span>
      </div>

      <div className="grid grid-cols-1 items-stretch gap-2.5 lg:grid-cols-[1fr_auto_1fr_auto_1fr]">
        {stages.map((st, idx) => {
          const isActive = role === st.key;
          return (
            <React.Fragment key={st.key}>
              <button
                type="button"
                onClick={() => setRole(st.key)}
                aria-pressed={isActive}
                className={`flex min-h-[76px] w-full flex-col justify-between rounded-lg border px-3.5 py-2.5 text-left transition-colors ${
                  isActive
                    ? "border-[#065F46] bg-[#ECFDF5] text-slate-900"
                    : "border-[#CBD8EA] bg-[#F8FAFC] text-slate-900 hover:border-[#065F46]"
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="text-[11px] font-extrabold text-[#065F46]">
                    {st.step} · {st.title}
                  </span>
                  {isActive && (
                    <span className="rounded bg-[#065F46] px-1.5 py-0.5 text-[10px] font-bold text-white">
                      Aktif
                    </span>
                  )}
                </div>
                <p className="num mt-1 text-sm font-extrabold text-slate-900">
                  {st.primaryStat}
                </p>
                <p className="mt-0.5 text-[11px] font-medium text-slate-600">
                  {st.secondaryStat}
                </p>
              </button>

              {idx < stages.length - 1 && (
                <div
                  className="hidden items-center justify-center text-[#065F46] lg:flex"
                  aria-hidden="true"
                >
                  <ArrowRight className="h-4 w-4" />
                </div>
              )}
            </React.Fragment>
          );
        })}
      </div>
    </section>
  );
}

export function WorkflowBridgeBar({
  currentStep,
  description,
  prevHref,
  prevLabel,
  nextHref,
  nextLabel,
}: {
  currentStep: string;
  description: string;
  prevHref?: string;
  prevLabel?: string;
  nextHref?: string;
  nextLabel?: string;
}) {
  return (
    <div className="card-surface flex flex-wrap items-center justify-between gap-3 px-4 py-3 text-xs">
      <div className="min-w-0">
        <span className="font-extrabold text-[#065F46]">{currentStep}</span>
        <span className="mx-2 text-slate-400">|</span>
        <span className="font-medium text-slate-700">{description}</span>
      </div>

      <div className="flex flex-wrap items-center gap-2">
        {prevHref && prevLabel && (
          <Link
            href={prevHref}
            className="inline-flex min-h-[44px] items-center rounded-lg border border-[#7B8CA3] bg-white px-3 py-2 font-bold text-slate-900 hover:bg-slate-50"
          >
            {prevLabel}
          </Link>
        )}
        {nextHref && nextLabel && (
          <Link
            href={nextHref}
            className="inline-flex min-h-[44px] items-center rounded-lg bg-[#065F46] px-3 py-2 font-bold text-white hover:bg-[#064E3B]"
          >
            {nextLabel}
          </Link>
        )}
      </div>
    </div>
  );
}
