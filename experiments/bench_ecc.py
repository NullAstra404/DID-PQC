import base64
import csv
import statistics as stats
import requests

BASE = "http://localhost:7000"
MESSAGE = b"hola"
MSG_B64 = base64.b64encode(MESSAGE).decode("ascii")

ITER = 30  # ajusta a 50/100 si quieres más rigor


def post(path, payload):
    r = requests.post(BASE + path, json=payload, timeout=15)
    r.raise_for_status()
    return r.json()


def get(path):
    r = requests.get(BASE + path, timeout=15)
    r.raise_for_status()
    return r.json()


def mean_std(values):
    xs = [v for v in values if isinstance(v, (int, float))]
    if not xs:
        return None, None
    if len(xs) == 1:
        return xs[0], 0.0
    return stats.mean(xs), stats.pstdev(xs)


def bench_suite(suite_id: str):
    t_sign = []
    t_verify = []
    sig_bytes = []
    pub_bytes = []
    priv_bytes = []
    valids = 0

    for _ in range(ITER):
        s = post("/sign", {"suiteId": suite_id, "messageB64": MSG_B64})
        meta = s.get("meta", {})

        t_sign.append(meta.get("t_sign_ms"))
        sig_bytes.append(meta.get("signature_bytes"))
        pub_bytes.append(meta.get("publicKey_bytes"))
        priv_bytes.append(meta.get("privateKey_bytes"))

        v = post("/verify", {
            "suiteId": suite_id,
            "messageB64": MSG_B64,
            "signatureB64": s["signatureB64"],
            "publicKeyB64": s["publicKeyB64"],
        })
        meta_v = v.get("meta", {})
        t_verify.append(meta_v.get("t_verify_ms"))
        if v.get("valid"):
            valids += 1

    t_sign_mean, t_sign_std = mean_std(t_sign)
    t_verify_mean, t_verify_std = mean_std(t_verify)

    sig_mean, _ = mean_std(sig_bytes)
    pub_mean, _ = mean_std(pub_bytes)
    priv_mean, _ = mean_std(priv_bytes)

    return {
        "suiteId": suite_id,
        "ITER": ITER,
        "valid_rate": valids / ITER,
        "t_sign_ms_mean": t_sign_mean,
        "t_sign_ms_std": t_sign_std,
        "t_verify_ms_mean": t_verify_mean,
        "t_verify_ms_std": t_verify_std,
        "signature_bytes_mean": sig_mean,
        "publicKey_bytes_mean": pub_mean,
        "privateKey_bytes_mean": priv_mean,
    }


def main():
    data = get("/suites?include_na=false")
    suites = data["suites"]

    # Solo ECC por ahora
    ecc_suites = [s for s in suites if s.get("mode") == "ECC"]
    # ordena por suiteId para que salga L1/L3/L5 en orden
    ecc_suites.sort(key=lambda x: x.get("suiteId", ""))

    results = []
    for s in ecc_suites:
        sid = s["suiteId"]
        print("Benchmark:", sid)
        results.append(bench_suite(sid))

    out = "bench_results_ecc.csv"
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(results[0].keys()))
        w.writeheader()
        for r in results:
            w.writerow(r)

    print("OK ->", out)


if __name__ == "__main__":
    main()
