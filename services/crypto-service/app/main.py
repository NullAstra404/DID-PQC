from functools import lru_cache
from typing import Any, Dict

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .suites import load_suites, get_available_suites
from .schemas import (
    KeygenRequest, KeygenResponse,
    SignRequest, SignResponse,
    VerifyRequest, VerifyResponse,
)

from .crypto_ecc import (
    ecc_keygen, ecc_sign, ecc_verify,
    ecc_sign_with_priv, ecc_pub_from_priv
)

# DID/VC + revocation
from .did_vc import did_generate, vc_issue, vc_verify
from .revocation import revoke_vc, is_revoked

app = FastAPI(title="Crypto Service (PQC) - DID_PQC", version="0.3.2")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# -----------------------------
# Suites: cache + reload control
# -----------------------------

@lru_cache(maxsize=1)
def _suites_data() -> Dict[str, Any]:
    return load_suites()

def _reload_suites() -> None:
    _suites_data.cache_clear()
    _suites_data()

def _get_suite(suite_id: str) -> Dict[str, Any]:
    data = _suites_data()
    for s in data.get("suites", []):
        if s.get("suiteId") == suite_id:
            return s
    raise HTTPException(status_code=404, detail=f"SuiteId not found: {suite_id}")

def _suite_alg_label(suite: Dict[str, Any]) -> str:
    a = suite.get("sigA", {}) or {}
    b = suite.get("sigB", None)
    return f"{a.get('alg')}+{b.get('alg')}" if b else f"{a.get('alg')}"

def _ensure_available(suite: Dict[str, Any], suite_id: str) -> None:
    if not suite.get("available", False):
        raise HTTPException(status_code=400, detail=f"Suite is N/A: {suite_id}")

# -----------------------------
# Basic endpoints
# -----------------------------

@app.on_event("startup")
def _startup():
    _suites_data()  # fail fast

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/suites/reload")
def suites_reload():
    try:
        _reload_suites()
        data = _suites_data()
        return {"ok": True, "count": len(data.get("suites", [])), "meta": data.get("meta", {})}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/suites")
def suites(include_na: bool = False):
    try:
        data = _suites_data()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    if include_na:
        return data

    return {
        "meta": data.get("meta", {}),
        "levels": data.get("levels", []),
        "modes": data.get("modes", []),
        "suites": get_available_suites(data),
    }

# -----------------------------
# Keygen / Sign / Verify
# -----------------------------

@app.post("/keygen", response_model=KeygenResponse)
def keygen(req: KeygenRequest):
    suite = _get_suite(req.suiteId)
    _ensure_available(suite, req.suiteId)

    sigA = suite.get("sigA", {}) or {}
    if sigA.get("family") == "ECC" and sigA.get("alg") == "ECDSA":
        priv_b64, pub_b64 = ecc_keygen(sigA.get("curve"))
        return KeygenResponse(
            suiteId=req.suiteId,
            alg=_suite_alg_label(suite),
            publicKeyB64=pub_b64,
            privateKeyB64=priv_b64,
        )

    raise HTTPException(status_code=501, detail=f"Not implemented for suite: {req.suiteId}")

@app.post("/sign", response_model=SignResponse)
def sign(req: SignRequest):
    suite = _get_suite(req.suiteId)
    _ensure_available(suite, req.suiteId)

    sigA = suite.get("sigA", {}) or {}
    if sigA.get("family") == "ECC" and sigA.get("alg") == "ECDSA":
        if req.privateKeyB64:
            sig_b64 = ecc_sign_with_priv(req.privateKeyB64, req.messageB64)
            pub_b64 = ecc_pub_from_priv(req.privateKeyB64)
            priv_b64 = req.privateKeyB64
            key_provided = True
        else:
            priv_b64, sig_b64 = ecc_sign(sigA.get("curve"), req.messageB64)
            pub_b64 = ecc_pub_from_priv(priv_b64)
            key_provided = False

        return SignResponse(
            suiteId=req.suiteId,
            alg=_suite_alg_label(suite),
            signatureB64=sig_b64,
            publicKeyB64=pub_b64,
            privateKeyB64=priv_b64,
            meta={"note": "ECC sign OK", "keyProvided": key_provided},
        )

    raise HTTPException(status_code=501, detail=f"Not implemented for suite: {req.suiteId}")

@app.post("/verify", response_model=VerifyResponse)
def verify(req: VerifyRequest):
    suite = _get_suite(req.suiteId)
    _ensure_available(suite, req.suiteId)

    sigA = suite.get("sigA", {}) or {}
    if sigA.get("family") == "ECC" and sigA.get("alg") == "ECDSA":
        ok = ecc_verify(req.publicKeyB64, req.messageB64, req.signatureB64)
        return VerifyResponse(
            suiteId=req.suiteId,
            alg=_suite_alg_label(suite),
            valid=ok,
            meta={"note": "ECC verify OK"},
        )

    raise HTTPException(status_code=501, detail=f"Not implemented for suite: {req.suiteId}")

# -----------------------------
# DID + VC + Revocation endpoints
# -----------------------------

@app.post("/did/generate")
def did_generate_ep(payload: dict):
    suite_id = payload.get("suiteId")
    if not suite_id:
        raise HTTPException(status_code=400, detail="suiteId is required")

    suite = _get_suite(suite_id)
    _ensure_available(suite, suite_id)
    return did_generate(suite)

@app.post("/vc/issue")
def vc_issue_ep(payload: dict):
    suite_id = payload.get("suiteId")
    issuer_did = payload.get("issuerDid")
    subject_did = payload.get("subjectDid")
    claims = payload.get("claims", {})
    issuer_priv = payload.get("issuerPrivateKeyB64")

    if not suite_id or not issuer_did or not subject_did or not issuer_priv:
        raise HTTPException(
            status_code=400,
            detail="suiteId, issuerDid, subjectDid, issuerPrivateKeyB64 are required"
        )

    suite = _get_suite(suite_id)
    _ensure_available(suite, suite_id)

    return vc_issue(
        suite=suite,
        issuer_did=issuer_did,
        subject_did=subject_did,
        claims=claims,
        issuer_private_key_b64=issuer_priv,
    )

@app.post("/vc/verify")
def vc_verify_ep(payload: dict):
    suite_id = payload.get("suiteId")
    vc = payload.get("vc")
    issuer_pub = payload.get("issuerPublicKeyB64")

    if not suite_id or vc is None or not issuer_pub:
        raise HTTPException(status_code=400, detail="suiteId, vc, issuerPublicKeyB64 are required")

    suite = _get_suite(suite_id)
    _ensure_available(suite, suite_id)

    res = vc_verify(suite=suite, vc=vc, issuer_public_key_b64=issuer_pub)

    vc_id = res.get("vcId")
    if not vc_id and isinstance(vc, dict):
        vc_id = vc.get("id") or vc.get("vcId")

    revoked = bool(is_revoked(vc_id)) if vc_id else False
    res["revoked"] = revoked
    if revoked:
        res["valid"] = False

    return res

@app.post("/vc/revoke")
def vc_revoke_ep(payload: dict):
    vc_id = payload.get("vcId") or payload.get("id")
    reason = payload.get("reason", "unspecified")
    if not vc_id:
        raise HTTPException(status_code=400, detail="vcId is required")

    return revoke_vc(vc_id=vc_id, reason=reason)

