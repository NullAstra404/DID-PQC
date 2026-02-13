import base64
import hashlib
import json
import time
import uuid
from typing import Any, Dict, Tuple, Optional

from .crypto_ecc import ecc_keygen, ecc_verify, ecc_sign_with_priv, ecc_pub_from_priv


# --------- helpers ---------

def _b64e(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")

def _b64d(s: str) -> bytes:
    return base64.b64decode(s.encode("ascii"))

def _canonical_json(obj: Any) -> bytes:
    # Canonical básico (suficiente para prototipo reproducible)
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")

def _sha3(data: bytes, alg: str) -> bytes:
    alg = (alg or "").lower()
    if alg in ["sha3-256", "sha3_256"]:
        return hashlib.sha3_256(data).digest()
    if alg in ["sha3-512", "sha3_512"]:
        return hashlib.sha3_512(data).digest()
    raise ValueError(f"Unsupported hash alg: {alg}")

def _did_from_pubkey(pub_pem_bytes: bytes, hash_alg: str) -> str:
    # did:pqc:<hash(pubkey)>
    h = _sha3(pub_pem_bytes, hash_alg)
    # para DID usamos base64url-like simple (sin padding) para que se vea limpio
    did_suffix = base64.urlsafe_b64encode(h).decode("ascii").rstrip("=")
    return f"did:pqc:{did_suffix}"

def _suite_hash(suite: Dict[str, Any]) -> Dict[str, str]:
    h = suite.get("hash") or {}
    return {
        "did": h.get("did", "sha3-256"),
        "vc": h.get("vc", "sha3-512"),
    }

# --------- DID ---------

def did_generate(suite: Dict[str, Any]) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """
    Genera:
    - DID string (derivado de pubkey)
    - DID Document mínimo
    - key material (pub/priv b64 PEM)
    Métricas: tiempos + tamaños
    """
    sigA = suite.get("sigA", {})
    hashes = _suite_hash(suite)

    if sigA.get("family") == "ECC" and sigA.get("alg") == "ECDSA":
        t0 = time.perf_counter_ns()
        priv_b64, pub_b64 = ecc_keygen(sigA.get("curve"))
        t1 = time.perf_counter_ns()

        pub_bytes = _b64d(pub_b64)
        did = _did_from_pubkey(pub_bytes, hashes["did"])

        did_doc = {
            "@context": ["https://www.w3.org/ns/did/v1"],
            "id": did,
            "verificationMethod": [{
                "id": f"{did}#key-1",
                "type": "JsonWebKey2020",  # placeholder tipo (demo)
                "controller": did,
                "publicKeyPem": pub_bytes.decode("utf-8"),
            }],
            "authentication": [f"{did}#key-1"],
            "assertionMethod": [f"{did}#key-1"],
        }

        meta = {
            "t_did_keygen_ms": (t1 - t0) / 1e6,
            "publicKey_bytes": len(pub_bytes),
            "privateKey_bytes": len(_b64d(priv_b64)),
            "hash_did": hashes["did"],
        }

        return (
            {
                "did": did,
                "didDocument": did_doc,
                "publicKeyB64": pub_b64,
                "privateKeyB64": priv_b64,
            },
            meta,
        )

    raise NotImplementedError("DID generation not implemented for this suite yet.")

# --------- VC ---------

def vc_issue(
    suite: Dict[str, Any],
    issuer_did: str,
    subject_did: str,
    claims: Dict[str, Any],
    issuer_private_key_b64: str,
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """
    Emite VC (JSON) con proof tipo "signatureValueB64".
    Firmamos hash(vcPayload) (sha3-512 por default) usando la suite.
    """
    sigA = suite.get("sigA", {})
    hashes = _suite_hash(suite)

    vc_id = f"urn:uuid:{uuid.uuid4()}"
    now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

    vc_payload = {
        "@context": ["https://www.w3.org/2018/credentials/v1"],
        "id": vc_id,
        "type": ["VerifiableCredential", "PQC-DemoVC"],
        "issuer": issuer_did,
        "issuanceDate": now,
        "credentialSubject": {
            "id": subject_did,
            **(claims or {}),
        },
    }

    payload_bytes = _canonical_json(vc_payload)
    h0 = time.perf_counter_ns()
    vc_hash = _sha3(payload_bytes, hashes["vc"])
    h1 = time.perf_counter_ns()

    # Firmamos el hash (en b64) para controlar tamaño/consistencia
    msg_b64 = _b64e(vc_hash)

    if sigA.get("family") == "ECC" and sigA.get("alg") == "ECDSA":
        s0 = time.perf_counter_ns()
        sig_b64 = ecc_sign_with_priv(issuer_private_key_b64, msg_b64)
        s1 = time.perf_counter_ns()

        # (opcional) derivar pub desde priv para consistencia interna
        issuer_pub_b64 = ecc_pub_from_priv(issuer_private_key_b64)


        # proof
        vc = {
            **vc_payload,
            "proof": {
                "type": "EcdsaSecp256r1Signature2019",  # placeholder
                "created": now,
                "proofPurpose": "assertionMethod",
                "verificationMethod": f"{issuer_did}#key-1",
                "hashAlg": hashes["vc"],
                "vcHashB64": _b64e(vc_hash),
                "signatureValueB64": sig_b64,
            }
        }

        meta = {
            "t_hash_vc_ms": (h1 - h0) / 1e6,
            "t_sign_ms": (s1 - s0) / 1e6,
            "vc_payload_bytes": len(payload_bytes),
            "vc_hash_bytes": len(vc_hash),
            "signature_bytes": len(_b64d(sig_b64)),
            "hash_vc": hashes["vc"],
            "note": "VC issue demo: ECC sign currently generates a fresh key (to be fixed with sign_with_priv).",
        }

        # regresamos el priv/pub REAL del issuer en response (aunque no lo usamos todavía)
        # y también el priv/pub usado por ecc_sign (priv_b64)
        return (
            {
                "vc": vc,
                "vcId": vc_id,
                "issuerDid": issuer_did,
                "subjectDid": subject_did,
            },
            meta,
        )

    raise NotImplementedError("VC issuance not implemented for this suite yet.")


def vc_verify(
    suite: Dict[str, Any],
    vc: Dict[str, Any],
    issuer_public_key_b64: str,
) -> Tuple[bool, Dict[str, Any]]:
    """
    Verifica:
    - recomputar hash del payload (sin proof)
    - comparar con vcHashB64
    - verificar firma sobre hash
    """
    sigA = suite.get("sigA", {})
    hashes = _suite_hash(suite)

    proof = vc.get("proof") or {}
    sig_b64 = proof.get("signatureValueB64")
    vc_hash_b64 = proof.get("vcHashB64")

    # reconstruir payload sin proof
    vc_payload = dict(vc)
    vc_payload.pop("proof", None)

    payload_bytes = _canonical_json(vc_payload)

    h0 = time.perf_counter_ns()
    vc_hash = _sha3(payload_bytes, hashes["vc"])
    h1 = time.perf_counter_ns()

    hash_matches = (vc_hash_b64 == _b64e(vc_hash))
    msg_b64 = _b64e(vc_hash)

    if sigA.get("family") == "ECC" and sigA.get("alg") == "ECDSA":
        v0 = time.perf_counter_ns()
        sig_ok = ecc_verify(issuer_public_key_b64, msg_b64, sig_b64)
        v1 = time.perf_counter_ns()

        meta = {
            "t_hash_vc_ms": (h1 - h0) / 1e6,
            "t_verify_ms": (v1 - v0) / 1e6,
            "hash_matches": hash_matches,
            "hash_vc": hashes["vc"],
        }
        return (hash_matches and sig_ok), meta

    raise NotImplementedError("VC verify not implemented for this suite yet.")
