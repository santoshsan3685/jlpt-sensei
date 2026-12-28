import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";

import { LoadingNote } from "@/components/loading-note";
import { UnitList } from "@/components/unit-list";
import { getUnits, type Level } from "@/lib/api";
import { cn } from "@/lib/utils";

export const metadata: Metadata = { title: "Learn" };

const LEVELS: Level[] = ["N5", "N4"];

export default function LearnPage({ searchParams }: PageProps<"/learn">) {
  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-semibold">Choose a unit</h1>
      <Suspense fallback={<LoadingNote>Loading units…</LoadingNote>}>
        <Units searchParams={searchParams} />
      </Suspense>
    </div>
  );
}

async function Units({ searchParams }: Pick<PageProps<"/learn">, "searchParams">) {
  const level: Level = (await searchParams).level === "N4" ? "N4" : "N5";
  const units = await getUnits(level);

  return (
    <>
      <nav aria-label="JLPT level" className="grid grid-cols-2 gap-1 rounded-xl bg-muted p-1">
        {LEVELS.map((l) => (
          <Link
            key={l}
            href={`/learn?level=${l}`}
            aria-current={l === level ? "page" : undefined}
            className={cn(
              "rounded-lg py-2.5 text-center font-medium text-muted-foreground",
              l === level && "bg-background text-foreground shadow-sm",
            )}
          >
            {l}
          </Link>
        ))}
      </nav>
      <UnitList units={units} />
    </>
  );
}
