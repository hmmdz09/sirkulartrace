"use client";

import { RefObject, useEffect } from "react";
import gsap from "gsap";

/**
 * Smooth 0.5s GPU-composited GSAP stagger entrance for KPI cards, panels, and table rows.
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
          { opacity: 0, y: 16, scale: 0.985 },
          {
            opacity: 1,
            y: 0,
            scale: 1,
            duration: 0.5,
            stagger: 0.08,
            ease: "power2.out",
            overwrite: "auto",
            clearProps: "transform,opacity",
          }
        );
      }

      const panels = el.querySelectorAll(".gsap-panel");
      if (panels.length > 0) {
        gsap.fromTo(
          panels,
          { opacity: 0, y: 18 },
          {
            opacity: 1,
            y: 0,
            duration: 0.5,
            delay: kpis.length > 0 ? 0.1 : 0,
            stagger: 0.09,
            ease: "power2.out",
            overwrite: "auto",
            clearProps: "transform,opacity",
          }
        );
      }

      const rows = el.querySelectorAll(".gsap-row");
      if (rows.length > 0) {
        gsap.fromTo(
          rows,
          { opacity: 0, y: 10 },
          {
            opacity: 1,
            y: 0,
            duration: 0.5,
            delay: 0.1,
            stagger: 0.045,
            ease: "power2.out",
            overwrite: "auto",
            clearProps: "transform,opacity",
          }
        );
      }
    }, el);

    return () => ctx.revert();
  }, [containerRef, triggerKey]);
}

/**
 * Smooth 0.5s route-level crossfade and gentle vertical glide on page switches.
 */
export function useGsapRouteTransition(
  containerRef: RefObject<HTMLElement | null>,
  routeKey: string
) {
  useEffect(() => {
    const el = containerRef.current;
    if (!el || typeof window === "undefined") return;

    const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (reduceMotion) return;

    const ctx = gsap.context(() => {
      gsap.fromTo(
        el,
        { opacity: 0, y: 10 },
        {
          opacity: 1,
          y: 0,
          duration: 0.5,
          ease: "power2.out",
          overwrite: "auto",
          clearProps: "transform,opacity",
        }
      );
    }, el);

    return () => ctx.revert();
  }, [containerRef, routeKey]);
}
