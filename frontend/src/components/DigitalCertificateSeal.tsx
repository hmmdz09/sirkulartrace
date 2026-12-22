"use client";

import React from "react";
import { CheckCircle2, KeyRound, ShieldCheck } from "lucide-react";
import { DigitalSignatureProof } from "@/lib/api";
import { formatDateTimeId } from "@/lib/format";

export function DigitalCertificateSeal({
  signature,
  qrImageUrl,
  verifyUrl,
}: {
  signature: DigitalSignatureProof;
  qrImageUrl: string;
  verifyUrl: string;
}) {
  return (
    <section
      aria-labelledby="judul-ttd-digital"
      className="card-surface overflow-hidden border-2 border-[#065F46]/35 bg-white"
    >
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#065F46]/20 bg-[#ECFDF5] px-5 py-3">
        <div className="flex items-center gap-2 text-xs font-extrabold text-[#065F46]">
          <ShieldCheck className="h-4 w-4 shrink-0" aria-hidden="true" />
          <h2 id="judul-ttd-digital">
            Tanda Tangan Digital &amp; Cap Sertifikat Elektronik
          </h2>
        </div>

        <span className="inline-flex items-center gap-1 rounded bg-[#065F46] px-2.5 py-1 text-[11px] font-bold text-white">
          <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
          {signature.signature_valid ? "TTD DIGITAL VALID" : "TTD TIDAK VALID"}
        </span>
      </div>

      <div className="grid grid-cols-1 gap-5 p-5 md:grid-cols-[1fr_auto]">
        <div className="space-y-3">
          <div className="grid grid-cols-1 gap-2.5 text-xs sm:grid-cols-2">
            <div className="rounded-lg border border-[#DCE4EE] bg-[#F8FAFC] p-3">
              <p className="text-[11px] font-semibold text-slate-600">No. Sertifikat</p>
              <p className="mt-0.5 font-mono font-bold text-slate-900">
                {signature.certificate_no}
              </p>
            </div>
            <div className="rounded-lg border border-[#DCE4EE] bg-[#F8FAFC] p-3">
              <p className="text-[11px] font-semibold text-slate-600">Waktu Penandatanganan</p>
              <p className="mt-0.5 font-semibold text-slate-900">
                {formatDateTimeId(signature.signed_at_utc)}
              </p>
            </div>
            <div className="rounded-lg border border-[#DCE4EE] bg-[#F8FAFC] p-3">
              <p className="text-[11px] font-semibold text-slate-600">
                Ditandatangani Secara Elektronik Oleh
              </p>
              <p className="mt-0.5 font-extrabold text-[#065F46]">
                {signature.signer_name.replace(" (Simulasi Lab)", "")}
              </p>
              <p className="mt-0.5 text-[11px] text-slate-600">{signature.signer_role}</p>
            </div>
            <div className="rounded-lg border border-[#DCE4EE] bg-[#F8FAFC] p-3">
              <p className="text-[11px] font-semibold text-slate-600">
                Registrasi Pertek &amp; Otoritas Audit
              </p>
              <p className="mt-0.5 font-mono text-[11px] font-bold text-slate-900">
                {signature.signer_license_no}
              </p>
              <p className="mt-0.5 text-[11px] text-slate-600">
                {signature.auditor_authority}
              </p>
            </div>
          </div>

          <div className="rounded-lg border border-[#DCE4EE] bg-[#F8FAFC] p-3 text-xs">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="inline-flex items-center gap-1.5 font-bold text-slate-800">
                <KeyRound className="h-3.5 w-3.5 text-[#065F46]" aria-hidden="true" />
                {signature.algorithm}
              </span>
              <span className="font-mono text-[11px] font-semibold text-slate-600">
                Key ID: {signature.key_id}
              </span>
            </div>
            <p className="mt-1.5 font-mono text-[11px] font-bold text-[#065F46]">
              ID Tanda Tangan: {signature.signature_fingerprint}
            </p>
          </div>

          <details className="rounded-lg border border-[#DCE4EE] bg-white">
            <summary className="flex min-h-[44px] cursor-pointer items-center justify-between px-3 py-2 text-xs font-bold text-slate-800 hover:bg-slate-50">
              <span>Lihat Bukti Kriptografi (Signature Hex &amp; Payload Kanonik)</span>
              <span className="font-mono text-[11px] text-slate-600">HMAC-SHA256</span>
            </summary>
            <div className="space-y-2 border-t border-[#DCE4EE] bg-[#F8FAFC] p-3 text-[11px]">
              <div>
                <p className="font-semibold text-slate-600">Signature HMAC-SHA256 (Hex):</p>
                <code className="mt-0.5 block break-all font-mono text-slate-900">
                  {signature.signature_hex}
                </code>
              </div>
              <div>
                <p className="font-semibold text-slate-600">Digest Payload SHA-256:</p>
                <code className="mt-0.5 block break-all font-mono text-slate-900">
                  {signature.payload_sha256}
                </code>
              </div>
              <div>
                <p className="font-semibold text-slate-600">Canonical Signed Payload:</p>
                <code className="mt-0.5 block break-all font-mono text-slate-700">
                  {signature.canonical_payload}
                </code>
              </div>
            </div>
          </details>
        </div>

        {/* Official Electronic Stamp & QR Verification Seal */}
        <div className="flex flex-col items-center justify-between gap-3 rounded-xl border border-[#065F46]/30 bg-[#ECFDF5]/60 p-4 md:w-[220px]">
          <div className="flex flex-col items-center text-center">
            <svg
              viewBox="0 0 180 180"
              className="h-28 w-28"
              role="img"
              aria-label={`Stempel TTD Digital ${signature.signature_fingerprint}`}
            >
              <circle
                cx="90"
                cy="90"
                r="82"
                fill="#FFFFFF"
                stroke="#065F46"
                strokeWidth="3"
              />
              <circle
                cx="90"
                cy="90"
                r="73"
                fill="none"
                stroke="#065F46"
                strokeWidth="1.2"
                strokeDasharray="4 3"
              />
              <rect
                x="22"
                y="67"
                width="136"
                height="46"
                rx="6"
                fill="#ECFDF5"
                stroke="#065F46"
                strokeWidth="2"
              />
              <text
                x="90"
                y="40"
                textAnchor="middle"
                fill="#065F46"
                fontSize="10.5"
                fontWeight="800"
                fontFamily="sans-serif"
                letterSpacing="1.1"
              >
                SIRKULARTRACE
              </text>
              <text
                x="90"
                y="86"
                textAnchor="middle"
                fill="#065F46"
                fontSize="11.5"
                fontWeight="800"
                fontFamily="sans-serif"
              >
                TTD DIGITAL
              </text>
              <text
                x="90"
                y="103"
                textAnchor="middle"
                fill="#0F172A"
                fontSize="9.5"
                fontWeight="700"
                fontFamily="monospace"
              >
                TERVERIFIKASI
              </text>
              <text
                x="90"
                y="134"
                textAnchor="middle"
                fill="#475569"
                fontSize="8.5"
                fontWeight="700"
                fontFamily="monospace"
              >
                {signature.key_id}
              </text>
              <text
                x="90"
                y="149"
                textAnchor="middle"
                fill="#065F46"
                fontSize="8.5"
                fontWeight="800"
                fontFamily="monospace"
              >
                {signature.signature_fingerprint.slice(0, 18)}
              </text>
            </svg>

            <p className="mt-1 text-[11px] font-extrabold text-[#065F46]">
              Disahkan Secara Elektronik
            </p>
          </div>

          <div className="flex flex-col items-center rounded-lg border border-[#DCE4EE] bg-white p-2.5 text-center">
            <img
              src={qrImageUrl}
              alt={`Kode QR Sertifikat ${signature.certificate_no}`}
              width={108}
              height={108}
              className="rounded border border-slate-200 bg-white p-1"
            />
            <span className="mt-1.5 max-w-[180px] break-all font-mono text-[9.5px] text-slate-600">
              {verifyUrl}
            </span>
          </div>
        </div>
      </div>
    </section>
  );
}
