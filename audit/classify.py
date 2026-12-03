"""Classification of X.509 signature algorithm strings, PQ vs classical."""

_MLDSA_MARKERS = ("mldsa", "ml-dsa", "dilithium", "2.16.840.1.101.3.4.3.17",
                  "2.16.840.1.101.3.4.3.18", "2.16.840.1.101.3.4.3.19")
_SLHDSA_MARKERS = ("slh", "sphincs", "2.16.840.1.101.3.4.3.20", "2.16.840.1.101.3.4.3.21")


def sig_family(sigalg: str) -> str:
    """Map a signature algorithm string/OID to ML-DSA|SLH-DSA|RSA|ECDSA|unknown."""
    s = (sigalg or "").lower()
    if any(m in s for m in _MLDSA_MARKERS):
        return "ML-DSA"
    if any(m in s for m in _SLHDSA_MARKERS):
        return "SLH-DSA"
    if "rsa" in s:
        return "RSA"
    if "ecdsa" in s:
        return "ECDSA"
    return "unknown"


def is_pq_signature(sigalg: str) -> bool:
    """True when the signature algorithm is post-quantum (ML-DSA or SLH-DSA)."""
    return sig_family(sigalg) in ("ML-DSA", "SLH-DSA")
