"use client";

import React from "react";
import { DigitalSignatureProof } from "@/lib/api";

export interface CertificateRowItem {
  label: string;
  value: React.ReactNode;
}

export function SimpleCertificateCard({
  headerTitle,
  statusLabel,
  isWarning = false,
  rows,
  pdfUrl,
  pdfFilename,
  secondaryAction,
  signature,
}: {
  headerTitle: string;
  statusLabel: string;
  isWarning?: boolean;
  rows: CertificateRowItem[];
  pdfUrl: string;
  pdfFilename: string;
  secondaryAction?: React.ReactNode;
  signature: DigitalSignatureProof;
}) {
  return (
    <div className="mx-auto max-w-xl space-y-4">
      <section className="gsap-panel card-surface overflow-hidden">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 bg-[#F8FAFC] px-6 py-4">
          <h1 className="text-sm font-extrabold text-slate-900">{headerTitle}</h1>
          <span
            className={`inline-flex items-center rounded-full px-3 py-1 text-[11px] font-bold ${
              isWarning
                ? "bg-[#FEF3C7] text-[#92400E]"
                : "bg-[#ECFDF5] text-[#065F46]"
            }`}
          >
            {statusLabel}
          </span>
        </div>

        <dl className="divide-y divide-slate-100 px-6">
          {rows.map((row) => (
            <div
              key={row.label}
              className="gsap-row grid grid-cols-1 gap-1 py-3 text-[13px] sm:grid-cols-[175px_1fr] sm:items-baseline sm:gap-2"
            >
              <dt className="font-medium text-slate-600">{row.label}</dt>
              <dd className="num font-semibold text-slate-900">
                <span className="mr-1.5 hidden text-slate-400 sm:inline">:</span>
                {row.value}
              </dd>
            </div>
          ))}
        </dl>

        <div className="flex flex-wrap items-center justify-between gap-2.5 border-t border-slate-100 bg-[#F8FAFC] px-6 py-4">
          <a
            href={pdfUrl}
            download={pdfFilename}
            className="inline-flex min-h-[44px] items-center justify-center rounded-full bg-[#065F46] px-5 py-2 text-xs font-bold text-white transition-colors hover:bg-[#064E3B]"
          >
            Unduh Sertifikat (PDF)
          </a>

          {secondaryAction}
        </div>
      </section>

      <details className="gsap-panel card-surface overflow-hidden">
        <summary className="flex min-h-[44px] cursor-pointer items-center justify-between px-6 py-3 text-xs font-bold text-slate-700 hover:bg-slate-50">
          <span>Bukti Kriptografi TTD Digital</span>
          <span className="num text-[11px] font-semibold text-[#065F46]">
            {signature.signature_valid ? "HMAC-SHA256 Valid" : "Tidak Valid"}
          </span>
        </summary>
        <div className="space-y-2 border-t border-slate-100 bg-[#F8FAFC] px-6 py-4 text-xs text-slate-700">
          <p className="num break-all">
            <span className="font-semibold text-slate-900">ID Tanda Tangan:</span>{" "}
            {signature.signature_fingerprint} ({signature.key_id})
          </p>
          <p className="num break-all">
            <span className="font-semibold text-slate-900">Signature Hex:</span>{" "}
            {signature.signature_hex}
          </p>
          <p className="num break-all">
            <span className="font-semibold text-slate-900">Digest SHA-256:</span>{" "}
            {signature.payload_sha256}
          </p>
        </div>
      </details>
    </div>
  );
}
