import "@/styles/main.css";
import { WIN_LINES } from "@/data/lines";
import { CONFERENCES, getTeam, type TeamId } from "@/data/teams";
import { tr } from "@/i18n/tr";
import { describeAbove, rankingConflicts } from "@/lib/consistency";
import {
  buildSummary,
  summarySections,
  type Summary,
  type SummaryRow,
} from "@/lib/summary";
import { formatLine } from "@/lib/totals";
import type { Draft } from "@/lib/validation";
import {
  actionBar,
  actionLink,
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
import { countTo, enterPage, revealOnScroll } from "@/ui/motion";
import { mountShell, page } from "@/ui/shell";
import { getDraft, getViewMode, subscribe } from "@/ui/store";

function stars(
  confidence: SummaryRow["confidence"],
  size: number,
  extraClass: string,
) {
  return h(
    "div",
    {
      class: `stars ${extraClass}`,
      role: "img",
      "aria-label": tr.picks.confidenceStar(confidence ?? 0),
    },
    [1, 2, 3].map((level) => {
      const on = (confidence ?? 0) >= level;
      const icon = star(on, size);
      if (!on) icon.classList.add("is-off");
      return icon;
    }),
  );
}

function summaryLine(row: SummaryRow): HTMLElement {
  const sideClass = row.side ? `is-${row.side}` : "";
  return h(
    "li",
    {
      class: `summary-row ${sideClass}`.trim(),
      "data-team": row.teamId,
      "data-row": true,
    },
    h("div", { class: "summary-rank" }, row.rank ?? "–"),
    teamBadge(row.teamId),
    teamName(row.teamId),
    h("div", { class: "summary-line" }, formatLine(row.line)),
    h(
      "div",
      { class: "summary-side" },
      row.side
        ? h(
            "span",
            { class: `chip chip-${row.side}` },
            row.side === "over" ? tr.picks.over : tr.picks.under,
          )
        : h(
            "span",
            { class: "faint" },
            h("span", { "aria-hidden": "true" }, "—"),
            h("span", { class: "sr-only" }, tr.summary.noPick),
          ),
      row.side ? stars(row.confidence, 12, "only-phone-flex") : null,
    ),
    stars(row.confidence, 20, "not-phone-flex"),
    h(
      "div",
      {
        class: `summary-projection ${row.conflict ? "is-conflict" : ""}`.trim(),
      },
      row.projectedWins ?? h("span", { class: "faint" }, "—"),
    ),
  );
}

function warnings(summary: Summary, draft: Draft): HTMLElement {
  const items: string[] = [];
  if (!summary.ranked) items.push(tr.summary.warn.unranked);
  if (summary.pickedCount < summary.teamCount) {
    items.push(
      tr.summary.warn.incomplete(summary.teamCount - summary.pickedCount),
    );
  }
  if (summary.totalStatus.level === "off") {
    items.push(tr.summary.warn.total(summary.totalStatus.deviation));
  }
  if (draft.ranking) {
    const nameOf = (teamId: TeamId) => getTeam(teamId).name;
    for (const conference of CONFERENCES) {
      for (const conflict of rankingConflicts(
        draft.ranking[conference],
        draft.picks,
      )) {
        const team = getTeam(conflict.teamId);
        items.push(
          tr.summary.warn.ranking(
            `${team.city} ${team.name}`,
            conflict.projectedWins,
            describeAbove(conflict, nameOf),
            conflict.above.length,
          ),
        );
      }
    }
  }
  for (const row of summary.conflicts) {
    if (row.conflict && row.projectedWins !== undefined) {
      const team = getTeam(row.teamId);
      items.push(
        `${team.city} ${team.name}: ${tr.picks.conflict[row.conflict](row.projectedWins, formatLine(row.line))}`,
      );
    }
  }
  if (items.length === 0) {
    return h("p", { class: "ok-note" }, icon.check(18), tr.summary.warn.none);
  }
  return h(
    "section",
    { class: "warn-box", "aria-labelledby": "summary-warnings" },
    h(
      "h2",
      { id: "summary-warnings", class: "warn-title" },
      icon.warn(),
      tr.summary.warn.title,
    ),
    h(
      "ul",
      {},
      items.map((item) => h("li", {}, item)),
    ),
  );
}

const initial = buildSummary(getDraft(), WIN_LINES);
const meter = winTotalMeter(initial.total);
const statsEl = h("dl", { class: "stats" });
const warningsSlot = h("div", {});
const tables = h("div", { class: "summary-columns" });

const status = actionBar(
  actionLink(
    page.picks,
    [icon.arrowLeft(), tr.summary.back],
    false,
    "not-phone-flex",
  ),
  downloadButton("ranking", tr.summary.downloadVariantShort.ranking),
  downloadButton("picks", tr.summary.downloadVariantShort.picks),
  downloadButton("all", tr.summary.downloadVariantShort.all, true),
);
status.setStatus(tr.summary.downloadHint);

mountShell(
  "summary",
  pageIntro(tr.summary.step, tr.summary.title, tr.summary.lead),
  h(
    "div",
    { class: "board" },
    h("div", { "data-enter": true }, meter.el),
    h("div", { "data-enter": true }, statsEl),
    h("div", { "data-enter": true }, warningsSlot),
    h("div", { class: "toolbar", "data-enter": true }, viewToggle()),
    tables,
  ),
  status.el,
);

let firstRender = true;
function render() {
  const draft = getDraft();
  const summary = buildSummary(draft, WIN_LINES);
  meter.update(summary.total, !firstRender);

  const stat = (label: string, value: number, suffix = "", tone = "") => {
    const number = h("span", {}, value);
    if (firstRender) countTo(number, 0, value);
    return h(
      "div",
      { class: "card stat" },
      h("dt", { class: "label" }, label),
      h("dd", { class: `stat-value ${tone}`.trim() }, number, suffix),
    );
  };
  replace(
    statsEl,
    stat(
      tr.summary.stats.picked,
      summary.pickedCount,
      ` / ${summary.teamCount}`,
    ),
    stat(tr.picks.over, summary.overCount, "", "tone-over"),
    stat(tr.picks.under, summary.underCount, "", "tone-under"),
    stat(tr.summary.stats.projections, summary.projectionCount),
    stat(tr.summary.stats.maxPoints, summary.maxPoints),
  );
  replace(warningsSlot, warnings(summary, draft));

  replace(
    tables,
    CONFERENCES.map((conference) =>
      h(
        "div",
        { class: "summary-column" },
        summarySections(summary, getViewMode(), [conference]).map((section) =>
          h(
            "section",
            {
              class: "summary-section",
              "aria-labelledby": `summary-title-${section.id}`,
              "data-reveal": true,
            },
            sectionTitle(`summary-title-${section.id}`, section),
            h(
              "div",
              { class: "card list" },
              h(
                "div",
                { class: "summary-row list-head", "aria-hidden": "true" },
                h(
                  "div",
                  {},
                  h("span", { class: "only-phone" }, "#"),
                  h("span", { class: "not-phone" }, tr.picks.columns.rank),
                ),
                h("div", { class: "span-2" }, tr.picks.columns.team),
                h("div", { class: "align-end" }, tr.picks.columns.line),
                h("div", {}, tr.summary.columns.side),
                h("div", { class: "not-phone" }, tr.picks.columns.confidence),
                h("div", { class: "align-end" }, tr.summary.columns.projection),
              ),
              h("ol", {}, section.rows.map(summaryLine)),
            ),
          ),
        ),
      ),
    ),
  );
  revealOnScroll(tables);
  firstRender = false;
}

render();
subscribe(render);
enterPage();
