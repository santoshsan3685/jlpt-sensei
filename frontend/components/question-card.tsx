import { Check, X } from "lucide-react";
import { useEffect, useRef } from "react";

import { Button } from "@/components/ui/button";
import type { PracticeQuestion } from "@/lib/api";
import { cn } from "@/lib/utils";

const INSTRUCTION: Record<string, string> = {
  kanji_reading: "Choose the reading of the underlined word.",
  orthography: "Choose the correct writing of the underlined word.",
  context_vocab: "Choose the word that fits the blank.",
  paraphrase: "Choose the sentence with the same meaning.",
  grammar_form: "Choose what fits the blank.",
  sentence_order: "Put the pieces in order. Which one goes in the ★ position?",
  reading_short: "Read the text and answer the question.",
};

/** Question files mark the tested word as 【word】 and put each speaker's line as A「…」B「…」. */
function Stem({ text }: { text: string }) {
  const lines = text.replace(/」\s*(?=[A-Z]「)/g, "」\n");
  return lines.split(/(【[^】]+】)/).map((part, i) =>
    part.startsWith("【") ? (
      <span key={i} className="underline decoration-primary decoration-2 underline-offset-8">
        {part.slice(1, -1)}
      </span>
    ) : (
      part
    ),
  );
}

type Props = {
  question: PracticeQuestion;
  selected: number | null;
  onSelect: (index: number) => void;
  nextLabel: string;
  onNext: () => void;
};

export function QuestionCard({ question, selected, onSelect, nextLabel, onNext }: Props) {
  const answered = selected !== null;
  const isCorrect = selected === question.answer_index;
  const nextRef = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    if (answered) nextRef.current?.focus(); // Enter moves on; also scrolls feedback into view
  }, [answered]);

  return (
    <section className="space-y-5">
      <p className="text-sm text-muted-foreground">
        {INSTRUCTION[question.format] ?? "Choose the correct answer."}
      </p>
      {question.passage && (
        <p lang="ja" className="rounded-lg bg-muted px-4 py-3 text-lg leading-loose whitespace-pre-line">
          {question.passage}
        </p>
      )}
      <h1 lang="ja" className="text-2xl leading-relaxed font-medium whitespace-pre-line">
        <Stem text={question.stem} />
      </h1>

      <ul className="space-y-3">
        {question.options.map((option) => {
          const right = answered && option.index === question.answer_index;
          const wrong = answered && option.index === selected && !right;
          return (
            <li key={option.index}>
              <button
                type="button"
                aria-disabled={answered}
                onClick={() => onSelect(option.index)}
                className={cn(
                  "flex min-h-14 w-full items-center justify-between gap-3 rounded-xl border px-4 py-3 text-left text-lg outline-none focus-visible:ring-3 focus-visible:ring-ring/50",
                  !answered && "hover:border-primary hover:bg-muted/60",
                  answered && "cursor-default",
                  answered && !right && !wrong && "text-muted-foreground",
                  right && "border-green-700 bg-green-50 text-green-900",
                  wrong && "border-red-700 bg-red-50 text-red-900",
                )}
              >
                <span lang="ja">{option.text}</span>
                {right && <Check role="img" aria-label="Correct answer" className="size-5 shrink-0" />}
                {wrong && <X role="img" aria-label="Your answer" className="size-5 shrink-0" />}
              </button>
            </li>
          );
        })}
      </ul>

      <div aria-live="polite">
        {answered && (
          <div className="space-y-2 rounded-xl bg-muted px-4 py-4">
            <p className={cn("font-semibold", isCorrect ? "text-green-800" : "text-red-800")}>
              {isCorrect ? "Correct" : "Not quite"}
            </p>
            <p>{question.explanation}</p>
            {question.reading_kana && (
              <p lang="ja" className="text-sm text-muted-foreground">
                {question.reading_kana}
              </p>
            )}
            {question.extra_example && (
              <p>
                <span lang="ja">{question.extra_example.ja}</span>
                <span className="block text-sm text-muted-foreground">
                  {question.extra_example.en}
                </span>
              </p>
            )}
          </div>
        )}
      </div>
      {answered && (
        <Button ref={nextRef} className="h-12 w-full text-base" onClick={onNext}>
          {nextLabel}
        </Button>
      )}
    </section>
  );
}
