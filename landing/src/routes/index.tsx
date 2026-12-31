import { useEffect, useState } from "react";
import { createFileRoute } from "@tanstack/react-router";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

const BACKEND_URL = import.meta.env.VITE_BACKEND_URL || "http://localhost:8000";

export const Route = createFileRoute("/")({
  component: Index,
});

interface Worker {
  id: string;
  name: string;
  active: boolean;
}

function Index() {
  const [backendStatus, setBackendStatus] = useState<string>("checking...");
  const [workers, setWorkers] = useState<Worker[]>([]);
  const [workersLoading, setWorkersLoading] = useState(true);
  const [workersError, setWorkersError] = useState<string | null>(null);

  useEffect(() => {
    fetch(`${BACKEND_URL}/health`)
      .then((res) => res.json())
      .then((data) => setBackendStatus(`backend says: ${JSON.stringify(data)}`))
      .catch((err) => setBackendStatus(`backend unreachable (${String(err)})`));

    fetch(`${BACKEND_URL}/api/workers`)
      .then((res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        return res.json();
      })
      .then((data: Worker[]) => {
        setWorkers(data);
        setWorkersLoading(false);
      })
      .catch((err) => {
        setWorkersError(err.message);
        setWorkersLoading(false);
      });
  }, []);

  return (
    <div className="flex min-h-screen items-center justify-center bg-background p-6">
      <Card className="w-full max-w-md">
        <CardHeader>
          <CardTitle>Warehouse Receiving</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <p className="text-sm text-muted-foreground">
            Hello world from the warehouse receiving app.
          </p>
          <p className="text-xs font-mono text-muted-foreground">
            {backendStatus}
          </p>
          <div>
            <h2 className="font-semibold">Active Workers</h2>
            {workersLoading && <p className="text-sm text-muted-foreground">Loading...</p>}
            {workersError && <p className="text-sm text-red-500">Error: {workersError}</p>}
            {!workersLoading && !workersError && workers.length === 0 && (
              <p className="text-sm text-muted-foreground">No active workers yet.</p>
            )}
            {!workersLoading && !workersError && workers.length > 0 && (
              <ul className="mt-2 space-y-1">
                {workers.map((worker) => (
                  <li key={worker.id} className="text-sm">
                    {worker.name}
                  </li>
                ))}
              </ul>
            )}
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
