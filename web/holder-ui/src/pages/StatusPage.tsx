import { useEffect, useState } from "react";
import { cryptoApi } from "../api/cryptoApi";
import { walletDb } from "../db/indexedDb";
import type { StoredCredential } from "../types/wallet";

export function StatusPage() {
  const [creds, setCreds] = useState<StoredCredential[]>([]);
  const [busyId, setBusyId] = useState<string>("");
  const [err, setErr] = useState("");

  async function refresh() {
    const all = await walletDb.listCredentials();
    all.sort((a, b) => b.createdAt.localeCompare(a.createdAt));
    setCreds(all);
  }

  useEffect(() => {
    refresh();
  }, []);

  async function checkOne(vcId: string) {
    setErr("");
    setBusyId(vcId);
    try {
      const c = await walletDb.getCredential(vcId);
      if (!c) return;

      const res = await cryptoApi.vcVerify(c.suiteId, c.vc, c.issuerPublicKeyB64);

      const updated: StoredCredential = {
        ...c,
        lastCheckedAt: new Date().toISOString(),
        lastValid: Boolean(res.valid),
        lastRevoked: Boolean(res.revoked),
      };
      await walletDb.upsertCredential(updated);
      await refresh();
    } catch (e: any) {
      setErr(e.message ?? String(e));
    } finally {
      setBusyId("");
    }
  }

  async function checkAll() {
    for (const c of creds) {
      await checkOne(c.id);
    }
  }

  return (
    <div style={{ display: "grid", gap: 12 }}>
      <h2>Holder — Status (valid / revoked)</h2>

      <div style={{ display: "flex", gap: 10 }}>
        <button onClick={checkAll} style={{ padding: "10px 12px" }}>
          Check All
        </button>
        <button onClick={refresh} style={{ padding: "10px 12px" }}>
          Refresh
        </button>
      </div>

      {err && <div style={{ color: "crimson", whiteSpace: "pre-wrap" }}>{err}</div>}

      {creds.length === 0 ? (
        <div>(No credentials yet)</div>
      ) : (
        <div style={{ display: "grid", gap: 10 }}>
          {creds.map((c) => (
            <div key={c.id} style={{ border: "1px solid #ddd", borderRadius: 12, padding: 12 }}>
              <div style={{ display: "flex", justifyContent: "space-between", gap: 10 }}>
                <div>
                  <div><strong>vcId:</strong> {c.id}</div>
                  <div>
                    <strong>status:</strong>{" "}
                    {c.lastCheckedAt
                      ? `${c.lastValid ? "VALID" : "INVALID"} / revoked=${Boolean(c.lastRevoked)}`
                      : "not checked"}
                  </div>
                  <div><strong>lastCheckedAt:</strong> {c.lastCheckedAt ?? "-"}</div>
                </div>

                <button
                  onClick={() => checkOne(c.id)}
                  disabled={busyId === c.id}
                  style={{ padding: "10px 12px" }}
                >
                  {busyId === c.id ? "Checking..." : "Check"}
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
