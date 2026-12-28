"""Flag release-relative wording in book prose, with actionable source locations."""
import re
from pathlib import Path

RULES = {
    "Use a direct noun or an article in place of an unnecessary possessive":
        r"\b(?:its|their)\b(?![-_])",
    "Remove signposting and state the finding directly":
        r"\b(?:it is worth noting|the key insight|crucially|importantly|two points follow|in order to|plays a role|serves to|delve into|what the curve hides)\b",
    "Describe the supported behavior directly":
        r"\b(?:currently|formerly|previously|nowadays|at present|as of (?:today|this writing|version|release)|for the time being|at the time of writing|in the past|no longer|not yet)\b",
    "Replace implementation history with the relevant behavior or limitation":
        r"\b(?:used to (?:be|require|support|allow|have|do|use|work)|earlier versions?|older versions?|prior releases?|(?:now|recently|newly) (?:can|supports?|allows?|requires?|added|available|implemented|introduced)|starting (?:with|in) version|since version|was introduced in|was added in)\b",
    "Keep roadmaps and release promises in the issue tracker":
        r"\b(?:coming soon|in (?:a |the )?(?:future|upcoming|next) (?:versions?|releases?|updates?)|in the future|(?:will|might|may|could|shall) (?:soon )?(?:be (?:added|implemented|available|supported|introduced|released)|support|allow)|(?:support|implementation) is planned|on the roadmap|planned (?:feature|support|sections?)|eventually)\b",
    "Identify the build in evidence metadata or use stable terminology":
        r"\b(?:latest|current|next|upcoming|previous) (?:build|version|release|implementation)\b",
}

def findings(text):
    fence=None
    lines=[]
    for raw in text.splitlines():
        marker=re.match(r"^\s*(" + chr(96) + r"{3,}|~{3,})", raw)
        if marker:
            if not fence:
                fence=marker[1][0]
            elif fence==marker[1][0]:
                fence=None
        line="" if marker or fence else re.sub(r"https?://\S+", "URL", raw)
        lines.append(line)
    body="\n".join(lines)
    for reason,pattern in RULES.items():
        for hit in re.finditer(pattern.replace(" ",r"\s+"),body,re.I):
            yield body.count("\n",0,hit.start())+1,hit.group(),reason

def check(files, titles=()):
    bad=[]
    for path in files:
        text=path.read_text()
        for title in titles:
            text=text.replace('['+title+'](', '[Publication title](')
        for n,phrase,reason in findings(text):
            bad.append(f"{path}:{n} {phrase!r}. {reason}.")
    if bad:
        raise SystemExit("\n".join(bad))

if __name__=="__main__":
    for phrase in ["It used to be done differently.", "It may be\nsupported in a future release.",
                   "MANTRA now supports this.", "This is not yet available.", "Coming soon.",
                   "Compare the files against its manifest.", "The samples and their times."]:
        assert list(findings(phrase)),phrase
    for phrase in ["The observations were used to estimate clearance.",
                   "Six samples were collected.", "A prior distribution is required.",
                   "~~~sh\nmantra --help # currently\n~~~"]:
        assert not list(findings(phrase)),phrase
    check([Path("README.md"),Path("preface.qmd"),Path("contents.json"),*Path("chapters").glob("*.qmd"),
           *Path("examples").rglob("*.md")])
    print("Evergreen prose checks passed.")
