import time
from typing import Dict, Any, Tuple

# Revocation registry mínimo en memoria (demo)
_REGISTRY: Dict[str, Dict[str, Any]] = {}


def revoke(vc_id: str, reason: str = "") -> Tuple[Dict[str, Any], Dict[str, Any]]:
    t0 = time.perf_counter_ns()
    ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

    _REGISTRY[vc_id] = {
        "revoked": True,
        "timestamp": ts,
        "reason": reason or "",
    }
    t1 = time.perf_counter_ns()

    return _REGISTRY[vc_id], {"t_revoke_ms": (t1 - t0) / 1e6}


def status(vc_id: str) -> Dict[str, Any]:
    return _REGISTRY.get(vc_id, {"revoked": False})


# -----------------------------
# Compatibility wrappers (used by main.py)
# -----------------------------

def revoke_vc(vc_id: str, reason: str = "unspecified") -> Dict[str, Any]:
    entry, meta = revoke(vc_id, reason)
    return {
        "vcId": vc_id,
        "revoked": bool(entry.get("revoked", False)),
        "timestamp": entry.get("timestamp"),
        "reason": entry.get("reason", ""),
        "meta": meta,
    }


def is_revoked(vc_id: str) -> bool:
    return bool(status(vc_id).get("revoked", False))

