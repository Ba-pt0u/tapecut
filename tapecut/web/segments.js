import { api } from "./api.js";
import { clock, h } from "./dom.js";
import { t } from "./i18n.js";
import { colourOf } from "./timeline.js";

/** One card per segment: picture, times, date, title, place. */
export function segmentCards(tape, { locked, geocoding, seek, change, merge }) {
  if (!tape.segments.length) return [h("p", { className: "muted" }, t("noSegments"))];
  return tape.segments.map((segment, i) => {
    const field = (key, extra) => h("input", { type: "text", value: segment[key] ?? "", disabled: locked,
      "aria-label": t(key), placeholder: t(key), "data-focus": `${key}-${i}`, ...extra,
      onchange: (e) => change(i, { [key]: e.target.value.trim() }) });
    const at = Math.min(segment.start + 2, (segment.start + segment.end) / 2);
    const picture = h("button", { className: "thumb", title: clock(segment.start), onclick: () => seek(segment.start) },
      h("img", { src: `/api/files/${tape.id}/thumb?t=${at.toFixed(1)}`, alt: "", loading: "lazy" }),
      h("span", {}, `${clock(segment.start)} – ${clock(segment.end)}`));

    const found = h("div", { className: "places" });
    // suggestions belong to the text that was searched
    const place = field("place", { oninput: () => found.replaceChildren() });
    const search = geocoding && h("button", { disabled: locked, onclick: async () => {
      const query = place.value;
      const { places } = await api("GET", `geocode?q=${encodeURIComponent(query)}`);
      if (place.value !== query) return;
      found.replaceChildren(...places.map((p) => h("button", {
        onclick: () => change(i, { place: p.name, lat: p.lat, lon: p.lon }) }, p.name)));
    } }, t("search"));

    const card = h("article", { className: "segment", "data-start": segment.start, "data-end": segment.end },
      picture,
      h("div", { className: "fields" },
        h("div", { className: "line" },
          field("date", { placeholder: "YYYY-MM-DD", size: 11, className: "date" }),
          tape.exported?.[i] && h("span", { className: "done" }, `✓ ${t("exportedOne")}`),
          (segment.flags ?? []).map((f) => h("span", { className: "flag" }, t(f)))),
        field("title"),
        h("div", { className: "line" }, place, search),
        found,
        h("div", { className: "line" },
          h("label", {}, h("input", { type: "checkbox", checked: !!segment.skip, disabled: locked,
            "data-focus": `skip-${i}`, onchange: (e) => change(i, { skip: e.target.checked }) }), ` ${t("skip")}`),
          i > 0 && h("button", { className: "merge", disabled: locked, onclick: () => merge(i) }, `⤒ ${t("merge")}`))));
    card.classList.toggle("skipped", !!segment.skip);
    card.style.borderLeftColor = colourOf(tape.segments, segment);
    return card;
  });
}
