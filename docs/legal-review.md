# Reviewing Yople’s site notices

The [English pages](../static/legal/index.html) are local static files. Copy the complete `static/legal/` directory to `legal/` under the published site root. Keep `index.html`, `LICENSE`, `NOTICE` and `NOTICE-org-kit` at that root. Include all files before calculating release checksums. Navigation and assets use relative links for extracted archives. Canonical URLs point to `https://yople.org/legal/` and its subpages.

## Check before publishing a new build

- Compare the [studio’s public contact record](https://github.com/sipyourdrink-ltd/legal/blob/main/v1/legal/sipyourdrink.ltd/privacy.json) with the site notes. Confirm who operates this deployment and who receives general mail. A fork or mirror may have a different operator. Update the contact and publisher statements for that deployment while preserving upstream attribution.
- Open the built page in a fresh browser. Type a fictional search, open a card, download a summary and inspect the resulting network and storage activity. Check the hosted copy too. Hosts can inject analytics, rewrite email links or add cookies independently of the source files.
- Confirm that Cloudflare proxies the static site at `https://yople.org/` to GitHub Pages and routes `https://yople.org/mcp` to the intended Worker. Keep the application read-only and stateless. Check that browser search and local stdio operate without contacting the hosted endpoint.
- Review the Worker with a fictional query and a public ID. Confirm that application logs, diagnostics and persistent storage exclude request bodies, queries and result content. Check [Workers Logs](https://developers.cloudflare.com/workers/observability/logs/workers-logs/), any configured exports, provider cookies, data recipients, retention settings and cross-border processing separately. A stateless application can still run on infrastructure that keeps request records.
- Update the notices if the actual data flow, service providers, client metadata, operator contact or retention practices change. Include new accounts, forms, ads or analytics in that review.
- Confirm the [private reporting option](https://docs.github.com/en/code-security/how-tos/report-and-fix-vulnerabilities/configure-vulnerability-reporting/configure-for-a-repository) separately. Checking in a security policy does not enable the feature. Keep the studio contact as a fallback while it is valid.
- Update the revision dates of changed pages. Check all three license files, the source revision and the export revision against the actual release. Run the legal tests after building. Review any jurisdiction-specific obligations with qualified counsel.

## Reference points

- The [studio repository](https://github.com/sipyourdrink-ltd/legal#copyright--scope-notice) distinguishes reusable tooling from protected prose and artwork. The current Yople pages are original text. If the studio adds canonical Yople records, confirm permission to distribute them, pin the reviewed revision and package a matching local fallback. Avoid runtime policy requests.
- [Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0.html) covers redistribution, contributions and trademarks in sections 4–6.
- [GitHub Pages data collection](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages) and [Cloudflare’s end-user privacy disclosures](https://www.cloudflare.com/privacypolicy/) explain provider-side processing. Check the settings and providers in use for each deployment.
- The [Israeli Privacy Protection Authority’s guidance on notice](https://www.gov.il/he/pages/duty_to_notify) is a starting point for reviewing requests for personal information. A build check cannot determine legal applicability or compliance.
