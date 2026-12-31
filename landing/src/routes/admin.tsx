import { useEffect, useState } from "react";
import { createFileRoute } from "@tanstack/react-router";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";

const API_URL = import.meta.env.VITE_BACKEND_URL || "http://localhost:8000";

export const Route = createFileRoute("/admin")({
  component: AdminPage,
});

interface Worker {
  id: string;
  name: string;
  active: boolean;
}

interface Receipt {
  id: string;
  request_id: string;
  status: string;
  worker_id: string;
  created_at: string;
  sku_decision: string | null;
  matched_product_id: number | null;
  bin_code: string | null;
}

const PIN_STORAGE_KEY = "wr-admin-pin";

function AdminPage() {
  const [pin, setPin] = useState("");
  const [storedPin, setStoredPin] = useState<string | null>(typeof window !== "undefined" ? localStorage.getItem(PIN_STORAGE_KEY) : null);
  const [pinError, setPinError] = useState<string | null>(null);
  const [workers, setWorkers] = useState<Worker[]>([]);
  const [newName, setNewName] = useState("");
  const [receipts, setReceipts] = useState<Receipt[]>([]);
  const [syncing, setSyncing] = useState<string | null>(null);
  const [syncResult, setSyncResult] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (storedPin) {
      loadData(storedPin);
    }
  }, [storedPin]);

  async function verify(enteredPin: string) {
    setPinError(null);
    const res = await fetch(`${API_URL}/api/admin/verify-pin`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ pin: enteredPin }),
    });
    const data = await res.json();
    if (data.valid) {
      localStorage.setItem(PIN_STORAGE_KEY, enteredPin);
      setStoredPin(enteredPin);
    } else {
      setPinError("Incorrect PIN");
    }
  }

  function logout() {
    localStorage.removeItem(PIN_STORAGE_KEY);
    setStoredPin(null);
    setWorkers([]);
    setReceipts([]);
  }

  async function loadData(authPin: string, attempt = 1) {
    setLoading(true);
    setError(null);
    try {
      const [workersRes, receiptsRes] = await Promise.all([
        fetch(`${API_URL}/api/workers`, headersWithPin(authPin)),
        fetch(`${API_URL}/api/admin/unsent-receipts`, headersWithPin(authPin)),
      ]);
      if (!workersRes.ok || !receiptsRes.ok) {
        const detail = await tryErrorDetail(workersRes, receiptsRes);
        throw new Error(detail);
      }
      setWorkers(await workersRes.json());
      setReceipts(await receiptsRes.json());
    } catch (err) {
      if (attempt < 3) {
        setTimeout(() => loadData(authPin, attempt + 1), 3000);
        return;
      }
      setError(String(err));
      // Don't auto-clear the PIN on a fetch failure. A transient network
      // hiccup (especially Render cold start) shouldn't lock the user into
      // a PIN entry loop.
    } finally {
      if (attempt >= 3) setLoading(false);
    }
  }

  async function toggleWorker(id: string, active: boolean) {
    const res = await fetch(`${API_URL}/api/workers/${id}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json", ...headersWithPinObj(storedPin) },
      body: JSON.stringify({ active }),
    });
    if (res.ok) loadData(storedPin!);
  }

  async function addWorker(e: React.FormEvent) {
    e.preventDefault();
    if (!newName.trim()) return;
    const res = await fetch(`${API_URL}/api/workers`, {
      method: "POST",
      headers: { "Content-Type": "application/json", ...headersWithPinObj(storedPin) },
      body: JSON.stringify({ name: newName.trim() }),
    });
    if (res.ok) {
      setNewName("");
      loadData(storedPin!);
    }
  }

  async function syncProducts() {
    setSyncing("products");
    setSyncResult(null);
    try {
      const res = await fetch(`${API_URL}/api/admin/sync-products`, {
        method: "POST",
        headers: headersWithPinObj(storedPin),
      });
      const data = await res.json();
      setSyncResult(`Products synced: ${data.imported}`);
    } catch (err) {
      setSyncResult(`Error: ${String(err)}`);
    } finally {
      setSyncing(null);
    }
  }

  async function syncBins() {
    setSyncing("bins");
    setSyncResult(null);
    try {
      const res = await fetch(`${API_URL}/api/admin/sync-bins`, {
        method: "POST",
        headers: headersWithPinObj(storedPin),
      });
      const data = await res.json();
      setSyncResult(`Bins synced: ${data.imported}`);
    } catch (err) {
      setSyncResult(`Error: ${String(err)}`);
    } finally {
      setSyncing(null);
    }
  }

  if (!storedPin) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-background p-4">
        <Card className="w-full max-w-sm">
          <CardHeader>
            <CardTitle className="text-center">Admin PIN</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            <Input
              type="password"
              inputMode="numeric"
              placeholder="Enter PIN"
              value={pin}
              onChange={(e) => setPin(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && verify(pin)}
            />
            {pinError && <p className="text-sm text-red-500">{pinError}</p>}
            <Button className="w-full" onClick={() => verify(pin)}>
              Unlock
            </Button>
          </CardContent>
        </Card>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-background p-4">
      <Card className="mx-auto max-w-md">
        <CardHeader className="flex flex-row items-center justify-between">
          <CardTitle>Admin</CardTitle>
          <Button variant="outline" size="sm" onClick={logout}>
            Lock
          </Button>
        </CardHeader>
        <CardContent className="space-y-6">
          {loading && <p className="text-muted-foreground">Loading...</p>}
          {error && <p className="text-red-500">{error}</p>}

          <section>
            <h2 className="mb-2 font-semibold">Erply Sync</h2>
            <div className="grid grid-cols-2 gap-2">
              <Button onClick={syncProducts} disabled={syncing === "products"}>
                {syncing === "products" ? "Syncing..." : "Sync products"}
              </Button>
              <Button onClick={syncBins} disabled={syncing === "bins"}>
                {syncing === "bins" ? "Syncing..." : "Sync bins"}
              </Button>
            </div>
            {syncResult && <p className="mt-2 text-sm text-muted-foreground">{syncResult}</p>}
          </section>

          <section>
            <h2 className="mb-2 font-semibold">Workers</h2>
            <form onSubmit={addWorker} className="mb-3 flex gap-2">
              <Input
                value={newName}
                onChange={(e) => setNewName(e.target.value)}
                placeholder="New worker name"
              />
              <Button type="submit">Add</Button>
            </form>
            <div className="space-y-2">
              {workers.map((w) => (
                <div key={w.id} className="flex items-center justify-between rounded-md border p-2">
                  <span className={w.active ? "" : "text-muted-foreground line-through"}>{w.name}</span>
                  <Button
                    variant={w.active ? "destructive" : "outline"}
                    size="sm"
                    onClick={() => toggleWorker(w.id, !w.active)}
                  >
                    {w.active ? "Deactivate" : "Activate"}
                  </Button>
                </div>
              ))}
            </div>
          </section>

          <section>
            <h2 className="mb-2 font-semibold">Unsent Receipts</h2>
            {receipts.length === 0 ? (
              <p className="text-muted-foreground">No unsent receipts.</p>
            ) : (
              <div className="space-y-2">
                {receipts.map((r) => (
                  <div key={r.id} className="rounded-md border p-2 text-sm">
                    <p><strong>{r.request_id}</strong> — {r.status}</p>
                    <p className="text-muted-foreground">
                      SKU: {r.matched_product_id || "new"} | Bin: {r.bin_code || "—"}
                    </p>
                    <p className="text-xs text-muted-foreground">{new Date(r.created_at).toLocaleString()}</p>
                  </div>
                ))}
              </div>
            )}
          </section>
        </CardContent>
      </Card>
    </div>
  );
}

function headersWithPin(pin: string | null): Record<string, string> {
  return pin ? { "X-Admin-PIN": pin, "Content-Type": "application/json" } : { "Content-Type": "application/json" };
}

function headersWithPinObj(pin: string | null): Record<string, string> {
  return pin ? { "X-Admin-PIN": pin } : {};
}

async function tryErrorDetail(...responses: Response[]): Promise<string> {
  for (const r of responses) {
    if (!r.ok) {
      try {
        const data = await r.json();
        return data.detail || `${r.status} ${r.statusText}`;
      } catch {
        return `${r.status} ${r.statusText}`;
      }
    }
  }
  return "Request failed";
}
