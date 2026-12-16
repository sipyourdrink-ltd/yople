const alphabet = new Intl.Collator("en", {numeric:true, sensitivity:"base"});

// Only the sort key loses its initial English article. Keep the source text for search and display.
function titleKey({title, locale}) {
  const text = title.trim();
  return locale && !/^en(?:-|$)/i.test(locale) ? text : text.replace(/^(?:an?|the)\s+/i, "");
}

export function compareTitles(a, b) {
  return alphabet.compare(titleKey(a), titleKey(b)) || alphabet.compare(a.id, b.id);
}
