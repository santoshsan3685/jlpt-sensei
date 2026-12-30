import Link from "next/link";

import { ApiStatus } from "@/components/api-status";
import { buttonVariants } from "@/components/ui/button";
import { cn } from "@/lib/utils";

export default function Home() {
  return (
    <div className="space-y-6">
      <p lang="ja" className="text-5xl font-semibold tracking-tight text-primary sm:text-6xl">
        <span className="inline-block">日本語、</span>
        <span className="inline-block">一問ずつ。</span>
      </p>
      <h1 className="text-2xl font-semibold">Pass JLPT N5 and N4, one question at a time</h1>
      <p className="max-w-prose text-muted-foreground">
        Free, open-source practice for vocabulary, kanji and grammar, with an explanation for every
        question.
      </p>
      <Link href="/learn" className={cn(buttonVariants(), "h-12 w-full text-base sm:w-auto sm:px-8")}>
        Start learning
      </Link>
      <ApiStatus />
    </div>
  );
}
