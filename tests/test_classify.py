from audit.classify import is_pq_signature, sig_family

def test_pq_by_name_and_oid():
    assert is_pq_signature("ML-DSA-65") and is_pq_signature("mldsa44")
    assert is_pq_signature("2.16.840.1.101.3.4.3.17") and is_pq_signature("SLH-DSA-SHA2-128s")
    assert is_pq_signature("id-ml-dsa-65 (2.16.840.1.101.3.4.3.18)")

def test_classical_and_unknown():
    assert not is_pq_signature("ecdsa-with-SHA384") and not is_pq_signature("sha256WithRSAEncryption")
    assert sig_family("ecdsa-with-SHA384") == "ECDSA"
    assert sig_family("sha384WithRSAEncryption") == "RSA"
    assert sig_family("ML-DSA-87") == "ML-DSA" and sig_family("SLH-DSA-SHAKE-256s") == "SLH-DSA"
    assert sig_family("weird-thing") == "unknown"
