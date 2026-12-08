"use client";

import { useEffect, useState } from "react";
import type { StyleKey, StyleMix } from "@/lib/types";
import { STYLE_BY_KEY, describeMix } from "@/lib/taxonomy";
import { Button } from "@/components/ui/Primitives";
import { Sheet } from "@/components/ui/Sheet";
import { StyleMixer, StylePicker, evenMix } from "./StyleMixer";

export function MixSheet({
  open,
  onClose,
  keys: initialKeys,
  mix: initialMix,
  onSave,
}: {
  open: boolean;
  onClose: () => void;
  keys: StyleKey[];
  mix: StyleMix;
  onSave: (keys: StyleKey[], mix: StyleMix) => void;
}) {
  const [keys, setKeys] = useState(initialKeys);
  const [mix, setMixLocal] = useState(initialMix);
  const [picking, setPicking] = useState(false);
  useEffect(() => {
    if (open) {
      setKeys(initialKeys);
      setMixLocal(evenMix(initialKeys, initialMix));
      setPicking(false);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open]);

  return (
    <Sheet
      open={open}
      onClose={onClose}
      overline="Style Mix"
      title={picking ? "选 3–5 种风格" : "调整风格占比"}
      footer={
        picking ? (
          <Button
            className="w-full"
            disabled={keys.length < 3}
            onClick={() => {
              setMixLocal(evenMix(keys, mix));
              setPicking(false);
            }}
          >
            {keys.length < 3 ? `至少 3 种` : "下一步：调占比"}
          </Button>
        ) : (
          <Button className="w-full" onClick={() => onSave(keys, mix)}>
            用这个占比
          </Button>
        )
      }
    >
      {picking ? (
        <StylePicker selected={keys} onToggle={(k) => setKeys((p) => (p.includes(k) ? p.filter((x) => x !== k) : [...p, k]))} />
      ) : (
        <>
          <StyleMixer keys={keys} mix={mix} onChange={setMixLocal} />
          <p className="mt-5 text-[13px] leading-relaxed text-graphite">{describeMix(mix)}</p>
          <button onClick={() => setPicking(true)} className="mt-4 text-[13px] underline decoration-ink/30 underline-offset-4">
            换几种风格（当前：{keys.map((k) => STYLE_BY_KEY[k].label).join(" / ")}）
          </button>
        </>
      )}
    </Sheet>
  );
}
