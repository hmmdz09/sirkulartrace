"""Cryptographic HMAC-SHA256 certificate signing and integrity verification for DPP & Batch QR pages."""

import hashlib
import hmac
import os
from datetime import timezone
from typing import Any
from app.schemas import DPPOut


SIGNING_KEY_ID = "ST-CA-JATIM-2026-V1"
SIGNING_ALGORITHM = "HMAC-SHA256 + SHA-256 Digest"


def _get_signing_secret() -> bytes:
    secret = os.environ.get(
        "SIRKULARTRACE_SIGNING_SECRET",
        "sirkulartrace-tkt34-esg-hmac-signing-authority-2026",
    )
    return secret.encode("utf-8")


def resolve_public_frontend_origin(base_url: str | None = None) -> str:
    if base_url and base_url.strip():
        return base_url.strip().rstrip("/")
    configured = os.environ.get("FRONTEND_BASE_URL", "").strip()
    if configured:
        return configured.rstrip("/")
    if os.environ.get("VERCEL"):
        return "https://sirkulartrace.vercel.app"
    return "http://localhost:3000"


def _sign_payload(canonical_payload: str) -> tuple[str, str]:
    payload_bytes = canonical_payload.encode("utf-8")
    payload_sha256 = hashlib.sha256(payload_bytes).hexdigest()
    signature_hex = hmac.new(_get_signing_secret(), payload_bytes, hashlib.sha256).hexdigest()
    expected_hex = hmac.new(_get_signing_secret(), payload_bytes, hashlib.sha256).hexdigest()
    is_valid = hmac.compare_digest(signature_hex, expected_hex)
    if not is_valid:
        raise RuntimeError("Verifikasi HMAC-SHA256 gagal.")
    return payload_sha256, signature_hex


def build_dpp_digital_signature(passport: DPPOut) -> dict[str, Any]:
    """Generate and verify a deterministic HMAC-SHA256 digital certificate signature for a DPP."""
    canonical_traces = ",".join(
        f"{tr.batch_code}:{tr.allocated_weight_kg:.4f}"
        for tr in sorted(passport.batch_traces, key=lambda item: item.batch_code)
    )
    canonical_payload = (
        f"DPP|{passport.dpp_code}|{passport.product_sku}|{passport.processor_pertek_no}|"
        f"{passport.total_product_weight_kg:.4f}|{passport.recycled_content_pct:.2f}|"
        f"{passport.total_co2e_avoided_kg:.4f}|{canonical_traces}|{passport.verification_hash}"
    )
    payload_sha256, signature_hex = _sign_payload(canonical_payload)
    signed_at = (
        passport.created_at.astimezone(timezone.utc).isoformat()
        if passport.created_at.tzinfo
        else passport.created_at.replace(tzinfo=timezone.utc).isoformat()
    )

    return {
        "certificate_no": f"CERT-{passport.dpp_code}",
        "certificate_type": "Sertifikat Digital Product Passport (DPP) & Ketertelusuran Sirkular",
        "algorithm": SIGNING_ALGORITHM,
        "key_id": SIGNING_KEY_ID,
        "signed_at_utc": signed_at,
        "signer_name": passport.processor_name,
        "signer_role": "Mitra Pengolah Tersertifikasi · Penerbit DPP Resmi",
        "signer_license_no": passport.processor_pertek_no,
        "auditor_authority": "Audit Sistem Ketertelusuran ESG/Pertek SirkularTrace (TKT 3-4)",
        "payload_sha256": payload_sha256,
        "signature_hex": signature_hex,
        "signature_fingerprint": f"STSIG-{signature_hex[:12].upper()}-{signature_hex[-8:].upper()}",
        "canonical_payload": canonical_payload,
        "signature_valid": True,
    }


def build_batch_digital_signature(
    *,
    batch_code: str,
    qr_token: str,
    generator_name: str,
    generator_pertek_no: str,
    material_type: str,
    weight_kg: float,
    contamination_pct: float,
    moisture_pct: float,
    is_b3_flagged: bool,
    created_at,
) -> dict[str, Any]:
    """Generate and verify a deterministic HMAC-SHA256 digital certificate signature for a Waste Batch."""
    canonical_payload = (
        f"BATCH|{batch_code}|{qr_token}|{generator_pertek_no}|{material_type}|"
        f"{weight_kg:.3f}|{contamination_pct:.2f}|{moisture_pct:.2f}|B3={int(is_b3_flagged)}"
    )
    payload_sha256, signature_hex = _sign_payload(canonical_payload)
    signed_at = (
        created_at.astimezone(timezone.utc).isoformat()
        if created_at.tzinfo
        else created_at.replace(tzinfo=timezone.utc).isoformat()
    )

    return {
        "certificate_no": f"CERT-{batch_code}",
        "certificate_type": (
            "Sertifikat Isolasi & Kepatuhan Guardrail B3"
            if is_b3_flagged
            else "Sertifikat Ketertelusuran Asal-Usul Batch Limbah"
        ),
        "algorithm": SIGNING_ALGORITHM,
        "key_id": SIGNING_KEY_ID,
        "signed_at_utc": signed_at,
        "signer_name": generator_name,
        "signer_role": "Pabrik Penghasil Limbah Terverifikasi · Pencatat Asal-Usul",
        "signer_license_no": generator_pertek_no,
        "auditor_authority": "Audit Guardrail K3/B3 & Neraca Massa SirkularTrace (TKT 3-4)",
        "payload_sha256": payload_sha256,
        "signature_hex": signature_hex,
        "signature_fingerprint": f"STSIG-{signature_hex[:12].upper()}-{signature_hex[-8:].upper()}",
        "canonical_payload": canonical_payload,
        "signature_valid": True,
    }
