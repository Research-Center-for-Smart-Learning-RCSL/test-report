# test-report

Analysis reports of the RCSL testing reports. Each report is a dated Markdown file in `reports/`; its screenshots live in `images/<report file name without extension>/` at the repository root (linked from the report as `../images/...`). A later report may keep linking the screenshots of an earlier report instead of copying them.

The web view (GitHub Pages) is generated from the newest file in `reports/` with `python pages-builder/build.py` (uses `pages-builder/template.html`, writes `index.html` at the repository root, which GitHub Pages serves). Edit the Markdown, rebuild, and commit both.
