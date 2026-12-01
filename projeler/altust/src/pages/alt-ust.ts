import "@/styles/main.css";
import { WIN_LINES } from "@/data/lines";
import {
  CONFERENCES,
  getTeam,
  TEAMS,
  type Conference,
  type TeamId,
} from "@/data/teams";
import { tr } from "@/i18n/tr";
import { pickConflict } from "@/lib/consistency";
import {
  parseProjectedWins,
  setConfidence,
  setProjectedWins,
  toggleSide,
} from "@/lib/draft";
import { buildSummary, summarySections } from "@/lib/summary";
import { formatLine } from "@/lib/totals";
import type { Draft, DraftPick } from "@/lib/validation";
import {
  actionBar,
  actionLink,
  lockNotice,
  pageIntro,
  sectionTitle,
  teamBadge,
  teamName,
  viewToggle,
  winTotalMeter,
} from "@/ui/components";
import { downloadButton } from "@/ui/download";
import { h, replace } from "@/ui/dom";
import { icon, star } from "@/ui/icons";
import { enterPage, growTo, pop, revealOnScroll } from "@/ui/motion";
import { mountShell, page } from "@/ui/shell";
import {
  getDraft,
  getViewMode,
  locked,
  onLock,
  subscribe,
  updateDraft,
} from "@/ui/store";

type Side = NonNullable<DraftPick["side"]>;
type Confidence = NonNullable<DraftPick["confidence"]>;
type Filter = Conference | "all";

const isLocked = locked();
const NEEDS_REVIEW = new Set(
  WIN_LINES.filter((line) => line.needsReview === true).map(
    (line) => line.teamId,
  ),
);
const FILTERS: Filter[] = [...CONFERENCES, "all"];
const LEVELS: Confidence[] = [1, 2, 3];

/** One team: Alt/Üst, confidence stars and an optional win projection. */
function pickRow(teamId: TeamId, rank: number | null, line: number) {
  const team = getTeam(teamId);
  const name = `${team.city} ${team.name}`;
  const lineText = formatLine(line);

  const sideButton = (side: Side) =>
    h(
      "button",
      {
        type: "button",
        class: `side-button side-${side}`,
        disabled: isLocked,
        onclick: () => updateDraft((draft) => toggleSide(draft, teamId, side)),
      },
      side === "over" ? icon.chevronUp(14) : icon.chevronDown(14),
      side === "over" ? tr.picks.over : tr.picks.under,
    );
  const under = sideButton("under");
  const over = sideButton("over");
  const stars = LEVELS.map((level) =>
    h("button", {
      type: "button",
      class: "star-button",
      "aria-label": tr.picks.confidenceStar(level),
      onclick: () =>
        updateDraft((draft) => setConfidence(draft, teamId, level)),
    }),
  );
  const input = h("input", {
    type: "number",
    inputmode: "numeric",
    min: 0,
    max: 82,
    step: 1,
    placeholder: "—",
    class: "projection-input",
    "aria-label": tr.picks.projectionLabel(name),
    disabled: isLocked,
  });
  input.addEventListener("input", () =>
    updateDraft((draft) =>
      setProjectedWins(draft, teamId, parseProjectedWins(input.value)),
    ),
  );
  const conflictSlot = h("div", { class: "pick-conflict-slot" });

  const li = h(
    "li",
    { class: "pick-row", "data-team": teamId, "data-row": true },
    h(
      "div",
      { class: "pick-grid" },
      h("div", { class: "pick-rank" }, rank ?? "–"),
      h("div", { class: "pick-team" }, teamBadge(teamId), teamName(teamId)),
      h(
        "div",
        { class: "pick-line" },
        h(
          "span",
          { class: "cell-label", "aria-hidden": "true" },
          tr.picks.columns.line,
        ),
        lineText,
        NEEDS_REVIEW.has(teamId)
          ? h(
              "sup",
              { title: tr.picks.needsReview },
              tr.picks.needsReviewMark,
              h("span", { class: "sr-only" }, tr.picks.needsReview),
            )
          : null,
      ),
      h(
        "div",
        {
          class: "pick-sides",
          role: "group",
          "aria-label": tr.picks.sideGroup(name),
        },
        under,
        over,
      ),
      h(
        "div",
        {
          class: "pick-stars",
          role: "group",
          "aria-label": tr.picks.confidenceGroup(name),
        },
        stars,
      ),
      h(
        "div",
        { class: "pick-projection" },
        h(
          "span",
          { class: "cell-label", "aria-hidden": "true" },
          tr.picks.columns.projection,
        ),
        input,
      ),
    ),
    conflictSlot,
  );

  let previous: DraftPick | undefined;
  function update(pick: DraftPick | undefined) {
    const side = pick?.side;
    li.classList.toggle("is-over", side === "over");
    li.classList.toggle("is-under", side === "under");
    for (const [button, value] of [
      [under, "under"],
      [over, "over"],
    ] as const) {
      button.setAttribute("aria-pressed", String(side === value));
      button.classList.toggle(
        "is-dimmed",
        side !== undefined && side !== value,
      );
    }
    if (side && side !== previous?.side) pop(side === "over" ? over : under);
    stars.forEach((button, i) => {
      const level = LEVELS[i];
      const on = (pick?.confidence ?? 0) >= level;
      button.setAttribute("aria-pressed", String(pick?.confidence === level));
      button.disabled = isLocked || side === undefined;
      button.classList.toggle("is-on", on);
      replace(button, star(on));
    });
    if (pick?.confidence && pick.confidence !== previous?.confidence) {
      pop(stars[pick.confidence - 1]);
    }
    if (document.activeElement !== input)
      input.value = String(pick?.projectedWins ?? "");
    const conflict = pickConflict(line, pick);
    input.classList.toggle("is-conflict", conflict !== null);
    if (conflict && pick?.projectedWins !== undefined) {
      replace(
        conflictSlot,
        h(
          "p",
          { class: "pick-conflict" },
          icon.warn(),
          h(
            "span",
            {},
            h("strong", {}, tr.picks.conflictTitle),
            " ",
            tr.picks.conflict[conflict](pick.projectedWins, lineText),
          ),
        ),
      );
    } else replace(conflictSlot);
    previous = pick;
  }
  input.addEventListener("blur", () => update(getDraft().picks[teamId]));
  return { li, update };
}

// --- Page ---

let filter: Filter = "all";
const meter = winTotalMeter(buildSummary(getDraft(), WIN_LINES).total);
const unrankedSlot = h("div", {});
const sectionsWrap = h("div", { class: "pick-sections" });
const pickedCount = h("strong", {});
const progress = h("div", { class: "progress-fill" });

const filterButtons = FILTERS.map((option) => {
  const count = h("span", { class: "seg-count" });
  const button = h(
    "button",
    {
      type: "button",
      class: "seg-button",
      onclick: () => {
        filter = option;
        render();
      },
    },
    tr.conference[option],
    count,
  );
  return { option, button, count };
});

const status = actionBar(
  actionLink(page.ranking, [
    icon.arrowLeft(),
    h("span", { class: "not-phone-sr" }, tr.picks.back),
  ]),
  downloadButton("picks", tr.summary.downloadShort),
  actionLink(page.summary, [tr.picks.next, icon.arrowRight()], true),
);

function legend() {
  return h(
    "div",
    { class: "legend" },
    h(
      "div",
      {},
      h("span", { class: "chip chip-over" }, tr.picks.over),
      tr.picks.overHint,
    ),
    h(
      "div",
      {},
      h("span", { class: "chip chip-under" }, tr.picks.under),
      tr.picks.underHint,
    ),
  );
}

mountShell(
  "picks",
  pageIntro(tr.picks.step, tr.picks.title, tr.picks.lead, legend()),
  h(
    "div",
    { class: "board" },
    h("div", { class: "meter-sticky", "data-enter": true }, meter.el),
    isLocked ? lockNotice() : null,
    unrankedSlot,
    h(
      "div",
      { class: "toolbar", "data-enter": true },
      h(
        "div",
        { class: "toolbar-group" },
        h(
          "div",
          {
            class: "segmented",
            role: "group",
            "aria-label": tr.conference.tabsLabel,
          },
          filterButtons.map((f) => f.button),
        ),
        viewToggle(),
      ),
      h(
        "div",
        { class: "picked" },
        h(
          "span",
          { class: "muted" },
          pickedCount,
          " ",
          tr.picks.pickedOf(TEAMS.length),
        ),
        h("div", { class: "progress", "aria-hidden": "true" }, progress),
      ),
    ),
    sectionsWrap,
    h(
      "p",
      { class: "hint" },
      `${tr.picks.footnote} ${tr.picks.needsReviewMark} ${tr.picks.needsReview}.`,
    ),
  ),
  status.el,
);

let rows = new Map<TeamId, ReturnType<typeof pickRow>>();
let sectionCounts: { el: HTMLElement; teams: TeamId[] }[] = [];
let structureKey = "";

/** Rebuilds the team tables (filter, grouping or ranking changed). */
function buildSections(draft: Draft) {
  const summary = buildSummary(draft, WIN_LINES);
  const sections = summarySections(
    summary,
    getViewMode(),
    CONFERENCES.filter(
      (conference) => filter === "all" || filter === conference,
    ),
  );
  rows = new Map();
  sectionCounts = [];
  replace(
    sectionsWrap,
    sections.map((section) => {
      const count = h("strong", {});
      sectionCounts.push({
        el: count,
        teams: section.rows.map((row) => row.teamId),
      });
      return h(
        "section",
        {
          class: "pick-section",
          "aria-labelledby": `picks-title-${section.id}`,
          "data-reveal": true,
        },
        h(
          "div",
          { class: "section-head" },
          sectionTitle(`picks-title-${section.id}`, section),
          h(
            "div",
            { class: "muted" },
            count,
            " ",
            tr.picks.conferencePicked(section.rows.length),
          ),
        ),
        h(
          "div",
          { class: "card list" },
          h(
            "div",
            { class: "pick-grid list-head", "aria-hidden": "true" },
            h("div", {}, tr.picks.columns.rank),
            h("div", {}, tr.picks.columns.team),
            h("div", {}, tr.picks.columns.line),
            h("div", {}, tr.picks.columns.side),
            h("div", {}, tr.picks.columns.confidence),
            h("div", {}, tr.picks.columns.projection),
          ),
          h(
            "ol",
            {},
            section.rows.map(({ teamId, rank, line }) => {
              const row = pickRow(teamId, rank, line);
              rows.set(teamId, row);
              return row.li;
            }),
          ),
        ),
      );
    }),
  );
  revealOnScroll(sectionsWrap);
}

function render() {
  const draft = getDraft();
  const key = `${filter}|${getViewMode()}|${JSON.stringify(draft.ranking)}`;
  if (key !== structureKey) {
    structureKey = key;
    buildSections(draft);
  }
  const summary = buildSummary(draft, WIN_LINES);
  rows.forEach((row, teamId) => row.update(draft.picks[teamId]));
  sectionCounts.forEach(({ el, teams }) => {
    el.textContent = String(
      teams.filter((teamId) => draft.picks[teamId]?.side).length,
    );
  });
  meter.update(summary.total);
  pickedCount.textContent = String(summary.pickedCount);
  growTo(progress, (summary.pickedCount / summary.teamCount) * 100);
  filterButtons.forEach(({ option, button, count }) => {
    button.setAttribute("aria-pressed", String(filter === option));
    count.textContent = String(
      option === "all" ? summary.teamCount : summary.conferences[option].length,
    );
  });
  replace(
    unrankedSlot,
    summary.ranked
      ? null
      : h(
          "p",
          { class: "muted" },
          tr.picks.unranked,
          " ",
          h("a", { href: page.ranking }, tr.picks.unrankedLink),
        ),
  );
  status.setStatus(tr.picks.remaining(summary.teamCount - summary.pickedCount));
}

render();
subscribe(render);
onLock(() => window.location.reload());
enterPage();
