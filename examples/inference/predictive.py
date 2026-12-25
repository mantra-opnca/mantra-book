"""Draw the predictive check from the 18 reported percentiles and intervals."""
import json
from pathlib import Path

here = Path(__file__).resolve().parent


def summarize(report):
    rows = []
    assert report['replicates'] == 200 and len(report['strata']) == 1
    for b in report['strata'][0]['bins']:
        assert b['records'] == 30 and b['simulated_absent'] == 0
        for obs, sim in zip(b['observed'], b['simulated'], strict=True):
            assert sim['probability'] == obs['probability'] and sim['defined_replicates'] == 200
            rows.append([b['x'], obs['probability'], round(obs['value'], 6),
                         *[round(sim[k], 6) for k in ('lower', 'median', 'upper')]])
    assert len(rows) == 18
    return rows


def plot(rows):
    def x(c):
        return round(88 + 185 * c, 2)
    lines = ['<svg xmlns="http://www.w3.org/2000/svg" width="710" height="444" viewBox="0 0 710 444">',
             '<rect width="710" height="444" rx="6" fill="#f7f6f0"/>',
             '<g font-family="sans-serif" font-size="16" text-anchor="middle" fill="#102e39">',
             '<text x="45" y="30">Hours</text>',
             '<text x="380" y="36">Concentration (mg/L)</text>']
    for i in range(7):
        c = i / 2
        lines.append(f'<path d="M{x(c)} 56V395" stroke="#ccd9d6"/>')
        lines.append(f'<text x="{x(c)}" y="420">{c:g}</text>')
    for i, (time, prob, value, low, mid, high) in enumerate(rows):
        y = 84 + 56 * (i // 3) + (i % 3 - 1) * 14
        if i % 3 == 1:
            lines.append(f'<text x="45" y="{y+5}">{time:g}</text>')
            if time != 12:
                lines.append(f'<path d="M23 {y+28}H680" stroke="#dce3df"/>')
        color = '#14726d' if prob == .5 else '#476985'
        lines.extend([f'<path d="M{x(low)} {y}H{x(high)}" stroke="{color}" stroke-width="5" stroke-opacity=".45"/>',
                      f'<path d="M{x(mid)} {y-6}v12" stroke="#102e39" stroke-width="2"/>',
                      f'<circle cx="{x(value)}" cy="{y}" r="4.5" fill="#ae461e" stroke="#fff" stroke-width="1.2"/>'])
    return '\n'.join([*lines, '</g>', '</svg>', ''])


if __name__ == '__main__':
    rows = json.loads((here / 'percentiles.json').read_text())
    assert plot(rows) == (here.parents[1] / 'assets/predictive.svg').read_text()
