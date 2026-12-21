"""Build paper/references.bib from the verified records in paper/ref_metadata.json (Crossref) plus the hand-verified
non-Crossref entries below (arXiv via DataCite, USENIX page, Kaggle page). Run: python paper/build_bib.py"""
import json, html, re
from pathlib import Path

HERE = Path(__file__).parent
rec = json.loads((HERE / "ref_metadata.json").read_text())["records"]

KEYS = {
 "10.2991/978-94-6463-210-1_43": "wang2023", "10.1007/s11628-009-0068-4": "an2009", "10.1016/j.rtbm.2021.100726": "noviantoro2022",
 "10.3390/app11115098": "gorzalczany2021", "10.1016/j.jairtraman.2019.04.001": "sezgen2019", "10.1016/j.jairtraman.2020.101764": "tahanisaz2020",
 "10.15282/daam.v4i1.9071": "hong2023", "10.1109/iiotbdsc60298.2023.00012": "yang2023", "10.1109/iiotbdsc60298.2023.00014": "yao2023",
 "10.37034/infeb.v5i4.728": "suprapto2023", "10.5220/0012911400004508": "zhang2024", "10.1109/iconstem56934.2023.10142807": "bhargav2023",
 "10.1111/j.2517-6161.1958.tb00292.x": "cox1958", "10.1002/9781118548387": "hosmer2013", "10.1214/aos/1013203451": "friedman2001",
 "10.1023/A:1010933404324": "breiman2001", "10.1214/aos/1176344552": "efron1979", "10.1098/rsta.2015.0202": "jolliffe2016",
 "10.1016/j.patrec.2005.10.010": "fawcett2006", "10.1016/j.ipm.2009.03.002": "sokolova2009", "10.1023/A:1024068626366": "nadeau2003",
 "10.1145/2382577.2382579": "kaufman2012", "10.1111/ecog.02881": "roberts2017", "10.1007/s10994-009-5152-4": "bendavid2010",
 "10.1186/1472-6947-12-8": "figueroa2012", "10.1109/ACCESS.2017.2685629": "shahin2017",
 "10.1109/ACCESS.2023.3262138": "kreuzberger2023", "10.1126/science.1213847": "peng2011", "10.1371/journal.pcbi.1003285": "sandve2013",
}
JOURNAL = {
 "Service Business": "Serv. Bus.", "Research in Transportation Business & Management": "Res. Transp. Bus. Manag.", "Applied Sciences": "Appl. Sci.",
 "Journal of Air Transport Management": "J. Air Transp. Manag.", "Data Analytics and Applied Mathematics (DAAM)": "Data Anal. Appl. Math.",
 "Jurnal Informatika Ekonomi Bisnis": "J. Inform. Ekon. Bisnis", "Journal of the Royal Statistical Society: Series B (Methodological)": "J. Roy. Statist. Soc. B, Methodol.",
 "The Annals of Statistics": "Ann. Statist.", "Machine Learning": "Mach. Learn.", "Journal of the Royal Statistical Society Series B: Statistical Methodology": "J. Roy. Statist. Soc. B",
 "Philosophical Transactions of the Royal Society A: Mathematical, Physical and Engineering Sciences": "Philos. Trans. Roy. Soc. A, Math. Phys. Eng. Sci.",
 "Pattern Recognition Letters": "Pattern Recognit. Lett.", "Information Processing & Management": "Inf. Process. Manage.",
 "ACM Transactions on Knowledge Discovery from Data": "ACM Trans. Knowl. Discov. Data", "Ecography": "Ecography", "BMC Medical Informatics and Decision Making": "BMC Med. Inform. Decis. Mak.",
 "Psychometrika": "Psychometrika", "IEEE Access": "IEEE Access", "Science": "Science", "PLoS Computational Biology": "PLoS Comput. Biol.",
}
BOOKTITLE = {
 "10.1109/iiotbdsc60298.2023.00012": "Proc. Int. Conf. Ind. IoT, Big Data Supply Chain (IIoTBDSC)",
 "10.1109/iiotbdsc60298.2023.00014": "Proc. Int. Conf. Ind. IoT, Big Data Supply Chain (IIoTBDSC)",
 "10.5220/0012911400004508": "Proc. 1st Int. Conf. Eng. Manage., Inf. Technol. Intell.",
 "10.1109/iconstem56934.2023.10142807": "Proc. 8th Int. Conf. Sci. Technol. Eng. Math. (ICONSTEM)",
}
MONTH = {"10.1109/iiotbdsc60298.2023.00012": "sep", "10.1109/iiotbdsc60298.2023.00014": "sep", "10.1109/iconstem56934.2023.10142807": "apr"}

ACC = {"‐": "-", "ï": r"{\"i}", "ł": r"{\l}", "ń": r"{\'n}", "ü": r'{\"u}', "é": r"{\'e}", "è": r"{\`e}", "ë": r'{\"e}', "—": "---", "–": "--", "’": "'", "ö": r'{\"o}', "ä": r'{\"a}'}
def tex(s):
    for k, v in ACC.items(): s = s.replace(k, v)
    return s
def raw(s): return html.unescape(re.sub(r"<[^>]+>", "", s or "")).strip()
def clean(s): return tex(raw(s).replace("&", r"\&"))
def authors(m):
    out = []
    for a in m.get("author", []):
        fam, giv = a.get("family", ""), a.get("given", "")
        if fam.isupper() and len(fam) > 3: fam = fam.title()
        if giv.isupper() and len(giv) > 3: giv = giv.title()
        fam = fam[:1].upper() + fam[1:]
        out.append(tex(f"{fam}, {giv}" if giv else "{" + fam + "}"))   # no given name in the record: keep the name unsplit
    return " and ".join(out)
PROTECT = ["MLOps", "ROC", "US", "Bayes", "COVID", "XGBoost", "SHAP", "Kaggle", "IoT"]
def title(m):
    t = clean((m.get("title") or [""])[0]).rstrip(".")
    for w in PROTECT:
        t = re.sub(r"(?<![\w{])" + w + r"(?![\w}])", "{" + w + "}", t)
    t = t.replace("K-Nearest", "{K}-Nearest").replace("Neighbour", "{N}eighbour")
    return "{" + t + "}"
def pages(m):
    p = m.get("page")
    return p.replace("-", "--") if p else None

entries = []
for doi, key in KEYS.items():
    m = rec[doi]; typ = m.get("type"); f = []
    year = {"10.1007/s10994-009-5152-4": 2010}.get(doi, m["issued"]["date-parts"][0][0])   # print year 2010 (Crossref published-print 2010-05)
    f.append(("author", authors(m))); f.append(("title", title(m)))
    cont = raw((m.get("container-title") or [""])[0])
    if doi in BOOKTITLE:
        et = "inproceedings"; f.append(("booktitle", BOOKTITLE[doi]))
    elif doi == "10.2991/978-94-6463-210-1_43":
        et = "inproceedings"; f.append(("booktitle", "Proc. 4th Int. Conf. E-Commerce Internet Technol. (ECIT 2023)"))
        f.append(("series", "Atlantis Highlights Eng.")); f.append(("volume", "18")); f.append(("publisher", "Atlantis Press"))
    elif doi == "10.1002/9781118548387":
        et = "book"; f.append(("publisher", "Wiley")); f.append(("edition", "3rd")); f.append(("address", "Hoboken, NJ, USA"))
    else:
        et = "article"; f.append(("journal", JOURNAL.get(cont, tex(cont.replace("&", r"\&")))))
        vol, iss = m.get("volume"), m.get("issue")
        if doi == "10.15282/daam.v4i1.9071": vol, iss = "4", "1"   # volume/issue from OpenAlex record (Crossref has pages only)
        if vol: f.append(("volume", vol))
        if iss: f.append(("number", iss))
    pg = pages(m)
    if pg and et != "book":
        if doi in ("10.1186/1472-6947-12-8",): f.append(("note", "{A}rt. no. 8"))
        elif doi in ("10.1016/j.rtbm.2021.100726", "10.1016/j.jairtraman.2020.101764", "10.3390/app11115098") :
            f.append(("note", "{A}rt. no. " + m["page"]))
        elif doi == "10.1098/rsta.2015.0202": f.append(("note", "{A}rt. no. 20150202"))
        elif doi == "10.1371/journal.pcbi.1003285": f.append(("note", "{A}rt. no. e1003285"))
        elif doi == "10.1145/2382577.2382579": f.append(("note", "{A}rt. no. 15"))
        else: f.append(("pages", pg))
    elif m.get("article-number") and et != "book":
        f.append(("note", "{A}rt. no. " + m["article-number"]))
    if doi in MONTH: f.append(("month", MONTH[doi]))
    f.append(("year", str(year)))
    f.append(("doi", doi))
    entries.append((et, key, f))

def fmt(et, key, f):
    lines = [f"@{et}{{{key},"]
    for k, v in f:
        if k == "author": lines.append("  author = {" + v + "},")
        elif k == "month": lines.append(f"  month = {v},")
        elif k == "doi": lines.append(f"  doi = {{{v}}},")
        elif v.startswith("{") and k != "note": lines.append(f"  {k} = {v},")
        else: lines.append(f"  {k} = {{{v}}},")
    lines.append("}")
    return "\n".join(lines)

manual = r'''
@misc{kaggle2020,
  author = {Klein, TJ},
  title = {{A}irline {P}assenger {S}atisfaction},
  howpublished = {Kaggle dataset},
  url = {https://www.kaggle.com/datasets/teejmahal20/airline-passenger-satisfaction},
  note = {Accessed: Dec. 2026}
}
@misc{pedregosa2012,
  author = {Pedregosa, Fabian and Varoquaux, Ga{\"e}l and Gramfort, Alexandre and others},
  title = {Scikit-learn: {M}achine learning in {P}ython},
  howpublished = {arXiv:1201.0490},
  year = {2012},
  doi = {10.48550/arXiv.1201.0490}
}
@misc{fisher2018,
  author = {Fisher, Aaron and Rudin, Cynthia and Dominici, Francesca},
  title = {All models are wrong, but many are useful: {L}earning a variable's importance by studying an entire class of prediction models simultaneously},
  howpublished = {arXiv:1801.01489},
  year = {2018},
  doi = {10.48550/arXiv.1801.01489}
}
@misc{pineau2020,
  author = {Pineau, Jo{\"e}lle and Vincent-Lamarre, Philippe and Sinha, Koustuv and others},
  title = {Improving reproducibility in machine learning research ({A} report from the {N}eur{IPS} 2019 reproducibility program)},
  howpublished = {arXiv:2003.12206},
  year = {2020},
  doi = {10.48550/arXiv.2003.12206}
}
@inproceedings{provos1999,
  author = {Provos, Niels and Mazi{\`e}res, David},
  title = {A future-adaptable password scheme},
  booktitle = {Proc. USENIX Annu. Tech. Conf.},
  year = {1999},
  url = {https://www.usenix.org/legacy/events/usenix99/provos.html}
}
'''
header = ('@IEEEtranBSTCTL{ctl, CTLuse_forced_etal="yes", CTLmax_names_forced_etal="6", CTLnames_show_etal="1"}\n\n')
(HERE / "references.bib").write_text(header + "\n\n".join(fmt(*e) for e in entries) + "\n" + manual, encoding="utf-8")
print(len(entries) + 5, "entries written")
