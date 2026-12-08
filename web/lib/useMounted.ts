"use client";

import { useEffect, useState } from "react";

/** Persisted client state (localStorage) must not render during SSR, or hydration diverges. */
export function useMounted() {
  const [m, setM] = useState(false);
  useEffect(() => setM(true), []);
  return m;
}
