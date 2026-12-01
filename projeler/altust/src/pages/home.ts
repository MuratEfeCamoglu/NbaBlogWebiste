import "@/styles/main.css";
import { SEASON } from "@config/season";
import { CONFERENCES, TEAMS } from "@/data/teams";
import { tr } from "@/i18n/tr";
import { teamBadge } from "@/ui/components";
import { h } from "@/ui/dom";
import { icon } from "@/ui/icons";
import { enterPage, revealOnScroll } from "@/ui/motion";
import { mountShell, page } from "@/ui/shell";

const hero = h(
  "section",
  { class: "hero" },
  h("p", { class: "eyebrow", "data-enter": true }, tr.home.eyebrow(SEASON.id)),
  h("h1", { class: "hero-title", "data-enter": true }, tr.home.title),
  h("p", { class: "lead", "data-enter": true }, tr.home.lead),
  h(
    "a",
    {
      href: page.ranking,
      class: "action action-primary action-lg",
      "data-enter": true,
    },
    tr.home.start,
    icon.arrowRight(),
  ),
);

const steps = h(
  "section",
  { class: "block", "aria-labelledby": "steps-title" },
  h(
    "h2",
    { id: "steps-title", class: "label", "data-enter": true },
    tr.home.stepsTitle,
  ),
  h(
    "ol",
    { class: "step-cards" },
    tr.home.steps.map((step) =>
      h(
        "li",
        { class: "card step-card", "data-enter": true },
        h("span", { class: "step-number" }, step.number),
        h("span", { class: "step-title" }, step.title),
        h("span", { class: "step-text" }, step.text),
      ),
    ),
  ),
);

const teams = h(
  "section",
  { class: "block", "aria-labelledby": "teams-title", "data-reveal": true },
  h(
    "div",
    { class: "block-head" },
    h("h2", { id: "teams-title", class: "label" }, tr.home.teamsTitle),
    h("span", { class: "muted" }, tr.home.teamCount(TEAMS.length)),
  ),
  h(
    "div",
    { class: "conference-cards" },
    CONFERENCES.map((conference) =>
      h(
        "div",
        { class: "card conference-card" },
        h(
          "h3",
          { class: "section-title" },
          tr.conference[conference],
          h("span", { class: "section-suffix" }, tr.conference.suffix),
        ),
        h(
          "ul",
          { class: "badge-grid" },
          TEAMS.filter((team) => team.conference === conference).map((team) =>
            h("li", { "data-row": true }, teamBadge(team.id)),
          ),
        ),
      ),
    ),
  ),
);

mountShell(undefined, hero, steps, teams);
enterPage();
revealOnScroll();
