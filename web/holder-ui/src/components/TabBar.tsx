type TabKey = "did" | "wallet" | "status";

export function TabBar({
  active,
  onChange,
}: {
  active: TabKey;
  onChange: (k: TabKey) => void;
}) {
  const btn = (key: TabKey, label: string) => (
    <button
      onClick={() => onChange(key)}
      style={{
        padding: "10px 12px",
        borderRadius: 10,
        border: active === key ? "2px solid #333" : "1px solid #bbb",
        background: active === key ? "#f2f2f2" : "white",
        cursor: "pointer",
      }}
    >
      {label}
    </button>
  );

  return (
    <div style={{ display: "flex", gap: 10, marginBottom: 16 }}>
      {btn("did", "DID & Keys")}
      {btn("wallet", "Wallet (VCs)")}
      {btn("status", "Status")}
    </div>
  );
}
