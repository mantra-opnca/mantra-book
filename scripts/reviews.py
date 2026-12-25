"""A signed-in human posts a statement on the chapter issue. Never infer review from a merge."""
import hashlib, json, re, urllib.request
from pathlib import Path

REPO = 'mantra-opnca/mantra-book'
OWNER = 'jprybylski'

def dependencies(key):
    if key != "introduction":
        return []
    return [Path('assets/oral.svg')]+[Path('examples/oral')/f for f in
        ('README.md','verify.py','check.py','events.json','model.json','generate.py','results.json')]

def fingerprint(key):
    return hashlib.sha256(b"".join(hashlib.sha256(p.read_bytes()).digest() for p in dependencies(key))).hexdigest()

def revision(item):
    digest = hashlib.sha256((item['key']+'\n'+item['title']).encode())
    for file in [Path('chapters',item['key']+'.qmd'),*dependencies(item['key'])]:
        digest.update(file.as_posix().encode()+b'\0'+hashlib.sha256(file.read_bytes()).digest())
    return digest.hexdigest()

def fetch(number):
    assert type(number) is int and number>0
    url = f'https://api.github.com/repos/{REPO}/issues/comments/{number}'
    with urllib.request.urlopen(url,timeout=20) as response:
        return json.load(response)

def review(item, config, lookup=fetch):
    key=item['key']
    number=config['comments'].get(key)
    if number is None:
        return 'Awaiting human review'
    comment=lookup(number)
    account=comment['user']['login']
    if (comment['user']['type'] != 'User' or account not in [OWNER,*config['approved_reviewers']]
        or comment['issue_url'] != f"https://api.github.com/repos/{REPO}/issues/{item['issue']}"
        or comment['id'] != number):
        raise ValueError('Review author or chapter mismatch for '+key)
    match=re.fullmatch('I approve the scientific content of '+re.escape(key)+r' at ([a-f0-9]{64})\.',comment['body'].strip())
    if not match:
        raise ValueError('Missing exact sign-off for '+key)
    label='Human reviewed' if match[1]==revision(item) else 'Changed since review'
    return f"{label} · {account} · {comment['updated_at'][:10]} · [record]({comment['html_url']})"

if __name__=='__main__':
    for item in json.loads(Path("contents.json").read_text()):
        print(item['key'],revision(item))
