"use client";

import { useEffect } from "react";

import { Button } from "@/components/ui/button";

export default function Error({ error, retry }: { error: unknown; retry: () => void }) {
  useEffect(() => console.error(error), [error]);

  return (
    <div role="alert" className="space-y-4 py-12 text-center">
      <h1 className="text-xl font-semibold">This page couldn&apos;t load</h1>
      <p className="text-muted-foreground">The server may still be waking up. Try again.</p>
      <Button className="h-11 px-5 text-base" onClick={() => retry()}>
        Try again
      </Button>
    </div>
  );
}
