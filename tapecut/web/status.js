/** What the tape needs next. */
export function progressOf(file) {
  if (!file.segments) return file.analysed ? "statusEmpty" : "statusNew";
  if (!file.kept) return "statusSkipped";
  return file.done === file.kept ? "statusExported" : "statusReview";
}
