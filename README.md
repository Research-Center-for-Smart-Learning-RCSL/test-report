# test-report

Analysis reports of the RCSL testing reports. Each report is a dated Markdown file in `reports/`; its screenshots live in `images/<report file name without extension>/` at the repository root (linked from the report as `../images/...`).

The web view (GitHub Pages) is generated from the newest file in `reports/` with `python build.py` (uses `template.html`, writes `index.html`). Edit the Markdown, rebuild, and commit both.
