"use client";

import { usePathname } from "next/navigation";
import { useEffect } from "react";

/**
 * Shared motion language of the NBA projects (Üçlük Devrimi, Fantezi, Alt/Üst): blocks rise in
 * as they scroll into view. Mark a block with `data-acil`; globals.css holds the styles.
 *
 * Blocks already on screen when the page loads are shown at once (their entrance comes from the
 * CSS keyframes), so server-rendered content never blinks out and back in.
 */
export function RevealOnScroll() {
  const pathname = usePathname();

  useEffect(() => {
    if (
      window.matchMedia("(prefers-reduced-motion: reduce)").matches ||
      !("IntersectionObserver" in window)
    ) {
      return;
    }
    const observer = new IntersectionObserver(
      (entries) => {
        let order = 0;
        for (const entry of entries) {
          if (!entry.isIntersecting) continue;
          const el = entry.target as HTMLElement;
          el.style.transitionDelay = `${order++ * 70}ms`;
          el.dataset.gorundu = "";
          observer.unobserve(el);
        }
      },
      { rootMargin: "0px 0px -8% 0px" },
    );
    const targets = document.querySelectorAll<HTMLElement>(
      "[data-acil]:not([data-gorundu])",
    );
    for (const el of targets) {
      if (el.getBoundingClientRect().top < window.innerHeight) {
        el.dataset.gorundu = "";
      } else {
        observer.observe(el);
      }
    }
    document.documentElement.classList.add("hareket");
    return () => observer.disconnect();
  }, [pathname]);

  return null;
}
