import { useState } from "react";
import { TabBar } from "./components/TabBar";
import { DIDKeysPage } from "./pages/DIDKeysPage";
import { WalletPage } from "./pages/WalletPage";
import { StatusPage } from "./pages/StatusPage";
import { AppLayout } from "./components/AppLayout";

type TabKey = "did" | "wallet" | "status";

export default function App() {
  const [tab, setTab] = useState<TabKey>("did");

  return (
    <AppLayout
      title="Holder UI — DID_PQC (Wallet Web)"
      footerLeft="Israel Jaudy Pérez Bermúdez — INAOE"
      footerRight="Maestría en Ciencias y Tecnologías de Seguridad"
    >
      <TabBar active={tab} onChange={setTab} />

      {tab === "did" && <DIDKeysPage />}
      {tab === "wallet" && <WalletPage />}
      {tab === "status" && <StatusPage />}
    </AppLayout>
  );
}
