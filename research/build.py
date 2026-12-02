# Assemble report.md, report.html (pandoc) and sources.md. Run: python3 -I build.py
import pathlib, re, subprocess
H = pathlib.Path(__file__).resolve().parent
chk = (H / "checks_out.md").read_text().splitlines()
pod = "\n".join("   " + l for l in chk if "pod" in l)
tim = "\n".join("   " + l for l in chk if "budget" in l or "v2 plan" in l)
tor = "\n".join("    " + l for l in chk if "torque" in l or "rpm" in l)
md = (H / "report_part1.md").read_text() + (H / "report_part2.md").read_text()
md = (md.replace("<!--BOM_TABLES-->", (H / "bom_tables.md").read_text())
        .replace("<!--CHECKS_POD-->", pod).replace("<!--CHECKS_TIME-->", tim).replace("<!--CHECKS_TORQUE-->", tor))
(H / "report.md").write_text(md)

url_re = re.compile(r"https?://[^\s)\]>|,;\"']+")
groups = {}
for f in sorted((H / "notes").glob("[A-E]-*.md")):
    groups[f.stem] = sorted({u.rstrip(".") for u in url_re.findall(f.read_text())})
groups["report (inline citations)"] = sorted({u.rstrip(".") for u in url_re.findall(md)})
src = ["# Sources (checked 2026-11-18)\n", "Deduplicated per workstream. Labels and context for each source are in the matching notes file.\n"]
for g, urls in groups.items():
    src.append(f"\n## {g} ({len(urls)})\n"); src += [f"- <{u}>" for u in urls]
(H / "sources.md").write_text("\n".join(src) + "\n")

css = """<style>
html{color-scheme:light only;background:#ffffff;color:#1d1d1f}
body{max-width:1060px;margin:2rem auto;padding:0 1.2rem;font:16px/1.55 -apple-system,Segoe UI,Helvetica,Arial,sans-serif;color:#1d1d1f}
h1{border-bottom:2px solid #3b6fd8;padding-bottom:.2rem;margin-top:2.4rem}h1.title{border:0;font-size:2rem}
table{border-collapse:collapse;width:100%;font-size:13.5px;margin:1rem 0;display:block;overflow-x:auto}
th,td{border:1px solid #d0d7de;padding:5px 7px;vertical-align:top}th{background:#f2f5fa}tr:nth-child(even) td{background:#fafbfc}
code{background:#f2f2f2;padding:1px 4px;border-radius:3px}a{color:#2456c7}
#TOC{background:#f7f9fc;border:1px solid #dde3ee;border-radius:8px;padding:.6rem 1.2rem;margin:1rem 0}
figure.svgfig{margin:1.2rem 0;text-align:center}figure.svgfig svg{max-width:100%;height:auto}figcaption{font-size:13px;color:#555}
</style>"""
(H / "_head.html").write_text(css)
subprocess.run(["pandoc", str(H / "report.md"), "-f", "markdown", "-t", "html5", "-s", "--toc", "--toc-depth=1",
                "-H", str(H / "_head.html"), "-o", str(H / "report.html")], check=True)
print("report.md", len(md), "chars; report.html", (H / "report.html").stat().st_size, "bytes; sources",
      sum(len(v) for v in groups.values()), "urls")
