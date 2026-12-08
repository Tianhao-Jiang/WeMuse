"use client";

import { AnimatePresence, motion } from "framer-motion";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Suspense, useState } from "react";
import { useSearchParams } from "next/navigation";
import { StyleMixer, StylePicker, evenMix } from "@/components/style/StyleMixer";
import { Button } from "@/components/ui/Primitives";
import { Icon } from "@/components/ui/Icon";
import { useStore } from "@/lib/store";
import { describeMix } from "@/lib/taxonomy";
import type { StyleKey, StyleMix } from "@/lib/types";

function Onboarding() {
  const router = useRouter();
  const params = useSearchParams();
  const next = params.get("next") ?? "/create";
  const stored = useStore();
  const [step, setStep] = useState<0 | 1>(0);
  const [keys, setKeys] = useState<StyleKey[]>(stored.selectedStyles);
  const [mix, setMix] = useState<StyleMix>(() => evenMix(stored.selectedStyles, stored.styleMix));

  const toggle = (k: StyleKey) =>
    setKeys((prev) => (prev.includes(k) ? prev.filter((x) => x !== k) : [...prev, k]));

  const goMix = () => {
    setMix(evenMix(keys, mix));
    setStep(1);
  };

  const finish = () => {
    stored.setStyles(keys);
    stored.finishOnboarding(mix);
    router.push(next);
  };

  return (
    <div className="flex min-h-dvh flex-col px-5 pt-[max(20px,env(safe-area-inset-top))]">
      <div className="flex items-center justify-between">
        {step === 1 ? (
          <button onClick={() => setStep(0)} className="-ml-2 grid h-10 w-10 place-items-center rounded-full hover:bg-ink/5" aria-label="上一步">
            <Icon name="arrow-left" size={20} />
          </button>
        ) : (
          <span className="display text-[24px] italic">WeMuse</span>
        )}
        <div className="flex items-center gap-1.5" aria-label={`第 ${step + 1} 步，共 2 步`}>
          {[0, 1].map((i) => (
            <span key={i} className={`h-[3px] rounded-full transition-all duration-300 ${i <= step ? "w-6 bg-ink" : "w-3 bg-ink/15"}`} />
          ))}
        </div>
        <Link href="/" className="hit relative text-[13px] text-graphite underline-offset-4 hover:underline">
          先随便看看
        </Link>
      </div>

      <AnimatePresence mode="wait">
        {step === 0 ? (
          <motion.section
            key="pick"
            initial={{ opacity: 0, x: 24 }}
            animate={{ opacity: 1, x: 0 }}
            exit={{ opacity: 0, x: -24 }}
            transition={{ duration: 0.3, ease: [0.22, 1, 0.36, 1] }}
            className="flex flex-1 flex-col"
          >
            <p className="eyebrow mt-8">No.00 — 风格底色 · 30 秒</p>
            <h1 className="cn-title mt-3 text-[30px] leading-[1.2]">
              不做问卷。
              <br />
              挑 3–5 种喜欢的样子。
            </h1>
            <p className="mt-3 text-[14px] leading-relaxed text-graphite">
              选的是方向，不是标签。下一步再用滑杆决定它们各占多少。
            </p>
            <div className="mt-6 pb-28">
              <StylePicker selected={keys} onToggle={toggle} />
            </div>
            <div className="fixed bottom-0 left-1/2 z-30 w-full max-w-[440px] -translate-x-1/2 bg-gradient-to-t from-paper via-paper to-paper/0 px-5 pb-[max(20px,env(safe-area-inset-bottom))] pt-6">
              <Button size="lg" className="w-full" onClick={goMix} disabled={keys.length < 3} iconRight="arrow-right">
                {keys.length < 3 ? `再选 ${3 - keys.length} 种` : `已选 ${keys.length} 种，调占比`}
              </Button>
            </div>
          </motion.section>
        ) : (
          <motion.section
            key="mix"
            initial={{ opacity: 0, x: 24 }}
            animate={{ opacity: 1, x: 0 }}
            exit={{ opacity: 0, x: -24 }}
            transition={{ duration: 0.3, ease: [0.22, 1, 0.36, 1] }}
            className="flex flex-1 flex-col"
          >
            <p className="eyebrow mt-8">No.00 — 风格占比</p>
            <h1 className="cn-title mt-3 text-[30px] leading-[1.2]">它们各占多少？</h1>
            <p className="mt-3 text-[14px] leading-relaxed text-graphite">
              占比决定三套方案的分寸：最大的一项做底色，第二项决定「个性」那套往哪走。
            </p>
            <div className="mt-7">
              <StyleMixer keys={keys} mix={mix} onChange={setMix} />
            </div>
            <div className="mt-7 rounded-2xl border border-hair bg-card px-4 py-3.5">
              <p className="eyebrow mb-1.5">读出来是这样</p>
              <p className="text-[14px] leading-relaxed">{describeMix(mix)}</p>
            </div>
            <div className="mt-auto pb-[max(20px,env(safe-area-inset-bottom))] pt-8">
              <Button size="lg" className="w-full" onClick={finish} iconRight="arrow-right">
                就这样，开始复刻
              </Button>
              <p className="mt-3 text-center text-[12px] text-mute">之后在「名片」里随时可以改。</p>
            </div>
          </motion.section>
        )}
      </AnimatePresence>
    </div>
  );
}

export default function OnboardingPage() {
  return (
    <Suspense>
      <Onboarding />
    </Suspense>
  );
}
