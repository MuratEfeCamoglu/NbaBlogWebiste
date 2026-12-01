import { SEASON } from "@config/season";
import Link from "next/link";
import { stagger } from "@/components/stagger";
import { SiteHeader } from "@/components/SiteHeader";
import { TeamBadge } from "@/components/TeamBadge";
import { CONFERENCES, TEAMS } from "@/data/teams";
import { tr } from "@/i18n/tr";

export default function HomePage() {
  return (
    <div className="mx-auto flex w-full max-w-[1440px] flex-1 flex-col">
      <SiteHeader />

      <main className="flex flex-1 flex-col gap-12 px-4 py-8 sm:gap-16 sm:px-6 sm:py-14 lg:px-30">
        <section className="flex flex-col gap-4">
          <p
            className="anim-gel text-ink-muted text-[13px] font-semibold tracking-[0.14em]"
            style={stagger(0)}
          >
            {tr.home.eyebrow(SEASON.id)}
          </p>
          <h1
            style={stagger(1)}
            className="anim-gel font-display max-w-[1040px] text-[2rem] leading-[0.95] font-extrabold sm:text-6xl lg:text-7xl"
          >
            {tr.home.title}
          </h1>
          <p
            className="anim-gel text-ink-soft mt-2 max-w-[620px] text-[15px] leading-[1.55] sm:text-[17px]"
            style={stagger(2)}
          >
            {tr.home.lead}
          </p>
          <Link
            href="/siralama"
            style={stagger(3)}
            className="anim-gel kart-kalk bg-ink text-bg font-display mt-4 flex h-13 w-full items-center justify-center gap-2 rounded-xl px-7 sm:w-fit text-base font-extrabold sm:text-lg tracking-[0.08em] hover:bg-white"
          >
            {tr.home.start}
          </Link>
        </section>

        <section
          aria-labelledby="steps-title"
          className="flex flex-col gap-5"
          data-acil
        >
          <h2
            id="steps-title"
            className="text-ink-muted text-xs font-semibold tracking-[0.14em]"
          >
            {tr.home.stepsTitle}
          </h2>
          <ol className="grid gap-4 md:grid-cols-3">
            {tr.home.steps.map((step, index) => (
              <li
                key={step.number}
                style={stagger(4 + index)}
                className="anim-gel kart-kalk border-border bg-surface-raised flex flex-col gap-2 rounded-2xl border p-5 sm:p-6"
              >
                <span className="font-display text-ink-faint text-2xl font-bold tabular-nums">
                  {step.number}
                </span>
                <span className="font-display text-lg font-bold sm:text-xl">
                  {step.title}
                </span>
                <span className="text-ink-soft text-sm leading-[1.5]">
                  {step.text}
                </span>
              </li>
            ))}
          </ol>
        </section>

        <section
          aria-labelledby="teams-title"
          className="flex flex-col gap-5"
          data-acil
        >
          <div className="flex items-baseline justify-between">
            <h2
              id="teams-title"
              className="text-ink-muted text-xs font-semibold tracking-[0.14em]"
            >
              {tr.home.teamsTitle}
            </h2>
            <span className="text-ink-soft text-sm">
              {tr.home.teamCount(TEAMS.length)}
            </span>
          </div>
          <div className="grid gap-4 md:grid-cols-2">
            {CONFERENCES.map((conference) => (
              <div
                key={conference}
                className="border-border bg-surface flex flex-col gap-5 rounded-2xl border p-4 sm:p-6"
              >
                <h3 className="font-display flex items-baseline gap-3 text-2xl leading-none font-extrabold sm:text-3xl">
                  {tr.conference[conference]}
                  <span className="text-ink-muted text-lg font-semibold tracking-[0.1em]">
                    {tr.conference.suffix}
                  </span>
                </h3>
                <ul className="rozet-akisi flex flex-wrap gap-2.5 sm:gap-3">
                  {TEAMS.filter((team) => team.conference === conference).map(
                    (team, index) => (
                      <li key={team.id} style={stagger(index)}>
                        <TeamBadge teamId={team.id} />
                      </li>
                    ),
                  )}
                </ul>
              </div>
            ))}
          </div>
        </section>
      </main>

      <footer className="border-border text-ink-muted flex flex-col gap-1 border-t px-4 py-6 text-[13px] leading-[1.5] sm:px-6 lg:px-30">
        <p>{tr.footer.disclaimer}</p>
        <p>{tr.footer.unofficial}</p>
      </footer>
    </div>
  );
}
