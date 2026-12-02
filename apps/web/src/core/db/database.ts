/**
 * Minimal promise wrapper around IndexedDB.
 *
 * The workspace is local-first: clients, uploads, match runs and items live in
 * this browser. There is no server database to sync with.
 */

const DB_NAME = "gst-agent";
const DB_VERSION = 1;

export const STORE_NAMES = [
  "clients",
  "gstins",
  "periods",
  "uploads",
  "invoices",
  "runs",
  "pairs",
  "items",
  "events",
  "claims",
  "status3b",
] as const;

export type StoreName = (typeof STORE_NAMES)[number];

const INDEXES: Partial<Record<StoreName, { name: string; keyPath: string }[]>> = {
  gstins: [{ name: "client_id", keyPath: "client_id" }],
  periods: [{ name: "gstin_id", keyPath: "gstin_id" }],
  uploads: [{ name: "period_id", keyPath: "period_id" }],
  invoices: [
    { name: "period_id", keyPath: "period_id" },
    { name: "upload_id", keyPath: "upload_id" },
  ],
  runs: [{ name: "period_id", keyPath: "period_id" }],
  pairs: [
    { name: "period_id", keyPath: "period_id" },
    { name: "run_id", keyPath: "run_id" },
  ],
  items: [
    { name: "period_id", keyPath: "period_id" },
    { name: "run_id", keyPath: "run_id" },
  ],
  events: [{ name: "item_id", keyPath: "item_id" }],
  claims: [{ name: "period_id", keyPath: "period_id" }],
  status3b: [{ name: "gstin_id", keyPath: "gstin_id" }],
};

let openPromise: Promise<IDBDatabase> | null = null;

export function db(): Promise<IDBDatabase> {
  if (!openPromise) {
    openPromise = new Promise((resolve, reject) => {
      const req = indexedDB.open(DB_NAME, DB_VERSION);
      req.onupgradeneeded = () => {
        const database = req.result;
        for (const store of STORE_NAMES) {
          if (database.objectStoreNames.contains(store)) continue;
          const objectStore = database.createObjectStore(store, { keyPath: "id" });
          for (const index of INDEXES[store] ?? []) {
            objectStore.createIndex(index.name, index.keyPath);
          }
        }
      };
      req.onsuccess = () => resolve(req.result);
      req.onerror = () => reject(req.error);
    });
  }
  return openPromise;
}

function request<T>(req: IDBRequest<T>): Promise<T> {
  return new Promise((resolve, reject) => {
    req.onsuccess = () => resolve(req.result);
    req.onerror = () => reject(req.error);
  });
}

function done(tx: IDBTransaction): Promise<void> {
  return new Promise((resolve, reject) => {
    tx.oncomplete = () => resolve();
    tx.onerror = () => reject(tx.error);
    tx.onabort = () => reject(tx.error);
  });
}

export async function getAll<T>(store: StoreName): Promise<T[]> {
  const database = await db();
  const tx = database.transaction(store, "readonly");
  return request<T[]>(tx.objectStore(store).getAll());
}

export async function get<T>(store: StoreName, key: string): Promise<T | undefined> {
  const database = await db();
  const tx = database.transaction(store, "readonly");
  const result = await request<T | undefined>(tx.objectStore(store).get(key));
  return result ?? undefined;
}

export async function getByIndex<T>(
  store: StoreName,
  index: string,
  key: string,
): Promise<T[]> {
  const database = await db();
  const tx = database.transaction(store, "readonly");
  return request<T[]>(tx.objectStore(store).index(index).getAll(key));
}

export async function put<T extends { id: string }>(store: StoreName, value: T): Promise<void> {
  const database = await db();
  const tx = database.transaction(store, "readwrite");
  tx.objectStore(store).put(value);
  await done(tx);
}

export async function putMany<T extends { id: string }>(
  store: StoreName,
  values: T[],
): Promise<void> {
  if (values.length === 0) return;
  const database = await db();
  const tx = database.transaction(store, "readwrite");
  const objectStore = tx.objectStore(store);
  for (const value of values) objectStore.put(value);
  await done(tx);
}

export async function remove(store: StoreName, key: string): Promise<void> {
  const database = await db();
  const tx = database.transaction(store, "readwrite");
  tx.objectStore(store).delete(key);
  await done(tx);
}

export async function removeByIndex(
  store: StoreName,
  index: string,
  key: string,
): Promise<void> {
  const database = await db();
  const readTx = database.transaction(store, "readonly");
  const keys = await request<IDBValidKey[]>(
    readTx.objectStore(store).index(index).getAllKeys(key),
  );
  if (keys.length === 0) return;

  const writeTx = database.transaction(store, "readwrite");
  const objectStore = writeTx.objectStore(store);
  for (const primaryKey of keys) objectStore.delete(primaryKey);
  await done(writeTx);
}

export async function clearAll(): Promise<void> {
  const database = await db();
  const tx = database.transaction([...STORE_NAMES], "readwrite");
  for (const store of STORE_NAMES) tx.objectStore(store).clear();
  await done(tx);
}
