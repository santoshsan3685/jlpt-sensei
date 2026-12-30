import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Suspense } from "react";

import { LoadingNote } from "@/components/loading-note";
import { buttonVariants } from "@/components/ui/button";
import { ApiError, getUnit } from "@/lib/api";
import { parseUnit } from "@/lib/units";
import { cn } from "@/lib/utils";

export const metadata: Metadata = { title: "Unit" };

export default function UnitPage({ params }: PageProps<"/learn/[unit]">) {
  return (
    <Suspense fallback={<LoadingNote>Loading unit…</LoadingNote>}>
      <Unit params={params} />
    </Suspense>
  );
}

async function Unit({ params }: Pick<PageProps<"/learn/[unit]">, "params">) {
  const number = parseUnit((await params).unit);
  if (number === null) notFound();
  const unit = await getUnit(number).catch((e: unknown) => {
    if (e instanceof ApiError && e.status === 404) notFound();
    throw e;
  });

  return (
    <div className="space-y-6">
      <div>
        <Link href={`/learn?level=${unit.level}`} className="text-sm text-primary underline-offset-4 hover:underline">
          All {unit.level} units
        </Link>
        <h1 className="mt-2 text-2xl font-semibold">
          Unit {unit.unit}: {unit.title_en}
        </h1>
        {unit.note && <p className="mt-2 text-muted-foreground">{unit.note}</p>}
      </div>

      <ul className="space-y-6">
        {unit.grammar.map((g) => (
          <li key={g.id} className="border-b pb-6 last:border-0">
            <h2 lang="ja" className="text-xl font-semibold">
              {g.written}
            </h2>
            <p className="text-muted-foreground">{g.meaning_en}</p>
            {g.example_ja && (
              <div className="mt-3 rounded-lg bg-muted px-4 py-3">
                <p lang="ja" className="text-lg">
                  {g.example_ja}
                </p>
                <p className="text-sm text-muted-foreground">{g.example_en}</p>
              </div>
            )}
          </li>
        ))}
      </ul>

      {unit.question_count > 0 ? (
        <Link
          href={`/practice?unit=${unit.unit}`}
          className={cn(buttonVariants(), "h-12 w-full text-base")}
        >
          Start practice
        </Link>
      ) : (
        <p className="rounded-lg border px-4 py-3 text-center text-muted-foreground">
          Practice questions for this unit are still being written.
        </p>
      )}
    </div>
  );
}
