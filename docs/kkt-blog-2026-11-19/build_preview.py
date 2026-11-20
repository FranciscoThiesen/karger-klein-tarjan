"""Build a local reading copy with embedded figures and offline MathML."""
from pathlib import Path
import base64
from html import escape
import re
import subprocess

HERE = Path(__file__).resolve().parent
MOBILE = {
    "concept-id-budget.svg": "concept-id-budget-mobile.svg",
    "concept-weight-order.svg": "concept-weight-order-mobile.svg",
    "crossover.svg": "crossover-mobile.svg",
    "hardware-accounting.svg": "hardware-accounting-mobile.svg",
}


def svg_url(path):
    return "data:image/svg+xml;base64," + base64.b64encode(path.read_bytes()).decode("ascii")


def figure(match):
    alt, source = match.groups()
    path = HERE / source
    mobile = ''
    if path.name in MOBILE:
        url = svg_url(path.with_name(MOBILE[path.name]))
        mobile = f'<source media="(max-width:600px)" srcset="{url}">'
    return (f'<figure><picture>{mobile}<img alt="{escape(alt, quote=True)}" '
            f'src="{svg_url(path)}"></picture><figcaption>{escape(alt)}</figcaption></figure>')


def main():
    post = (HERE / "POST.md").read_text()
    for link in re.findall(r'\]\(([^)]+)\)', post):
        if not link.startswith(('https://', '#')):
            assert (HERE / link.split('#')[0]).exists(), link
    source = re.sub(r'!\[([^\]]+)\]\(([^)]+)\)', figure, post)
    fragment = subprocess.run(
        ["pandoc", "-f", "markdown+tex_math_dollars", "-t", "html5", "--mathml"],
        input=source, text=True, check=True, capture_output=True
    ).stdout
    assert fragment.count('<math ') == post.count('$$') // 2
    assert fragment.count('<picture>') == post.count('![')
    style = (HERE / 'reader.css').read_text()
    html = f'''<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Maybe KKT is not galactic after all</title><style>{style}</style></head>
<body><main>{fragment}</main></body></html>'''
    (HERE / 'preview.html').write_text(html)


if __name__ == '__main__':
    main()
