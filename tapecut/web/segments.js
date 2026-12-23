import { api } from "./api.js";
import { clock, h, stampText, thumbUrl } from "./dom.js";
import { t } from "./i18n.js";

/** The days of the tape, one row each; the selected row opens its form. */
export function segmentCards(tape, { locked, geocoding, select, change, merge }) {
  if (!tape.segments.length) return [h("p", { className: "muted" }, t("noSegments"))];
  return tape.segments.map((segment, i) => {
    const field = (key, extra) => h("input", { type: "text", value: segment[key] ?? "", disabled: locked,
      "data-focus": `${key}-${i}`, ...extra,
      onchange: (e) => change(i, { [key]: e.target.value.trim() }) });
    const labelled = (key, control) => h("label", { className: "field-label" }, t(key), control);

    const stamp = h("span", { className: "stamp" }, segment.date ? stampText(segment.date) : t("undated"));
    const title = h("strong", {}, segment.title || t("untitled"));
    const summary = h("button", { className: "summary", "data-focus": `row-${i}`, onclick: () => select(i) },
      h("img", { src: thumbUrl(tape.id, segment), alt: "", loading: "lazy" }),
      stamp, title,
      // "undated" is already what the stamp says
      h("span", { className: "flags" }, (segment.flags ?? []).filter((f) => f !== "undated")
        .map((f) => h("span", { className: "flag" }, t(f)))),
      h("span", { className: "muted times" }, `${clock(segment.start)} – ${clock(segment.end)}`),
      tape.exported?.[i] ? h("span", { className: "done", title: t("exportedOne") },
        h("span", { "aria-hidden": "true" }, "✓"), h("span", { className: "sr" }, t("exportedOne")))
        : h("span", {}));

    const found = h("div", { className: "places" });
    // suggestions belong to the text that was searched
    const place = field("place", { placeholder: t("addPlace"), oninput: () => found.replaceChildren() });
    const search = geocoding && h("button", { disabled: locked, onclick: async () => {
      const query = place.value;
      const { places } = await api("GET", `geocode?q=${encodeURIComponent(query)}`);
      if (place.value !== query) return;
      found.replaceChildren(...places.map((p) => h("button", {
        onclick: () => change(i, { place: p.name, lat: p.lat, lon: p.lon }) }, p.name)));
    } }, t("search"));

    const card = h("article", { className: "segment", "data-start": segment.start, "data-end": segment.end },
      summary,
      h("div", { className: "details" },
        labelled("title", field("title")),
        labelled("place", h("span", { className: "line" }, place, search)),
        h("div", { className: "line" },
          labelled("date", field("date", { placeholder: "YYYY-MM-DD", size: 11, className: "date" })),
          i > 0 && h("button", { disabled: locked, title: t("merge"), onclick: () => merge(i) }, t("mergeShort")),
          h("label", { className: "toggle" }, h("input", { type: "checkbox", checked: !!segment.skip,
            disabled: locked, "data-focus": `skip-${i}`,
            onchange: (e) => change(i, { skip: e.target.checked }) }), ` ${t("skip")}`)),
        found));
    card.classList.toggle("skipped", !!segment.skip);
    return card;
  });
}
