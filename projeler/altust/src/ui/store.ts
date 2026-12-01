import { SEASON } from "@config/season";
import { emptyDraft, parseDraft } from "@/lib/draft";
import { isLocked } from "@/lib/lock";
import { parseViewMode, type ViewMode } from "@/lib/summary";
import type { Draft } from "@/lib/validation";

/**
 * The prediction being edited, kept in localStorage and shared across pages and tabs.
 * Pages subscribe and redraw what changed; nothing else writes the draft.
 */
const STORAGE_KEY = `nba-tahmin:draft:${SEASON.id}`;
const VIEW_KEY = "nba-tahmin:view";
const LOCK_CHECK_INTERVAL_MS = 30_000;

let cachedRaw: string | null = null;
let cachedDraft: Draft = emptyDraft(SEASON.id);
/** false once localStorage turned out to be unusable; the draft then lives in memory. */
let storageUsable = true;
let memoryView: ViewMode = "conference";
const listeners = new Set<() => void>();

function notify(): void {
  listeners.forEach((listener) => listener());
}

window.addEventListener("storage", (event) => {
  if (event.key === STORAGE_KEY || event.key === VIEW_KEY) notify();
});

export function getDraft(): Draft {
  if (!storageUsable) return cachedDraft;
  let raw: string | null;
  try {
    raw = window.localStorage.getItem(STORAGE_KEY);
  } catch {
    storageUsable = false;
    return cachedDraft;
  }
  if (raw !== cachedRaw) {
    cachedRaw = raw;
    cachedDraft = parseDraft(raw, SEASON.id);
  }
  return cachedDraft;
}

/** true once the season's first game has tipped off. */
export function locked(): boolean {
  return isLocked(new Date(), SEASON.lockAt);
}

/** Applies `change` to the draft and saves it; ignored after the lock. */
export function updateDraft(change: (draft: Draft) => Draft): void {
  if (locked()) return;
  const next = change(getDraft());
  cachedRaw = JSON.stringify(next);
  cachedDraft = next;
  if (storageUsable) {
    try {
      window.localStorage.setItem(STORAGE_KEY, cachedRaw);
    } catch {
      storageUsable = false;
    }
  }
  notify();
}

/** Whether teams are listed by conference or by division; remembered per browser. */
export function getViewMode(): ViewMode {
  if (!storageUsable) return memoryView;
  try {
    return parseViewMode(window.localStorage.getItem(VIEW_KEY));
  } catch {
    return memoryView;
  }
}

export function setViewMode(mode: ViewMode): void {
  memoryView = mode;
  try {
    window.localStorage.setItem(VIEW_KEY, mode);
  } catch {
    storageUsable = false;
  }
  notify();
}

/** Calls `listener` whenever the draft or the view mode changes (also from other tabs). */
export function subscribe(listener: () => void): () => void {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

/** Calls `listener` once when the lock time passes while the page is open. */
export function onLock(listener: () => void): void {
  if (locked()) return;
  const timer = window.setInterval(() => {
    if (!locked()) return;
    window.clearInterval(timer);
    listener();
  }, LOCK_CHECK_INTERVAL_MS);
}
