import { ApiStatus } from "@/components/api-status";

export default function Home() {
  return (
    <div className="space-y-6">
      <p lang="ja" className="text-5xl font-semibold tracking-tight text-primary sm:text-6xl">
        日本語、一問ずつ。
      </p>
      <h1 className="text-2xl font-semibold">Pass JLPT N5 and N4, one question at a time</h1>
      <p className="max-w-prose text-muted-foreground">
        Free, open-source practice for vocabulary, kanji and grammar, with an explanation for every
        question.
      </p>
      <ApiStatus />
    </div>
  );
}
