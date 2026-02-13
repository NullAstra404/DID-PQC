from pydantic import BaseModel, Field
from typing import Optional, Dict, Any


class KeygenRequest(BaseModel):
    suiteId: str


class KeygenResponse(BaseModel):
    suiteId: str
    alg: str
    publicKeyB64: str
    privateKeyB64: str


class SignRequest(BaseModel):
    suiteId: str
    messageB64: str = Field(..., description="Mensaje (bytes) en base64")
    privateKeyB64: Optional[str] = Field(None, description="PrivKey en base64 (si ya existe)")


class SignResponse(BaseModel):
    suiteId: str
    alg: str
    signatureB64: str
    publicKeyB64: Optional[str] = None
    privateKeyB64: Optional[str] = None
    meta: Dict[str, Any] = {}


class VerifyRequest(BaseModel):
    suiteId: str
    messageB64: str
    signatureB64: str
    publicKeyB64: str


class VerifyResponse(BaseModel):
    suiteId: str
    alg: str
    valid: bool
    meta: Dict[str, Any] = {}
from typing import Optional, Dict, Any

class DidGenerateRequest(BaseModel):
    suiteId: str

class DidGenerateResponse(BaseModel):
    suiteId: str
    did: str
    didDocument: Dict[str, Any]
    publicKeyB64: str
    privateKeyB64: str
    meta: Optional[Dict[str, Any]] = None

class VCIssueRequest(BaseModel):
    suiteId: str
    issuerDid: str
    subjectDid: str
    claims: Dict[str, Any] = {}
    issuerPrivateKeyB64: str  # para flujo real (aunque en demo aún no se usa)

class VCIssueResponse(BaseModel):
    suiteId: str
    vcId: str
    vc: Dict[str, Any]
    meta: Optional[Dict[str, Any]] = None

class VCVerifyRequest(BaseModel):
    suiteId: str
    vc: Dict[str, Any]
    issuerPublicKeyB64: str

class VCVerifyResponse(BaseModel):
    suiteId: str
    vcId: str
    valid: bool
    revoked: bool
    meta: Optional[Dict[str, Any]] = None

class VCRevokeRequest(BaseModel):
    vcId: str
    reason: str = ""

class VCRevokeResponse(BaseModel):
    vcId: str
    revoked: bool
    timestamp: Optional[str] = None
    reason: Optional[str] = ""
    meta: Optional[Dict[str, Any]] = None
