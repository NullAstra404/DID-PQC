import base64
from dataclasses import dataclass
from typing import Tuple
import time 
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature, encode_dss_signature


_CURVE_MAP = {
    "P-256": ec.SECP256R1(),
    "P-384": ec.SECP384R1(),
    "P-521": ec.SECP521R1(),
}

_HASH_MAP = {
    "sha3-256": hashes.SHA3_256(),
    "sha3-512": hashes.SHA3_512(),
}


def _b64e(b: bytes) -> str:
    return base64.b64encode(b).decode("ascii")


def _b64d(s: str) -> bytes:
    return base64.b64decode(s.encode("ascii"))


def ecc_keygen(curve_name: str) -> Tuple[str, str]:
    if curve_name not in _CURVE_MAP:
        raise ValueError(f"Unsupported curve: {curve_name}")
    priv = ec.generate_private_key(_CURVE_MAP[curve_name])
    pub = priv.public_key()

    priv_pem = priv.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    pub_pem = pub.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    return _b64e(priv_pem), _b64e(pub_pem)


def ecc_sign(curve_name: str, message_b64: str) -> Tuple [str, str]:
    priv_pem_b64, _ = ecc_keygen(curve_name)
    priv = serialization.load_pem_private_key(_b64d(priv_pem_b64), password=None)

    msg = _b64d(message_b64)
    sig_der = priv.sign(msg, ec.ECDSA(hashes.SHA256()))
    # Guardamos en base64 DER por simplicidad
    return priv_pem_b64, _b64e(sig_der)


def ecc_verify(public_key_b64: str, message_b64: str, signature_b64: str) -> bool:
    try:
        pub = serialization.load_pem_public_key(_b64d(public_key_b64))
        msg = _b64d(message_b64)
        sig = _b64d(signature_b64)
    except Exception:
        return False

    try:
        pub.verify(sig, msg, ec.ECDSA(hashes.SHA256()))
        return True
    except Exception:
        return False

def ecc_sign_with_priv(private_key_b64: str, message_b64: str) -> str:
    """
    Firma message_b64 usando una private key PEM en base64.
    Regresa signatureB64.
    """
    t0 = time.perf_counter_ns()
    priv = serialization.load_pem_private_key(_b64d(private_key_b64), password=None)
    msg = _b64d(message_b64)

    sig_der = priv.sign(msg, ec.ECDSA(hashes.SHA256()))
    t1 = time.perf_counter_ns()

    sig_b64 = _b64e(sig_der)
    return sig_b64


def ecc_pub_from_priv(private_key_b64: str) -> str:
    """
    Deriva public key PEM en base64 desde private key PEM en base64.
    """
    priv = serialization.load_pem_private_key(_b64d(private_key_b64), password=None)
    pub_pem = priv.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    return _b64e(pub_pem)
