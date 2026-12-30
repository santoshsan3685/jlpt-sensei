"use client";

import { useEffect, useState } from "react";

import { getHealth } from "@/lib/api";

type State = "checking" | "ok" | "down";

const LABEL: Record<State, string> = {
  checking: "Waking up the server… this can take a minute on the free plan.",
  ok: "Server is ready.",
  down: "The server isn't responding. Try again in a minute.",
};

/** Pings the API from the home page, which also wakes Render's sleeping free instance. */
export function ApiStatus() {
  const [state, setState] = useState<State>("checking");

  useEffect(() => {
    const controller = new AbortController();
    getHealth(controller.signal)
      .then(() => setState("ok"))
      .catch(() => {
        if (!controller.signal.aborted) setState("down");
      });
    return () => controller.abort();
  }, []);

  return (
    <p role="status" className="text-sm text-muted-foreground">
      {LABEL[state]}
    </p>
  );
}
