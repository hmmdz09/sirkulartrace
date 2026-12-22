"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { Download, QrCode, Radio, X } from "lucide-react";
import {
  API_BASE_URL,
  IoTTelemetryLog,
  Organization,
  WasteBatch,
  apiRequest,
} from "@/lib/api";
import { useRole } from "@/components/RoleContext";
import { WorkflowBridgeBar } from "@/components/ThreePovStrip";
import {
  EmptyState,
  ErrorState,
  LoadingState,
} from "@/components/StateViews";
import {
  formatDateTimeId,
  formatKg,
  formatMaterialLabel,
  formatNumber,
  formatPct,
} from "@/lib/format";

const MATERIAL_OPTIONS = [
  "HDPE",
  "PP",
  "LDPE",
  "PET",
  "PVC",
  "Multilayer_Plastic",
  "Biomassa_Sekam_Bagasse",
  "Palet_Kayu_Industri",
];

const PHYSICAL_FORMS = [
  { value: "Utuh_Press", label: "Utuh / Bal Press" },
  { value: "Cacahan_Flake", label: "Cacahan / Flake" },
  { value: "Serbuk_Fiber", label: "Serbuk / Serat" },
  { value: "Campuran_Kotor", label: "Campuran Kotor" },
];

export default function BatchesAndIoTPage() {
  const { role, selectedOrgId, dataVersion } = useRole();

  const [generators, setGenerators] = useState<Organization[]>([]);
  const [batches, setBatches] = useState<WasteBatch[]>([]);
  const [iotLogs, setIotLogs] = useState<IoTTelemetryLog[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [intakeTab, setIntakeTab] = useState<"manual" | "iot">("manual");
  const [generatorId, setGeneratorId] = useState<number>(0);
  const [materialType, setMaterialType] = useState("HDPE");
  const [weightKg, setWeightKg] = useState("650");
  const [contaminationPct, setContaminationPct] = useState("3.5");
  const [moisturePct, setMoisturePct] = useState("4.2");
  const [physicalForm, setPhysicalForm] = useState("Cacahan_Flake");
  const [isB3Flagged, setIsB3Flagged] = useState(false);
  const [hazardNote, setHazardNote] = useState("");
  const [submittingBatch, setSubmittingBatch] = useState(false);
  const [formFeedback, setFormFeedback] = useState<{
    type: "success" | "error" | "warning";
    text: string;
    createdBatchId?: number;
    isB3?: boolean;
  } | null>(null);

  const [iotDeviceId, setIotDeviceId] = useState("ESP32-LOADCELL-SBY04");
  const [iotRefWeight, setIotRefWeight] = useState("420");
  const [iotMaterial, setIotMaterial] = useState("PP");
  const [iotMoisture, setIotMoisture] = useState("5.4");
  const [iotContam, setIotContam] = useState("2.8");
  const [sendingIot, setSendingIot] = useState(false);
  const [convertingLogId, setConvertingLogId] = useState<number | null>(null);
  const [iotFeedback, setIotFeedback] = useState<{
    text: string;
    convertedBatchId?: number;
  } | null>(null);

  const [activeQrBatch, setActiveQrBatch] = useState<WasteBatch | null>(null);

  const fetchData = useCallback(
    async (silent: boolean) => {
      if (!silent) {
        setLoading(true);
      }
      setError(null);
      try {
        const [genList, batchList, logList] = await Promise.all([
          apiRequest<Organization[]>("/api/organizations?org_type=waste_generator"),
          apiRequest<WasteBatch[]>("/api/batches"),
          apiRequest<IoTTelemetryLog[]>("/api/iot/logs?limit=8"),
        ]);
        setGenerators(genList);
        if (genList.length > 0) {
          const preferred =
            role === "waste_generator" && selectedOrgId
              ? genList.find((g) => g.id === selectedOrgId)?.id ?? genList[0].id
              : genList[0].id;
          setGeneratorId((prev) => (prev === 0 ? preferred : prev));
        }
        setBatches(batchList);
        setIotLogs(logList);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Gagal memuat data batch.");
      } finally {
        if (!silent) {
          setLoading(false);
        }
      }
    },
    [role, selectedOrgId]
  );

  const loadData = useCallback(() => fetchData(false), [fetchData]);

  useEffect(() => {
    void fetchData(false);
  }, [fetchData]);

  useEffect(() => {
    if (dataVersion > 0) {
      void fetchData(true);
    }
  }, [dataVersion, fetchData]);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        setActiveQrBatch(null);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, []);

  const handleManualSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormFeedback(null);

    const w = Number(weightKg);
    const c = Number(contaminationPct);
    const m = Number(moisturePct);

    if (!Number.isFinite(w) || w <= 0) {
      setFormFeedback({ type: "error", text: "Berat batch harus lebih besar dari 0 kg." });
      return;
    }
    if (!Number.isFinite(c) || c < 0 || c > 100 || !Number.isFinite(m) || m < 0 || m > 100) {
      setFormFeedback({ type: "error", text: "Persentase wajib di antara 0% hingga 100%." });
      return;
    }

    setSubmittingBatch(true);
    try {
      const created = await apiRequest<WasteBatch>("/api/batches", {
        method: "POST",
        body: JSON.stringify({
          generator_id: generatorId,
          material_type: materialType,
          weight_kg: w,
          contamination_pct: c,
          moisture_pct: m,
          physical_form: physicalForm,
          is_b3_flagged: isB3Flagged,
          chemical_hazard_note: hazardNote.trim() || null,
          intake_source: "Manual_Form",
          is_simulation_data: false,
        }),
      });
      if (created.is_b3_flagged) {
        setFormFeedback({
          type: "warning",
          text: `${created.batch_code} dicatat sebagai limbah B3 dan diblokir otomatis dari jalur Mitra Pengolah / DPP.`,
          isB3: true,
        });
      } else {
        setFormFeedback({
          type: "success",
          text: `${created.batch_code} (${formatKg(created.weight_kg)}) tersimpan dan siap dikirim ke POV 2 (AI Matcher).`,
          createdBatchId: created.id,
        });
      }
      setHazardNote("");
      setIsB3Flagged(false);
      await fetchData(true);
    } catch (err) {
      setFormFeedback({
        type: "error",
        text: err instanceof Error ? err.message : "Gagal menyimpan batch.",
      });
    } finally {
      setSubmittingBatch(false);
    }
  };

  const handleSimulateIoTPacket = async (e: React.FormEvent) => {
    e.preventDefault();
    setIotFeedback(null);
    const refW = Number(iotRefWeight);
    const moist = Number(iotMoisture);
    const contam = Number(iotContam);

    if (!Number.isFinite(refW) || refW <= 0) {
      setIotFeedback({ text: "Beban referensi load cell harus > 0 kg." });
      return;
    }

    setSendingIot(true);
    try {
      const jitterFactor = 1 + (Math.random() * 0.016 - 0.008);
      const measuredW = Number((refW * jitterFactor).toFixed(3));

      const log = await apiRequest<IoTTelemetryLog>("/api/iot/ingest", {
        method: "POST",
        body: JSON.stringify({
          device_id: iotDeviceId.trim() || "ESP32-LOADCELL-01",
          reference_weight_kg: refW,
          measured_weight_kg: measuredW,
          moisture_pct: moist,
          contamination_est_pct: contam,
          material_type: iotMaterial,
          sent_timestamp_ms: Date.now(),
        }),
      });
      setIotFeedback({
        text: `Terukur ${log.measured_weight_kg} kg (eror ${log.calibration_error_pct ?? 0}%, latensi ${log.ingest_latency_ms} ms). Klik Jadikan Batch untuk menerbitkan kode batch.`,
      });
      await fetchData(true);
    } catch (err) {
      setIotFeedback({ text: err instanceof Error ? err.message : "Gagal mengirim paket IoT." });
    } finally {
      setSendingIot(false);
    }
  };

  const handleConvertIoTToBatch = async (log: IoTTelemetryLog) => {
    if (!generatorId) return;
    setConvertingLogId(log.id);
    setIotFeedback(null);
    try {
      let parsedMat = iotMaterial;
      let parsedMoist = Number(iotMoisture) || 5.0;
      let parsedContam = Number(iotContam) || 3.0;
      try {
        const raw = JSON.parse(log.raw_payload_json);
        if (raw.material_type) parsedMat = raw.material_type;
        if (typeof raw.moisture_pct === "number") parsedMoist = raw.moisture_pct;
        if (typeof raw.contamination_est_pct === "number") parsedContam = raw.contamination_est_pct;
      } catch {
        // Keep form defaults when raw JSON omits fields.
      }

      const batch = await apiRequest<WasteBatch>(`/api/iot/logs/${log.id}/convert-batch`, {
        method: "POST",
        body: JSON.stringify({
          generator_id: generatorId,
          material_type: parsedMat,
          contamination_pct: parsedContam,
          moisture_pct: parsedMoist,
          physical_form: "Utuh_Press",
          is_b3_flagged: false,
        }),
      });
      setIotFeedback({
        text: `Log #${log.id} dikonversi menjadi ${batch.batch_code} (${formatKg(batch.weight_kg)}).`,
        convertedBatchId: batch.id,
      });
      await fetchData(true);
    } catch (err) {
      setIotFeedback({ text: err instanceof Error ? err.message : "Konversi batch gagal." });
    } finally {
      setConvertingLogId(null);
    }
  };

  if (loading) {
    return <LoadingState message="Memuat Pencatatan Batch & Timbangan IoT..." />;
  }

  if (error) {
    return <ErrorState title="Gagal memuat Batch & IoT" detail={error} onRetry={loadData} />;
  }

  const visibleBatches =
    role === "waste_generator" && selectedOrgId
      ? batches.filter((b) => b.generator_id === selectedOrgId)
      : batches;

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2 px-0.5">
        <div>
          <h1 className="text-xl font-extrabold tracking-tight text-slate-900 sm:text-2xl">
            Catat Batch Limbah & Timbangan IoT
          </h1>
          <p className="mt-0.5 text-xs font-medium text-slate-600">
            Tahap awal POV 1 dengan penyaringan otomatis limbah B3 (PP No. 22/2021)
          </p>
        </div>
      </div>

      <WorkflowBridgeBar
        currentStep="Tahap 1 (POV 1 · Penghasil Limbah)"
        description="Batch non-B3 yang tercatat langsung tersedia di POV 2 (AI Matcher & Pengolah) dan dicatat di Neraca Auditor."
        prevHref="/"
        prevLabel="Alur 3 POV"
        nextHref="/matching"
        nextLabel="Lanjut: Cari Mitra AI (POV 2)"
      />

      {/* Simplified Tabbed Intake + Telemetry Side Panel */}
      <section className="card-surface overflow-hidden">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#DCE4EE] px-4 sm:px-5" role="tablist">
          <div className="flex gap-2">
            <button
              type="button"
              role="tab"
              aria-selected={intakeTab === "manual"}
              onClick={() => setIntakeTab("manual")}
              className={`min-h-[44px] border-b-2 px-3 py-2.5 text-xs transition-colors ${intakeTab === "manual"
                ? "border-[#065F46] font-bold text-[#065F46]"
                : "border-transparent font-semibold text-slate-600 hover:text-slate-900"
                }`}
            >
              Input Manual & Guardrail B3
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={intakeTab === "iot"}
              onClick={() => setIntakeTab("iot")}
              className={`min-h-[44px] border-b-2 px-3 py-2.5 text-xs transition-colors ${intakeTab === "iot"
                ? "border-[#065F46] font-bold text-[#065F46]"
                : "border-transparent font-semibold text-slate-600 hover:text-slate-900"
                }`}
            >
              Simulator Timbangan IoT ESP32
            </button>
          </div>

          <span className="font-mono text-[11px] font-semibold text-slate-600">
            {intakeTab === "manual" ? "POST /api/batches" : "POST /api/iot/ingest"}
          </span>
        </div>

        <div className="p-4 sm:p-5" role="tabpanel">
          {intakeTab === "manual" ? (
            <form onSubmit={handleManualSubmit} className="space-y-3.5">
              <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
                <div>
                  <label htmlFor="batch-generator" className="block text-xs font-semibold text-slate-700">
                    Pabrik Penghasil
                  </label>
                  <select
                    id="batch-generator"
                    value={generatorId}
                    onChange={(e) => setGeneratorId(Number(e.target.value))}
                    className="mt-1 min-h-[44px] w-full rounded-lg border border-[#7B8CA3] bg-white px-3 py-2 text-xs font-semibold text-slate-900"
                  >
                    {generators.map((g) => (
                      <option key={g.id} value={g.id}>
                        {g.name.replace(" (Simulasi Lab)", "")} ({g.city})
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label htmlFor="batch-material" className="block text-xs font-semibold text-slate-700">
                    Material
                  </label>
                  <select
                    id="batch-material"
                    value={materialType}
                    onChange={(e) => setMaterialType(e.target.value)}
                    className="mt-1 min-h-[44px] w-full rounded-lg border border-[#7B8CA3] bg-white px-3 py-2 text-xs font-semibold text-slate-900"
                  >
                    {MATERIAL_OPTIONS.map((m) => (
                      <option key={m} value={m}>
                        {formatMaterialLabel(m)}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label htmlFor="batch-form" className="block text-xs font-semibold text-slate-700">
                    Bentuk Fisik
                  </label>
                  <select
                    id="batch-form"
                    value={physicalForm}
                    onChange={(e) => setPhysicalForm(e.target.value)}
                    className="mt-1 min-h-[44px] w-full rounded-lg border border-[#7B8CA3] bg-white px-3 py-2 text-xs font-semibold text-slate-900"
                  >
                    {PHYSICAL_FORMS.map((pf) => (
                      <option key={pf.value} value={pf.value}>
                        {pf.label}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                <div>
                  <label htmlFor="batch-weight" className="block text-xs font-semibold text-slate-700">
                    Berat Input (kg)
                  </label>
                  <input
                    id="batch-weight"
                    type="number"
                    step="0.1"
                    min="0.1"
                    required
                    value={weightKg}
                    onChange={(e) => setWeightKg(e.target.value)}
                    className="num mt-1 min-h-[44px] w-full rounded-lg border border-[#7B8CA3] bg-white px-3 py-2 text-xs font-semibold text-slate-900"
                  />
                </div>

                <div>
                  <label htmlFor="batch-contam" className="block text-xs font-semibold text-slate-700">
                    Kontaminasi (%)
                  </label>
                  <input
                    id="batch-contam"
                    type="number"
                    step="0.1"
                    min="0"
                    max="100"
                    required
                    value={contaminationPct}
                    onChange={(e) => setContaminationPct(e.target.value)}
                    className="num mt-1 min-h-[44px] w-full rounded-lg border border-[#7B8CA3] bg-white px-3 py-2 text-xs font-semibold text-slate-900"
                  />
                </div>

                <div>
                  <label htmlFor="batch-moisture" className="block text-xs font-semibold text-slate-700">
                    Kadar Air (%)
                  </label>
                  <input
                    id="batch-moisture"
                    type="number"
                    step="0.1"
                    min="0"
                    max="100"
                    required
                    value={moisturePct}
                    onChange={(e) => setMoisturePct(e.target.value)}
                    className="num mt-1 min-h-[44px] w-full rounded-lg border border-[#7B8CA3] bg-white px-3 py-2 text-xs font-semibold text-slate-900"
                  />
                </div>
              </div>

              <div className="grid grid-cols-1 items-center gap-3 rounded-lg border border-[#D97706] bg-[#FEF3C7] p-3 lg:grid-cols-12">
                <div className="flex items-center gap-2.5 lg:col-span-5">
                  <input
                    id="batch-b3-flag"
                    type="checkbox"
                    checked={isB3Flagged}
                    onChange={(e) => setIsB3Flagged(e.target.checked)}
                    className="h-4.5 w-4.5 rounded border-[#92400E]"
                  />
                  <label htmlFor="batch-b3-flag" className="text-xs font-bold text-[#92400E]">
                    Tandai Mengandung Limbah B3 (Blokir Non-B3)
                  </label>
                </div>
                <div className="lg:col-span-7">
                  <label htmlFor="batch-hazard-note" className="sr-only">
                    Catatan inspeksi K3
                  </label>
                  <input
                    id="batch-hazard-note"
                    type="text"
                    value={hazardNote}
                    onChange={(e) => setHazardNote(e.target.value)}
                    placeholder="Catatan inspeksi K3 (kata kunci pelarut, oli bekas, asam kuat otomatis memblokir)"
                    className="min-h-[44px] w-full rounded-lg border border-[#D97706] bg-white px-3 py-2 text-xs text-slate-900"
                  />
                </div>
              </div>

              {formFeedback && (
                <div
                  role="status"
                  className={`flex flex-wrap items-center justify-between gap-2 rounded-lg border px-3.5 py-2.5 text-xs font-semibold ${formFeedback.type === "error"
                    ? "border-[#B91C1C] bg-[#FEF2F2] text-[#991B1B]"
                    : formFeedback.type === "warning"
                      ? "border-[#D97706] bg-[#FEF3C7] text-[#92400E]"
                      : "border-[#065F46] bg-[#ECFDF5] text-[#065F46]"
                    }`}
                >
                  <span>{formFeedback.text}</span>
                  {formFeedback.createdBatchId && (
                    <Link
                      href={`/matching?batch_id=${formFeedback.createdBatchId}`}
                      className="rounded-lg bg-[#065F46] px-3 py-1.5 text-xs font-bold text-white hover:bg-[#064E3B]"
                    >
                      Cocokkan ke Mitra AI (POV 2)
                    </Link>
                  )}
                </div>
              )}

              <div className="flex justify-end">
                <button
                  type="submit"
                  disabled={submittingBatch}
                  className="inline-flex min-h-[44px] items-center justify-center rounded-lg bg-[#065F46] px-5 py-2 text-xs font-bold text-white hover:bg-[#064E3B] disabled:opacity-60"
                >
                  {submittingBatch ? "Menyimpan..." : "Catat Batch & Terbitkan QR"}
                </button>
              </div>
            </form>
          ) : (
            <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
              <form onSubmit={handleSimulateIoTPacket} className="space-y-3 lg:col-span-6">
                <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                  <div>
                    <label htmlFor="iot-device-id" className="block text-xs font-semibold text-slate-700">
                      ID Perangkat ESP32
                    </label>
                    <input
                      id="iot-device-id"
                      type="text"
                      required
                      value={iotDeviceId}
                      onChange={(e) => setIotDeviceId(e.target.value)}
                      className="mt-1 min-h-[44px] w-full rounded-lg border border-[#7B8CA3] bg-white px-3 py-2 font-mono text-xs text-slate-900"
                    />
                  </div>
                  <div>
                    <label htmlFor="iot-material" className="block text-xs font-semibold text-slate-700">
                      Material
                    </label>
                    <select
                      id="iot-material"
                      value={iotMaterial}
                      onChange={(e) => setIotMaterial(e.target.value)}
                      className="mt-1 min-h-[44px] w-full rounded-lg border border-[#7B8CA3] bg-white px-3 py-2 text-xs font-semibold text-slate-900"
                    >
                      {MATERIAL_OPTIONS.map((m) => (
                        <option key={m} value={m}>
                          {m.replaceAll("_", " ")}
                        </option>
                      ))}
                    </select>
                  </div>
                </div>

                <div className="grid grid-cols-3 gap-3">
                  <div>
                    <label htmlFor="iot-ref-weight" className="block text-xs font-semibold text-slate-700">
                      Beban (kg)
                    </label>
                    <input
                      id="iot-ref-weight"
                      type="number"
                      step="0.1"
                      min="0.5"
                      required
                      value={iotRefWeight}
                      onChange={(e) => setIotRefWeight(e.target.value)}
                      className="num mt-1 min-h-[44px] w-full rounded-lg border border-[#7B8CA3] bg-white px-3 py-2 text-xs font-semibold text-slate-900"
                    />
                  </div>
                  <div>
                    <label htmlFor="iot-moisture" className="block text-xs font-semibold text-slate-700">
                      Kadar Air (%)
                    </label>
                    <input
                      id="iot-moisture"
                      type="number"
                      step="0.1"
                      min="0"
                      max="100"
                      required
                      value={iotMoisture}
                      onChange={(e) => setIotMoisture(e.target.value)}
                      className="num mt-1 min-h-[44px] w-full rounded-lg border border-[#7B8CA3] bg-white px-3 py-2 text-xs font-semibold text-slate-900"
                    />
                  </div>
                  <div>
                    <label htmlFor="iot-contam" className="block text-xs font-semibold text-slate-700">
                      Kontam (%)
                    </label>
                    <input
                      id="iot-contam"
                      type="number"
                      step="0.1"
                      min="0"
                      max="100"
                      required
                      value={iotContam}
                      onChange={(e) => setIotContam(e.target.value)}
                      className="num mt-1 min-h-[44px] w-full rounded-lg border border-[#7B8CA3] bg-white px-3 py-2 text-xs font-semibold text-slate-900"
                    />
                  </div>
                </div>

                <button
                  type="submit"
                  disabled={sendingIot}
                  className="inline-flex min-h-[44px] w-full items-center justify-center gap-2 rounded-lg bg-[#065F46] px-4 py-2 text-xs font-bold text-white hover:bg-[#064E3B] disabled:opacity-60"
                >
                  <Radio className="h-4 w-4" aria-hidden="true" />
                  {sendingIot ? "Mengirim Paket..." : "Kirim Paket Timbangan IoT"}
                </button>

                {iotFeedback && (
                  <div
                    role="status"
                    className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-[#065F46]/40 bg-[#ECFDF5] px-3 py-2 text-xs font-semibold text-[#065F46]"
                  >
                    <span>{iotFeedback.text}</span>
                    {iotFeedback.convertedBatchId && (
                      <Link
                        href={`/matching?batch_id=${iotFeedback.convertedBatchId}`}
                        className="rounded-lg bg-[#065F46] px-2.5 py-1 text-[11px] font-bold text-white hover:bg-[#064E3B]"
                      >
                        Match AI
                      </Link>
                    )}
                  </div>
                )}
              </form>

              <div className="lg:col-span-6">
                <h2 className="text-xs font-bold text-slate-700">Log Telemetri Masuk</h2>
                {iotLogs.length === 0 ? (
                  <p className="mt-2 text-xs text-slate-600">Belum ada paket IoT diterima.</p>
                ) : (
                  <div className="mt-2 max-h-56 overflow-y-auto rounded-lg border border-[#DCE4EE] custom-scroll">
                    <table className="min-w-full divide-y divide-[#DCE4EE] text-left text-xs">
                      <thead className="bg-[#F8FAFC] text-[11px] font-bold text-slate-600">
                        <tr>
                          <th className="px-3 py-2">Perangkat</th>
                          <th className="px-3 py-2 text-right">Berat</th>
                          <th className="px-3 py-2 text-right">Latensi</th>
                          <th className="px-3 py-2 text-right">Konversi</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-[#DCE4EE] bg-white">
                        {iotLogs.map((log) => (
                          <tr key={log.id}>
                            <td className="px-3 py-2 font-mono text-[11px] text-slate-900">
                              {log.device_id}
                            </td>
                            <td className="num px-3 py-2 text-right font-semibold text-slate-900">
                              {formatNumber(log.measured_weight_kg, 2)} kg
                            </td>
                            <td className="num px-3 py-2 text-right text-slate-600">
                              {formatNumber(log.ingest_latency_ms, 1)} ms
                            </td>
                            <td className="px-3 py-2 text-right">
                              {log.converted_batch_id ? (
                                <span className="text-[11px] font-bold text-[#065F46]">Batch OK</span>
                              ) : (
                                <button
                                  type="button"
                                  disabled={convertingLogId === log.id}
                                  onClick={() => handleConvertIoTToBatch(log)}
                                  className="min-h-[44px] rounded-lg bg-[#065F46] px-3 py-2 text-[11px] font-bold text-white hover:bg-[#064E3B] disabled:opacity-50"
                                >
                                  {convertingLogId === log.id ? "..." : "Jadikan Batch"}
                                </button>
                              )}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>
            </div>
          )}
        </div>
      </section>

      {/* Clean Batch Ledger */}
      <section className="card-surface p-4 sm:p-5">
        <div className="flex items-center justify-between gap-2 pb-3 border-b border-[#DCE4EE]">
          <h2 className="text-sm font-extrabold text-slate-900">
            Daftar Batch Tercatat ({visibleBatches.length})
          </h2>
          <Link href="/matching" className="text-xs font-bold text-[#065F46] hover:underline">
            Proses ke POV 2 (AI Matcher)
          </Link>
        </div>

        {visibleBatches.length === 0 ? (
          <div className="mt-4">
            <EmptyState
              title="Belum ada batch terdaftar"
              description="Catat batch melalui form manual atau simulator IoT di atas."
            />
          </div>
        ) : (
          <div className="mt-2 overflow-x-auto">
            <table className="min-w-full divide-y divide-[#DCE4EE] text-left text-xs">
              <thead>
                <tr className="text-[11px] font-bold text-slate-600">
                  <th className="py-2.5 pr-4">Kode Batch</th>
                  <th className="py-2.5 pr-4">Pabrik Sumber</th>
                  <th className="py-2.5 pr-4">Material & Sumber</th>
                  <th className="py-2.5 pr-4 text-right">Berat</th>
                  <th className="py-2.5 pr-4 text-right">Sisa Bersih</th>
                  <th className="py-2.5 pr-4 text-right">Kontam · Air</th>
                  <th className="py-2.5 pr-4">Status</th>
                  <th className="py-2.5 text-right">Aksi</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#DCE4EE]">
                {visibleBatches.map((b) => (
                  <tr key={b.id} className={b.is_b3_flagged ? "bg-[#FEF3C7]/40" : ""}>
                    <td className="whitespace-nowrap py-3 pr-4 font-mono font-bold text-slate-900">
                      {b.batch_code}
                    </td>
                    <td
                      className="max-w-[190px] truncate py-3 pr-4 font-medium text-slate-800"
                      title={b.generator_name}
                    >
                      {b.generator_name.replace(" (Simulasi Lab)", "")}
                    </td>
                    <td className="whitespace-nowrap py-3 pr-4 text-slate-800">
                      {b.material_type.replaceAll("_", " ")} ·{" "}
                      <span className="text-slate-600">
                        {b.intake_source === "IoT_Weighing_Webhook" ? "IoT" : "Manual"}
                      </span>
                    </td>
                    <td className="num whitespace-nowrap py-3 pr-4 text-right font-bold text-slate-900">
                      {formatKg(b.weight_kg, 0)}
                    </td>
                    <td className="num whitespace-nowrap py-3 pr-4 text-right font-bold text-[#065F46]">
                      {formatKg(b.available_weight_kg, 0)}
                    </td>
                    <td className="num whitespace-nowrap py-3 pr-4 text-right text-slate-700">
                      {formatPct(b.contamination_pct)} · {formatPct(b.moisture_pct)}
                    </td>
                    <td className="whitespace-nowrap py-3 pr-4">
                      {b.is_b3_flagged ? (
                        <span
                          title={b.b3_block_reason || undefined}
                          className="inline-block rounded border border-[#D97706] bg-[#FEF3C7] px-2 py-0.5 text-[11px] font-bold text-[#92400E]"
                        >
                          Blokir B3
                        </span>
                      ) : (
                        <span
                          className={`inline-block rounded px-2 py-0.5 text-[11px] font-bold ${b.status === "Terolah"
                            ? "bg-[#ECFDF5] text-[#065F46]"
                            : "bg-slate-100 text-slate-800"
                            }`}
                        >
                          {b.status.replaceAll("_", " ")}
                        </span>
                      )}
                    </td>
                    <td className="whitespace-nowrap py-3 text-right">
                      <div className="flex justify-end gap-1.5">
                        <button
                          type="button"
                          onClick={() => setActiveQrBatch(b)}
                          className="inline-flex min-h-[44px] items-center gap-1 rounded-lg border border-[#7B8CA3] bg-white px-3 py-2 text-xs font-bold text-slate-900 hover:bg-slate-50"
                        >
                          <QrCode className="h-3.5 w-3.5" aria-hidden="true" />
                          QR
                        </button>
                        {!b.is_b3_flagged && (
                          <Link
                            href={`/matching?batch_id=${b.id}`}
                            className="inline-flex min-h-[44px] items-center rounded-lg bg-[#065F46] px-3 py-2 text-xs font-bold text-white hover:bg-[#064E3B]"
                          >
                            Match
                          </Link>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {activeQrBatch && (() => {
        const originForQr =
          typeof window !== "undefined" ? window.location.origin : "http://localhost:3000";
        const verifyBatchPath = `/verify/batch/${encodeURIComponent(activeQrBatch.qr_token)}`;
        const qrBaseQuery = `base_url=${encodeURIComponent(originForQr)}`;
        return (
          <div
            role="dialog"
            aria-modal="true"
            aria-labelledby="judul-modal-qr-batch"
            className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4"
          >
            <div className="card-surface w-full max-w-sm p-6 shadow-xl">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <h2 id="judul-modal-qr-batch" className="text-base font-extrabold text-slate-900">
                    QR Sertifikat {activeQrBatch.batch_code}
                  </h2>
                  <p className="font-mono text-[11px] text-slate-600">{activeQrBatch.qr_token}</p>
                </div>
                <button
                  type="button"
                  aria-label="Tutup dialog QR Batch"
                  onClick={() => setActiveQrBatch(null)}
                  className="inline-flex min-h-[44px] min-w-[44px] items-center justify-center rounded-lg border border-[#7B8CA3] text-slate-800 hover:bg-slate-100"
                >
                  <X className="h-4 w-4" aria-hidden="true" />
                </button>
              </div>

              <div className="mt-4 flex flex-col items-center rounded-lg border border-[#DCE4EE] bg-[#F8FAFC] p-4">
                <img
                  src={`${API_BASE_URL}/api/batches/${activeQrBatch.id}/qr?format=png&${qrBaseQuery}`}
                  alt={`Kode QR batch ${activeQrBatch.batch_code}`}
                  width={210}
                  height={210}
                  className="rounded border border-[#DCE4EE] bg-white p-2"
                />
                <p className="mt-2 text-xs font-semibold text-slate-800">
                  {formatMaterialLabel(activeQrBatch.material_type)} · {formatKg(activeQrBatch.weight_kg)}
                </p>
                <p className="text-[11px] text-slate-600">
                  {formatDateTimeId(activeQrBatch.created_at)}
                </p>
                <p className="mt-1.5 break-all text-center font-mono text-[10px] text-slate-600">
                  {originForQr}/verify/batch/{activeQrBatch.qr_token}
                </p>
              </div>

              <div className="mt-4 space-y-2.5">
                <Link
                  href={verifyBatchPath}
                  onClick={() => setActiveQrBatch(null)}
                  className="inline-flex min-h-[44px] w-full items-center justify-center gap-1.5 rounded-lg bg-[#065F46] px-3 py-2 text-xs font-bold text-white hover:bg-[#064E3B]"
                >
                  Buka Sertifikat &amp; TTD Digital
                </Link>
                <div className="grid grid-cols-2 gap-2.5">
                  <a
                    href={`${API_BASE_URL}/api/batches/${activeQrBatch.id}/qr?format=png&${qrBaseQuery}`}
                    download={`${activeQrBatch.batch_code}_QR.png`}
                    className="inline-flex min-h-[44px] items-center justify-center gap-1.5 rounded-lg border border-[#7B8CA3] bg-white px-3 py-2 text-xs font-bold text-slate-900 hover:bg-slate-50"
                  >
                    <Download className="h-4 w-4" aria-hidden="true" />
                    QR PNG
                  </a>
                  <a
                    href={`${API_BASE_URL}/api/batches/${activeQrBatch.id}/qr?format=svg&${qrBaseQuery}`}
                    download={`${activeQrBatch.batch_code}_QR.svg`}
                    className="inline-flex min-h-[44px] items-center justify-center gap-1.5 rounded-lg border border-[#7B8CA3] bg-white px-3 py-2 text-xs font-bold text-slate-900 hover:bg-slate-50"
                  >
                    <Download className="h-4 w-4" aria-hidden="true" />
                    QR SVG
                  </a>
                </div>
              </div>
            </div>
          </div>
        );
      })()}
    </div>
  );
}
