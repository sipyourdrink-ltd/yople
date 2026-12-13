// Share public brief terms and optional subject labels across all search summaries.
export function keywords(card) {
  return [card.brief?.inputs, card.brief?.deliverable, ...(card.search_topics ?? []),
    ...new Set(card.stages.map(s => s.role))].join(" ");
}
