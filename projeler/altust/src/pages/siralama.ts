import "@/styles/main.css";
import Sortable from "sortablejs";
import {
  CONFERENCES,
  getTeam,
  type Conference,
  type TeamId,
} from "@/data/teams";
import { tr } from "@/i18n/tr";
import {
  describeAbove,
  rankingConflicts,
  sortByProjection,
} from "@/lib/consistency";
import { setRanking } from "@/lib/draft";
import { defaultRanking, moveTeam } from "@/lib/ranking";
import type { Draft, Ranking } from "@/lib/validation";
import {
  actionBar,
  actionLink,
  lockNotice,
  pageIntro,
  teamBadge,
  teamName,
  warningBox,
} from "@/ui/components";
import { downloadButton } from "@/ui/download";
import { h, replace, srOnly } from "@/ui/dom";
import { icon } from "@/ui/icons";
import { cascade, enterPage, reducedMotion } from "@/ui/motion";
import { mountShell, page } from "@/ui/shell";
import { getDraft, locked, onLock, subscribe, updateDraft } from "@/ui/store";

const DEFAULT_RANKING = defaultRanking();
const isLocked = locked();

const label = (teamId: TeamId) => {
  const team = getTeam(teamId);
  return `${team.city} ${team.name}`;
};

function currentRanking(draft: Draft = getDraft()): Ranking {
  return draft.ranking ?? DEFAULT_RANKING;
}

function saveConference(conference: Conference, order: TeamId[]): void {
  updateDraft((draft) =>
    setRanking(draft, { ...currentRanking(draft), [conference]: order }),
  );
}

/** Screen-reader announcements for drag-and-drop and keyboard moves. */
const announcer = h("div", {
  class: "sr-only",
  "aria-live": "assertive",
  role: "status",
});
function announce(text: string): void {
  announcer.textContent = text;
}

interface Row {
  li: HTMLLIElement;
  handle: HTMLButtonElement;
  rank: HTMLSpanElement;
  projection: HTMLSpanElement;
  up: HTMLButtonElement;
  down: HTMLButtonElement;
}

/** One conference: a sortable list of 15 teams with a conflict notice above it. */
function conferenceBoard(conference: Conference) {
  const rows = new Map<TeamId, Row>();
  const notice = h("div", { class: "conflict-slot" });
  const list = h("ol", {
    class: "card list rank-list",
    "aria-label": tr.ranking.listLabel(tr.conference.names[conference]),
  });
  const section = h(
    "section",
    {
      class: "rank-section",
      "aria-labelledby": `ranking-title-${conference}`,
      "data-enter": true,
    },
    h(
      "h2",
      { id: `ranking-title-${conference}`, class: "section-title" },
      tr.conference[conference],
      h("span", { class: "section-suffix" }, tr.conference.suffix),
    ),
    notice,
    list,
  );

  /** Keyboard move in progress: the team, where it started and where it is now. */
  let grab: { teamId: TeamId; from: number; at: number } | null = null;
  /** true while a keyboard move re-inserts the row; the handle's blur then is not a cancel. */
  let moving = false;

  const orderInDom = () =>
    [...list.children].map((li) => (li as HTMLElement).dataset.team as TeamId);

  function moveBy(teamId: TeamId, offset: -1 | 1) {
    const order = [...currentRanking()[conference]];
    const index = order.indexOf(teamId);
    saveConference(conference, moveTeam(order, index, index + offset));
  }

  function keyboardMove(event: KeyboardEvent, teamId: TeamId) {
    if (isLocked) return;
    const row = rows.get(teamId)!;
    const order = orderInDom();
    const at = order.indexOf(teamId);
    if (event.key === " " || event.key === "Enter") {
      event.preventDefault();
      if (!grab) {
        grab = { teamId, from: at, at };
        row.li.classList.add("is-grabbed");
        announce(tr.ranking.announce.start(label(teamId)));
      } else {
        row.li.classList.remove("is-grabbed");
        grab = null;
        announce(tr.ranking.announce.end(label(teamId), at + 1));
        saveConference(conference, order);
      }
    } else if (grab && (event.key === "ArrowUp" || event.key === "ArrowDown")) {
      event.preventDefault();
      const next = at + (event.key === "ArrowUp" ? -1 : 1);
      if (next < 0 || next >= order.length) return;
      const sibling =
        list.children[event.key === "ArrowUp" ? next : next + 1] ?? null;
      moving = true;
      list.insertBefore(row.li, sibling);
      row.handle.focus();
      moving = false;
      grab.at = next;
      announce(tr.ranking.announce.over(label(teamId), next + 1));
    } else if (grab && event.key === "Escape") {
      event.preventDefault();
      cancelGrab();
    }
  }

  function cancelGrab() {
    if (!grab) return;
    const { teamId } = grab;
    rows.get(teamId)?.li.classList.remove("is-grabbed");
    grab = null;
    announce(tr.ranking.announce.cancel(label(teamId)));
    render(getDraft());
    rows.get(teamId)?.handle.focus();
  }

  function createRow(teamId: TeamId): Row {
    const name = label(teamId);
    const handle = h(
      "button",
      {
        type: "button",
        class: "handle",
        "aria-label": tr.ranking.dragHandle(name),
        disabled: isLocked,
        onkeydown: (event: KeyboardEvent) => keyboardMove(event, teamId),
        onblur: () => {
          if (!moving && grab?.teamId === teamId) cancelGrab();
        },
      },
      icon.grip(),
    );
    const up = h(
      "button",
      {
        type: "button",
        class: "icon-button",
        "aria-label": tr.ranking.moveUp(name),
        onclick: () => moveBy(teamId, -1),
      },
      icon.chevronUp(),
    );
    const down = h(
      "button",
      {
        type: "button",
        class: "icon-button",
        "aria-label": tr.ranking.moveDown(name),
        onclick: () => moveBy(teamId, 1),
      },
      icon.chevronDown(),
    );
    const rank = h("span", { class: "rank-number" });
    const projection = h("span", { class: "rank-projection" });
    const li = h(
      "li",
      { class: "rank-row", "data-team": teamId, "data-row": true },
      handle,
      rank,
      teamBadge(teamId),
      teamName(teamId, "span"),
      projection,
      h("span", { class: "move-buttons" }, up, down),
    );
    return { li, handle, rank, projection, up, down };
  }

  function render(draft: Draft) {
    const order = currentRanking(draft)[conference];
    const conflicts = rankingConflicts(order, draft.picks);
    const conflicted = new Set(conflicts.map((conflict) => conflict.teamId));

    order.forEach((teamId, index) => {
      let row = rows.get(teamId);
      if (!row) {
        row = createRow(teamId);
        rows.set(teamId, row);
      }
      row.rank.textContent = String(index + 1);
      row.up.disabled = isLocked || index === 0;
      row.down.disabled = isLocked || index === order.length - 1;
      const wins = draft.picks[teamId]?.projectedWins;
      const conflict = conflicted.has(teamId);
      row.projection.classList.toggle("is-conflict", conflict);
      row.projection.title = conflict ? tr.ranking.conflictMark : "";
      if (wins === undefined) replace(row.projection);
      else
        replace(
          row.projection,
          conflict ? icon.warn(14) : null,
          h("span", { "aria-hidden": "true" }, wins),
          srOnly(
            `${tr.ranking.projection(wins)}${conflict ? `. ${tr.ranking.conflictMark}` : ""}`,
          ),
        );
      if (list.children[index] !== row.li)
        list.insertBefore(row.li, list.children[index] ?? null);
    });

    const nameOf = (teamId: TeamId) => getTeam(teamId).name;
    if (conflicts.length === 0) replace(notice);
    else
      replace(
        notice,
        warningBox(
          tr.ranking.conflictTitle,
          conflicts.map((conflict) =>
            tr.ranking.conflictItem(
              nameOf(conflict.teamId),
              conflict.projectedWins,
              describeAbove(conflict, nameOf),
              conflict.above.length,
            ),
          ),
          h(
            "div",
            { class: "warn-actions" },
            h(
              "button",
              {
                type: "button",
                class: "warn-button",
                disabled: isLocked,
                onclick: () =>
                  updateDraft((current) => {
                    const base = currentRanking(current);
                    return setRanking(current, {
                      ...base,
                      [conference]: sortByProjection(
                        base[conference],
                        current.picks,
                      ),
                    });
                  }),
              },
              tr.ranking.sortByProjection,
            ),
            h("span", { class: "muted" }, tr.ranking.sortHint),
          ),
        ),
      );
  }

  Sortable.create(list, {
    handle: ".handle",
    disabled: isLocked,
    forceFallback: true,
    fallbackTolerance: 3,
    animation: reducedMotion ? 0 : 200,
    easing: "cubic-bezier(0.16, 1, 0.3, 1)",
    ghostClass: "is-ghost",
    chosenClass: "is-chosen",
    dragClass: "is-dragging",
    onStart: (event) => {
      const teamId = (event.item as HTMLElement).dataset.team as TeamId;
      announce(tr.ranking.announce.start(label(teamId)));
    },
    onEnd: (event) => {
      const teamId = (event.item as HTMLElement).dataset.team as TeamId;
      if (event.oldIndex === event.newIndex) {
        announce(tr.ranking.announce.cancel(label(teamId)));
        return;
      }
      announce(
        tr.ranking.announce.end(label(teamId), (event.newIndex ?? 0) + 1),
      );
      saveConference(conference, orderInDom());
    },
  });

  return { section, list, render, isGrabbing: () => grab !== null };
}

const boards = CONFERENCES.map(conferenceBoard);
const status = actionBar(
  h(
    "button",
    {
      type: "button",
      class: "action",
      onclick: () => updateDraft((draft) => setRanking(draft, DEFAULT_RANKING)),
    },
    h(
      "span",
      { class: "only-phone", "aria-hidden": "true" },
      tr.ranking.resetShort,
    ),
    h("span", { class: "not-phone-sr" }, tr.ranking.reset),
  ),
  downloadButton("ranking", tr.summary.downloadShort),
  actionLink(page.picks, [tr.ranking.next, icon.arrowRight()], true),
);
const resetButton = status.el.querySelector("button")!;

// Leaving for the picks page saves the alphabetical order too, so ranks show there.
status.el
  .querySelector(`a[href="${page.picks}"]`)!
  .addEventListener("click", () =>
    updateDraft((draft) =>
      draft.ranking ? draft : setRanking(draft, currentRanking(draft)),
    ),
  );

mountShell(
  "ranking",
  pageIntro(tr.ranking.step, tr.ranking.title, tr.ranking.lead),
  h(
    "div",
    { class: "board" },
    isLocked ? lockNotice() : null,
    h(
      "div",
      { class: "rank-grid" },
      boards.map((board) => board.section),
    ),
    h("p", { class: "hint not-phone" }, tr.ranking.keyboardHint),
    announcer,
  ),
  status.el,
);

function render() {
  if (boards.some((board) => board.isGrabbing())) return;
  const draft = getDraft();
  // Keep keyboard focus on the same control when rows move.
  const focusedLabel = document.activeElement?.getAttribute("aria-label");
  boards.forEach((board) => board.render(draft));
  if (
    focusedLabel &&
    document.activeElement?.getAttribute("aria-label") !== focusedLabel
  ) {
    document
      .querySelector<HTMLElement>(`[aria-label="${CSS.escape(focusedLabel)}"]`)
      ?.focus();
  }
  status.setStatus(draft.ranking ? tr.ranking.saved : tr.ranking.unsaved);
  resetButton.disabled = isLocked || draft.ranking === null;
}

render();
subscribe(render);
onLock(() => window.location.reload());
enterPage();
boards.forEach((board) =>
  cascade(board.list.querySelectorAll("[data-row]"), 0.3),
);
