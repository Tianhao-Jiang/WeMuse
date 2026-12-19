"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useRef, useState } from "react";
import { Icon } from "@/components/ui/Icon";
import { lessons, readNote, writeNote, type Example } from "@/lib/practice";

function Comparison({ index, choice, onSelect }: {
  index: number; choice?: Example; onSelect: (example: Example) => void;
}) {
  const lesson = lessons[index];
  const [saved, setSaved] = useState(() => readNote(lesson));
  const [error, setError] = useState(false);
  const explanation = useRef<HTMLDivElement>(null);

  function select(example: Example) {
    onSelect(example);
    setError(false);
    requestAnimationFrame(() => explanation.current?.scrollIntoView({ block: "nearest" }));
  }

  function toggle() {
    const next = choice === saved ? undefined : choice;
    try {
      writeNote(lesson, next);
      setSaved(next);
      setError(false);
    } catch {
      setError(true);
    }
  }

  return (
    <>
      <h1 className="cn-title mt-4 text-[clamp(21px,6.2vw,26px)]">{lesson.question}</h1>
      <p className="mt-1.5 text-[13px] text-graphite">{lesson.prompt}</p>
      <div role="group" aria-label="选择更喜欢的一套" className="mt-4 grid grid-cols-2 gap-2">
        {lesson.examples.map((example, i) => (
          <button key={example.photo} aria-pressed={choice === example} onClick={() => select(example)}
            className="group min-w-0 border-b border-hair-2 text-left hover:border-ink aria-pressed:border-ink">
            <span className="relative block bg-accent-soft group-aria-pressed:after:absolute group-aria-pressed:after:inset-0 group-aria-pressed:after:border-2 group-aria-pressed:after:border-ink">
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img src={"/refs/ref_" + example.photo + ".jpg"} alt={example.alt} className="aspect-[4/5] w-full object-cover object-top" />
            </span>
            <span className="flex min-h-12 items-center gap-2 px-1 text-[14px] group-aria-pressed:bg-ink group-aria-pressed:text-white">
              <span className="font-mono text-xs">{i ? "B" : "A"}</span>
              <span className="font-semibold">{example.label}</span>
              <Icon className="ml-auto" name={choice === example ? "check" : "arrow-right"} size={15} />
            </span>
          </button>
        ))}
      </div>
      <div ref={explanation} aria-live="polite" className="scroll-mb-[calc(var(--tabbar-h)+env(safe-area-inset-bottom)+16px)]">
        {choice && <div className="pt-4">
          <p className="text-[14px] leading-6">{choice.observation}</p>
          <div className="mt-3 bg-accent-soft px-4 py-3">
            <h2 className="text-[13px] font-semibold">用自己的衣服试试</h2>
            <p className="mt-1 text-[13px] leading-[1.75]">{choice.experiment}</p>
          </div>
          <Link href={"/create?source=practice&lesson=" + lesson.id + "&ref=ref_" + choice.photo}
            prefetch={false} className="mt-3 flex min-h-12 items-center justify-center gap-2 bg-ink px-3 text-sm font-semibold text-white">
            照着搭三套 <span className="text-xs font-normal text-white/80">练习不计天气</span><Icon name="arrow-right" size={16} />
          </Link>
          <div className="flex items-center justify-between gap-2 pt-1 text-[13px]">
            <button onClick={toggle} className="flex min-h-11 items-center gap-1.5" aria-pressed={choice === saved}>
              <Icon name={choice === saved ? "heart-fill" : "heart"} size={17} />
              {choice === saved ? "已记下 · 撤销" : saved ? "更新这篇笔记" : "记下这次选择"}
            </button>
            <Link href="/me#practice-notes" className="inline-flex min-h-11 items-center text-graphite">我的笔记 ↗</Link>
          </div>
          {error && <p role="alert" className="text-xs text-amber">浏览器暂时无法保存，请允许本地存储后再试。</p>}
        </div>}
      </div>
    </>
  );
}

export function Practice() {
  const params = useSearchParams();
  const [choices, setChoices] = useState(() => lessons.map(readNote));
  const index = Math.max(0, lessons.findIndex(l => l.id === params.get("lesson")));
  return (
    <section className="mx-5 mt-6" id="practice" aria-label="穿搭练习">
      <div className="flex items-center justify-between gap-1 border-t border-ink">
        <h2 className="shrink-0 text-sm font-semibold">穿搭练习</h2>
        <nav aria-label="练习主题" className="flex text-[13px]">
          {lessons.map((l, i) => (
            <Link key={l.id} href={"/?lesson=" + l.id} replace scroll={false} aria-current={index === i ? "page" : undefined}
              className="inline-flex min-h-11 min-w-11 items-center justify-center border-b-2 border-transparent text-graphite aria-[current]:border-ink aria-[current]:font-semibold aria-[current]:text-ink">
              {l.topic}
            </Link>
          ))}
        </nav>
      </div>
      <Comparison key={index} index={index} choice={choices[index]}
        onSelect={example => setChoices(prev => prev.map((choice, i) => i === index ? example : choice))} />
    </section>
  );
}

export function PracticeNotes() {
  const [notes, setNotes] = useState(() => lessons.map(readNote));
  const [error, setError] = useState(false);
  function remove(index: number) {
    try {
      writeNote(lessons[index]);
      setNotes(lessons.map(readNote));
      setError(false);
    } catch {
      setError(true);
    }
  }
  return (
    <section className="mx-5 mt-7 scroll-mt-4 border-t border-ink pt-4" id="practice-notes">
      <h2 className="cn-title text-lg">穿搭笔记</h2>
      <p className="mt-1 text-xs text-graphite">只保存在此浏览器，随时可以重选。</p>
      {notes.map((example, i) => example && (
        <div className="flex items-center gap-3 border-b border-hair py-3" key={lessons[i].id}>
          <Link className="flex flex-1 items-center gap-3" href={"/?lesson=" + lessons[i].id + "#practice"}>
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img className="h-20 w-16 object-cover" src={"/refs/ref_" + example.photo + ".jpg"} alt="" />
            <span><span className="text-sm font-semibold">{lessons[i].topic} · {example.label} ↗</span>
              <span className="mt-1 block text-xs leading-5 text-graphite">{example.experiment}</span></span>
          </Link>
          <button onClick={() => remove(i)} className="grid size-11 place-items-center text-graphite" aria-label={"移除" + example.label + "笔记"}>
            <Icon name="trash" size={17} />
          </button>
        </div>
      ))}
      {!notes.some(Boolean) && <Link className="mt-3 flex min-h-12 items-center justify-between bg-accent-soft px-3 text-sm" href="/#practice">
        看两套穿法，选一套喜欢的 <Icon name="arrow-right" size={17} />
      </Link>}
      {error && <p role="alert" className="text-xs text-amber">暂时无法移除笔记，请重试。</p>}
    </section>
  );
}
