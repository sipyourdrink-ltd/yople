// A release must explicitly select reviewed surfaces. Empty also disables the
// preference UI and storage access. Server configuration cannot opt a browser in.
export const approvedUsage = Object.freeze([]);

export const browserUsage = new Map([
  ["yople-record-open", {surface:"website", origins:["https://yople.org"]}],
  ["yople-docs-open", {surface:"docs", origins:["https://docs.yople.org"]}],
  ["yople-playground-run", {surface:"playground", origins:["https://yople.org","https://api.yople.org"]}],
  ["yople-download-click", {surface:"downloads", origins:["https://yople.org"]}]
]);

export function excludedAgent(agent) {
  return !agent || /bot|spider|crawl|slurp|preview|headless|webdriver|selenium|playwright|puppeteer|lighthouse|pagespeed|synthetic|monitor|uptime|health[-_ ]?check|prerender|prefetch/i.test(agent);
}
