"use client";

import { RefObject, useEffect } from "react";
import gsap from "gsap";

/**
 * Smooth, GPU-composited GSAP entrance animations for KPI cards, panels, and table rows.
 * Respects `prefers-reduced-motion` and cleanly reverts under React StrictMode.
 */
export function useGsapStagger(
  containerRef: RefObject<HTMLElement | null>,
  triggerKey: string | number
) {
  useEffect(() => {
    const el = containerRef.current;
    if (!el || typeof window === "undefined") return;

    const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (reduceMotion) return;

    const ctx = gsap.context(() => {
      const kpis = el.querySelectorAll(".gsap-kpi");
      if (kpis.length > 0) {
        gsap.fromTo(
          kpis,
          { opacity: 0, y: 14, scale: 0.985 },
          {
            opacity: 1,
            y: 0,
            scale: 1,
            duration: 0.42,
            stagger: 0.055,
            ease: "power3.out",
            clearProps: "transform,opacity",
          }
        );
      }

      const panels = el.querySelectorAll(".gsap-panel");
      if (panels.length > 0) {
        gsap.fromTo(
          panels,
          { opacity: 0, y: 16 },
          {
            opacity: 1,
            y: 0,
            duration: 0.46,
            delay: kpis.length > 0 ? 0.08 : 0,
            stagger: 0.07,
            ease: "power3.out",
            clearProps: "transform,opacity",
          }
        );
      }

      const rows = el.querySelectorAll(".gsap-row");
      if (rows.length > 0) {
        gsap.fromTo(
          rows,
          { opacity: 0, y: 8 },
          {
            opacity: 1,
            y: 0,
            duration: 0.32,
            delay: 0.08,
            stagger: 0.03,
            ease: "power2.out",
            clearProps: "transform,opacity",
          }
        );
      }
    }, el);

    return () => ctx.revert();
  }, [containerRef, triggerKey]);
}
