"""LaTeX (Overleaf, elsarticle) version of the manuscript, generated from the same text as the Word file.

Run: python -m hotel_agent.build_latex
Output: paper/latex/main.tex, paper/latex/figures/*.png and paper/overleaf_upload.zip
"""
import re
import shutil
import zipfile
from pathlib import Path
from unittest.mock import MagicMock

from hotel_agent import build_manuscript as bm

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "paper" / "latex"
EVENTS: list = []

UNI = {"×": r"$\times$", "−": r"$-$", "“": "``", "”": "''", "≥": r"$\geq$", "≤": r"$\leq$", "≈": r"$\approx$", "–": "--", "—": "---",
       "∗": r"$^{*}$", "…": r"\ldots{}", "→": r"$\rightarrow$", "×": r"$\times$"}
SPECIAL = {"&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#", "_": r"\_", "{": r"\{", "}": r"\}",
           "~": r"\textasciitilde{}", "^": r"\textasciicircum{}", "\\": r"\textbackslash{}"}
TOKEN = re.compile(r"(https?://[^\s]+)|\[(\d+(?:, \d+)*)\]")


def _plain(s):
    s = "".join(SPECIAL.get(c, UNI.get(c, c)) for c in s)
    return re.sub(r"(?<![\w$-])-(?=\d)", "$-$", s)


def esc(s):
    out, pos = [], 0
    for m in TOKEN.finditer(s):
        out.append(_plain(s[pos:m.start()]))
        if m.group(1):
            url = m.group(1)
            tail = ""
            while url and url[-1] in ".,;)":
                tail, url = url[-1] + tail, url[:-1]
            out.append(r"\url{" + url + "}" + tail)
        else:
            out.append(r"\cite{" + ",".join("r" + n.strip() for n in m.group(2).split(",")) + "}")
        pos = m.end()
    out.append(_plain(s[pos:]))
    return "".join(out)


def rec(kind):
    def f(doc, *a, **k):
        EVENTS.append((kind, a, k))
    return f


def fixed(txt):
    return re.sub(r"^(Figure|Table) \d+: ", "", txt)


def render():
    ev = [e for e in EVENTS if not (e[0] == "para" and not e[1][0].strip())]
    i = next(n for n, e in enumerate(ev) if e[0] == "head" and e[1][0].startswith("1. Introduction"))
    front, body = ev[:i], ev[i:]
    paras = [e[1][0] for e in front if e[0] == "para"]
    title, affil = paras[0], paras[1]
    abstract = next(p for p in paras if p.startswith("Hotels overbook because"))
    kws = next(p for p in paras if p.startswith("Keywords:")).split(":", 1)[1].strip().split("; ")
    corr = next(p for p in paras if p.startswith("∗Corresponding")).lstrip("∗")
    affil = re.sub(r"^ᵃ ?", "", affil)
    corr = corr.replace("Süeda Yurdakonar: [email to be added].", "Süeda Yurdakonar: [email to be added].")

    L = [r"\documentclass[preprint,12pt]{elsarticle}",
         r"\usepackage[utf8]{inputenc}", r"\usepackage[T1]{fontenc}", r"\usepackage{lmodern}",
         r"\usepackage{graphicx}", r"\usepackage{booktabs}", r"\usepackage{amsmath}",
         r"\usepackage{float}", r"\usepackage[hidelinks]{hyperref}", r"\usepackage{url}",
         r"\usepackage[font=small,labelfont=bf]{caption}", r"\usepackage{enumitem}",
         r"\setlist[itemize]{itemsep=2pt,topsep=3pt}",
         r"\journal{" + esc(bm.JOURNAL_NAME) + "}", "",
         r"\begin{document}", r"\begin{frontmatter}", "",
         r"\title{" + esc(title) + "}", "",
         r"\author[a]{Süeda Yurdakonar}", r"\author[a]{Emre Atay Tümer\corref{cor1}}",
         r"\address[a]{" + esc(affil) + "}",
         r"\cortext[cor1]{" + esc(corr) + "}", "",
         r"\begin{abstract}", esc(abstract), r"\end{abstract}", "",
         r"\begin{keyword}", r" \sep ".join(esc(k) for k in kws), r"\end{keyword}", "",
         r"\end{frontmatter}", ""]
    n_tab = n_fig = 0
    refs, in_refs, in_ack = [], False, False
    for kind, a, k in body:
        if kind == "head":
            text, level = a[0], (a[1] if len(a) > 1 else k.get("level", 1))
            if text == "References":
                in_refs = True
                continue
            m = re.match(r"^\d+(\.\d+)?\.? (.*)$", text)
            if m:
                L.append(("\\section{" if level == 1 else "\\subsection{") + esc(m.group(2)) + "}")
            else:
                L.append("\\section*{" + esc(text) + "}")
        elif kind == "para":
            t = a[0]
            if in_refs:
                m = re.match(r"^\[(\d+)\] (.*)$", t)
                refs.append((m.group(1), m.group(2)))
            else:
                t = esc(t)
                for lead in ("Proposition.", "Proof."):
                    if t.startswith(lead):
                        t = "\\noindent\\textbf{" + lead + "}" + t[len(lead):]
                L += [t, ""]
        elif kind == "bullets":
            L += [r"\begin{itemize}"] + ["\\item " + esc(x) for x in a[0]] + [r"\end{itemize}", ""]
        elif kind == "figure":
            n_fig += 1
            name, cap = a[0], a[1]
            w = a[2] if len(a) > 2 else k.get("width", 14.5)
            L += [r"\begin{figure}[htbp]", r"\centering",
                  (f"\\includegraphics[width={w:g}cm]{{figures/{name}}}" if w < 13 else f"\\includegraphics[width=\\linewidth]{{figures/{name}}}"),
                  "\\caption{" + esc(fixed(cap)) + "}", f"\\label{{fig:{n_fig}}}", r"\end{figure}", ""]
        elif kind == "table":
            n_tab += 1
            header, rows = a[0], a[1]
            cap = k.get("caption", "")
            spec = "l" + "c" * (len(header) - 1)
            L += [r"\begin{table}[htbp]", r"\centering", "\\caption{" + esc(fixed(cap)) + "}", f"\\label{{tab:{n_tab}}}",
                  r"\footnotesize" if len(header) > 3 else r"\small"]
            if len(header) > 4:
                L.append(r"\resizebox{\textwidth}{!}{%")
            L += ["\\begin{tabular}{" + spec + "}", r"\toprule", " & ".join(esc(h) for h in header) + r" \\", r"\midrule"]
            L += [" & ".join(esc(str(c)) for c in r) + r" \\" for r in rows]
            L += [r"\bottomrule", r"\end{tabular}"]
            if len(header) > 4:
                L.append("}")
            L += [r"\end{table}", ""]
    L += [r"\begin{thebibliography}{" + str(len(refs)) + "}"]
    for n, t in refs:
        L.append(f"\\bibitem{{r{n}}} " + esc(t))
    L += [r"\end{thebibliography}", "", r"\end{document}", ""]
    return "\n".join(L)


def main():
    EVENTS.clear()
    bm.Document = lambda: MagicMock()
    bm._border = lambda *a, **k: None
    bm.authors_line = lambda d: None
    bm.head, bm.para, bm.bullets, bm.figure, bm.table = (rec(x) for x in ("head", "para", "bullets", "figure", "table"))
    bm.main()
    tex = render()
    (OUT / "figures").mkdir(parents=True, exist_ok=True)
    (OUT / "main.tex").write_text(tex, encoding="utf-8")
    for _, a, _k in (e for e in EVENTS if e[0] == "figure"):
        shutil.copy(Path(bm.REP) / a[0], OUT / "figures" / a[0])
    print("wrote", OUT / "main.tex")


def zip_it():
    z = ROOT / "paper" / "overleaf_upload.zip"
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as f:
        for p in [OUT / "main.tex", *sorted((OUT / "figures").glob("*.png"))]:
            f.write(p, p.relative_to(OUT).as_posix())
    print("wrote", z)


if __name__ == "__main__":
    main()
    zip_it()
