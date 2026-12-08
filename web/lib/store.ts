"use client";

import { create } from "zustand";
import { createJSONStorage, persist } from "zustand/middleware";
import type { GenerateRequest, Look, SavedState, StyleCard, StyleKey, StyleMix, Weather } from "./types";
import { DEFAULT_MIX, WEATHER_PRESETS } from "./taxonomy";

type Saved = Record<string, SavedState[]>;

type State = {
  hydrated: boolean;
  onboarded: boolean;
  selectedStyles: StyleKey[];
  styleMix: StyleMix;
  weather: Weather;
  styleCard: StyleCard | null;
  saved: Saved;
  /** Last generation, so returning to /create shows the results instead of an empty form. */
  lastRun: { request: GenerateRequest; looks: Look[]; formulas: string[]; at: number } | null;
  setHydrated: () => void;
  setStyles: (keys: StyleKey[]) => void;
  setMix: (mix: StyleMix) => void;
  finishOnboarding: (mix: StyleMix) => void;
  setWeather: (w: Weather) => void;
  setStyleCard: (c: StyleCard | null) => void;
  setSaved: (lookId: string, states: SavedState[]) => void;
  setLastRun: (r: State["lastRun"]) => void;
  replaceLookInRun: (oldId: string, look: Look) => void;
};

export const useStore = create<State>()(
  persist(
    (set) => ({
      hydrated: false,
      onboarded: false,
      selectedStyles: ["urban_minimal", "avant_romantic", "quiet_luxury"],
      styleMix: DEFAULT_MIX,
      weather: WEATHER_PRESETS[0],
      styleCard: null,
      saved: {},
      lastRun: null,
      setHydrated: () => set({ hydrated: true }),
      setStyles: (keys) => set({ selectedStyles: keys }),
      setMix: (mix) => set({ styleMix: mix }),
      finishOnboarding: (mix) => set({ styleMix: mix, onboarded: true }),
      setWeather: (weather) => set({ weather }),
      setStyleCard: (styleCard) => set({ styleCard }),
      setSaved: (lookId, states) => set((s) => ({ saved: { ...s.saved, [lookId]: states } })),
      setLastRun: (lastRun) => set({ lastRun }),
      replaceLookInRun: (oldId, look) =>
        set((s) =>
          s.lastRun
            ? { lastRun: { ...s.lastRun, looks: s.lastRun.looks.map((l) => (l.id === oldId ? look : l)) } }
            : {},
        ),
    }),
    {
      name: "wemuse.state.v1",
      storage: createJSONStorage(() => localStorage),
      partialize: (s) => ({
        onboarded: s.onboarded,
        selectedStyles: s.selectedStyles,
        styleMix: s.styleMix,
        weather: s.weather,
        styleCard: s.styleCard,
        saved: s.saved,
        lastRun: s.lastRun,
      }),
      onRehydrateStorage: () => (state) => state?.setHydrated(),
    },
  ),
);
