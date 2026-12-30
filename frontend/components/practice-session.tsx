"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { LoadingNote } from "@/components/loading-note";
import { QuestionCard } from "@/components/question-card";
import { Button, buttonVariants } from "@/components/ui/button";
import { Progress } from "@/components/ui/progress";
import { getPracticeQuestions, postAttempt, type PracticeQuestion } from "@/lib/api";
import { deviceId, newId } from "@/lib/device";
import { cn } from "@/lib/utils";

const RETRY_DELAYS_MS = [2_000, 10_000, 30_000];

/** Retries reuse the attempt's id, so the server records the answer only once. */
async function saveAnswer(questionId: string, selectedIndex: number): Promise<void> {
  const attempt = { id: newId(), question_id: questionId, selected_index: selectedIndex };
  for (const delay of [...RETRY_DELAYS_MS, null]) {
    try {
      await postAttempt(deviceId(), attempt);
      return;
    } catch (e) {
      if (delay === null) throw e;
      await new Promise((resolve) => setTimeout(resolve, delay));
    }
  }
}

/**
 * Next.js keeps visited pages alive in the background, state included. The key gives every visit
 * from a link a new round, while the browser's back and forward buttons return to the same one.
 */
export function PracticeSession({ unit }: { unit: number }) {
  const { bfcacheId } = useRouter();
  return <PracticeRound key={bfcacheId} unit={unit} />;
}

function PracticeRound({ unit }: { unit: number }) {
  const [round, setRound] = useState(0);
  const [questions, setQuestions] = useState<PracticeQuestion[] | null>(null);
  const [failed, setFailed] = useState(false);
  const [position, setPosition] = useState(0);
  const [selected, setSelected] = useState<number | null>(null);
  const [score, setScore] = useState(0);
  const [unsaved, setUnsaved] = useState(false);

  useEffect(() => {
    if (questions) return; // runs again when a kept page is shown: don't replace a round in progress
    const controller = new AbortController();
    getPracticeQuestions(unit, controller.signal)
      .then(setQuestions)
      .catch(() => {
        if (!controller.signal.aborted) setFailed(true);
      });
    return () => controller.abort();
  }, [unit, round, questions]);

  function restart() {
    setQuestions(null);
    setFailed(false);
    setPosition(0);
    setSelected(null);
    setScore(0);
    setUnsaved(false);
    setRound((r) => r + 1);
  }

  if (failed) {
    return (
      <div role="alert" className="space-y-4 py-12 text-center">
        <p>The questions couldn&apos;t load. The server may still be waking up.</p>
        <Button className="h-11 px-5 text-base" onClick={restart}>
          Try again
        </Button>
      </div>
    );
  }
  if (!questions) return <LoadingNote>Loading questions…</LoadingNote>;

  const backToUnit = (
    <Link
      href={`/learn/${unit}`}
      className={cn(buttonVariants({ variant: "outline" }), "h-12 w-full text-base")}
    >
      Back to unit {unit}
    </Link>
  );

  if (questions.length === 0) {
    return (
      <div className="space-y-6 py-12 text-center">
        <p>Practice questions for this unit are still being written.</p>
        {backToUnit}
      </div>
    );
  }

  const unsavedNote = unsaved && (
    <p role="status" className="text-sm text-muted-foreground">
      Some answers couldn&apos;t be saved, so your progress may be incomplete.
    </p>
  );

  if (position >= questions.length) {
    return (
      <div className="space-y-6 py-8 text-center">
        <h1 className="text-xl font-semibold">Practice finished</h1>
        <p className="text-5xl font-semibold text-primary tabular-nums">
          {score} / {questions.length}
        </p>
        {unsavedNote}
        <div className="space-y-3">
          <Button className="h-12 w-full text-base" onClick={restart}>
            Practise again
          </Button>
          {backToUnit}
        </div>
      </div>
    );
  }

  const question = questions[position];

  function answer(index: number) {
    if (selected !== null) return;
    setSelected(index);
    if (index === question.answer_index) setScore((s) => s + 1);
    saveAnswer(question.id, index).catch(() => setUnsaved(true));
  }

  return (
    <div className="space-y-6">
      <div className="space-y-2">
        <p className="text-sm text-muted-foreground tabular-nums">
          Unit {unit} · Question {position + 1} of {questions.length}
        </p>
        <Progress
          aria-label="Practice progress"
          value={position + (selected === null ? 0 : 1)}
          max={questions.length}
        />
      </div>
      <QuestionCard
        key={question.id}
        question={question}
        selected={selected}
        onSelect={answer}
        nextLabel={position + 1 < questions.length ? "Next question" : "See your score"}
        onNext={() => {
          setSelected(null);
          setPosition((p) => p + 1);
        }}
      />
      {unsavedNote}
    </div>
  );
}
