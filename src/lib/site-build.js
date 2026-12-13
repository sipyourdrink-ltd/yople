// Only a GitHub build of this repository has a known public revision.
// A local checkout or a fork must not point readers at an unrelated commit.
export function siteBuild({ GITHUB_REPOSITORY, GITHUB_SHA }) {
  const repo = "sipyourdrink-ltd/yople";
  if (GITHUB_REPOSITORY !== repo || !/^[a-f0-9]{40}$/.test(GITHUB_SHA) || /^0+$/.test(GITHUB_SHA)) return null;
  const github = "https://github.com/" + repo;
  return {
    short: GITHUB_SHA.slice(0, 8),
    commit: github + "/commit/" + GITHUB_SHA,
    notes: github + "/blob/" + GITHUB_SHA + "/CHANGELOG.md",
  };
}
