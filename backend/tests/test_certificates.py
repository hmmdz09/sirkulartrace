"""Tests for scannable web QR URLs, HMAC-SHA256 digital signatures, and ReportLab PDF certificates."""

import pytest
import httpx


@pytest.mark.asyncio
async def test_qr_web_urls_digital_signatures_and_pdf_certificates(async_client: httpx.AsyncClient):
    # 1. Verify seeded DPP certificate endpoint + digital signature proof
    dpps = (await async_client.get("/api/dpp")).json()
    assert len(dpps) >= 1
    dpp = dpps[0]

    dpp_verify_resp = await async_client.get(f"/api/verify/{dpp['verification_hash']}")
    assert dpp_verify_resp.status_code == 200
    dpp_cert = dpp_verify_resp.json()
    assert dpp_cert["verified"] is True
    sig = dpp_cert["digital_signature"]
    assert sig["signature_valid"] is True
    assert sig["certificate_no"] == f"CERT-{dpp['dpp_code']}"
    assert len(sig["signature_hex"]) == 64
    assert len(sig["payload_sha256"]) == 64
    assert sig["signer_license_no"] == dpp["processor_pertek_no"]

    # 2. Verify DPP signed PDF certificate export
    dpp_pdf_resp = await async_client.get(
        f"/api/verify/{dpp['verification_hash']}/certificate/pdf",
        params={"base_url": "https://sirkulartrace.vercel.app"},
    )
    assert dpp_pdf_resp.status_code == 200
    assert "application/pdf" in dpp_pdf_resp.headers.get("content-type", "")
    assert dpp_pdf_resp.content[:5] == b"%PDF-"
    assert len(dpp_pdf_resp.content) > 2500

    # 3. Verify Batch QR encodes web certificate URL and /api/verify/batch/{qr_token} returns signed certificate
    batches = (await async_client.get("/api/batches")).json()
    assert len(batches) >= 1
    batch = batches[0]

    batch_qr_svg = await async_client.get(
        f"/api/batches/{batch['id']}/qr",
        params={"format": "svg", "base_url": "https://sirkulartrace.vercel.app"},
    )
    assert batch_qr_svg.status_code == 200
    assert "image/svg+xml" in batch_qr_svg.headers.get("content-type", "")

    batch_verify_resp = await async_client.get(f"/api/verify/batch/{batch['qr_token']}")
    assert batch_verify_resp.status_code == 200
    batch_cert = batch_verify_resp.json()
    assert batch_cert["verified"] is True
    assert batch_cert["batch"]["batch_code"] == batch["batch_code"]
    assert batch_cert["digital_signature"]["signature_valid"] is True
    assert batch_cert["digital_signature"]["certificate_no"] == f"CERT-{batch['batch_code']}"
    assert len(batch_cert["digital_signature"]["signature_hex"]) == 64

    # 4. Verify Batch signed PDF certificate export
    batch_pdf_resp = await async_client.get(
        f"/api/verify/batch/{batch['qr_token']}/certificate/pdf",
        params={"base_url": "https://sirkulartrace.vercel.app"},
    )
    assert batch_pdf_resp.status_code == 200
    assert "application/pdf" in batch_pdf_resp.headers.get("content-type", "")
    assert batch_pdf_resp.content[:5] == b"%PDF-"
    assert len(batch_pdf_resp.content) > 2000
