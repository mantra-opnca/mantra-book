"""Check the listing palette before rendering either Quarto theme."""
import re
from pathlib import Path


def luminance(color):
    channels = [int(color[i:i+2], 16) / 255 for i in (1, 3, 5)]
    linear = [c/12.92 if c <= .04045 else ((c+.055)/1.055)**2.4 for c in channels]
    return sum(c * w for c, w in zip(linear, (.2126, .7152, .0722)))


def contrast(a, b):
    low, high = sorted(map(luminance, [a, b]))
    return (high+.05)/(low+.05)


css = Path('assets/tide.css').read_text()
for theme, sheet in [('body', 'paper'), ('body.quarto-dark', 'deep')]:
    block, = re.findall('^'+re.escape(theme)+r' \{([^}]*--listing-paper:[^}]*)\}', css, re.M)
    palette = dict(re.findall(r'--listing-(\w+): (#[0-9a-f]{6});', block))
    page, = re.findall(r'\$body-bg: (#[0-9a-f]{6});', Path('assets', sheet+'.scss').read_text())
    pairs = [(palette[key], palette['paper']) for key in ('ink','command','option','string','muted')]
    pairs += [(palette['command'], page), (palette['ink'], palette['selection']),
              (palette['command'], palette['selection'])]
    for fg, bg in pairs:
        assert contrast(fg, bg) >= 4.5, (theme, fg, bg, contrast(fg, bg))
    print(sheet, 'minimum listing contrast', round(min(contrast(*pair) for pair in pairs[:5]), 2))
