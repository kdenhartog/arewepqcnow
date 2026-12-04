"""Parse a PEM root bundle into a lookup table keyed by normalized subject DN."""

import re
import subprocess

_CURVE_RE = re.compile(r"NIST CURVE:\s*(P-\d+)|ASN1 OID:\s*(prime256v1|secp256r1|secp384r1)")
_CURVE_ALIASES = {"prime256v1": "P-256", "secp256r1": "P-256", "secp384r1": "P-384"}


def curve_of(cert_text: str) -> str | None:
    """Named EC curve of a cert's key from `openssl x509 -text` output; None for RSA/unknown."""
    m = _CURVE_RE.search(cert_text or "")
    if not m:
        return None
    return m.group(1) or _CURVE_ALIASES[m.group(2)]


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
        m_ski = re.search(r"Subject Key Identifier:\s*\n\s*([0-9A-F:]+)", out)
        m_alg = re.search(r"Signature Algorithm:\s+(\S+)", out)
        m_end = re.search(r"notAfter=(.+)$", out, re.M)
        m_cn = re.search(r"CN\s*=\s*([^,\n]+)", subject)
        m_org = re.search(r"O\s*=\s*([^,\n]+)", subject)
        curve = curve_of(out)
        bundle[normalize_dn(subject)] = {
            "cn": m_cn.group(1).strip() if m_cn else "?",
            "org": m_org.group(1).strip() if m_org else "?",
            "sigalg": m_alg.group(1) if m_alg else "unknown",
            "not_after": m_end.group(1).strip() if m_end else "?",
            "ski": m_ski.group(1).replace(":", "").lower() if m_ski else None,
            "curve": curve,
            "p256": curve == "P-256",
        }
    return bundle


def find_root(dn_candidates: list[str], bundle: dict,
              keyid_candidates: list[str] = ()) -> dict | None:
    for dn in dn_candidates:
        hit = bundle.get(normalize_dn(dn))
        if hit:
            return hit
    # Servers often omit the root from the chain; the last certificate's
    # Authority Key Identifier then names the root's Subject Key Identifier.
    for keyid in keyid_candidates:
        if not keyid:
            continue
        keyid = keyid.replace(":", "").lower()
        for entry in bundle.values():
            if entry.get("ski") and entry["ski"] == keyid:
                return entry
    return None
