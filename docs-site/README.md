# Yople documentation

The manual uses Material for MkDocs. Its Markdown source lives in `content/`. Read the Docs can import the repository with its root `.readthedocs.yaml`. The public Worker configuration serves the same static build from the project's GitHub Pages distribution at `/manual/`. It uses `https://docs.yople.org/` as the canonical address and redirects `/en/latest/` links.

## Build and verify

From the repository root, using Python 3.12 and Node 24, choose an empty output directory.

```sh
python -m pip install -r docs-site/requirements.txt
python -B docs-site/build.py /tmp/yople-manual
node --test tests/docs.test.mjs
python -m http.server 8080 --bind 127.0.0.1 --directory /tmp/yople-manual
```

The strict build checks local links, canonical addresses, Markdown alternates and the search index. The post-build hook also emits `llms.txt`, `llms-full.txt`, a sitemap and robots instructions. The Worker adds content negotiation and HTTP headers. The local file server exposes the generated files directly.

## Add a guide

Use a lowercase slug with hyphens in `content/`. Add its page to the navigation in `mkdocs.yml` and to the page allowlist in `edge/docs.mjs`. Use relative Markdown links for other guides. The hook publishes absolute links in the plain-text edition. Check examples against the extracted public archive and use fictional inputs.
