"""Per-section word counts (texcount "words in text": captions, tables, figures and equations excluded), after expanding the
number macros of generated.tex so quoted figures count as words. Usage: python paper/count_words.py"""
import re
import subprocess
import tempfile
from pathlib import Path

here = Path(__file__).parent
src = (here / "main.tex").read_text()
macros = dict(re.findall(r"\\newcommand\{\\(\w+)\}\{(.*?)\}\n", (here / "generated.tex").read_text()))


def expand(t: str) -> str:
    for _ in range(3):
        t = re.sub(r"\\(\w+)(\{\})?", lambda m: macros[m.group(1)] if m.group(1) in macros else m.group(0), t)
    return t


def count(chunk: str) -> int:
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "c.tex"
        f.write_text("\\documentclass{article}\\begin{document}" + chunk + "\\end{document}")
        out = subprocess.run(["texcount", "-1", "-q", str(f)], capture_output=True, text=True).stdout
    return int(out.strip().split("+")[0])


exp = expand(src)
body = exp.split("\\begin{document}")[1]
abstract = re.search(r"\\begin\{abstract\}(.*?)\\end\{abstract\}", body, re.S).group(1)
print(f"{'Abstract':55s}{count(abstract):6d}")
rest = body.split("\\end{abstract}")[1]
parts = re.split(r"(?=\\section\*?\{)", rest)
for part in parts:
    m = re.match(r"\\section\*?\{(.*?)\}", part)
    if not m:
        continue
    print(f"{m.group(1)[:55]:55s}{count(part):6d}")
    subs = re.split(r"(?=\\subsection\{)", part)
    if len(subs) > 1:
        for sp in subs[1:]:
            mm = re.match(r"\\subsection\{(.*?)\}", sp)
            print(f"    {mm.group(1)[:51]:51s}{count(sp):6d}")
