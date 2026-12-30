import type { Metadata } from "next";
import { redirect } from "next/navigation";
import { Suspense } from "react";

import { LoadingNote } from "@/components/loading-note";
import { PracticeSession } from "@/components/practice-session";
import { parseUnit } from "@/lib/units";

export const metadata: Metadata = { title: "Practice" };

export default function PracticePage({ searchParams }: PageProps<"/practice">) {
  return (
    <Suspense fallback={<LoadingNote>Loading questions…</LoadingNote>}>
      <Practice searchParams={searchParams} />
    </Suspense>
  );
}

async function Practice({ searchParams }: Pick<PageProps<"/practice">, "searchParams">) {
  const unit = parseUnit((await searchParams).unit);
  if (unit === null) redirect("/learn");
  return <PracticeSession key={unit} unit={unit} />;
}
