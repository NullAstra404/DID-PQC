import { useEffect, useState } from "react";
import { cryptoApi, type Suite } from "../api/cryptoApi";
import { walletDb } from "../db/indexedDb";
import type { HolderIdentity } from "../types/wallet";

function copy(text: string) {
  navigator.clipboard.writeText(text);
}

export function DIDKeysPage() {
  const [suites, setSuites] = useState<Suite[]>([]);
  const [suiteId, setSuiteId] = useState<string>("ECC_P256_SHA3_256");
  const [identity, setIdentity] = useState<HolderIdentity | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string>("");

  useEffect(() => {
    (async () => {
      try {
        const s = await cryptoApi.suites();
        setSuites(s.suites ?? []);
      } catch (e: any) {
        setErr(e.message ?? String(e));
      }
      const id = await walletDb.getIdentity();
      if (id) setIdentity(id);
    })();
  }, []);

  async function onGenerate() {
    setErr("");
    setBusy(true);
    try {
      const res = await cryptoApi.didGenerate(suiteId);
      const bundle: HolderIdentity = {
        id: "holder_identity",
        suiteId,
        did: res.did,
        publicKeyB64: res.publicKeyB64,
        privateKeyB64: res.privateKeyB64,
        createdAt: new Date().toISOString(),
      };
      await walletDb.setIdentity(bundle);
      setIdentity(bundle);
    } catch (e: any) {
      setErr(e.message ?? String(e));
    } finally {
      setBusy(false);
    }
  }

  async function onClear() {
    await walletDb.clearIdentity();
    setIdentity(null);
  }

  return (
    <div style={{ display: "grid", gap: 12 }}>
      <h2>Holder — DID & Keys</h2>

      <div style={{ display: "grid", gap: 8, maxWidth: 720 }}>
        <label>
          Suite (firma):
          <select
            value={suiteId}
            onChange={(e) => setSuiteId(e.target.value)}
            style={{ marginLeft: 10, padding: 8, borderRadius: 8 }}
          >
            {suites.map((s) => (
              <option key={s.suiteId} value={s.suiteId}>
                {s.suiteId}
              </option>
            ))}
          </select>
        </label>

        <div style={{ display: "flex", gap: 10 }}>
          <button onClick={onGenerate} disabled={busy} style={{ padding: "10px 12px" }}>
            {busy ? "Generating..." : "Generate DID"}
          </button>
          <button onClick={onClear} style={{ padding: "10px 12px" }}>
            Clear Identity
          </button>
        </div>

        {err && (
          <div style={{ color: "crimson", whiteSpace: "pre-wrap" }}>
            {err}
          </div>
        )}
      </div>

      <div style={{ display: "grid", gap: 10, maxWidth: 920 }}>
        <div style={{ padding: 12, border: "1px solid #ddd", borderRadius: 12 }}>
          <div style={{ display: "flex", justifyContent: "space-between", gap: 10 }}>
            <strong>DID</strong>
            <button onClick={() => identity && copy(identity.did)} disabled={!identity}>
              Copy DID
            </button>
          </div>
          <pre style={{ overflowX: "auto" }}>
            {identity ? identity.did : "(No identity yet)"}
          </pre>
        </div>

        <div style={{ padding: 12, border: "1px solid #ddd", borderRadius: 12 }}>
          <div style={{ display: "flex", justifyContent: "space-between", gap: 10 }}>
            <strong>Public Key (B64 PEM)</strong>
            <button onClick={() => identity && copy(identity.publicKeyB64)} disabled={!identity}>
              Copy Public Key
            </button>
          </div>
          <pre style={{ overflowX: "auto" }}>
            {identity ? identity.publicKeyB64 : "(No key yet)"}
          </pre>
        </div>

        <div style={{ padding: 12, border: "1px solid #ddd", borderRadius: 12 }}>
          <div style={{ display: "flex", justifyContent: "space-between", gap: 10 }}>
            <strong>Private Key (B64 PEM) — DEMO</strong>
            <button onClick={() => identity && copy(identity.privateKeyB64)} disabled={!identity}>
              Copy Private Key
            </button>
          </div>
          <pre style={{ overflowX: "auto" }}>
            {identity ? identity.privateKeyB64 : "(No key yet)"}
          </pre>
        </div>
      </div>
    </div>
  );
}
