const BASE_URL = import.meta.env.VITE_CRYPTO_URL ?? "http://localhost:7000";

export type Suite = {
  suiteId: string;
  available: boolean;
  mode?: string;
  securityLevel?: string;
  sigA?: { family?: string; alg?: string; curve?: string };
  sigB?: { family?: string; alg?: string };
  hash?: { alg?: string };
};

export type SuitesResponse = {
  meta?: Record<string, unknown>;
  levels?: string[];
  modes?: string[];
  suites: Suite[];
};

export type DidGenerateResponse = {
  suiteId?: string;
  did: string;
  publicKeyB64: string;
  privateKeyB64: string;
  didDocument?: unknown;
};

export type VCVerifyResponse = {
  valid: boolean;
  revoked?: boolean;
  vcId?: string;
  meta?: Record<string, unknown>;
};

async function http<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE_URL}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
  });

  if (!res.ok) {
    const text = await res.text();
    throw new Error(`${res.status} ${res.statusText}: ${text}`);
  }
  return res.json() as Promise<T>;
}

export const cryptoApi = {
  health: () => http<{ status: string }>("/health"),
  suites: () => http<SuitesResponse>("/suites"),

  didGenerate: (suiteId: string) =>
    http<DidGenerateResponse>("/did/generate", {
      method: "POST",
      body: JSON.stringify({ suiteId }),
    }),

  vcVerify: (suiteId: string, vc: unknown, issuerPublicKeyB64: string) =>
    http<VCVerifyResponse>("/vc/verify", {
      method: "POST",
      body: JSON.stringify({ suiteId, vc, issuerPublicKeyB64 }),
    }),
};
