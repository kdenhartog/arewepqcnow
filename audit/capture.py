"""Capture a TLS server's certificate chain with openssl s_client."""

import re
import subprocess

from .roots import curve_of

_PEM_RE = re.compile(r"-----BEGIN CERTIFICATE-----.*?-----END CERTIFICATE-----", re.S)


def parse_chain(raw: str) -> dict | None:
    blocks = _PEM_RE.findall(raw or "")
    if not blocks:
        return None

    leaf = subprocess.run(
        ["openssl", "x509", "-noout", "-issuer", "-fingerprint", "-sha256", "-text"],
        input=blocks[0].encode(), capture_output=True,
    ).stdout.decode("utf-8", "replace")
    leaf_fp = re.search(r"sha256 Fingerprint=([0-9A-F:]+)", leaf)
    leaf_issuer = re.search(r"^issuer=(.+)$", leaf, re.M)
    m_aki = re.search(r"Authority Key Identifier:\s*\n\s*(?:keyid:)?\s*([0-9A-F:]+)", leaf)
    leaf_aki = m_aki.group(1).replace(":", "").lower() if m_aki else None
    m_kem = re.search(r"Negotiated TLS1\.3 group:\s*(\S+)", raw)
    kem = m_kem.group(1) if m_kem else None

    certs = []
    for block in blocks:
        out = subprocess.run(
            ["openssl", "x509", "-noout", "-subject", "-text"],
            input=block.encode(), capture_output=True,
        ).stdout.decode("utf-8", "replace")
        m_subj = re.search(r"^subject=(.+)$", out, re.M)
        m_aki = re.search(r"Authority Key Identifier:\s*\n\s*(?:keyid:)?\s*([0-9A-F:]+)", out)
        certs.append({
            "subject": m_subj.group(1).strip() if m_subj else None,
            "aki": m_aki.group(1).replace(":", "").lower() if m_aki else None,
            "curve": curve_of(out),
        })

    last = subprocess.run(
        ["openssl", "x509", "-noout", "-subject", "-issuer"],
        input=blocks[-1].encode(), capture_output=True,
    ).stdout.decode("utf-8", "replace")
    m_subj = re.search(r"^subject=(.+)$", last, re.M)
    m_issuer = re.search(r"^issuer=(.+)$", last, re.M)

    return {
        "chain_len": len(blocks),
        "leaf_sha256": leaf_fp.group(1).replace(":", "").lower() if leaf_fp else None,
        "leaf_issuer_dn": leaf_issuer.group(1).strip() if leaf_issuer else None,
        "leaf_aki": leaf_aki,
        "kem": kem,
        "certs": certs,
        "last_subject_dn": m_subj.group(1).strip() if m_subj else None,
        "last_issuer_dn": m_issuer.group(1).strip() if m_issuer else None,
    }


def capture_chain(host: str, timeout: float = 12.0) -> dict:
    try:
        proc = subprocess.run(
            ["openssl", "s_client", "-connect", f"{host}:443", "-servername", host, "-showcerts"],
            input=b"", capture_output=True, timeout=timeout,
        )
        raw = proc.stdout.decode("utf-8", "replace")
    except (subprocess.TimeoutExpired, OSError):
        return {"host": host, "status": "error"}
    parsed = parse_chain(raw)
    if not parsed:
        return {"host": host, "status": "no-tls"}
    return {"host": host, "status": "ok", **parsed}
