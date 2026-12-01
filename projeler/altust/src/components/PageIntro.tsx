import type { ReactNode } from "react";
import { stagger } from "@/components/stagger";

/** Step label, large page title and lead paragraph at the top of a step page. */
export function PageIntro({
  step,
  title,
  lead,
  aside,
}: {
  step: string;
  title: string;
  lead: string;
  aside?: ReactNode;
}) {
  return (
    <section className="flex flex-wrap items-end justify-between gap-x-12 gap-y-6 px-4 pt-8 pb-6 sm:px-6 sm:pt-14 sm:pb-8 lg:px-30">
      <div className="flex flex-col gap-3">
        <p
          className="anim-gel text-ink-muted text-[13px] font-semibold tracking-[0.14em]"
          style={stagger(0)}
        >
          {step}
        </p>
        <h1
          style={stagger(1)}
          className="anim-gel font-display text-[2.6rem] leading-[0.95] font-extrabold sm:text-6xl lg:text-7xl"
        >
          {title}
        </h1>
        <p
          style={stagger(2)}
          className="anim-gel text-ink-soft mt-1 max-w-[620px] text-[15px] leading-[1.55] sm:mt-2 sm:text-[17px]"
        >
          {lead}
        </p>
      </div>
      {aside && (
        <div className="anim-gel" style={stagger(3)}>
          {aside}
        </div>
      )}
    </section>
  );
}
