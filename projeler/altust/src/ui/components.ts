import { SEASON, TOTAL_WINS } from "@config/season";
import { getTeam, type TeamId } from "@/data/teams";
import { tr } from "@/i18n/tr";
import { assetPath } from "@/lib/basePath";
import type { SummarySection, ViewMode } from "@/lib/summary";
import { formatDeviation, totalStatus } from "@/lib/totals";
import { h, replace, srOnly, type Child } from "@/ui/dom";
import { icon } from "@/ui/icons";
import { countTo, slideTo } from "@/ui/motion";
import { getViewMode, setViewMode, subscribe } from "@/ui/store";

/** Team logo on a light tile, framed in the team's primary colour. */
export function teamBadge(teamId: TeamId): HTMLElement {
  const team = getTeam(teamId);
  const name = `${team.city} ${team.name}`;
  return h(
    "span",
    {
      class: "badge",
      role: "img",
      "aria-label": name,
      title: name,
      "data-team-badge": team.id,
      style: { "--team": team.colors.primary },
    },
    h("img", {
      src: assetPath(`/logos/${team.id}.png`),
      alt: "",
      width: 38,
      height: 38,
      loading: "lazy",
      decoding: "async",
    }),
    srOnly(team.id),
  );
}

/** City over team name, as in every team row. */
export function teamName(
  teamId: TeamId,
  tag: "div" | "span" = "div",
): HTMLElement {
  const team = getTeam(teamId);
  return h(
    tag,
    { class: "team-name" },
    h(tag, { class: "team-city", lang: "en" }, team.city),
    h(tag, { class: "team-nick", lang: "en" }, team.name),
  );
}

/** Step label, large page title and lead paragraph at the top of a step page. */
export function pageIntro(
  step: string,
  title: string,
  lead: string,
  aside?: Child,
): HTMLElement {
  return h(
    "section",
    { class: "intro" },
    h(
      "div",
      { class: "intro-text" },
      h("p", { class: "eyebrow", "data-enter": true }, step),
      h("h1", { class: "intro-title", "data-enter": true }, title),
      h("p", { class: "lead", "data-enter": true }, lead),
    ),
    aside
      ? h("div", { class: "intro-aside", "data-enter": true }, aside)
      : null,
  );
}

export function lockNotice(): HTMLElement {
  return h(
    "p",
    { class: "notice", role: "status" },
    icon.lock(),
    h(
      "span",
      {},
      h("strong", {}, tr.lock.lockedTitle),
      " ",
      tr.lock.lockedText,
    ),
  );
}

/** Heading of a team table: a conference, or a division with its conference. */
export function sectionTitle(
  id: string,
  section: Pick<SummarySection, "conference" | "division">,
): HTMLElement {
  return h(
    "h2",
    { id, class: "section-title" },
    section.division
      ? tr.division[section.division]
      : tr.conference[section.conference],
    h(
      "span",
      { class: "section-suffix" },
      section.division
        ? `${tr.division.suffix} · ${tr.conference[section.conference]}`
        : tr.conference.suffix,
    ),
  );
}

const MODES: ViewMode[] = ["conference", "division"];

/** Lets the visitor list teams by conference (15 + 15) or by division (6 groups of 5). */
export function viewToggle(): HTMLElement {
  const buttons = MODES.map((mode) =>
    h(
      "button",
      { type: "button", class: "seg-button", onclick: () => setViewMode(mode) },
      tr.view[mode],
    ),
  );
  const sync = () => {
    const current = getViewMode();
    buttons.forEach((button, i) =>
      button.setAttribute("aria-pressed", String(MODES[i] === current)),
    );
  };
  sync();
  subscribe(sync);
  return h(
    "div",
    { class: "segmented", role: "group", "aria-label": tr.view.label },
    buttons,
  );
}

const TOLERANCE = SEASON.projectionTotalTolerance;

/** League-wide sanity check: the visitor's total wins against 1230. Call `update` on change. */
export function winTotalMeter(initialTotal: number) {
  const totalEl = h("span", {
    class: "meter-total",
    "data-testid": "win-total",
  });
  const deviationEl = h("span", { class: "meter-deviation" });
  const marker = h("div", { class: "meter-marker" });
  const statusIcon = h("span", { class: "meter-icon" });
  const statusTitle = h("div", { class: "meter-title" });
  const statusText = h("div", { class: "meter-text" });
  const el = h(
    "div",
    { class: "meter", role: "status", "aria-live": "polite" },
    h(
      "div",
      { class: "meter-figure" },
      h("div", { class: "label" }, tr.meter.label),
      h(
        "div",
        { class: "meter-numbers" },
        totalEl,
        h("span", { class: "meter-slash" }, "/"),
        h("span", { class: "meter-target" }, TOTAL_WINS),
        deviationEl,
      ),
    ),
    h(
      "div",
      { class: "meter-scale", "aria-hidden": "true" },
      h(
        "div",
        { class: "meter-track" },
        h("div", { class: "meter-band" }),
        h("div", { class: "meter-center" }),
        marker,
      ),
      h(
        "div",
        { class: "meter-ticks" },
        h("span", {}, formatDeviation(-TOLERANCE * 2)),
        h("span", {}, tr.meter.scaleCenter(TOLERANCE)),
        h("span", {}, formatDeviation(TOLERANCE * 2)),
      ),
    ),
    h(
      "div",
      { class: "meter-status" },
      statusIcon,
      h("div", {}, statusTitle, statusText),
    ),
  );

  let shown = initialTotal;
  function update(total: number, animateNumber = true) {
    const { deviation, level, markerPercent } = totalStatus(total);
    const off = level === "off";
    el.classList.toggle("is-off", off);
    if (animateNumber) countTo(totalEl, shown, total, 0.5);
    else totalEl.textContent = String(total);
    shown = total;
    deviationEl.textContent = formatDeviation(deviation);
    if (animateNumber) slideTo(marker, markerPercent);
    else marker.style.left = `${markerPercent}%`;
    replace(statusIcon, off ? icon.warn(22) : icon.check());
    statusTitle.textContent = off ? tr.meter.offTitle : tr.meter.balancedTitle;
    statusText.textContent = off
      ? tr.meter.offText(deviation, TOTAL_WINS)
      : tr.meter.balancedText(TOTAL_WINS);
  }
  update(initialTotal, false);
  return { el, update };
}

/**
 * Bottom bar of a step page: a floating glass bar. On phones it is one row of buttons; the status
 * text shows from tablet width up.
 */
export function actionBar(...buttons: Child[]) {
  const status = h("p", { class: "action-status", role: "status" });
  const el = h(
    "div",
    { class: "action-bar" },
    h(
      "div",
      { class: "action-inner" },
      status,
      h("div", { class: "action-buttons" }, buttons),
    ),
  );
  return {
    el,
    setStatus: (text: string) => {
      status.textContent = text;
    },
  };
}

/** A link styled as an action button. */
export function actionLink(
  href: string,
  content: Child[],
  primary = false,
  extraClass = "",
): HTMLAnchorElement {
  return h(
    "a",
    {
      href,
      class: `action ${primary ? "action-primary" : ""} ${extraClass}`.trim(),
    },
    content,
  );
}

/** A warning box with a title and a list of items. */
export function warningBox(
  title: string,
  items: Child[],
  extra?: Child,
): HTMLElement {
  return h(
    "div",
    { class: "warn-box" },
    h("p", { class: "warn-title" }, icon.warn(), title),
    h(
      "ul",
      {},
      items.map((item) => h("li", {}, item)),
    ),
    extra ?? null,
  );
}
