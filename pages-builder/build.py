"""Build index.html (GitHub Pages) from the dated Markdown report.

Usage: python pages-builder/build.py  (reads the newest reports/20*.md)
The Markdown file is the single source of truth; index.html is generated.
"""
import glob
import html
import re
from pathlib import Path

TOOL = Path(__file__).parent
ROOT = TOOL.parent
SRC = sorted(glob.glob(str(ROOT / "reports" / "20*.md")))[-1]

FIELD_ORDER = ["受影響對象", "問題描述", "影響", "預期行為", "建議修法", "待確認項目"]
FIELD_CLASS = {
    "受影響對象": "scope",
    "問題描述": "desc",
    "影響": "impact",
    "預期行為": "expect",
    "建議修法": "fix",
    "待確認項目": "todo",
}
ISSUE_RE = re.compile(r"^### ([AKS]{1,3}\d+) (.+)$")
LABEL_RE = re.compile(r"^\*\*(受影響對象|問題描述|影響|預期行為|建議修法|待確認項目)。\*\*\s*")


def inline(text):
    text = html.escape(text, quote=False)
    text = re.sub(
        r"!\[([^\]]*)\]\(([^)]+)\)",
        lambda m: f'<img src="{m.group(2)}" alt="{m.group(1)}" loading="lazy">',
        text,
    )
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    return text.replace("\n", "<br>")


def table_html(block):
    rows = [r for r in block.split("\n") if r.strip().startswith("|")]
    cells = [[c.strip() for c in r.strip().strip("|").split("|")] for r in rows]
    head, body = cells[0], [r for r in cells[2:]]
    out = ["<div class='tablewrap'><table><thead><tr>"]
    out += [f"<th>{inline(c)}</th>" for c in head]
    out.append("</tr></thead><tbody>")
    for r in body:
        out.append("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>")
    out.append("</tbody></table></div>")
    return "".join(out)


def block_html(block):
    block = block.strip("\n")
    if block.startswith("|"):
        return table_html(block)
    m = re.fullmatch(r"!\[([^\]]*)\]\(([^)]+)\)", block.strip())
    if m:
        src = m.group(2)
        stem, _, ext = src.rpartition(".")
        mobile = f"{stem}-m.{ext}"
        picture_src = ""
        if (ROOT / mobile).exists():
            picture_src = f'<source media="(max-width:700px)" srcset="{mobile}">'
        return (
            f'<figure><picture>{picture_src}<img src="{src}" alt="{html.escape(m.group(1))}" loading="lazy"></picture>'
            f"<figcaption>{html.escape(m.group(1))}</figcaption></figure>"
        )
    if block.startswith("- "):
        items = "".join(f"<li>{inline(l[2:])}</li>" for l in block.split("\n"))
        return f"<ul>{items}</ul>"
    return f"<p>{inline(block)}</p>"


def split_blocks(lines):
    blocks, cur = [], []
    for line in lines:
        if line.strip() == "":
            if cur:
                blocks.append("\n".join(cur))
                cur = []
        else:
            cur.append(line)
    if cur:
        blocks.append("\n".join(cur))
    return blocks


text = Path(SRC).read_text(encoding="utf-8").replace("\r\n", "\n").replace("](../images/", "](images/")
lines = text.split("\n")

title = lines[0].lstrip("# ").strip()
sections = []  # (heading, [lines])
pre, cur = [], None
for line in lines[1:]:
    if line.startswith("## "):
        cur = (line[3:].strip(), [])
        sections.append(cur)
    elif cur is None:
        pre.append(line)
    else:
        cur[1].append(line)

# index table metadata
meta = {}
for head, body in sections:
    if head.startswith("2."):
        for b in split_blocks(body):
            if b.startswith("|"):
                for row in b.split("\n")[2:]:
                    c = [x.strip() for x in row.strip().strip("|").split("|")]
                    meta[c[0]] = {"target": c[1], "title": c[2], "judge": c[3], "rec": c[4], "age": "new" if len(c) > 5 and c[5] == "新增" else "old", "ver": c[5] if len(c) > 5 else ""}


def targets(t):
    """Affected targets; parenthetical notes are dropped, 'school agent' is its own token."""
    core = re.sub(r"\([^)]*\)", "", t)
    out = []
    if "agent.rcsl.online" in core:
        out.append("web")
    if "實體機器人" in core:
        out.append("robot")
    if "school" in core:
        out.append("school")
    if "school 代理人" in t or "school 模式" in t:
        out.append("schoolagent")
    return out or ["other"]


def targets_from_id(iid):
    """Filter tokens come from the ID letters (A, K, S in fixed order), not from the free-text column."""
    letters = re.match(r"[AKS]+", iid).group(0)
    out = []
    if "A" in letters:
        out.append("web")
    if "K" in letters:
        out.append("robot")
    if letters == "S":
        out.append("school")
    elif "S" in letters:
        out.append("schoolagent")
    return out


def rec_class(r):
    if r.startswith("已"):
        return "done"
    if r.startswith("先"):
        return "probe"
    if r.startswith("視"):
        return "maybe"
    return "fix"


def judge_class(j):
    if j.startswith("已確認"):
        return "ok"
    if j.startswith("推論") or j.startswith("錯誤來源"):
        return "infer"
    return "none"


def issue_card(block_lines):
    m = ISSUE_RE.match(block_lines[0])
    iid, ititle = m.group(1), m.group(2)
    mt = meta.get(iid, {"target": "", "judge": "", "rec": "", "title": ititle, "age": "old"})
    fields, label = {}, None
    for b in split_blocks(block_lines[1:]):
        lm = LABEL_RE.match(b)
        if lm:
            label = lm.group(1)
            b = LABEL_RE.sub("", b, count=1)
            fields[label] = []
            if b.strip():
                fields[label].append(b)
        elif label:
            fields[label].append(b)
    tg = targets_from_id(iid)
    out = [
        f'<article class="issue" id="{iid}" data-target="{" ".join(tg)}" data-rec="{rec_class(mt["rec"])}" data-age="{mt["age"]}">',
        f'<header><span class="id">{iid}</span><h3>{inline(ititle)}</h3></header>',
        '<div class="badges">',
        f'<span class="badge rec {rec_class(mt["rec"])}">建議:{html.escape(mt["rec"])}</span>',
        f'<span class="badge judge {judge_class(mt["judge"])}">{html.escape(mt["judge"])}</span>',
        '<span class="badge age new">新問題(本版新增)</span>' if mt["age"] == "new" else f'<span class="badge age old">舊問題({html.escape(mt.get("ver") or "先前版本")}已列)</span>',
        "</div>",
    ]
    for f in FIELD_ORDER:
        if f not in fields:
            continue
        body = "".join(block_html(b) for b in fields[f])
        cls = FIELD_CLASS[f]
        if f == "受影響對象":
            out.append(f'<div class="field {cls}"><h4>{f}</h4>{body}</div>')
        else:
            out.append(
                f'<details class="field {cls}" open><summary><h4>{f}</h4></summary>{body}</details>'
            )
    out.append("</article>")
    return "".join(out), iid, ititle, tg, rec_class(mt["rec"])


def render_section_body(body_lines):
    """Render a section: plain blocks, plus issue cards split on '### X1 ' headings."""
    parts, cards = [], []
    buf, issue = [], None

    def flush_plain():
        nonlocal buf
        for b in split_blocks(buf):
            if b.startswith("### "):
                parts.append(f"<h3>{inline(b[4:])}</h3>")
            else:
                parts.append(block_html(b))
        buf = []

    def flush_issue():
        nonlocal issue
        if issue:
            card, iid, it, tg, rc = issue_card(issue)
            parts.append(card)
            cards.append((iid, it, tg, rc))
            issue = None

    for line in body_lines:
        if line.startswith("### "):
            flush_plain()
            flush_issue()
            if ISSUE_RE.match(line):
                issue = [line]
            else:
                buf.append(line)
        elif issue is not None:
            issue.append(line)
        else:
            buf.append(line)
    flush_plain()
    flush_issue()
    return "".join(parts), cards


html_sections, all_cards, nav = [], [], []
summary_html = ""
for head, body in sections:
    if head.startswith("2."):
        continue
    if head.startswith("附錄"):
        inner = "".join(block_html(b) for b in split_blocks(body))
        html_sections.append(
            f'<section id="appendix"><details><summary><h2>{inline(head)}</h2></summary>'
            f'<div class="appendix">{inner}</div></details></section>'
        )
        nav.append(("appendix", head, None))
        continue
    inner, cards = render_section_body(body)
    sid = "sec-" + re.sub(r"\W+", "", head.split(" ")[0]) if re.match(r"\d", head) else "sec-x"
    if head.startswith("1."):
        summary_html = f'<section id="{sid}"><h2>{inline(head)}</h2>{inner}</section>'
        continue
    html_sections.append(f'<section id="{sid}"><h2>{inline(head)}</h2>{inner}</section>')
    nav.append((sid, head, cards))
    all_cards.extend(cards)

# overview table (interactive)
rows = []
for iid, it, tg, rc in all_cards:
    mt = meta[iid]
    rows.append(
        f'<tr data-target="{" ".join(tg)}" data-rec="{rc}" data-age="{mt["age"]}"><td><a href="#{iid}">{iid}</a></td>'
        f'<td>{html.escape(mt["target"])}</td><td>{inline(mt["title"])}</td>'
        f'<td><span class="badge judge {judge_class(mt["judge"])}">{html.escape(mt["judge"])}</span></td>'
        f'<td><span class="badge rec {rc}">{html.escape(mt["rec"])}</span></td>'
        f'<td><span class="badge age {mt["age"]}">{"新問題" if mt["age"] == "new" else "舊問題"}</span></td></tr>'
    )
count = {k: sum(1 for c in all_cards if c[3] == k) for k in ("fix", "probe", "maybe", "done")}
tcount = {k: sum(1 for c in all_cards if k in c[2]) for k in ("web", "robot", "school", "schoolagent")}

nav_html = []
for sid, head, cards in nav:
    nav_html.append(f'<div class="navgroup"><a class="navh" href="#{sid}">{inline(head)}</a>')
    for iid, it, tg, rc in cards or []:
        nav_html.append(f'<a class="navi {rc}" href="#{iid}" data-target="{" ".join(tg)}" data-age="{meta[iid]["age"]}"><b>{iid}</b> {inline(it)}{" <em class=newtag>新</em>" if meta[iid]["age"] == "new" else ""}</a>')
    nav_html.append("</div>")

intro = "".join(block_html(b) for b in split_blocks(pre))

PAGE = Path(TOOL / "template.html").read_text(encoding="utf-8")
page = (
    PAGE.replace("{{TITLE_H1}}", re.sub(r"\d{4}-\d{2}-\d{2}$", lambda m: '<span style="white-space:nowrap">' + m.group(0) + "</span>", html.escape(title)))
    .replace("{{TITLE}}", html.escape(title))
    .replace("{{INTRO}}", intro)
    .replace("{{SUMMARY}}", summary_html)
    .replace("{{ROWS}}", "".join(rows))
    .replace("{{SECTIONS}}", "".join(html_sections))
    .replace("{{NAV}}", "".join(nav_html))
    .replace("{{N_FIX}}", str(count["fix"]))
    .replace("{{N_PROBE}}", str(count["probe"]))
    .replace("{{N_MAYBE}}", str(count["maybe"]))
    .replace("{{N_DONE}}", str(count["done"]))
    .replace("{{N_WEB}}", str(tcount["web"]))
    .replace("{{N_ROBOT}}", str(tcount["robot"]))
    .replace("{{N_SCHOOL}}", str(tcount["school"]))
    .replace("{{N_SCHOOLAGENT}}", str(tcount["schoolagent"]))
    .replace("{{N_ALL}}", str(len(all_cards)))
    .replace("{{N_NEW}}", str(sum(1 for c in all_cards if meta[c[0]]["age"] == "new")))
    .replace("{{N_OLD}}", str(sum(1 for c in all_cards if meta[c[0]]["age"] == "old")))
    .replace("{{SRC}}", Path(SRC).name)
)
(ROOT / "index.html").write_text(page, encoding="utf-8")
print("built index.html:", len(all_cards), "issues from", Path(SRC).name)
