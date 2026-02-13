import type { HolderIdentity, StoredCredential } from "../types/wallet";

const DB_NAME = "holder_wallet_db";
const DB_VERSION = 1;

const STORE_IDENTITY = "identity";
const STORE_CREDS = "credentials";

function openDb(): Promise<IDBDatabase> {
  return new Promise((resolve, reject) => {
    const req = indexedDB.open(DB_NAME, DB_VERSION);

    req.onupgradeneeded = () => {
      const db = req.result;

      if (!db.objectStoreNames.contains(STORE_IDENTITY)) {
        db.createObjectStore(STORE_IDENTITY, { keyPath: "id" });
      }
      if (!db.objectStoreNames.contains(STORE_CREDS)) {
        db.createObjectStore(STORE_CREDS, { keyPath: "id" });
      }
    };

    req.onsuccess = () => resolve(req.result);
    req.onerror = () => reject(req.error);
  });
}

async function tx<T>(
  storeName: string,
  mode: IDBTransactionMode,
  fn: (store: IDBObjectStore) => IDBRequest<T>
): Promise<T> {
  const db = await openDb();
  return new Promise((resolve, reject) => {
    const t = db.transaction(storeName, mode);
    const store = t.objectStore(storeName);
    const req = fn(store);

    req.onsuccess = () => resolve(req.result);
    req.onerror = () => reject(req.error);

    t.oncomplete = () => db.close();
    t.onerror = () => reject(t.error);
  });
}

export const walletDb = {
  getIdentity: () =>
    tx<HolderIdentity | undefined>(STORE_IDENTITY, "readonly", (s) =>
      s.get("holder_identity")
    ),

  setIdentity: (identity: HolderIdentity) =>
    tx<IDBValidKey>(STORE_IDENTITY, "readwrite", (s) => s.put(identity)),

  clearIdentity: () =>
    tx<IDBValidKey>(STORE_IDENTITY, "readwrite", (s) => s.delete("holder_identity")),

  listCredentials: async (): Promise<StoredCredential[]> => {
    const db = await openDb();
    return new Promise((resolve, reject) => {
      const t = db.transaction(STORE_CREDS, "readonly");
      const store = t.objectStore(STORE_CREDS);
      const req = store.getAll();

      req.onsuccess = () => resolve((req.result ?? []) as StoredCredential[]);
      req.onerror = () => reject(req.error);

      t.oncomplete = () => db.close();
      t.onerror = () => reject(t.error);
    });
  },

  upsertCredential: (cred: StoredCredential) =>
    tx<IDBValidKey>(STORE_CREDS, "readwrite", (s) => s.put(cred)),

  deleteCredential: (vcId: string) =>
    tx<IDBValidKey>(STORE_CREDS, "readwrite", (s) => s.delete(vcId)),

  getCredential: (vcId: string) =>
    tx<StoredCredential | undefined>(STORE_CREDS, "readonly", (s) => s.get(vcId)),
};
