"use client";

import { ChevronRight } from "lucide-react";
import Link from "next/link";
import { useEffect, useState } from "react";

import { getUnitProgress, type UnitSummary } from "@/lib/api";
import { deviceId } from "@/lib/device";

export function UnitList({ units }: { units: UnitSummary[] }) {
  const [correct, setCorrect] = useState<Record<number, number>>({});

  useEffect(() => {
    const controller = new AbortController();
    getUnitProgress(deviceId(), controller.signal)
      .then((rows) => setCorrect(Object.fromEntries(rows.map((r) => [r.unit, r.correct]))))
      .catch(() => {}); // progress is a bonus here: the list works without it
    return () => controller.abort();
  }, []);

  return (
    <ul className="divide-y rounded-xl border">
      {units.map((u) => (
        <li key={u.unit}>
          <Link
            href={`/learn/${u.unit}`}
            className="flex min-h-16 items-center gap-4 px-4 py-3 hover:bg-muted/60"
          >
            <span className="w-7 text-xl font-semibold text-primary tabular-nums">{u.unit}</span>
            <span className="min-w-0 flex-1">
              <span className="block font-medium">{u.title_en}</span>
              <span className="block text-sm text-muted-foreground">
                {u.question_count
                  ? `${correct[u.unit] ?? 0} of ${u.question_count} questions correct`
                  : "Grammar notes only for now"}
              </span>
            </span>
            <ChevronRight aria-hidden className="size-5 text-muted-foreground" />
          </Link>
        </li>
      ))}
    </ul>
  );
}
