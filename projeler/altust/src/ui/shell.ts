import { SEASON } from "@config/season";
import { tr } from "@/i18n/tr";
import { assetPath } from "@/lib/basePath";
import { formatDateTime } from "@/lib/datetime";
import { h, type Child } from "@/ui/dom";

export type Step = "ranking" | "picks" | "summary";

/** Internal page links: clean URLs under the base path (`/altust/siralama`). */
export const page = {
  home: assetPath("/"),
  ranking: assetPath("/siralama"),
  picks: assetPath("/alt-ust"),
  summary: assetPath("/ozet"),
};

const STEPS: { id: Step; href: string; label: string }[] = [
  { id: "ranking", href: page.ranking, label: tr.nav.ranking },
  { id: "picks", href: page.picks, label: tr.nav.picks },
  { id: "summary", href: page.summary, label: tr.nav.summary },
];

/** "2026-27" → "26–27" */
function shortSeason(season: string): string {
  return season.slice(2).replace("-", "–");
}

/**
 * "NBA Projeleri" bar: the same floating menu as on the Üçlük Devrimi and Fantezi sites. The other
 * projects live on the same domain (nba-ppg-tahmin.vercel.app), so these are root paths.
 */
function projectsBar(): HTMLElement {
  return h(
    "nav",
    { class: "nba-cubuk", "aria-label": tr.portal.label, "data-enter": true },
    h(
      "a",
      { class: "nba-logo", href: tr.portal.homeHref },
      h("span", { class: "nba-top", "aria-hidden": "true" }),
      h("span", { class: "nba-logo-metin" }, tr.portal.label),
    ),
    h(
      "div",
      { class: "nba-linkler" },
      tr.portal.links.map((link) =>
        h(
          "a",
          {
            href: link.href,
            "aria-current": link.current ? "page" : undefined,
          },
          link.label,
        ),
      ),
    ),
  );
}

function siteHeader(current?: Step): HTMLElement {
  return h(
    "header",
    { class: "site-header", "data-enter": true },
    h(
      "a",
      { class: "brand", href: page.home, "aria-label": tr.brand.homeLabel },
      h("span", { class: "brand-season" }, shortSeason(SEASON.id)),
      h("span", { class: "brand-name" }, tr.brand.name),
    ),
    h(
      "nav",
      { class: "steps", "aria-label": tr.nav.label },
      h(
        "ol",
        {},
        STEPS.map((step) =>
          h(
            "li",
            {},
            h(
              "a",
              {
                href: step.href,
                "aria-current": current === step.id ? "step" : undefined,
              },
              step.label,
            ),
          ),
        ),
      ),
    ),
    h(
      "div",
      { class: "lock-time" },
      h(
        "span",
        { class: "lock-label" },
        h(
          "span",
          { class: "only-phone", "aria-hidden": "true" },
          tr.lock.shortLabel,
        ),
        h("span", { class: "not-phone" }, tr.lock.label),
      ),
      h(
        "time",
        { datetime: SEASON.lockAt },
        formatDateTime(SEASON.lockAt, SEASON.displayTimeZone),
      ),
      h("span", { class: "lock-zone" }, tr.lock.zone),
    ),
  );
}

function footer(): HTMLElement {
  return h(
    "footer",
    { class: "site-footer" },
    h("p", {}, tr.footer.disclaimer),
    h("p", {}, tr.footer.unofficial),
  );
}

/** Builds the page frame into `#app` and returns the `<main>` to fill. */
export function mountShell(
  current: Step | undefined,
  ...content: Child[]
): HTMLElement {
  const main = h("main", { class: "main" }, content);
  const app = document.getElementById("app")!;
  app.replaceChildren(projectsBar(), siteHeader(current), main, footer());
  return main;
}
