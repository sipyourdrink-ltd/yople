// Run after npm ci and before the final distribution checksums are computed.
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";

const root = new URL("../", import.meta.url);
const read = path => readFileSync(new URL(path, root), "utf8").replace(/\r\n?/g, "\n").trim();
const lock = JSON.parse(read("package-lock.json")).packages;

// Astro's browser code hydrates the React islands. Avoid pulling its entire
// compiler, dev server and platform-dependent build toolchain into the list.
const framework = [
  "astro", "@astrojs/react", "@astrojs/react-renderer", "@astrojs/runtime",
  "@astrojs/internal-helpers", "vite", "rolldown",
];

function packagePath(name, parent = "") {
  // Resolve nested runtime dependencies before considering a hoisted copy.
  for (;;) {
    const path = (parent ? parent + "/" : "") + "node_modules/" + name;
    if (Object.hasOwn(lock, path)) return path;
    if (!parent) throw new Error("Missing locked package " + name);
    parent = parent.replace(/(^|\/)node_modules\/(?:@[^/]+\/)?[^/]+$/, "");
  }
}

function notice(path, pkg) {
  if (!["MIT", "ISC", "OFL-1.1", "0BSD"].includes(pkg.license)) {
    throw new Error("Review license for " + pkg.name);
  }
  // Vite's LICENSE.md also contains notices for the dependencies of its CLI.
  if (pkg.name === "vite") {
    return read(path + "/LICENSE.md").split("\n# Licenses of bundled dependencies")[0].trim();
  }
  if (pkg.name === "tslib") {
    return read(path + "/CopyrightNotice.txt") + "\n\n" + read(path + "/LICENSE.txt");
  }
  const text = read(path + "/LICENSE");
  if (pkg.name === "@fontsource-variable/source-serif-4") {
    // The package LICENSE credits Google. Preserve the extra copyright and
    // reserved name in the supplied WOFF2 font's OpenType name record 0.
    if (pkg.version !== "5.3.2") throw new Error("Recheck Source Serif 4 font metadata");
    return "© 2014 - 2021 Adobe Systems Incorporated (http://www.adobe.com/), " +
      "with Reserved Font Name ‘Source’.\n\n" + text;
  }
  // Include the entire Lucide file, including its Feather attribution and MIT terms.
  return text;
}

export function renderNotices() {
  const seen = new Set();
  const groups = new Map();
  function collect(path, recurse) {
    if (seen.has(path)) return;
    seen.add(path);
    const pkg = JSON.parse(read(path + "/package.json"));
    const pinned = lock[path];
    if (!path.endsWith("node_modules/" + pkg.name) ||
        pkg.version !== pinned.version || pkg.license !== pinned.license) {
      throw new Error("Installed package differs from lockfile for " + pkg.name);
    }
    const text = notice(path, pkg);
    if (!text) throw new Error("Empty notice for " + pkg.name);
    if (!groups.has(text)) groups.set(text, []);
    groups.get(text).push(pkg.name + "@" + pkg.version + " (" + pkg.license + ")");
    if (recurse) {
      for (const name of Object.keys(pkg.dependencies ?? {}).sort()) {
        collect(packagePath(name, path), true);
      }
    }
  }

  for (const name of Object.keys(lock[""].dependencies).sort()) {
    if (!framework.includes(name)) collect(packagePath(name), true);
  }
  for (const name of framework) collect(packagePath(name), false);

  const blocks = [...groups].map(([text, names]) => names.sort().join("\n") + "\n\n" + text);
  const design = JSON.parse(read("docs/design.lock.json"));
  return [
    "Yople — Third-party notices",
    "The web edition uses Inter and Source Serif 4, Lucide icons, React, Radix UI\n" +
    "and Astro. The notices below cover these packages, their browser dependencies\n" +
    "and selected build helpers. Each component retains its own license.",
    ...blocks.sort(),
    read("src/components/playground/NOTICE.md"),
    "Ecosystem link data — " + design.repository + "\nRevision: " + design.revision +
      "\nSource: " + design.asset.source + "\nSHA-256: " + design.asset.sha256 +
      "\n" + design.copyright + "\nLicensed under Apache-2.0; see LICENSE.",
  ].join("\n\n" + "-".repeat(72) + "\n\n") + "\n";
}

if (import.meta.main) {
  const text = renderNotices();
  const output = new URL("dist/", root);
  mkdirSync(output, { recursive: true });
  writeFileSync(new URL("THIRD-PARTY.txt", output), text, "utf8");
}
