# app/crypto_pqc_openssl.py
from __future__ import annotations

import base64
import os
import subprocess
import tempfile
import time
from dataclasses import dataclass
from typing import Optional, Tuple


def _b64e(b: bytes) -> str:
    return base64.b64encode(b).decode("ascii")


def _b64d(s: str) -> bytes:
    # tolera espacios/nuevas líneas
    return base64.b64decode("".join(s.split()).encode("ascii"))


@dataclass
class PQCKeyPair:
    alg: str
    private_key_pem_b64: str
    public_key_pem_b64: str
    private_key_bytes: int
    public_key_bytes: int
    t_keygen_ms: float


@dataclass
class PQCSignature:
    alg: str
    signature_b64: str
    signature_bytes: int
    t_sign_ms: float


@dataclass
class PQCVerifyResult:
    alg: str
    valid: bool
    t_verify_ms: float


def _run(cmd: list[str]) -> subprocess.CompletedProcess:
    # Captura stdout/stderr para debug reproducible
    return subprocess.run(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
        text=False,
    )


def pqc_keygen(alg: str) -> PQCKeyPair:
    """
    Genera par de llaves para un algoritmo de firma soportado por OpenSSL.
    Usa: openssl genpkey -algorithm <ALG>
    """
    t0 = time.perf_counter_ns()

    with tempfile.TemporaryDirectory(prefix="did_pqc_") as td:
        priv_path = os.path.join(td, "sk.pem")
        pub_path = os.path.join(td, "pk.pem")

        # private
        p = _run(["openssl", "genpkey", "-algorithm", alg, "-out", priv_path])
        if p.returncode != 0:
            raise RuntimeError(
                f"OpenSSL genpkey failed for alg={alg}. "
                f"stderr={p.stderr.decode(errors='ignore')}"
            )

        # public
        p2 = _run(["openssl", "pkey", "-in", priv_path, "-pubout", "-out", pub_path])
        if p2.returncode != 0:
            raise RuntimeError(
                f"OpenSSL pkey -pubout failed for alg={alg}. "
                f"stderr={p2.stderr.decode(errors='ignore')}"
            )

        priv_pem = open(priv_path, "rb").read()
        pub_pem = open(pub_path, "rb").read()

    t1 = time.perf_counter_ns()
    return PQCKeyPair(
        alg=alg,
        private_key_pem_b64=_b64e(priv_pem),
        public_key_pem_b64=_b64e(pub_pem),
        private_key_bytes=len(priv_pem),
        public_key_bytes=len(pub_pem),
        t_keygen_ms=(t1 - t0) / 1e6,
    )


def pqc_sign_with_priv(alg: str, private_key_pem_b64: str, message_b64: str) -> PQCSignature:
    """
    Firma bytes (mensaje en base64) usando:
      openssl pkeyutl -sign -inkey sk.pem -rawin -in msg.bin -out sig.bin
    Nota: Para firmas PQC en OpenSSL, pkeyutl suele funcionar con -rawin.
    """
    msg = _b64d(message_b64)
    sk_pem = _b64d(private_key_pem_b64)

    t0 = time.perf_counter_ns()
    with tempfile.TemporaryDirectory(prefix="did_pqc_") as td:
        sk_path = os.path.join(td, "sk.pem")
        msg_path = os.path.join(td, "msg.bin")
        sig_path = os.path.join(td, "sig.bin")

        open(sk_path, "wb").write(sk_pem)
        open(msg_path, "wb").write(msg)

        p = _run(["openssl", "pkeyutl", "-sign", "-inkey", sk_path, "-rawin", "-in", msg_path, "-out", sig_path])
        if p.returncode != 0:
            raise RuntimeError(
                f"OpenSSL pkeyutl -sign failed for alg={alg}. "
                f"stderr={p.stderr.decode(errors='ignore')}"
            )

        sig = open(sig_path, "rb").read()

    t1 = time.perf_counter_ns()
    return PQCSignature(
        alg=alg,
        signature_b64=_b64e(sig),
        signature_bytes=len(sig),
        t_sign_ms=(t1 - t0) / 1e6,
    )


def pqc_verify_with_pub(alg: str, public_key_pem_b64: str, message_b64: str, signature_b64: str) -> PQCVerifyResult:
    """
    Verifica firma con:
      openssl pkeyutl -verify -pubin -inkey pk.pem -rawin -in msg.bin -sigfile sig.bin
    """
    msg = _b64d(message_b64)
    pk_pem = _b64d(public_key_pem_b64)
    sig = _b64d(signature_b64)

    t0 = time.perf_counter_ns()
    with tempfile.TemporaryDirectory(prefix="did_pqc_") as td:
        pk_path = os.path.join(td, "pk.pem")
        msg_path = os.path.join(td, "msg.bin")
        sig_path = os.path.join(td, "sig.bin")

        open(pk_path, "wb").write(pk_pem)
        open(msg_path, "wb").write(msg)
        open(sig_path, "wb").write(sig)

        p = _run([
            "openssl", "pkeyutl", "-verify",
            "-pubin", "-inkey", pk_path,
            "-rawin", "-in", msg_path,
            "-sigfile", sig_path
        ])

        # returncode 0 => OK, !=0 => FAIL (incluye "Signature Verification Failure")
        valid = (p.returncode == 0)

    t1 = time.perf_counter_ns()
    return PQCVerifyResult(
        alg=alg,
        valid=valid,
        t_verify_ms=(t1 - t0) / 1e6,
    )
