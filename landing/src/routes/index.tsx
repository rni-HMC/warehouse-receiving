import { createFileRoute } from "@tanstack/react-router";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import ReceivingApp from "@/components/ReceivingApp";

export const Route = createFileRoute("/")({
  component: Index,
});

function Index() {
  return (
    <div className="flex min-h-screen items-center justify-center bg-background p-4">
      <Card className="w-full max-w-md">
        <CardHeader>
          <CardTitle className="text-center text-xl">Warehouse Receiving</CardTitle>
        </CardHeader>
        <CardContent>
          <ReceivingApp />
        </CardContent>
      </Card>
    </div>
  );
}
