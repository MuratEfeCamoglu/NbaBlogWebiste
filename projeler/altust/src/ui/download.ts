import { SEASON } from "@config/season";
import { WIN_LINES } from "@/data/lines";
import { tr } from "@/i18n/tr";
import { buildSummary } from "@/lib/summary";
import { h, replace } from "@/ui/dom";
import { icon } from "@/ui/icons";
import { getDraft, getViewMode } from "@/ui/store";
import {
  downloadBlob,
  prefersShareSheet,
  renderSummaryImage,
  shareImage,
  type ImageVariant,
} from "@/ui/summaryImage";

function canShareFile(blob: Blob, fileName: string): boolean {
  try {
    const file = new File([blob], fileName, { type: "image/png" });
    return navigator.canShare?.({ files: [file] }) ?? false;
  } catch {
    return false;
  }
}

function errorDetail(error: unknown): string {
  if (error instanceof Error) return `${error.name}: ${error.message}`;
  return String(error);
}

/**
 * Downloads the current prediction (or one part of it) as a PNG. On touch devices a preview opens
 * right away; from there the image can be shared, saved or long-pressed, because a bare download
 * link does not work in every mobile browser. Failures show in the preview instead of vanishing.
 */
export function downloadButton(
  variant: ImageVariant,
  shortLabel: string,
  primary = false,
  extraClass = "",
): HTMLElement {
  const label = tr.summary.download[variant];
  const title = tr.summary.imageTitle[variant];
  const text = h("span", {});
  const button = h(
    "button",
    {
      type: "button",
      class: `action ${primary ? "action-primary" : ""} ${extraClass}`.trim(),
      "aria-label": label,
    },
    icon.download(),
    text,
  );
  const alert = h("span", { role: "alert", class: "sr-only" });
  const wrap = h("span", { class: "download-wrap" }, button, alert);

  function setState(state: "idle" | "working" | "failed") {
    button.toggleAttribute("disabled", state === "working");
    button.setAttribute(
      "aria-label",
      state === "working" ? tr.summary.downloading : label,
    );
    button.title = state === "failed" ? tr.summary.downloadError : "";
    if (state === "working") replace(text, tr.summary.downloading);
    else if (state === "failed") replace(text, tr.summary.retry);
    else
      replace(
        text,
        h("span", { class: "only-phone" }, shortLabel),
        h("span", { class: "not-phone" }, label),
      );
    alert.textContent = state === "failed" ? tr.summary.downloadError : "";
  }
  setState("idle");

  async function run(preview: Preview | null) {
    setState("working");
    preview?.working();
    try {
      const summary = buildSummary(getDraft(), WIN_LINES);
      const blob = await renderSummaryImage(summary, variant, getViewMode());
      const fileName = tr.summary.fileName[variant](SEASON.id);
      if (preview) preview.ready(blob, fileName, canShareFile(blob, fileName));
      else downloadBlob(blob, fileName);
      setState("idle");
    } catch (error) {
      setState("failed");
      preview?.failed(errorDetail(error));
    }
  }

  button.addEventListener("click", () => {
    if (prefersShareSheet()) {
      const preview = openPreview(
        title,
        () => run(preview),
        () => setState("idle"),
      );
      void run(preview);
    } else {
      void run(null);
    }
  });
  return wrap;
}

interface Preview {
  working(): void;
  ready(blob: Blob, fileName: string, canShare: boolean): void;
  failed(detail: string): void;
}

function openPreview(
  title: string,
  onRetry: () => void,
  onClose: () => void,
): Preview {
  let url: string | null = null;
  const body = h("div", { class: "preview-body" });
  const dialog = h(
    "dialog",
    { class: "preview", "aria-labelledby": "image-preview-title" },
    h(
      "div",
      { class: "preview-inner" },
      h(
        "div",
        { class: "preview-head" },
        h("h2", { id: "image-preview-title" }, title),
        h(
          "button",
          {
            type: "button",
            class: "icon-button",
            "aria-label": tr.summary.previewClose,
            onclick: () => dialog.close(),
          },
          icon.close(),
        ),
      ),
      body,
    ),
  );
  dialog.addEventListener("click", (event) => {
    if (event.target === dialog) dialog.close();
  });
  dialog.addEventListener("close", () => {
    if (url) URL.revokeObjectURL(url);
    dialog.remove();
    onClose();
  });
  document.body.appendChild(dialog);
  if (typeof dialog.showModal === "function") dialog.showModal();
  else dialog.setAttribute("open", "");

  return {
    working() {
      replace(
        body,
        h(
          "p",
          { class: "preview-wait", role: "status" },
          h("span", { class: "spinner", "aria-hidden": "true" }),
          tr.summary.preparing,
        ),
      );
    },
    failed(detail) {
      replace(
        body,
        h(
          "div",
          { class: "preview-error", role: "alert" },
          h("p", { class: "preview-error-title" }, tr.summary.downloadError),
          h("p", { class: "preview-error-detail" }, detail),
          h(
            "button",
            {
              type: "button",
              class: "action action-primary",
              onclick: onRetry,
            },
            tr.summary.retry,
          ),
        ),
      );
    },
    ready(blob, fileName, canShare) {
      if (url) URL.revokeObjectURL(url);
      url = URL.createObjectURL(blob);
      const share = canShare
        ? h(
            "button",
            {
              type: "button",
              class: "action action-primary",
              onclick: async () => {
                if (!(await shareImage(blob, fileName)))
                  downloadBlob(blob, fileName);
              },
            },
            icon.share(),
            tr.summary.share,
          )
        : null;
      replace(
        body,
        h(
          "div",
          { class: "preview-image" },
          h("img", { src: url, alt: title }),
        ),
        h("p", { class: "preview-hint" }, tr.summary.previewHint),
        h(
          "div",
          { class: "preview-actions" },
          share,
          h(
            "a",
            {
              href: url,
              download: fileName,
              class: `action ${canShare ? "" : "action-primary"}`.trim(),
            },
            icon.download(),
            tr.summary.save,
          ),
        ),
      );
    },
  };
}
