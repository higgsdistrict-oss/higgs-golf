"""Build the Higgs Golf gift-guide pages.

Run:  python tools/build_guides.py
It reads the product list (P = [...]) straight out of index.html, so the guides
always use the same products, ASINs and guide prices as the main shop. Then it
writes one static HTML page per guide (good for Google: the words are in the
page, not drawn by JavaScript), plus sitemap.xml and robots.txt.

Rules this follows (Jake's): real products only, real prices with the date they
were checked, Amazon Associates disclosure at the top and bottom of every page,
every Amazon link tagged higgsgolf-21 and marked rel="sponsored".
"""
import html, json, re, pathlib, urllib.parse

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = "https://higgsdistrict-oss.github.io/higgs-golf/"
TAG = "higgsgolf-21"
CHECKED = "29 Nov 2026"          # date the guide prices in index.html were checked
UPDATED = "30 Nov 2026"          # date these guide pages were last updated

src = (ROOT / "index.html").read_text(encoding="utf-8")
block = re.search(r"var P = \[(.*?)\n\];", src, re.S).group(1)
P = {}
for m in re.finditer(r'\["([^"]+)","([^"]+)","([^"]+)","([pb])","([A-Z0-9]{10})",([\d.]+)\]', block):
    cat, name, why, kind, asin, price = m.groups()
    P[asin] = dict(cat=cat, name=name, why=why, kind=kind, asin=asin, price=float(price))

def dp(asin): return f"https://www.amazon.co.uk/dp/{asin}?tag={TAG}"
def search(q): return "https://www.amazon.co.uk/s?" + urllib.parse.urlencode({"k": q, "tag": TAG})
e = html.escape
ARROW = "<svg viewBox='0 0 14 14' fill='none' stroke='currentColor' stroke-width='1.6' stroke-linecap='round' stroke-linejoin='round' aria-hidden='true'><path d='M4 10l6-6M5 4h5v5'/></svg>"

GUIDES = {}  # slug -> dict, filled below

# ---------- page pieces ----------
CSS = """@font-face{font-family:"Bodoni Moda";font-style:normal;font-weight:400 700;font-display:swap;src:url("../assets/fonts/bodoni-moda-latin.woff2") format("woff2")}
:root{--green:#0f2a1d;--green2:#1b4632;--cream:#eef2ea;--paper:#fbfcf8;--gold:#c8a45a;--gold-ink:#6b5a2e;--ink:#16211b;--muted:#55635a;--line:#d3dccf;--on-green:#cfdacf;--red:#8a2b1f;--display:"Bodoni Moda",Georgia,"Times New Roman",serif;--ease:cubic-bezier(.16,1,.3,1)}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}
body{margin:0;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;background:var(--cream);color:var(--ink);line-height:1.55}
a{color:inherit;text-underline-offset:3px}:focus-visible{outline:2px solid var(--gold);outline-offset:3px;border-radius:6px}
.wrap{max-width:860px;margin:0 auto;padding:0 20px}
header{background:var(--green);color:var(--cream);padding:calc(18px + env(safe-area-inset-top)) 0 40px}
.logo{font-family:var(--display);font-size:21px;text-decoration:none}.logo span{color:var(--gold)}
.crumb{font-size:.8125rem;color:var(--on-green);margin:28px 0 10px}.crumb a{color:var(--on-green)}
h1{font-family:var(--display);font-weight:400;font-size:clamp(2rem,7vw,3.4rem);line-height:1.06;letter-spacing:-.015em;margin:0 0 14px;text-wrap:balance}
h1 em{color:var(--gold);font-style:normal}
.intro{color:var(--on-green);font-size:1.0625rem;max-width:58ch;margin:0}
.updated{font-size:.8125rem;color:var(--on-green);margin:14px 0 0}
.disc{background:var(--paper);border:1px solid var(--line);border-radius:12px;padding:12px 14px;font-size:.875rem;color:var(--muted);margin:20px 0 0}
.disc strong{color:var(--ink)}
.banner{background:var(--red);color:#fff;border-radius:12px;padding:12px 14px;margin:20px 0 0;font-size:.9375rem;display:none}
.banner a{color:#fff;font-weight:600}
.toc{display:flex;gap:8px;flex-wrap:wrap;margin:18px 0 0;padding:0;list-style:none}
.toc a{display:inline-flex;align-items:center;min-height:44px;padding:0 14px;border-radius:999px;border:1px solid var(--line);background:var(--paper);text-decoration:none;font-size:.875rem}
main{padding:4px 0 56px}
h2{font-family:var(--display);font-weight:400;font-size:1.75rem;line-height:1.15;margin:40px 0 6px;scroll-margin-top:16px}
.lede{color:var(--muted);margin:0 0 12px;max-width:62ch}
.shot{display:block;width:100%;height:auto;aspect-ratio:16/7;object-fit:cover;border-radius:14px;margin:10px 0 4px;background:var(--green)}
.cap{font-size:.75rem;color:var(--muted);margin:0 0 6px}
ol.picks{list-style:none;margin:0;padding:0;border-top:1px solid var(--line);counter-reset:n}
.pick{display:grid;grid-template-columns:1fr auto;gap:4px 16px;align-items:center;padding:16px 0;border-bottom:1px solid var(--line);counter-increment:n}
.pick h3{font-size:1.0625rem;font-weight:600;line-height:1.3;margin:0}
.pick h3::before{content:counter(n) ". ";color:var(--gold-ink)}
.pick p{grid-column:1;margin:0;font-size:.9375rem;color:var(--muted);max-width:60ch}
.price{grid-column:1;font-size:.875rem;font-variant-numeric:tabular-nums;color:var(--ink)}
.price s{color:var(--muted)}.price b{color:var(--red)}
.src{font-size:.75rem;color:var(--muted)}
.btn{grid-column:2;grid-row:1 / span 3;display:inline-flex;align-items:center;gap:6px;text-decoration:none;white-space:nowrap;background:var(--green);color:var(--cream);padding:0 16px;min-height:44px;border-radius:999px;font-size:.9375rem}
.btn svg{width:14px;height:14px}
.btn.wide{width:100%;justify-content:center;margin:14px 0 0}
.faq details{border-bottom:1px solid var(--line);padding:4px 0}
.faq summary{cursor:pointer;min-height:44px;display:flex;align-items:center;font-weight:600}
.faq p{margin:0 0 12px;color:var(--muted)}
.more{display:grid;gap:10px;margin:12px 0 0}
.more a{display:block;background:var(--paper);border:1px solid var(--line);border-radius:14px;padding:14px 16px;text-decoration:none}
.more a b{display:block;font-family:var(--display);font-weight:400;font-size:1.2rem}
.more a span{font-size:.875rem;color:var(--muted)}
@media (min-width:700px){.more{grid-template-columns:1fr 1fr}}
footer{background:var(--green);color:var(--on-green);font-size:.875rem;padding:32px 0 calc(32px + env(safe-area-inset-bottom))}
footer p{margin:0 0 10px;max-width:70ch}footer strong{color:var(--cream)}footer a{color:var(--cream)}
@media (max-width:520px){.pick{grid-template-columns:1fr}.btn{grid-column:1;grid-row:auto;justify-self:start;margin-top:8px}}
@media (hover:hover){.btn:hover{background:var(--green2)}.toc a:hover,.more a:hover{border-color:var(--green2)}}"""

DISCLOSURE = ("<p class='disc'><strong>Affiliate disclosure:</strong> Higgs Golf is a participant in the Amazon Associates "
              "programme. As an Amazon Associate we earn from qualifying purchases. If you buy through a link on this page "
              "we may earn a small commission, at no extra cost to you. It never changes which products we list.</p>")

def pick_html(it):
    """it: dict with name, why, href, price line html."""
    return (f"<li class='pick'><h3>{e(it['name'])}</h3><p>{e(it['why'])}</p>"
            f"<div class='price'>{it['price']}</div>"
            f"<a class='btn' rel='sponsored nofollow noopener' target='_blank' href='{e(it['href'])}' "
            f"aria-label='See today&#39;s price for {e(it['name'])} on Amazon UK'>See today&#39;s price{ARROW}</a></li>")

def from_cat(asin, why=None):
    p = P[asin]
    return dict(name=p["name"], why=why or p["why"], href=dp(asin), asin=asin,
                price=f"Guide price £{p['price']:.2f} <span class='src'>(Amazon UK, checked {CHECKED})</span>")

def page(slug, g):
    url = SITE + slug + "/"
    others = [s for s in GUIDES if s != slug]
    secs = ""
    items_ld = []
    toc = "".join(f"<li><a href='#{s['id']}'>{e(s['title'])}</a></li>" for s in g["sections"])
    for s in g["sections"]:
        img = (f"<img class='shot' src='../assets/img/{s['img']}.webp' alt='{e(s['alt'])}' width='1376' height='768' loading='lazy' decoding='async'>"
               f"<p class='cap'>Illustrative photo, not the exact products listed.</p>") if s.get("img") else ""
        secs += f"<section><h2 id='{s['id']}'>{e(s['title'])}</h2><p class='lede'>{s['lede']}</p>{img}<ol class='picks'>"
        for it in s["items"]:
            secs += pick_html(it)
            items_ld.append({"@type": "ListItem", "position": len(items_ld) + 1, "name": it["name"], "url": it["href"]})
        secs += "</ol>"
        if s.get("extra"): secs += s["extra"]
        secs += "</section>"
    faq = ""
    if g.get("faq"):
        faq = "<section class='faq'><h2 id='faq'>Questions</h2>" + "".join(
            f"<details><summary>{e(q)}</summary><p>{e(a)}</p></details>" for q, a in g["faq"]) + "</section>"
    more = "<section><h2 id='more'>More gift guides</h2><div class='more'>" + "".join(
        f"<a href='../{s}/'><b>{e(GUIDES[s]['short'])}</b><span>{e(GUIDES[s]['blurb'])}</span></a>" for s in others) + \
        "<a href='../'><b>The full shop</b><span>All 70 products, by category, with one-tap bundles.</span></a></div></section>"
    ld = [
        {"@context": "https://schema.org", "@type": "Article", "headline": g["h1_plain"], "dateModified": "2026-11-30",
         "datePublished": "2026-11-30", "author": {"@type": "Organization", "name": "Higgs Golf"},
         "publisher": {"@type": "Organization", "name": "Higgs Golf"}, "mainEntityOfPage": url,
         "image": SITE + "assets/img/" + g["sections"][0].get("img", "balls") + ".webp"},
        {"@context": "https://schema.org", "@type": "ItemList", "name": g["h1_plain"], "itemListElement": items_ld},
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Higgs Golf", "item": SITE},
            {"@type": "ListItem", "position": 2, "name": g["short"], "item": url}]},
    ]
    if g.get("faq"):
        ld.append({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in g["faq"]]})
    banner = g.get("banner", "")
    return f"""<!DOCTYPE html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{e(g['title'])}</title>
<meta name="description" content="{e(g['desc'])}">
<link rel="canonical" href="{url}">
<meta name="theme-color" content="#0f2a1d">
<meta property="og:type" content="article"><meta property="og:site_name" content="Higgs Golf">
<meta property="og:title" content="{e(g['title'])}"><meta property="og:description" content="{e(g['desc'])}">
<meta property="og:url" content="{url}"><meta property="og:image" content="{SITE}assets/img/{g['sections'][0].get('img','balls')}.webp">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='7' fill='%230f2a1d'/%3E%3Ccircle cx='16' cy='16' r='7' fill='%23c8a45a'/%3E%3C/svg%3E">
<link rel="preload" href="../assets/fonts/bodoni-moda-latin.woff2" as="font" type="font/woff2" crossorigin>
<style>{CSS}</style>
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
</head>
<body>
<header><div class="wrap">
<a class="logo" href="../">Higgs <span>Golf</span></a>
<p class="crumb"><a href="../">Home</a> › Gift guides › {e(g['short'])}</p>
<h1>{g['h1']}</h1>
<p class="intro">{g['intro']}</p>
<p class="updated">Updated {UPDATED}. Prices are set by Amazon and change often; the button always shows today's price.</p>
</div></header>
<main class="wrap">
{banner}
{DISCLOSURE}
<ul class="toc">{toc}</ul>
{secs}
{faq}
{more}
</main>
<footer><div class="wrap">
<p><strong>How this site works.</strong> We point you to the exact product page on Amazon UK. As an Amazon Associate we earn from qualifying purchases, at no extra cost to you. Links are marked as sponsored.</p>
<p>Guide prices were checked on Amazon UK on the date shown next to each one. "Was/now" deal prices are quoted from the named source on that date; Amazon sets the real price and deals can end without notice. Category photos are illustrative. Product names and brands belong to their owners.</p>
<p><a href="../">Higgs Golf home</a> · © 2026 Higgs Golf</p>
</div></footer>
{g.get('script','')}
</body>
</html>
"""

# ---------- the guides ----------
C = from_cat

def deal(name, why, was, now, source, href):
    return dict(name=name, why=why, href=href,
                price=f"<s>£{was:.2f}</s> <b>£{now:.2f}</b> <span class='src'>(Amazon UK deal reported by {e(source)})</span>")

def reported(name, why, now, was, source, href):
    return dict(name=name, why=why, href=href,
                price=f"UK deal price reported: <b>£{now:.2f}</b> (was £{was:.2f}) <span class='src'>({e(source)}; retailer not named, check Amazon's price)</span>")

GUIDES["cyber-monday-golf-deals"] = dict(
    short="Cyber Monday golf deals", blurb="The Amazon UK golf deals we could confirm, plus great-value picks.",
    title="Cyber Monday Golf Deals 2026 (UK): Amazon Picks, Checked | Higgs Golf",
    desc="The Cyber Monday 2026 golf deals on Amazon UK we could actually confirm, including Titleist Pro V1 at £43.99, plus golf gifts at good everyday prices.",
    h1_plain="Cyber Monday Golf Deals 2026 (UK)",
    h1="Cyber Monday <em>golf deals</em>, checked.",
    intro="No made-up \"90% off\" claims. These are the Amazon UK golf deals we could confirm from a named source, then the best-value gear in our shop at its checked price.",
    banner=("<p class='banner' id='over'>Cyber Monday is over and these deal prices may have ended. "
            "For gift ideas at today's prices, see the <a href='../christmas-gifts-for-golfers/'>Christmas gift guide for golfers</a>.</p>"),
    script="<script>if(new Date()>new Date('2026-12-02T00:00:00Z'))document.getElementById('over').style.display='block';</script>",
    sections=[
        dict(id="confirmed", title="Deals we could confirm", img="balls", alt="Golf balls, tees and a pitch mark tool on green felt",
             lede="Each deal below was reported on Amazon UK by Golf Monthly over Black Friday and Cyber Monday weekend (29 to 30 Nov 2026). Tap through to see if it is still live.",
             items=[
                deal("Titleist Pro V1 golf balls (dozen)", "The tour benchmark ball. Golf Monthly called £43.99 the cheapest it had seen a dozen.", 52, 43.99, "Golf Monthly, 29 Nov 2026", dp("B0DPN7QZ9R")),
                deal("Shot Scope G6 GPS watch", "GPS golf watch with front, middle and back distances and no subscription.", 179.99, 149.99, "Golf Monthly, Nov 2026", search("Shot Scope G6 golf watch")),
             ]),
        dict(id="reported", title="Other UK deal prices reported this weekend", img="gps", alt="A laser rangefinder and a golf watch",
             lede="These UK prices were reported on 29 Nov 2026, but the source did not say they were at Amazon. The button shows Amazon's own price, which may be higher or lower.",
             items=[
                reported("Garmin Approach S12 golf watch", "Simple, light GPS watch with 42,000+ preloaded courses.", 109.99, 179.99, "the5krunner, 29 Nov 2026", search("Garmin Approach S12")),
                reported("Garmin Approach S44 golf watch", "Garmin's newer mid-range golf watch with a bright touchscreen.", 199.99, 259.99, "the5krunner, 29 Nov 2026", search("Garmin Approach S44")),
             ]),
        dict(id="value", title="Best value in our shop right now", img="clothing", alt="A folded polo, cap and waterproof jacket",
             lede="Not deals, just gear we rate at its normal Amazon price. Good for gifting if a deal has sold out.",
             items=[C("B0BMGYT38K"), C("B0DCVZZZKM"), C("B0HS43DMBV"), C("B0CYT7RJ54"), C("B075MDJ87H"), C("B0777137V2"), C("B01GH5GM5S"), C("B0785VSQRJ")],
             extra=f"<a class='btn wide' rel='sponsored nofollow noopener' target='_blank' href='{e(search('golf deals'))}'>Browse all of Amazon UK's golf deals{ARROW}</a>"),
    ],
    faq=[
        ("When does Cyber Monday 2026 end on Amazon UK?", "Cyber Monday is Monday 30 November 2026. Amazon UK's Black Friday week ran up to that date, and some deals end at midnight while others run on. The product page always shows whether a deal is still live."),
        ("Are these prices guaranteed?", "No. Amazon sets the price and changes it often. We show the price a named source reported, with the date, and the button opens the live Amazon page."),
        ("Is Titleist Pro V1 cheaper on Cyber Monday?", "Golf Monthly reported a dozen Pro V1 at £43.99 on Amazon UK, down from £52, which it called the lowest price it had seen."),
    ])

GUIDES["christmas-gifts-for-golfers"] = dict(
    short="Christmas gifts for golfers", blurb="Gift ideas at every budget, from £6 stocking fillers to the big present.",
    title="Christmas Gifts for Golfers 2026 (UK): {n} Ideas by Budget | Higgs Golf",
    desc="The best Christmas gifts for golfers in 2026, sorted by budget: stocking fillers under £20, gifts under £50, winter warmers, gadgets and the big present. Amazon UK prices checked.",
    h1_plain="Christmas Gifts for Golfers 2026",
    h1="Christmas gifts for <em>golfers</em>, by budget.",
    intro="Gifts golfers actually use, sorted by how much you want to spend. Every pick is a real Amazon UK product with the price we checked and the date we checked it.",
    sections=[
        dict(id="under-20", title="Stocking fillers under £20", img="tees", alt="Wooden tees, a ball marker and a pitch mark tool",
             lede="Small, useful, and every golfer gets through them.",
             items=[C("B0BMGYT38K"), C("B002BTM03I"), C("B06XGNHD7B"), C("B088YTNZRM"), C("B00H4OACN0"), C("B0FJZW3L1Z"), C("B076HMW3DD"), C("B0HS43DMBV"), C("B007H3WSRG")]),
        dict(id="under-50", title="Gifts £20 to £50", img="clothing", alt="A folded polo, cap and waterproof jacket",
             lede="The sweet spot for a present that feels proper.",
             items=[C("B0DPN7QZ9R", "The ball most tour players use. Reported at £43.99 on Amazon UK over Cyber Monday weekend."), C("B0DCVZZZKM"), C("B0BJL78435"), C("B013HLGU02"), C("B00AAUEG28"), C("B0FB311HC9"), C("B0777137V2"), C("B0785VSQRJ"), C("B0DSGKKB6K")]),
        dict(id="winter", title="For the golfer who plays all winter", img="clothing", alt="A folded polo, cap and waterproof jacket",
             lede="British winter golf means wet hands and cold ears. These fix both.",
             items=[C("B0CHWHVGJZ"), C("B00NQ28SF8"), C("B07ZG12N8H"), C("B00OTHZVGS"), C("B00FQLL0IO")]),
        dict(id="practice", title="For practising at home", img="training", alt="Alignment sticks and a putting mat at home",
             lede="Course shut? These keep the swing going in the garden, garage or living room.",
             items=[C("B0F6234ZPG"), C("B09JGSX9SC"), C("B073SZXD2Q"), C("B015N2NX3A")]),
        dict(id="big", title="The big present", img="gps", alt="A laser rangefinder and a golf watch",
             lede="For a milestone birthday-at-Christmas or a joint family gift.",
             items=[C("B0CYT7RJ54"), C("B07237NH19"), C("B0C4TNKZFG"), C("B095QX1FSR"), C("B0F3DYJ142")]),
    ],
    faq=[
        ("What do you buy a golfer who has everything?", "Things they use up: a dozen good balls (Titleist Pro V1 or Callaway Supersoft), rain gloves, tees and hand warmers. Golfers lose balls and wear out gloves every season."),
        ("What is a good golf gift under £20?", "Callaway Supersoft balls, a retractable club brush, a 4-in-1 divot tool, a winter beanie or snood, or rechargeable hand warmers are all under £20 at our last check."),
        ("When should I order golf gifts for Christmas?", "Check the delivery date Amazon shows on the product page before you buy. Prime and standard cut-off dates for Christmas delivery are set by Amazon and vary by item and seller."),
        ("Do I need to know their handicap or club size?", "No. Everything in the stocking filler and £20 to £50 sections fits any golfer. Gloves come in sizes, so pick the same size as the glove in their bag, or choose balls instead."),
    ])

u50 = sorted([a for a, p in P.items() if p["price"] <= 50], key=lambda a: P[a]["price"])
GUIDES["golf-gifts-under-50"] = dict(
    short="Golf gifts under £50", blurb="Every gift in our shop under £50, cheapest first.",
    title=f"Best Golf Gifts Under £50 (UK, 2026): {len(u50)} Ideas | Higgs Golf",
    desc=f"{len(u50)} golf gifts under £50 on Amazon UK, cheapest first: balls, rain gloves, hand warmers, beanies, putting mats and training aids. Prices checked {CHECKED}.",
    h1_plain="Best Golf Gifts Under £50",
    h1="Golf gifts <em>under £50</em>.",
    intro=f"{len(u50)} presents a golfer will genuinely use, from a £6 bag of tees to a dozen tour balls. Sorted cheapest first so you can stop where your budget does.",
    sections=[
        dict(id="under-25", title="Under £25", img="tees", alt="Wooden tees, a ball marker and a pitch mark tool",
             lede="Great for Secret Santa, stocking fillers or a 'just because'.",
             items=[C(a) for a in u50 if P[a]["price"] < 25]),
        dict(id="25-50", title="£25 to £50", img="balls", alt="Golf balls, tees and a pitch mark tool on green felt",
             lede="A proper present without the big-ticket price.",
             items=[C(a) for a in u50 if P[a]["price"] >= 25]),
    ],
    faq=[
        ("What is the best golf gift under £50?", "A dozen Titleist Pro V1 balls is the classic choice and was reported at £43.99 on Amazon UK over Cyber Monday weekend. For winter golfers, FootJoy RainGrip gloves or rechargeable hand warmers are hard to beat."),
        ("Are these prices still right?", f"They were checked on Amazon UK on {CHECKED}. Amazon changes prices often, so the button always opens the live page with today's price."),
    ])

GUIDES["best-golf-gadgets-2026"] = dict(
    short="Best golf gadgets 2026", blurb="GPS watches, rangefinders, launch monitors and clever training tech.",
    title="Best Golf Gadgets 2026 (UK): GPS, Rangefinders & Training Tech | Higgs Golf",
    desc="The best golf gadgets of 2026 on Amazon UK: GPS watches, laser rangefinders, home launch monitors, rechargeable hand warmers and smart training aids, with checked prices.",
    h1_plain="Best Golf Gadgets 2026",
    h1="The best golf <em>gadgets</em> of 2026.",
    intro="Tech that actually helps you score or practise, not novelty junk. Real products, real Amazon UK prices, and what each one is best for.",
    sections=[
        dict(id="distance", title="Know your distances", img="gps", alt="A laser rangefinder and a golf watch",
             lede="A GPS watch gives front, middle and back of the green at a glance; a laser gives the exact yardage to the flag.",
             items=[C("B0CYT7RJ54", "GPS plus automatic shot tracking, with no subscription. Our pick for most golfers."),
                    deal("Shot Scope G6 GPS watch", "Shot Scope's newer watch, front/middle/back distances, no subscription.", 179.99, 149.99, "Golf Monthly, Nov 2026", search("Shot Scope G6 golf watch")),
                    C("B07237NH19"), C("B0C4TNKZFG")]),
        dict(id="launch", title="Launch monitors for home and range", img="training", alt="Alignment sticks and a putting mat at home",
             lede="See ball speed, carry and spin on every shot. Pair one with a net and mat for a winter home setup.",
             items=[C("B095QX1FSR"), C("B0BTPZMCSF"), C("B0FB311HC9"), C("B0F6234ZPG")]),
        dict(id="training", title="Smart training aids", img="training", alt="Alignment sticks and a putting mat at home",
             lede="Low-tech but proven. These give instant feedback on every swing or putt.",
             items=[C("B09JGSX9SC"), C("B073SZXD2Q"), C("B0777137V2"), C("B015N2NX3A")]),
        dict(id="comfort", title="Winter comfort tech", img="clothing", alt="A folded polo, cap and waterproof jacket",
             lede="Warm hands swing better. Rechargeable warmers are the gadget gift of this winter.",
             items=[C("B0HS43DMBV"), C("B013HLGU02"), C("B07ZG12N8H")]),
    ],
    faq=[
        ("GPS watch or laser rangefinder?", "A GPS watch is quicker and shows hazards and the shape of the green; a laser is more precise to the flag. Most club golfers are happiest with a GPS watch; competitive players often carry both."),
        ("Do golf GPS watches need a subscription?", "The Shot Scope and Garmin watches listed here work without a subscription. Check the product page for any optional paid features."),
        ("Is a home launch monitor worth it?", "If you practise in winter, yes. The Garmin Approach R10 and Rapsodo MLM2PRO both show carry distance and ball speed on your phone. Use one with a net and hitting mat."),
    ])

u20 = sorted([a for a, p in P.items() if p["price"] < 20], key=lambda a: P[a]["price"])
GUIDES["golf-stocking-fillers"] = dict(
    short="Golf stocking fillers", blurb="Every golf stocking filler under £20, cheapest first.",
    title=f"Golf Stocking Fillers Under £20 (UK, 2026): {len(u20)} Ideas | Higgs Golf",
    desc=f"{len(u20)} golf stocking fillers under £20 on Amazon UK: tees, balls, divot tools, club brushes, beanies, snoods and hand warmers. Prices checked {CHECKED}.",
    h1_plain="Golf Stocking Fillers Under £20",
    h1="Golf <em>stocking fillers</em> under £20.",
    intro="Little gifts every golfer gets through. All under £20 at our last check, sorted cheapest first.",
    sections=[
        dict(id="fillers", title="Stocking fillers, cheapest first", img="tees", alt="Wooden tees, a ball marker and a pitch mark tool",
             lede="Mix two or three of these for a golfer's stocking.",
             items=[C(a) for a in u20],
             extra=f"<a class='btn wide' rel='sponsored nofollow noopener' target='_blank' href='https://www.amazon.co.uk/gp/aws/cart/add.html?ASIN.1=B0BMGYT38K&amp;Quantity.1=1&amp;ASIN.2=B002BTM03I&amp;Quantity.2=1&amp;ASIN.3=B00H4OACN0&amp;Quantity.3=1&amp;ASIN.4=B088YTNZRM&amp;Quantity.4=1&amp;AssociateTag={TAG}'>Add our 4-item stocking set to your Amazon basket{ARROW}</a>"
                   "<p class='cap' style='margin-top:8px'>Set: Callaway Supersoft balls, Pride wooden tees, Callaway towel, Champkey club brush.</p>"),
    ],
    faq=[
        ("What are good golf stocking fillers?", "Balls, tees, a divot tool, a club brush, a towel, a beanie or snood and hand warmers. They are cheap, useful and get used up, so they never go to waste."),
    ])

# ---------- write ----------
for g in GUIDES.values():
    g["title"] = g["title"].replace("{n}", str(sum(len(s["items"]) for s in g["sections"])))
for slug, g in GUIDES.items():
    d = ROOT / slug
    d.mkdir(exist_ok=True)
    (d / "index.html").write_text(page(slug, g), encoding="utf-8")
    print("wrote", slug, sum(len(s["items"]) for s in g["sections"]), "picks")

urls = [SITE] + [SITE + s + "/" for s in GUIDES]
(ROOT / "sitemap.xml").write_text(
    '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
    "".join(f"  <url><loc>{u}</loc><lastmod>2026-11-30</lastmod></url>\n" for u in urls) + "</urlset>\n", encoding="utf-8")
print("wrote sitemap.xml (submit it in Google Search Console; robots.txt only works at a domain root)")
