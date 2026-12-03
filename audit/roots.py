"""Parse a PEM root bundle into a lookup table keyed by normalized subject DN."""

import re
import subprocess


def normalize_dn(dn: str) -> str:
    parts = [p.strip().lower() for p in (dn or "").split(",") if p.strip()]
    parts = [re.sub(r"\s*=\s*", "=", re.sub(r"\s+", " ", p)) for p in parts]
    return ",".join(sorted(parts))


def parse_bundle(pem_text: str) -> dict[str, dict]:
    blocks = re.findall(r"-----BEGIN CERTIFICATE-----.*?-----END CERTIFICATE-----", pem_text, re.S)
    bundle: dict[str, dict] = {}
    for block in blocks:
        out = subprocess.run(
            ["openssl", "x509", "-noout", "-subject", "-enddate", "-text"],
            input=block.encode(), capture_output=True,
        ).stdout.decode("utf-8", "replace")
        m_subj = re.search(r"^subject=(.+)$", out, re.M)
        if not m_subj:
            continue
        subject = m_subj.group(1).strip()
        m_alg = re.search(r"Signature Algorithm:\s+(\S+)", out)
        m_end = re.search(r"notAfter=(.+)$", out, re.M)
        m_cn = re.search(r"CN\s*=\s*([^,\n]+)", subject)
        m_org = re.search(r"O\s*=\s*([^,\n]+)", subject)
        bundle[normalize_dn(subject)] = {
            "cn": m_cn.group(1).strip() if m_cn else "?",
            "org": m_org.group(1).strip() if m_org else "?",
            "sigalg": m_alg.group(1) if m_alg else "unknown",
            "not_after": m_end.group(1).strip() if m_end else "?",
        }
    return bundle


def find_root(dn_candidates: list[str], bundle: dict) -> dict | None:
    for dn in dn_candidates:
        hit = bundle.get(normalize_dn(dn))
        if hit:
            return hit
    return None
