export type HolderIdentity = {
  id: "holder_identity";
  suiteId: string;
  did: string;
  publicKeyB64: string;
  privateKeyB64: string;
  createdAt: string;
};

export type StoredCredential = {
  id: string;                 // vcId
  suiteId: string;            // suite usada para verify
  issuerPublicKeyB64: string; // copy/paste por ahora
  vc: any;                    // JSON VC
  createdAt: string;
  lastCheckedAt?: string;
  lastValid?: boolean;
  lastRevoked?: boolean;
};
