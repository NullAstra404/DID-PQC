import { useEffect, useState } from "react";
import { walletDb } from "../db/indexedDb";
import type { StoredCredential } from "../types/wallet";

function copy(text: string) {
  navigator.clipboard.writeText(text);
}

function guessVcId(vc: any): string | null {
  if (!vc || typeof vc !== "object") return null;
  return vc.id || vc.vcId || null;
}

export function WalletPage() {
  const [creds, setCreds] = useState<StoredCredential[]>([]);
  const [suiteId, setSuiteId] = useState("ECC_P256_SHA3_256");
  const [issuerPub, setIssuerPub] = useState("");
  const [vcText, setVcText] = useState("");
  const [err, setErr] = useState("");

  async function refresh() {
    const all = await walletDb.listCredentials();
    all.sort((a, b) => b.createdAt.localeCompare(a.createdAt));
    setCreds(all);
  }

  useEffect(() => {
    refresh();
  }, []);

  async function onImport() {
    setErr("");
    try {
      const vc = JSON.parse(vcText);
      const vcId = guessVcId(vc);
      if (!vcId) throw new Error("VC JSON no contiene 'id' (vcId).");
      if (!issuerPub.trim()) throw new Error("issuerPublicKeyB64 es requerido (copy/paste desde Issuer por ahora).");

      const rec: StoredCredential = {
        id: vcId,
        suiteId,
        issuerPublicKeyB64: issuerPub.trim(),
        vc,
        createdAt: new Date().toISOString(),
      };

      await walletDb.upsertCredential(rec);
      setVcText("");
      await refresh();
    } catch (e: any) {
      setErr(e.message ?? String(e));
    }
  }

  async function onDelete(vcId: string) {
    await walletDb.deleteCredential(vcId);
    await refresh();
  }

  return (
    <div style={{ display: "grid", gap: 12 }}>
      <h2>Holder — Wallet (VCs)</h2>

      <div style={{ display: "grid", gap: 8, maxWidth: 980 }}>
        <label>
          Suite para verificar VC:
          <input
            value={suiteId}
            onChange={(e) => setSuiteId(e.target.value)}
            style={{ marginLeft: 10, padding: 8, borderRadius: 8, width: 260 }}
          />
        </label>

        <label>
          issuerPublicKeyB64 (copy/paste desde Issuer):
          <textarea value={issuerPub} onChange={(e) => setIssuerPub(e.target.value)} rows={3}
            style={{ width: "100%", padding: 10, borderRadius: 10 }} />
        </label>

        <label>
          VC JSON (paste):
          <textarea value={vcText} onChange={(e) => setVcText(e.target.value)} rows={8}
            style={{ width: "100%", padding: 10, borderRadius: 10 }} />
        </label>

        <button onClick={onImport} style={{ padding: "10px 12px", width: 180 }}>
          Import VC
        </button>

        {err && <div style={{ color: "crimson", whiteSpace: "pre-wrap" }}>{err}</div>}
      </div>

      <div style={{ display: "grid", gap: 10 }}>
        <h3>Stored Credentials</h3>

        {creds.length === 0 ? (
          <div>(No credentials yet)</div>
        ) : (
          <div style={{ display: "grid", gap: 10 }}>
            {creds.map((c) => (
              <div key={c.id} style={{ border: "1px solid #ddd", borderRadius: 12, padding: 12 }}>
                <div style={{ display: "flex", justifyContent: "space-between", gap: 10 }}>
                  <div>
                    <div><strong>vcId:</strong> {c.id}</div>
                    <div><strong>suiteId:</strong> {c.suiteId}</div>
                    <div><strong>created:</strong> {c.createdAt}</div>
                    <div>
                      <strong>last status:</strong>{" "}
                      {c.lastCheckedAt
                        ? `${c.lastValid ? "valid" : "invalid"} / revoked=${Boolean(c.lastRevoked)} @ ${c.lastCheckedAt}`
                        : "not checked"}
                    </div>
                  </div>

                  <div style={{ display: "flex", gap: 8, alignItems: "flex-start" }}>
                    <button onClick={() => copy(JSON.stringify(c.vc, null, 2))}>Copy VC</button>
                    <button onClick={() => onDelete(c.id)}>Delete</button>
                  </div>
                </div>

                <details style={{ marginTop: 8 }}>
                  <summary>View VC JSON</summary>
                  <pre style={{ overflowX: "auto" }}>{JSON.stringify(c.vc, null, 2)}</pre>
                </details>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
