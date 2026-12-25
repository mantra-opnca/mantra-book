"""Check quotations in the cited editions. The normal build checks the verified text offline."""
from pathlib import Path
from urllib.parse import urldefrag
from html.parser import HTMLParser
import hashlib, json, sys

entries = json.loads(Path('epigraphs.json').read_text())
record = Path('docs/editorial/epigraphs.sha256')


class Passage(HTMLParser):
    def __init__(self, fragment):
        super().__init__(convert_charrefs=True)
        self.fragment = fragment
        self.active = not fragment
        self.words = []
        self.ignore = False

    def handle_starttag(self, tag, attrs):
        if tag in ('style', 'script'):
            self.ignore = True
        if self.fragment in (dict(attrs).get('id'), dict(attrs).get('name')):
            self.active = True

    def handle_endtag(self, tag):
        if tag in ('style', 'script'):
            self.ignore = False

    def handle_data(self, data):
        if self.active and not self.ignore:
            self.words.append(data)


def verify(directory=None):
    assert len(entries) == len({item['author'] for item in entries}) == 6
    digest = hashlib.sha256(json.dumps(entries, sort_keys=True).encode()).hexdigest()
    if directory is None:
        assert record.read_text().strip() == digest, 'Recheck edited epigraphs against the cited editions'
        return
    for i, item in enumerate(entries, 1):
        url, fragment = urldefrag(item['url'])
        parser = Passage(fragment)
        parser.feed((directory / f'{i}.html').read_text())
        words = ' '.join(' '.join(parser.words).split())
        quote = ' '.join(item['quote'].replace('*', '').split())
        assert quote in words, (item['author'], url, fragment)
        print('Matched', item['author'], item['location'])
    record.write_text(digest+'\n')


def credit(entry):
    return f"{entry['author']}, [*{entry['work']}*]({entry['url']}), {entry['location']}"


def opening(number, heading, chapters, web):
    entry = entries[number]
    lines = entry['quote'].splitlines()
    quote = '  \n'.join(lines)
    if web:
        listing = '\n\n'.join(f"[{n}. {item['title']}]({item['key']}.qmd)" for n, item in chapters)
        return (f'# {heading}\n\n::: {{.epigraph}}\n{quote}\n\n{credit(entry)}\n:::\n\n'
                f'::: {{.part-contents}}\n{listing}\n:::\n')
    title = heading.split('. ', 1)
    listing = '\n\n'.join(f"{n}. {item['title']}" for n, item in chapters)
    return f"""~~~{{=typst}}
#v(9%)
#text(size: 11pt, tracking: 0.13em, fill: rgb("#17635b"))[PART {title[0]}]
#v(6pt)
#text(size: 27pt, fill: rgb("#102e39"))[{title[1]}]
#v(8%)
#block(width: 95%)[
#set par(justify: false)
#set text(size: 15pt, style: "italic", fill: rgb("#174e50"))
~~~

{quote}

~~~{{=typst}}
#v(6pt)
#set text(size: 10pt, style: "normal", fill: rgb("#365357"))
~~~

{credit(entry)}

~~~{{=typst}}
]
#v(1fr)
#line(length: 100%, stroke: 0.55pt + rgb("#99b5af"))
~~~

{listing}
"""


if __name__ == '__main__':
    verify(Path(sys.argv[1]) if len(sys.argv)>1 else None)
