from html.parser import HTMLParser
from pathlib import Path

class PlatformSection(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links=[]
        self.counts=[]
    def handle_starttag(self, tag, attrs):
        a=dict(attrs)
        if a.get("data-company")=="AfterQuery":
            self.links.append(a)
        if "data-live-company" in a:
            self.counts.append(a["data-live-company"])

page=Path("site/index.html").read_text()
parser=PlatformSection()
parser.feed(page)
assert "Coming soon" not in page
assert sorted(parser.counts)==["Mercor","Micro1","Terac"]
assert len(parser.links)==1
assert parser.links[0]["href"]=="https://experts.afterquery.com/invite/40A12502"
assert "sponsored" in parser.links[0]["rel"]
assert 'href="#afterquery"' in page
for file in ["site/disclosure.html","site/privacy.html"]:
    assert "AfterQuery" in Path(file).read_text()
print("Platform, referral and disclosure checks passed")
