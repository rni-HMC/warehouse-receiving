import { createFileRoute } from "@tanstack/react-router";
import { useEffect, useState } from "react";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

const BACKEND_URL = import.meta.env.VITE_BACKEND_URL || "http://localhost:8000";

export const Route = createFileRoute("/")({
  component: Index,
});

function Index() {
  const [backendStatus, setBackendStatus] = useState<string>("checking...");

  useEffect(() => {
    fetch(`${BACKEND_URL}/health`)
      .then((res) => res.json())
      .then((data) => setBackendStatus(`backend says: ${JSON.stringify(data)}`))
      .catch((err) => setBackendStatus(`backend unreachable (${String(err)})`));
  }, []);

  return (
    <div className="flex min-h-screen items-center justify-center bg-background p-6">
      <Card className="w-full max-w-md">
        <CardHeader>
          <CardTitle>Warehouse Receiving</CardTitle>
        </CardHeader>
        <CardContent className="space-y-2">
          <p className="text-sm text-muted-foreground">
            Hello world from the landing page.
          </p>
          <p className="text-xs font-mono text-muted-foreground">
            {backendStatus}
          </p>
        </CardContent>
      </Card>
    </div>
  );
}
