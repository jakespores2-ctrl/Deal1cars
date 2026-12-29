#!/usr/bin/env python3
"""Builds search-friendly landing pages from listings.json (run after fetch_listings.py).

Writes browse/<slug>.html for each type page and each state with enough listings,
refreshes sitemap.xml, and refreshes the "Browse by state" links block in index.html.
Standard library only. Listings are baked into the HTML so Google can read them.
"""
import datetime
import html
import json
import os
import re

SITE = "https://deal1cars.com"
OUT_DIR = os.environ.get("BROWSE_DIR", "browse")
LISTINGS = os.environ.get("LISTINGS_FILE", "listings.json")
SITEMAP = os.environ.get("SITEMAP_FILE", "sitemap.xml")
INDEX = os.environ.get("INDEX_FILE", "index.html")
MAX_CARDS = 60
MIN_STATE = 3

STATES = {"AL": "Alabama", "AK": "Alaska", "AZ": "Arizona", "AR": "Arkansas", "CA": "California", "CO": "Colorado",
          "CT": "Connecticut", "DE": "Delaware", "DC": "Washington DC", "FL": "Florida", "GA": "Georgia", "HI": "Hawaii",
          "ID": "Idaho", "IL": "Illinois", "IN": "Indiana", "IA": "Iowa", "KS": "Kansas", "KY": "Kentucky",
          "LA": "Louisiana", "ME": "Maine", "MD": "Maryland", "MA": "Massachusetts", "MI": "Michigan", "MN": "Minnesota",
          "MS": "Mississippi", "MO": "Missouri", "MT": "Montana", "NE": "Nebraska", "NV": "Nevada", "NH": "New Hampshire",
          "NJ": "New Jersey", "NM": "New Mexico", "NY": "New York", "NC": "North Carolina", "ND": "North Dakota",
          "OH": "Ohio", "OK": "Oklahoma", "OR": "Oregon", "PA": "Pennsylvania", "RI": "Rhode Island",
          "SC": "South Carolina", "SD": "South Dakota", "TN": "Tennessee", "TX": "Texas", "UT": "Utah", "VT": "Vermont",
          "VA": "Virginia", "WA": "Washington", "WV": "West Virginia", "WI": "Wisconsin", "WY": "Wyoming",
          "PR": "Puerto Rico", "GU": "Guam"}

TRUCK_RE = re.compile(r"\b(TRUCK|PICKUP|F-?[1-9]50|SILVERADO|SIERRA|RAM|TUNDRA|TACOMA|DUMP|FLATBED)\b", re.I)
SUV_RE = re.compile(r"\b(SUV|VAN|MINIVAN|EXPLORER|TAHOE|SUBURBAN|EXPEDITION|YUKON|ESCAPE|CARAVAN|TRANSIT|ODYSSEY|SIENNA)\b", re.I)

# slug, h1, short name, category filter or None, extra regex, intro paragraphs, home link param
TYPES = [
    ("government-surplus-trucks", "Government Surplus Trucks at Auction", "trucks", "vehicle", TRUCK_RE,
     ["Federal agencies sell pickups, dump trucks, flatbeds and utility trucks once they leave service. This page lists trucks currently offered on GSA Auctions and eBay Motors, refreshed daily.",
      "Work trucks often have high mileage and visible wear, so check the listing photos and inspection details, and ask about a viewing before you bid."],
     "type=vehicle&q=truck"),
    ("government-surplus-suvs-and-vans", "Government Surplus SUVs and Vans at Auction", "SUVs and vans", "vehicle", SUV_RE,
     ["SUVs, passenger vans and cargo vans are among the most common vehicles sold at government surplus auctions. These are current listings from GSA Auctions and eBay Motors.",
      "Condition varies a lot between lots. Read each listing for mileage, keys and title notes before you bid."],
     "type=vehicle&q=suv"),
    ("government-surplus-cars-and-trucks", "Government Surplus Cars and Trucks at Auction", "cars and trucks", "vehicle", None,
     ["Every car, truck, van and SUV we found on GSA Auctions and eBay Motors, in one list. Bids are placed on the original site, so each button below opens the real listing.",
      "Prices shown are the last bid seen at the latest update and can change at any time."],
     "type=vehicle"),
    ("boats-at-auction", "Boats at Auction: Government Surplus and eBay Motors", "boats", "boat", None,
     ["Boats from eBay Motors and government surplus sales, from small skiffs and pontoons to larger craft and patrol boats. These listings come from GSA Auctions and eBay Motors.",
      "Boats can need work and are often sold as-is. Check hull, engine and trailer details in the listing, and ask about inspection before you bid."],
     "type=boat"),
    ("outboard-motors-at-auction", "Outboard Motors at Auction: Government Surplus and eBay Motors", "outboard motors", "outboard", None,
     ["Outboard motors from eBay Motors auctions and government surplus sales, listed in one place. Each button opens the original listing, where you place your bid.",
      "Ask the seller about hours, compression and whether the motor has been run in water. Check shaft length, horsepower and the control type before you bid."],
     "type=outboard"),
    ("trailers-at-auction", "Trailers at Auction: Government Surplus and eBay Motors", "trailers", "trailer", None,
     ["Utility, flatbed, enclosed and equipment trailers appear regularly in surplus sales. These are the trailers currently listed on GSA Auctions and eBay Motors.",
      "Look for title or registration notes in each listing, since paperwork rules differ by state."],
     "type=trailer"),
    ("motorcycles-and-atvs-at-auction", "Motorcycles, ATVs and UTVs at Auction", "motorcycles and ATVs", "motorcycle", None,
     ["Motorcycles, ATVs, UTVs, scooters and golf carts sold through government surplus and eBay Motors auctions, listed in one place.",
      "Many are sold as-is. Check mileage, keys and title notes in the original listing."],
     "type=motorcycle"),
    ("rvs-and-motorhomes-at-auction", "RVs and Motorhomes at Auction", "RVs and motorhomes", "rv", None,
     ["Motorhomes and campers offered at government surplus and eBay Motors auctions.",
      "Inspect living quarters and mechanicals where you can, and read the listing for what is included."],
     "type=rv"),
    ("aircraft-at-auction", "Aircraft at Auction: Airplanes and Helicopters", "aircraft", "aircraft", None,
     ["Airplanes, helicopters and other aircraft offered at government surplus and eBay Motors auctions, listed in one place.",
      "Aircraft sales have extra paperwork. Ask about logbooks, airworthiness and registration, and have a licensed mechanic inspect it before you bid."],
     "type=aircraft"),
    ("heavy-equipment-at-auction", "Heavy Equipment at Auction: Government Surplus", "heavy equipment", "equipment", None,
     ["Tractors, loaders, forklifts, graders and other heavy equipment sold by government agencies on GSA Auctions.",
      "Equipment is usually sold as-is, so check hours, condition notes and pickup requirements in the listing."],
     "type=equipment"),
]

CSS = """
:root{--bg:#f1f4f6;--surface:#fff;--fg:#14202b;--muted:#566878;--line:#d8e0e6;--accent:#0b6b63;--accent-fg:#fff;--soft:#e1f0ee;--hi:#a8520a;--gsa:#1d4f91;--gsa-bg:#e3edf9;--ebay:#8a2b6b;--ebay-bg:#f8e6f1;--shadow:0 1px 2px rgba(20,32,43,.06),0 6px 18px rgba(20,32,43,.07);--font-display:"Bricolage Grotesque","Helvetica Neue",Arial,sans-serif;--font-body:"Inter",system-ui,-apple-system,"Segoe UI",sans-serif}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#0e151b;--surface:#161f27;--fg:#e8eef3;--muted:#94a5b4;--line:#26333f;--accent:#3fc1b2;--accent-fg:#05201d;--soft:#13302e;--hi:#f0a24a;--gsa:#8db8f0;--gsa-bg:#162a45;--ebay:#eba4d2;--ebay-bg:#3a1830;--shadow:0 1px 2px rgba(0,0,0,.4),0 6px 18px rgba(0,0,0,.3);color-scheme:dark}}
:root[data-theme="dark"]{--bg:#0e151b;--surface:#161f27;--fg:#e8eef3;--muted:#94a5b4;--line:#26333f;--accent:#3fc1b2;--accent-fg:#05201d;--soft:#13302e;--hi:#f0a24a;--gsa:#8db8f0;--gsa-bg:#162a45;--ebay:#eba4d2;--ebay-bg:#3a1830;--shadow:0 1px 2px rgba(0,0,0,.4),0 6px 18px rgba(0,0,0,.3);color-scheme:dark}
html{color-scheme:light dark}*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.55 var(--font-body)}
a{color:var(--accent)}:focus-visible{outline:3px solid var(--hi);outline-offset:2px}
.wrap{max-width:1160px;margin:0 auto;padding:14px 16px 48px}
.sitebar{display:flex;align-items:center;gap:6px 18px;flex-wrap:wrap;background:var(--surface);border:1px solid var(--line);border-radius:14px;padding:10px 14px;margin-bottom:20px;box-shadow:var(--shadow)}
.sitebar .brand{display:flex;align-items:center;gap:12px;font-family:var(--font-display);font-weight:700;font-size:24px;color:var(--fg);text-decoration:none;margin-right:auto}
.sitebar .brand img{width:50px;height:50px;display:block;border-radius:12px}
.sitebar nav{display:flex;flex-wrap:wrap;align-items:center;gap:4px}
.sitebar nav a{text-decoration:none;font-size:14px;font-weight:500;color:var(--muted);padding:7px 11px;border-radius:8px}
.sitebar nav a:hover{color:var(--fg);background:var(--bg)}
.sitebar nav a.primary{background:var(--accent);color:var(--accent-fg);font-weight:600}
.sitebar nav .sep{width:1px;height:20px;background:var(--line);margin:0 4px}
.crumbs{font-size:13px;color:var(--muted);margin:0 0 8px}.crumbs a{color:var(--muted)}
h1{font-family:var(--font-display);font-size:clamp(26px,4.5vw,40px);line-height:1.1;margin:0 0 10px;text-wrap:balance}
.lead{color:var(--muted);max-width:75ch;margin:0 0 8px}
.cta{display:inline-block;margin:10px 0 4px;padding:11px 18px;border-radius:10px;background:var(--accent);color:var(--accent-fg);font-weight:600;text-decoration:none}
.ad{margin:20px 0;min-height:90px;display:flex;align-items:center;justify-content:center;border:1px dashed var(--line);border-radius:10px;color:var(--muted);font-size:12px}
.meta-line{color:var(--muted);font-size:13px;margin:16px 0 12px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:16px;list-style:none;margin:0;padding:0}
.card{display:flex;flex-direction:column;background:var(--surface);border:1px solid var(--line);border-radius:14px;overflow:hidden;box-shadow:var(--shadow);min-width:0}
.thumb{position:relative;aspect-ratio:16/10;background:linear-gradient(135deg,var(--soft),var(--bg));display:flex;align-items:center;justify-content:center;color:var(--muted);font-size:13px;overflow:hidden}
.thumb img{width:100%;height:100%;object-fit:cover;display:block}
.badge{position:absolute;top:10px;left:10px;font-size:11px;font-weight:600;letter-spacing:.04em;text-transform:uppercase;padding:3px 9px;border-radius:99px}
.badge.gsa{color:var(--gsa);background:var(--gsa-bg)}.badge.ebay{color:var(--ebay);background:var(--ebay-bg)}.badge.dealer{color:#7a4a00;background:#fdf0d5}
.ends{position:absolute;top:10px;left:10px;z-index:2;font-size:12px;font-weight:700;padding:4px 10px;border-radius:99px;background:rgba(10,20,28,.78);color:#fff;box-shadow:0 1px 3px rgba(0,0,0,.25)}.ends.hot{background:#d93a3f}.ends.warm{background:#f2b04a;color:#1b1200}
.body{padding:13px 15px 15px;display:flex;flex-direction:column;gap:5px;flex:1}
.card h2{font-family:var(--font-display);font-size:17px;line-height:1.25;margin:0;overflow-wrap:anywhere}
.price{font-size:21px;font-weight:600;color:var(--accent)}.price small{font-size:12px;font-weight:500;color:var(--muted)}
.meta{color:var(--muted);font-size:13px}
.view{margin-top:auto;display:block;text-align:center;padding:10px;border-radius:10px;background:var(--accent);color:var(--accent-fg);font-weight:600;font-size:14px;text-decoration:none}
.empty{background:var(--surface);border:1px solid var(--line);border-radius:14px;padding:28px 20px;text-align:center}
.links{margin-top:34px}.links h2{font-family:var(--font-display);font-size:20px;margin:0 0 10px}
.links ul{list-style:none;margin:0;padding:0;display:flex;flex-wrap:wrap;gap:8px}
.links a{display:inline-block;padding:7px 13px;border:1px solid var(--line);border-radius:99px;background:var(--surface);text-decoration:none;font-size:14px;color:var(--fg)}
.links a:hover{border-color:var(--accent)}
footer{margin-top:28px;font-size:12.5px;color:var(--muted);max-width:90ch}
@media(max-width:640px){.sitebar nav{display:none}.sitebar{justify-content:center;padding:14px}.sitebar .brand{margin:0;font-size:30px;gap:14px}.sitebar .brand img{width:64px;height:64px;border-radius:16px}.mobnav{display:flex!important}}
.mobnav{display:none;flex-wrap:wrap;justify-content:center;gap:8px 16px;margin:26px 0 8px;font-size:14px}.mobnav a{color:var(--accent);font-weight:600;text-decoration:none}
"""

HEAD_LINKS = ('<link rel="icon" href="/favicon.ico" sizes="48x48"><link rel="icon" href="/favicon.svg" type="image/svg+xml" sizes="any"><link rel="icon" href="/favicon-96x96.png" type="image/png" sizes="96x96">'
              '<link rel="apple-touch-icon" href="/apple-touch-icon.png"><link rel="preconnect" href="https://fonts.googleapis.com">'
              '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,500;12..96,700&family=Inter:wght@400;500;600&display=swap">')

BAR = ('<div class="sitebar"><a class="brand" href="/"><img src="/favicon.svg" alt="" width="50" height="50">Deal1Cars</a>'
       '<nav aria-label="Main"><a class="primary" href="/">Auctions</a><a href="/browse/tools-and-parts.html">Tools &amp; Parts</a><span class="sep" aria-hidden="true"></span>'
       '<a href="/auto-loan-calculator.html">Loan Calculator</a>'
       '<a href="/scientific-calculator.html">Calculator</a></nav>'
       '<div class="postwrap"><a class="postbtn" href="/seller.html?new"><span aria-hidden="true">+</span> Post a listing</a><a class="loginlnk" href="/seller.html">Log in</a></div></div>')

SRC = {"gsa": "GSA Auctions", "ebay": "eBay Motors", "dealer": "For sale"}


VEHICLE_JUNK_RE = re.compile(r"(?<!\w)(?:smart[- ]?carts?|a[- ]system|pallets?|mini[- ]?computers?|service[- ]?carts?|cpap|bipap|ventilators?|oxygen[- ]concentrators?|defibrillators?|infusion[- ]pumps?|hospital[- ]beds?|dental[- ]chairs?)(?!\w)", re.I)


def e(s):
    return html.escape(str(s if s is not None else ""), quote=True)


def slugify(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def parse_end(l):
    s = l.get("endAt") or l.get("endDate")
    if not s:
        return datetime.datetime.max
    try:
        return datetime.datetime.fromisoformat(str(s).replace("Z", "")[:19])
    except ValueError:
        return datetime.datetime.max


def is_future(l, now):
    d = parse_end(l)
    if l.get("endAt"):
        return d > now
    return d == datetime.datetime.max or d.date() >= now.date()


NEIGHBORS = {k: v.split() for k, v in (x.split(":") for x in "AL:FL GA MS TN|AZ:CA CO NV NM UT|AR:LA MS MO OK TN TX|CA:AZ NV OR|CO:AZ KS NE NM OK UT WY|CT:MA NY RI|DE:MD NJ PA|DC:MD VA|FL:AL GA|GA:AL FL NC SC TN|ID:MT NV OR UT WA WY|IL:IN IA KY MO WI|IN:IL KY MI OH|IA:IL MN MO NE SD WI|KS:CO MO NE OK|KY:IL IN MO OH TN VA WV|LA:AR MS TX|ME:NH|MD:DE PA VA WV DC|MA:CT NH NY RI VT|MI:IN OH WI|MN:IA ND SD WI|MS:AL AR LA TN|MO:AR IL IA KS KY NE OK TN|MT:ID ND SD WY|NE:CO IA KS MO SD WY|NV:AZ CA ID OR UT|NH:MA ME VT|NJ:DE NY PA|NM:AZ CO OK TX UT|NY:CT MA NJ PA VT|NC:GA SC TN VA|ND:MN MT SD|OH:IN KY MI PA WV|OK:AR CO KS MO NM TX|OR:CA ID NV WA|PA:DE MD NJ NY OH WV|RI:CT MA|SC:GA NC|SD:IA MN MT ND NE WY|TN:AL AR GA KY MS MO NC VA|TX:AR LA NM OK|UT:AZ CO ID NV NM WY|VT:MA NH NY|VA:KY MD NC TN WV DC|WA:ID OR|WV:KY MD OH PA VA|WI:IL IA MI MN|WY:CO ID MT NE SD UT".split("|"))}
GUIDE_LINKS = [("/guides/how-to-buy-at-a-gsa-auction.html", "Guide: how a GSA auction works"),
               ("/guides/milwaukee-12-inch-spline-core-bit-adapter.html", "Guide: 'a couple more inches' (Milwaukee core bit adapter)"),
               ("/guides/what-as-is-means-at-auction.html", "Guide: what as-is means"),
               ("/guides/move-a-boat-you-won-at-auction.html", "Guide: moving a boat you won"),
               ("/guides/outboard-motor-buying-checklist.html", "Guide: outboard motor checklist"),
("/guides/how-to-buy-government-surplus-vehicle.html", "Guide: buying government surplus vehicles"),
               ("/guides/how-to-buy-a-boat-at-auction.html", "Guide: buying a boat at auction"),
               ("/guides/inspect-a-government-surplus-truck.html", "Guide: inspecting a surplus truck"),
               ("/guides/auction-fees-and-hidden-costs.html", "Guide: auction fees and hidden costs")]
CAT_WORDS = {"vehicle": "cars and trucks", "boat": "boats", "outboard": "outboard motors", "trailer": "trailers", "motorcycle": "motorcycles and ATVs",
             "rv": "RVs and motorhomes", "aircraft": "aircraft", "equipment": "heavy equipment"}


def state_info(code, name, rows, states, st_types=()):
    """Text that is different for every state because it is built from that state's current listings."""
    n = len(rows)
    if not n:
        return ""
    counts = {}
    for l in rows:
        counts[l.get("category") or "vehicle"] = counts.get(l.get("category") or "vehicle", 0) + 1
    parts = ["%d %s" % (v, CAT_WORDS.get(k, k)) for k, v in sorted(counts.items(), key=lambda kv: -kv[1])][:5]
    prices = sorted(l["price"] for l in rows if isinstance(l.get("price"), (int, float)) and l["price"] > 0)
    gsa = sum(1 for l in rows if l.get("source") == "gsa")
    ebay = sum(1 for l in rows if l.get("source") == "ebay")
    p1 = "Deal1Cars currently lists %d auction%s and sale%s in %s: %s." % (n, "" if n == 1 else "s", "" if n == 1 else "s", name, ", ".join(parts))
    if prices:
        p1 += " Listed prices run from $%s to $%s." % (format(int(prices[0]), ","), format(int(prices[-1]), ","))
    if gsa or ebay:
        p1 += " %d come from GSA Auctions and %d from eBay Motors." % (gsa, ebay)
    nxt = [l for l in rows if l.get("endDate") or l.get("endAt")]
    nxt.sort(key=parse_end)
    if nxt and parse_end(nxt[0]) != datetime.datetime.max:
        p1 += " The next one to close is %s." % (nxt[0].get("title") or "").strip()
    nb = [(s2, STATES[s2]) for s2 in NEIGHBORS.get(code, []) if s2 in states]
    nb_html = ""
    if nb:
        nb_html = '<p>Also browse nearby: %s.</p>' % ", ".join('<a href="/browse/government-surplus-vehicles-%s.html">%s</a>' % (slugify(nm), e(nm)) for _c, nm in nb)
    if st_types:
        nb_html = '<p>Browse %s by type: %s.</p>' % (e(name), ", ".join('<a href="%s">%s</a>' % (u, e(t)) for u, t in st_types)) + nb_html
    return ('<section class="more-info stateinfo"><h2>%s auctions at a glance</h2><p>%s</p>%s'
            '<h2>Buying in %s: common questions</h2>'
            '<p><b>Can I bid from another state?</b> Usually yes. GSA Auctions and eBay Motors are open to bidders nationwide, but you normally arrange and pay for pickup yourself, and each sale has its own terms.</p>'
            '<p><b>Who handles the title and tax?</b> Your state motor vehicle agency does, in the state where you register the vehicle. Sales or use tax is typically due then, and rates and inspection rules differ, so check with them before you bid.</p>'
            '<p><b>How current is this page?</b> It is rebuilt every hour from GSA Auctions and eBay Motors listings. Always confirm details and end times on the original listing. See our guides on <a href="/guides/how-to-buy-government-surplus-vehicle.html">buying surplus vehicles</a> and <a href="/guides/auction-fees-and-hidden-costs.html">auction fees</a>.</p>'
            '</section>') % (e(name), e(p1), nb_html, e(name))


CAT_PLURAL = {"vehicle": "Cars and Trucks", "boat": "Boats", "outboard": "Outboard Motors", "trailer": "Trailers", "motorcycle": "Motorcycles and ATVs",
              "rv": "RVs and Motorhomes", "aircraft": "Aircraft", "equipment": "Heavy Equipment"}
CAT_SLUG = {"vehicle": "cars-and-trucks", "boat": "boats", "outboard": "outboard-motors", "trailer": "trailers", "motorcycle": "motorcycles-and-atvs",
            "rv": "rvs-and-motorhomes", "aircraft": "aircraft", "equipment": "heavy-equipment"}
CAT_GUIDE = {"boat": ("/guides/how-to-buy-a-boat-at-auction.html", "How to buy a boat at auction"),
             "outboard": ("/guides/outboard-motor-buying-checklist.html", "Outboard motor buying checklist"),
             "vehicle": ("/guides/inspect-a-government-surplus-truck.html", "How to inspect a government surplus truck")}
MIN_ST_TYPE = 3
LISTING_DIR = os.environ.get("LISTING_DIR", "listing")


def st_type_path(cat, st):
    return "/browse/%s-at-auction-in-%s.html" % (CAT_SLUG[cat], slugify(STATES[st]))


def listing_slug(l):
    base = slugify("%s %s %s" % (l.get("title") or "", l.get("city") or "", l.get("state") or ""))[:90].strip("-")
    return "%s-%s" % (base, re.sub(r"[^a-z0-9]", "", (l.get("id") or "").lower()))


def state_type_after(cat, st, rows):
    name = STATES[st]
    words = CAT_PLURAL[cat].lower()
    prices = sorted(l["price"] for l in rows if isinstance(l.get("price"), (int, float)) and l["price"] > 0)
    cities = {}
    for l in rows:
        if l.get("city"):
            cities[l["city"]] = cities.get(l["city"], 0) + 1
    top = sorted(cities.items(), key=lambda kv: (-kv[1], kv[0]))[:5]
    p = "This page lists %d %s currently offered in %s." % (len(rows), words, name)
    if top:
        p += " Pickup locations include %s." % ", ".join(c for c, _n in top)
    if prices:
        p += " Current bids and asking prices run from $%s to $%s." % (format(int(prices[0]), ","), format(int(prices[-1]), ","))
    g = CAT_GUIDE.get(cat)
    links = ['<a href="/browse/government-surplus-vehicles-%s.html">All auctions in %s</a>' % (slugify(name), e(name))]
    links.append('<a href="/browse/%s-at-auction.html">%s across the US</a>' % (CAT_SLUG[cat] if cat != "vehicle" else "government-surplus-cars-and-trucks", e(CAT_PLURAL[cat])))
    if g:
        links.append('<a href="%s">%s</a>' % g)
    return ('<section class="more-info stateinfo"><h2>%s at auction in %s</h2><p>%s</p><p>Auction items are usually sold as-is and picked up by the buyer, so check the original listing for photos, '
            'condition notes and pickup rules before you bid. Your state motor vehicle or boating agency handles titles and registration where it applies.</p><p>%s</p></section>'
            % (e(CAT_PLURAL[cat]), e(name), e(p), " &middot; ".join(links)))


def listing_page_html(l, similar, now):
    title = l["title"]
    loc = ", ".join(x for x in (l.get("city"), l.get("state")) if x)
    d = l.get("_d") or {}
    lots = d.get("lots") or ([l["desc"]] if l.get("desc") else [])
    price = l.get("price")
    facts = []
    if price and not low_nobid(l):
        facts.append(("Current bid", "$%s" % format(int(round(price)), ",")))
    else:
        facts.append(("Current bid", "No bids yet"))
    if l.get("bids") is not None:
        facts.append(("Bidders", str(l.get("bids") or 0)))
    if l.get("endDate"):
        facts.append(("Auction ends", l["endDate"]))
    if loc:
        facts.append(("Pickup location", loc))
    if l.get("year"):
        facts.append(("Year", str(l["year"])))
    if l.get("seller"):
        facts.append(("Selling agency", l["seller"]))
    if d.get("sale"):
        facts.append(("GSA sale / lot", "%s / %s" % (d["sale"], d.get("lot") or "")))
    facts.append(("Category", CAT_PLURAL.get(l.get("category") or "vehicle", "Vehicles")))
    img = l.get("image") or ""
    imgh = ('<img src="%s" alt="%s" referrerpolicy="no-referrer" width="640" height="400">' % (e(img), e(title))) if re.match(r"^https?://", img, re.I) else ""
    desc_html = "".join("<p>%s</p>" % e(t) for t in lots)
    sim = "".join('<li><a href="/listing/%s.html">%s</a>%s</li>' % (listing_slug(s), e(s["title"]), (" &ndash; $%s" % format(int(s["price"]), ",")) if s.get("price") else "") for s in similar)
    st = (l.get("state") or "").upper()
    cat = l.get("category") or "vehicle"
    nav = []
    if st in STATES:
        nav.append('<a href="/browse/government-surplus-vehicles-%s.html">All auctions in %s</a>' % (slugify(STATES[st]), e(STATES[st])))
    g = CAT_GUIDE.get(cat)
    if g:
        nav.append('<a href="%s">%s</a>' % g)
    nav.append('<a href="/guides/how-to-buy-government-surplus-vehicle.html">How to buy at a government auction</a>')
    nav.append('<a href="/guides/auction-fees-and-hidden-costs.html">Auction fees and hidden costs</a>')
    body = ('<div class="lst"><div>%s</div><div><table class="facts">%s</table>'
            '<p><a class="view" href="%s" target="_blank" rel="noopener noreferrer">Bid on GSA Auctions &#8599;</a></p></div></div>'
            '<h2>Description</h2>%s%s<h2>Related</h2><p>%s</p>'
            '<small class="note">Details come from the GSA Auctions listing and can change. Bids and end times on this page are as of the latest hourly update; confirm everything on the original listing before you bid. Deal1Cars is not the seller and does not take bids.</small>'
            % (imgh, "".join("<tr><th>%s</th><td>%s</td></tr>" % (e(a), e(b)) for a, b in facts), e(l["url"]), desc_html,
               ('<h2>Similar listings</h2><ul class="simil">%s</ul>' % sim) if sim else "", " &middot; ".join(nav)))
    return body


LISTING_CSS = ".lst{display:grid;grid-template-columns:1fr 1fr;gap:18px}.lst img{width:100%;height:auto;border-radius:10px}@media(max-width:700px){.lst{grid-template-columns:1fr}}.facts{width:100%;border-collapse:collapse}.facts th{text-align:left;color:#9aa;font-weight:600;padding:6px 8px 6px 0;white-space:nowrap}.facts td{padding:6px 0}.simil{padding-left:18px}.simil li{margin:4px 0}"


FLT_CSS = ".nwh{margin:16px 0 8px;font-size:17px}.nwrow{grid-template-columns:repeat(auto-fit,minmax(220px,1fr))!important;margin-bottom:6px}.nwbottom{margin:22px 0 6px}.flt{display:flex;flex-wrap:wrap;gap:10px;align-items:end;margin:14px 0;padding:14px;border:1px solid var(--line);border-radius:14px;background:var(--surface)}.flt label{display:block;font-size:12px;font-weight:600;color:var(--muted);margin-bottom:4px}.flt select{min-width:170px;padding:10px 12px;border-radius:10px;border:1px solid var(--line);background:var(--bg);color:var(--fg);font:inherit}.flt .fc{margin-left:auto;color:var(--muted);font-size:13px}.flt .fe{display:none;width:100%;color:var(--muted)}"
ENDS_JS = "<script>(function(){function f(){var n=document.querySelectorAll('.ends[data-end]'),now=Date.now();[].forEach.call(n,function(x){var s=x.getAttribute('data-end'),pre=s.length<=10,d=new Date(pre?s+'T23:59:59':s);if(isNaN(d)){x.remove();return;}var ms=d-now,t,c='';if(ms<=0){x.textContent='Ended';x.className='ends';return;}var h=ms/36e5;if(!pre&&h<24){var m=Math.max(1,Math.round(ms/6e4)),hh=Math.floor(m/60);t='Ends in '+(hh?hh+'h '+(m%60)+'m':m+'m');c=h<6?' hot':' warm';}else{var a=new Date(now),b=d,da=Math.round((new Date(b.getFullYear(),b.getMonth(),b.getDate())-new Date(a.getFullYear(),a.getMonth(),a.getDate()))/864e5);t=da<=0?'Ends today':da===1?'Ends tomorrow':'Ends in '+da+' days';c=da<=0?' hot':da<=2?' warm':'';}x.textContent=t;x.className='ends'+c;});}f();setInterval(f,60000);})();</script>"
DET_CSS = """
.stateth .card{cursor:pointer}.stateth .card:focus-visible{outline:3px solid var(--st);outline-offset:2px}
dialog.detail{position:fixed;inset:0;width:100%;height:100%;max-width:none;max-height:none;margin:0;padding:0;border:0;background:var(--bg);color:var(--fg);overflow:auto}
dialog.detail::backdrop{background:rgba(0,0,0,.6)}
.dwrap{max-width:980px;margin:0 auto;padding:14px max(16px,env(safe-area-inset-right,0px)) 40px max(16px,env(safe-area-inset-left,0px))}
.dbar{position:sticky;top:0;z-index:2;display:flex;justify-content:space-between;align-items:center;gap:10px;padding:10px 0;background:var(--bg)}
.dbar button{font:inherit;font-weight:600;font-size:14px;color:#fff;background:#c62828;border:1px solid #c62828;border-radius:10px;padding:9px 16px;cursor:pointer}
.dbar button:hover{background:#a81f1f;border-color:#a81f1f}
.dgrid{display:grid;grid-template-columns:minmax(0,1.4fr) minmax(0,1fr);gap:22px;align-items:start}
@media(max-width:760px){.dgrid{grid-template-columns:minmax(0,1fr)}}
.dphoto{position:relative;aspect-ratio:4/3;border-radius:18px;overflow:hidden;background:linear-gradient(135deg,var(--soft),var(--bg));border:1px solid var(--line);box-shadow:0 10px 30px rgba(20,32,43,.18);display:flex;align-items:center;justify-content:center;color:var(--muted);font-size:14px;isolation:isolate}
.dphoto .dbg{position:absolute;inset:-30px;background-size:cover;background-position:center;filter:blur(28px) saturate(1.2) brightness(.85);z-index:-1}
.dphoto img{display:block;width:100%;height:100%;object-fit:contain;filter:drop-shadow(0 6px 18px rgba(0,0,0,.28))}
.dinfo h2{font-family:var(--font-display);font-size:clamp(22px,4vw,30px);line-height:1.15;margin:0 0 8px;overflow-wrap:anywhere}
.dinfo .price{font-size:28px;margin-bottom:14px}
.dl{display:grid;grid-template-columns:max-content minmax(0,1fr);gap:7px 16px;margin:0 0 16px;font-size:14.5px}.dl dt{color:var(--muted)}.dl dd{margin:0;overflow-wrap:anywhere}
.ddesc{margin:0 0 16px;font-size:14.5px;line-height:1.6;overflow-wrap:anywhere}
.dgo{display:block;text-align:center;padding:13px;border-radius:10px;background:var(--accent);color:var(--accent-fg);font-weight:600;text-decoration:none}.dgo:hover{filter:brightness(1.1)}
.dnote{color:var(--muted);font-size:12.5px;margin:10px 0 0}
.dbar .dbadge{font-size:11px;font-weight:600;letter-spacing:.04em;text-transform:uppercase;padding:3px 9px;border-radius:99px;background:var(--soft);color:var(--fg)}
"""
DET_HTML = '<dialog class="detail" id="detail" aria-labelledby="dtitle"><div class="dwrap"><div class="dbar"><span class="dbadge" id="dbadge"></span><button type="button" id="dclose">&times; Close</button></div><div class="dgrid"><div class="dphoto" id="dphoto"></div><div class="dinfo" id="dinfo"></div></div></div></dialog>'
DET_JS = r"""<script>(function(){if(!document.querySelector('.stateth'))return;var $=function(i){return document.getElementById(i)},dlg=$('detail'),open=false,SRC={gsa:'GSA Auctions',ebay:'eBay Motors',dealer:'For sale'},CN={vehicle:'Cars & trucks',boat:'Boats',outboard:'Outboard motors',trailer:'Trailers',motorcycle:'Motorcycles & ATVs',rv:'RVs',aircraft:'Aircraft',equipment:'Equipment & mowers',other:'Other'};
function el(t,c,x){var e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e}
function safe(u){return typeof u==='string'&&/^https?:\/\//i.test(u)?u:''}
function hi(u,s){return /^https:\/\/i\.ebayimg\.com\//i.test(u)?u.replace(/\/s-l\d+\.(jpg|jpeg|png|webp)/i,'/s-l'+s+'.$1'):u}
function money(n){return '$'+Math.round(n).toLocaleString('en-US')}
function endT(l){var s=l.endAt||l.endDate;if(!s)return 'End date not listed';var d=new Date(l.endAt?s:s+'T23:59:59');return isNaN(d)?'End date not listed':'Ends '+d.toLocaleDateString('en-US',{month:'short',day:'numeric'})}
function row(dl,k,v){if(v==null||v==='')return;dl.appendChild(el('dt',null,k));dl.appendChild(el('dd',null,String(v)))}
function show(l){var fs=l.source==='dealer'||l.source==='seller'||!!l.fixed,u=safe(l.url),img=safe(l.image),ph=$('dphoto');ph.textContent='';
if(img){var bg=el('div','dbg');bg.setAttribute('aria-hidden','true');bg.style.backgroundImage='url("'+img.replace(/["\\\s]/g,encodeURIComponent)+'")';var im=document.createElement('img');im.alt=l.title||'';im.referrerPolicy='no-referrer';im.src=hi(img,1600);im.onerror=function(){if(im.src!==img&&!im._f){im._f=1;im.src=img;return}ph.textContent='No photo available'};ph.appendChild(bg);ph.appendChild(im)}else ph.textContent='No photo available';
$('dbadge').textContent=l.fixed?'eBay \u00b7 For sale':(SRC[l.source]||l.label||l.source||'');
var info=$('dinfo');info.textContent='';var h=el('h2',null,l.title||'');h.id='dtitle';info.appendChild(h);
var p=el('div','price'),low=!fs&&typeof l.price==='number'&&l.price>0&&l.price<=10&&l.bids===0;
if(l.price!=null&&!low){p.appendChild(document.createTextNode(money(l.price)+' '));p.appendChild(el('small',null,fs?(l.fixed?'Buy It Now':'asking price'):l.bids?'current bid \u00b7 '+l.bids+' bid'+(l.bids===1?'':'s'):'current bid'))}else p.appendChild(el('small',null,fs?'See listing for price':'No bids yet'));
info.appendChild(p);var dl=el('dl','dl');
row(dl,'Type',CN[l.category||'vehicle']||'Vehicle');row(dl,'Year',l.year);row(dl,'Miles',l.miles?Number(l.miles).toLocaleString('en-US'):'');row(dl,'Location',[l.city,l.state].filter(Boolean).join(', '));
row(dl,fs?'Sale type':'Auction ends',fs?(l.fixed?'Buy It Now, no end date':'For sale'):endT(l));if(!fs&&l.bids!=null)row(dl,'Bids',l.bids||0);row(dl,'Seller',l.seller);row(dl,'Source',SRC[l.source]||l.label||l.source);
info.appendChild(dl);if(l.desc)info.appendChild(el('p','ddesc',l.desc));
if(u){var a=el('a','dgo',(l.source==='dealer'?'View dealer listing':'View on '+(SRC[l.source]||l.label||'source site'))+' \u2197');a.href=u;a.target='_blank';a.rel='noopener noreferrer'+(l.source==='ebay'?' sponsored':'');info.appendChild(a)}
info.appendChild(el('p','dnote','Details come from the original listing and can be out of date. Check the listing before you bid or buy. Some links are affiliate links.'));
var rp=el('a','dnote','Report this listing');rp.style.display='inline-block';rp.style.textDecoration='underline';rp.href='mailto:Deal1cars.com@protonmail.com?subject='+encodeURIComponent('Report listing: '+(l.title||'')+(l.id?' ('+l.id+')':''))+'&body='+encodeURIComponent('What is wrong with this listing?\n');info.appendChild(rp);
dlg.scrollTop=0;if(!dlg.open){dlg.showModal();history.pushState({dlg:1},'');open=true}}
function closeIt(){if(open)history.back();else if(dlg.open)dlg.close()}
dlg.addEventListener('close',function(){if(open){open=false;history.back()}});window.addEventListener('popstate',function(){if(open){open=false;if(dlg.open)dlg.close()}});$('dclose').onclick=closeIt;
function go(c){var l;try{l=JSON.parse(c.getAttribute('data-l')||'')}catch(e){return}if(l)show(l)}
[].forEach.call(document.querySelectorAll('.stateth .card[data-l]'),function(c){c.tabIndex=0;c.setAttribute('role','button');c.setAttribute('aria-label','Open details: '+(c.querySelector('h2')||{}).textContent);c.addEventListener('click',function(ev){if(ev.target.closest('a'))return;go(c)});c.addEventListener('keydown',function(ev){if((ev.key==='Enter'||ev.key===' ')&&ev.target===c){ev.preventDefault();go(c)}})})})();</script>"""
FLT_JS = "<script>(function(){var s=document.getElementById('fst'),p=document.getElementById('fpr'),c=document.getElementById('fcount'),e=document.getElementById('fempty'),cs=[].slice.call(document.querySelectorAll('.grid:not(.nwrow) .card'));function go(){var st=s.value,mx=+p.value||0,n=0;cs.forEach(function(x){var ok=(!st||x.getAttribute('data-st')===st)&&(!mx||(+x.getAttribute('data-p')>0&&+x.getAttribute('data-p')<=mx));x.style.display=ok?'':'none';if(ok)n++;});c.textContent=n+' of '+cs.length+' shown';e.style.display=n?'none':'block';}s.onchange=p.onchange=go;go();})();</script>"


def filter_bar(rows):
    sts = sorted({(l.get("state") or "").upper() for l in rows if (l.get("state") or "").upper() in STATES}, key=lambda x: STATES[x])
    so = '<option value="">All states</option>' + "".join('<option value="%s">%s</option>' % (s, e(STATES[s])) for s in sts)
    po = '<option value="">Any price</option>' + "".join('<option value="%d">Up to $%s</option>' % (v, format(v, ",")) for v in (1000, 2500, 5000, 10000, 25000, 50000))
    return ('<style>%s</style><div class="flt" role="search" aria-label="Filter new listings"><div><label for="fst">State</label><select id="fst">%s</select></div>'
            '<div><label for="fpr">Max price</label><select id="fpr">%s</select></div><span class="fc" id="fcount"></span>'
            '<p class="fe" id="fempty">No new listings match. Try another state or a higher price.</p></div>' % (FLT_CSS, so, po))


LOW_BID_MAX = 10  # an auction at $1-$10 with zero bidders shows "No bids yet" instead of a token starting price


def low_nobid(l):
    """True for an open auction that has no bidders and a starting price of $1 to LOW_BID_MAX. Real bids always show their real price."""
    p = l.get("price")
    if l.get("source") in ("dealer", "seller") or l.get("fixed"):
        return False
    return isinstance(p, (int, float)) and 0 < p <= LOW_BID_MAX and l.get("bids") == 0


CARD_DETAIL = False  # set by page() for state pages so each card carries what the pop-up detail view needs


def card_data(l):
    d = {k: l.get(k) for k in ("title", "price", "bids", "source", "fixed", "category", "year", "miles", "city", "state", "endAt", "endDate", "image", "url", "label", "seller", "id") if l.get(k) not in (None, "")}
    if l.get("desc"):
        d["desc"] = re.sub(r"\s+", " ", str(l["desc"])).strip()[:700]
    return json.dumps(d, ensure_ascii=False, separators=(",", ":"))


def card(l):
    url = l.get("url") or ""
    if not re.match(r"^https?://", url, re.I):
        return ""
    img = l.get("image") or ""
    big = re.sub(r"/s-l\d+\.(jpg|jpeg|png|webp)", r"/s-l640.\1", img, flags=re.I) if re.match(r"^https://i\.ebayimg\.com/", img, re.I) else img
    thumb = ('<img src="%s" alt="%s" loading="lazy" referrerpolicy="no-referrer" width="400" height="250"%s>'
             % (e(big), e(l.get("title")), (' onerror="this.onerror=null;this.src=\'%s\'"' % e(img)) if big != img else "")
             if re.match(r"^https?://", img, re.I) else "No photo")
    price = l.get("price")
    dealer = l.get("source") == "dealer" or bool(l.get("fixed"))
    p = ("$%s <small>%s</small>" % (format(int(round(price)), ","), "asking price" if dealer else "current bid")) if (price and not low_nobid(l)) else "<small>No bids yet</small>"
    loc = ", ".join(x for x in (l.get("city"), l.get("state")) if x)
    end = l.get("endDate") or ""
    endiso = l.get("endAt") or end
    ends_badge = ('<span class="ends" data-end="%s"></span>' % e(endiso)) if (endiso and not dealer and l.get("source") != "seller") else ""
    rel = "noopener noreferrer sponsored" if l.get("source") == "ebay" else "noopener noreferrer"
    dattr = (' data-l="%s"' % e(card_data(l))) if CARD_DETAIL else ""
    return ('<li class="card" data-st="%s" data-p="%s"%s><div class="thumb">%s%s</div><div class="body"><h2>%s</h2>'
            '<div class="price">%s</div>%s%s<a class="view" href="%s" target="_blank" rel="%s">View %s &#8599;</a></div></li>'
            % ((l.get("state") or "").upper()[:2], int(price) if isinstance(price, (int, float)) and price > 0 else 0, dattr, thumb, ends_badge, e(l.get("title")), p,
               ('<div class="meta">%s</div>' % e(loc)) if loc else "",
               ('<div class="meta">Ends %s</div>' % e(end)) if end and not dealer else ('<div class="meta">For sale</div>' if dealer else ""), e(url), rel,
               "dealer listing" if l.get("source") == "dealer" else e("on " + (l.get("label") or SRC.get(l.get("source"), "source site")))))


STAT_CSS = """
.stats{margin:18px 0 6px}.stats h2{font-family:var(--font-display);font-size:20px;margin:0 0 6px}.stats p{margin:0 0 10px;color:var(--fg)}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin:12px 0}
.tile{background:var(--surface);border:1px solid var(--line);border-radius:12px;padding:12px 14px}.tile b{display:block;font-family:var(--font-display);font-size:24px;line-height:1.1}.tile span{display:block;color:var(--muted);font-size:13px;margin-top:4px}
.stats small.note{display:block;color:var(--muted);font-size:12.5px;margin-top:6px}
"""

# Each state page keeps the same layout but gets its own colors, emoji and nickname.
# (nickname, emoji, color 1, color 2). Colors are darkened automatically when needed so white text stays readable.
STATE_THEME = {
    "AL": ("Heart of Dixie", "\U0001F33E", "#9e1b32", "#3d1a22"), "AK": ("The Last Frontier", "\U0001F3D4\uFE0F", "#0b4f8a", "#e0a800"),
    "AZ": ("The Grand Canyon State", "\U0001F335", "#b4462a", "#1c4f8c"), "AR": ("The Natural State", "\U0001F48E", "#1f5a8c", "#8c1d2c"),
    "CA": ("The Golden State", "\U0001F334", "#9a5b00", "#7a2e1b"), "CO": ("The Centennial State", "\u26F0\uFE0F", "#1f4e8c", "#8a6a00"),
    "CT": ("The Constitution State", "\u2693", "#1c3f7a", "#5a7bb5"), "DE": ("The First State", "\U0001F3DB\uFE0F", "#1f6aa5", "#c9a227"),
    "DC": ("The Nation's Capital", "\U0001F3DB\uFE0F", "#b3202a", "#1c3f7a"), "FL": ("The Sunshine State", "\U0001F31E", "#0a7a7a", "#e07a1f"),
    "GA": ("The Peach State", "\U0001F351", "#c2492a", "#2f6b3a"), "HI": ("The Aloha State", "\U0001F33A", "#0a7a6a", "#c2185b"),
    "ID": ("The Gem State", "\U0001F954", "#1d5c63", "#6b4f1d"), "IL": ("The Prairie State", "\U0001F33D", "#1c4f8c", "#b3562a"),
    "IN": ("The Hoosier State", "\U0001F3C1", "#1c3f7a", "#b88a00"), "IA": ("The Hawkeye State", "\U0001F33E", "#a8741a", "#1c4f8c"),
    "KS": ("The Sunflower State", "\U0001F33B", "#9a6b00", "#1c3f7a"), "KY": ("The Bluegrass State", "\U0001F40E", "#1f4e8c", "#2f6b3a"),
    "LA": ("The Pelican State", "\U0001F3B7", "#5b2a86", "#b88a00"), "ME": ("The Pine Tree State", "\U0001F99E", "#1f5a3a", "#b3302a"),
    "MD": ("The Old Line State", "\U0001F980", "#b3202a", "#b88a00"), "MA": ("The Bay State", "\u26F5", "#1c3f7a", "#8c1d2c"),
    "MI": ("The Great Lakes State", "\U0001F697", "#1c4f8c", "#b88a00"), "MN": ("Land of 10,000 Lakes", "\U0001F6F6", "#1f5a8c", "#2f6b3a"),
    "MS": ("The Magnolia State", "\U0001F33C", "#1c3f7a", "#9e1b32"), "MO": ("The Show-Me State", "\U0001F309", "#9e1b32", "#1c3f7a"),
    "MT": ("Big Sky Country", "\U0001F9AC", "#1f4e8c", "#2f6b3a"), "NE": ("The Cornhusker State", "\U0001F33D", "#9e2a1b", "#8a6a00"),
    "NV": ("The Silver State", "\U0001F3B0", "#1f4e8c", "#5a6670"), "NH": ("The Granite State", "\U0001F342", "#1c3f7a", "#8a4a1b"),
    "NJ": ("The Garden State", "\U0001F33F", "#8a6a00", "#1c3f7a"), "NM": ("Land of Enchantment", "\U0001F336\uFE0F", "#b3302a", "#b88a00"),
    "NY": ("The Empire State", "\U0001F5FD", "#1c3f7a", "#b3562a"), "NC": ("The Tar Heel State", "\u2708\uFE0F", "#1f5a8c", "#8c1d2c"),
    "ND": ("The Peace Garden State", "\U0001F33E", "#1f4e8c", "#8a6a00"), "OH": ("The Buckeye State", "\U0001F330", "#9e1b32", "#1c3f7a"),
    "OK": ("The Sooner State", "\U0001F6E2\uFE0F", "#1c5f8c", "#8a4a1b"), "OR": ("The Beaver State", "\U0001F332", "#1f5a3a", "#1c3f7a"),
    "PA": ("The Keystone State", "\U0001F514", "#1c3f7a", "#b88a00"), "RI": ("The Ocean State", "\u2693", "#1f5a8c", "#8a6a00"),
    "SC": ("The Palmetto State", "\U0001F334", "#1c4f8c", "#2f6b3a"), "SD": ("The Mount Rushmore State", "\U0001F5FF", "#1f5a8c", "#8a4a1b"),
    "TN": ("The Volunteer State", "\U0001F3B8", "#b3302a", "#1c3f7a"), "TX": ("The Lone Star State", "\u2B50", "#1c3f7a", "#b3202a"),
    "UT": ("The Beehive State", "\U0001F3DC\uFE0F", "#b3562a", "#1c3f7a"), "VT": ("The Green Mountain State", "\U0001F341", "#1f5a3a", "#b3562a"),
    "VA": ("Old Dominion", "\U0001F3DB\uFE0F", "#1c3f7a", "#8c1d2c"), "WA": ("The Evergreen State", "\U0001F332", "#1f5a4a", "#1c4f8c"),
    "WV": ("The Mountain State", "\u26F0\uFE0F", "#1c4f8c", "#8a6a00"), "WI": ("America's Dairyland", "\U0001F9C0", "#9a6b00", "#8c1d2c"),
    "WY": ("The Cowboy State", "\U0001F920", "#1c3f7a", "#8c1d2c"), "PR": ("La Isla del Encanto", "\U0001F334", "#1f5a8c", "#b3202a"),
    "GU": ("Where America's Day Begins", "\U0001F33A", "#1c3f7a", "#b3302a"),
}


def _lum(h):
    r, g, b = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def readable(h):
    """Darken a color until white text on it has contrast of at least 4.5:1."""
    while 1.05 / (_lum(h) + 0.05) < 4.5:
        h = "#%02x%02x%02x" % tuple(int(int(h[i:i + 2], 16) * 0.9) for i in (1, 3, 5))
    return h


STATE_CSS = """
.shero{position:relative;overflow:hidden;margin:4px 0 6px;padding:24px 26px 20px;border-radius:20px;color:#fff;background:linear-gradient(135deg,var(--st),var(--st2));box-shadow:var(--shadow)}
.shero:before{content:"";position:absolute;inset:0;background-image:radial-gradient(rgba(255,255,255,.22) 2px,transparent 2.5px);background-size:22px 22px;opacity:.5;pointer-events:none}
.shero>*{position:relative}.shero h1{color:#fff;margin:2px 0 10px;max-width:22ch}.shero .lead{color:rgba(255,255,255,.92);margin:0 0 6px;max-width:68ch}
.shero .seyebrow{display:inline-block;font-weight:600;font-size:13px;letter-spacing:.08em;text-transform:uppercase;background:rgba(255,255,255,.2);border-radius:99px;padding:4px 12px}
.shero .semoji{position:absolute;right:20px;top:6px;font-size:96px;line-height:1;opacity:.9;transform:rotate(10deg);pointer-events:none}
.wrap{--accent:var(--st)}
.stateth .card{border-top:4px solid var(--st)}
.stateth .tile{border-top:3px solid var(--st)}
@media(prefers-color-scheme:dark){:root:not([data-theme="light"]) .wrap{--accent:color-mix(in srgb,var(--st) 55%,#fff)}}
:root[data-theme="dark"] .wrap{--accent:color-mix(in srgb,var(--st) 55%,#fff)}
@media(max-width:640px){.shero{padding:20px 18px 16px}.shero .semoji{font-size:64px;right:12px}.shero h1{max-width:14ch}}
"""


OEDRO_URL = "https://www.awin1.com/cread.php?awinmid=28349&awinaffid=3188683"
PARTNER_CSS = """
.partner{display:flex;gap:16px;align-items:center;justify-content:space-between;flex-wrap:wrap;margin:22px 0 8px;padding:16px 20px;border-radius:20px;background:var(--surface);border:1px solid var(--line)}
.partner b{display:block;font-size:17px;margin:2px 0 4px}.partner p{margin:0;color:var(--muted);font-size:14px;max-width:62ch}
.partner .ptag{font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:var(--muted)}
.partner .pbtn{background:var(--accent);color:var(--accent-fg);font-weight:600;padding:10px 18px;border-radius:14px;text-decoration:none;white-space:nowrap}
"""
def partner_card(url=OEDRO_URL):
    return ('<aside class="partner"><div><span class="ptag">Partner offer</span><b>Aftermarket car parts and accessories at Oedro</b>'
            '<p>Headlights, taillights and other upgrades for your next project vehicle. We may earn a commission if you buy through this link, at no extra cost to you.</p></div>'
            '<a class="pbtn" href="%s" target="_blank" rel="sponsored nofollow noopener noreferrer">Shop Oedro &#8599;</a></aside>' % e(url))
AD_CSS = """
.oad{display:flex;align-items:flex-end;position:relative;margin:22px 0 8px;padding:20px 22px;min-height:200px;border-radius:16px;text-decoration:none;color:#fff;overflow:hidden;box-sizing:border-box;background:linear-gradient(90deg,rgba(10,12,16,.92) 0%,rgba(10,12,16,.72) 38%,rgba(10,12,16,0) 70%),url(/oedro-truck.jpg) right 35%/62% auto no-repeat #14181d}
.oad .olab{position:absolute;top:8px;right:12px;font-size:10px;letter-spacing:.08em;text-transform:uppercase;color:rgba(255,255,255,.85);text-shadow:0 1px 2px rgba(0,0,0,.7)}
.oad .otxt{display:flex;flex-direction:column;align-items:flex-start;gap:4px;max-width:46%}
.oad .oh{font-size:26px;font-weight:800;line-height:1.1;text-transform:uppercase;letter-spacing:.01em}
.oad .os{font-size:13.5px;color:rgba(255,255,255,.88)}
.oad .ob{margin-top:8px;background:#e8452c;color:#fff;font-weight:700;font-size:14px;padding:9px 18px;border-radius:8px}
.oad:hover .ob{background:#c93820}
@media(max-width:640px){.oad{min-height:150px;padding:16px 14px;background:linear-gradient(0deg,rgba(10,12,16,.92) 0%,rgba(10,12,16,.55) 55%,rgba(10,12,16,0) 100%),url(/oedro-truck.jpg) center/cover #14181d}.oad .otxt{max-width:100%}.oad .oh{font-size:21px}.oad .os{display:none}.oad .ob{margin-top:6px;padding:8px 14px;font-size:13px}}
"""
AD_HTML = '<a class="oad" href="https://www.awin1.com/cread.php?awinmid=28349&amp;awinaffid=3188683" target="_blank" rel="sponsored nofollow noopener noreferrer" aria-label="Advertisement: Oedro aftermarket auto parts"><span class="olab">Advertisement</span><span class="otxt"><span class="oh">Build your truck your way</span><span class="os">Aftermarket parts and accessories at Oedro</span><span class="ob">Shop Oedro &#8599;</span></span></a>'
def ad_banner(url=OEDRO_URL):
    return AD_HTML
PARTNER_SLUGS = ("government-surplus-trucks", "government-surplus-suvs-and-vans", "government-surplus-cars-and-trucks")

TYPE_THEME = {
    "government-surplus-trucks": ("Work trucks", "\U0001F6FB", "#c2410c", "#7c2d12"),
    "government-surplus-suvs-and-vans": ("Fleet SUVs and vans", "\U0001F690", "#0f766e", "#164e63"),
    "government-surplus-cars-and-trucks": ("Every ride in one list", "\U0001F697", "#1d4ed8", "#4c1d95"),
    "boats-at-auction": ("Out on the water", "\u26F5", "#0369a1", "#0e7490"),
    "outboard-motors-at-auction": ("Power for the stern", "\U0001F30A", "#0e7490", "#1e3a8a"),
    "trailers-at-auction": ("Haul it home", "\U0001F69B", "#a16207", "#78350f"),
    "motorcycles-and-atvs-at-auction": ("Two wheels and four", "\U0001F3CD\uFE0F", "#b91c1c", "#831843"),
    "rvs-and-motorhomes-at-auction": ("Home on the road", "\U0001F3D5\uFE0F", "#15803d", "#14532d"),
    "aircraft-at-auction": ("Take to the skies", "\u2708\uFE0F", "#4338ca", "#0c4a6e"),
    "heavy-equipment-at-auction": ("Built to work", "\U0001F69C", "#b45309", "#44403c"),
}
TYPE_CSS = """
.shero{padding:16px 22px 14px;margin:2px 0 10px}.shero h1{font-size:clamp(22px,3.4vw,32px);margin:6px 0 6px;max-width:30ch}
.shero .lead{font-size:15px;margin:0;max-width:60ch}.shero .semoji{font-size:72px;top:4px;right:18px}
.shero:after{content:"";position:absolute;right:-40px;bottom:-60px;width:220px;height:220px;border-radius:50%;background:rgba(255,255,255,.12)}
.wrap>.cta{display:inline-block;margin:0 0 10px;padding:8px 16px;font-size:14px}
.more-info{margin:26px 0 8px;padding-top:6px}.more-info p{color:var(--muted);max-width:70ch}
@media(max-width:640px){.shero{padding:14px 16px 12px}.shero .semoji{font-size:48px;right:10px}.shero h1{max-width:16ch;font-size:22px}.shero .lead{font-size:14px}}
"""

CAT_NAMES = {"vehicle": "cars and trucks", "boat": "boats", "outboard": "outboard motors", "trailer": "trailers", "motorcycle": "motorcycles and ATVs",
             "rv": "RVs", "aircraft": "aircraft", "equipment": "equipment"}


def money(n):
    return "$" + format(int(round(n)), ",")


def median(vals):
    v = sorted(vals)
    n = len(v)
    if not n:
        return None
    return v[n // 2] if n % 2 else (v[n // 2 - 1] + v[n // 2]) / 2


def stats_block(rows, subject, now, place="", show_types=False, show_states=False):
    """Facts computed from the listings on the page, written into the HTML (no estimates, only what is listed)."""
    n = len(rows)
    if n < 3:
        return ""
    fixed = [l for l in rows if l.get("source") == "dealer" or l.get("fixed")]
    auctions = [l for l in rows if l not in fixed]
    ask = [l["price"] for l in fixed if isinstance(l.get("price"), (int, float)) and l["price"] > 0]
    bids = [l["price"] for l in auctions if isinstance(l.get("price"), (int, float)) and l["price"] > 0 and not low_nobid(l)]
    nobid = sum(1 for l in auctions if low_nobid(l) or not (isinstance(l.get("price"), (int, float)) and l["price"] > 0))
    week = now + datetime.timedelta(days=7)
    ending = sum(1 for l in auctions if parse_end(l) != datetime.datetime.max and parse_end(l) <= week)
    gsa = sum(1 for l in rows if l.get("source") == "gsa")
    ebay = sum(1 for l in rows if l.get("source") == "ebay")
    tiles, sent = [], ["Right now there are %s %s%s." % (format(n, ","), subject, place)]
    tiles.append(("%s" % format(n, ","), "listed now"))
    if len(ask) >= 3:
        m = median(ask)
        tiles.append((money(m), "median asking price (%d Buy It Now)" % len(ask)))
        tiles.append(("%s to %s" % (money(min(ask)), money(max(ask))), "asking price range"))
        sent.append("The median asking price of the %d fixed-price listings is %s, with asking prices from %s to %s." % (len(ask), money(m), money(min(ask)), money(max(ask))))
    if len(bids) >= 3:
        m = median(bids)
        tiles.append((money(m), "median current bid (%d auctions)" % len(bids)))
        sent.append("The median current bid across %d auctions with bids is %s." % (len(bids), money(m)))
    if auctions:
        tiles.append((str(ending), "auctions ending in 7 days"))
        sent.append("%d of %d auctions end within the next 7 days%s." % (ending, len(auctions), (" and %d %s no bids yet" % (nobid, "has" if nobid == 1 else "have")) if nobid else ""))
    if gsa and ebay:
        sent.append("%d come from GSA Auctions and %d from eBay Motors." % (gsa, ebay))
    extra = ""
    if show_types:
        cnt = {}
        for l in rows:
            c = l.get("category") or "vehicle"
            cnt[c] = cnt.get(c, 0) + 1
        top = sorted(cnt.items(), key=lambda x: -x[1])[:4]
        if len(top) > 1:
            extra = "<p>By type: %s.</p>" % e(", ".join("%d %s" % (v, CAT_NAMES.get(k, k)) for k, v in top))
    if show_states:
        cs = {}
        for l in rows:
            st = (l.get("state") or "").upper()
            if st in STATES:
                cs[st] = cs.get(st, 0) + 1
        top = sorted(cs.items(), key=lambda x: (-x[1], x[0]))[:3]
        if top:
            extra += "<p>Most listings by state: %s.</p>" % e(", ".join("%s (%d)" % (STATES[k], v) for k, v in top))
    tiles_html = "".join('<div class="tile"><b>%s</b><span>%s</span></div>' % (e(a), e(b)) for a, b in tiles[:6])
    return ('<section class="stats" aria-label="Listing statistics"><h2>%s at a glance</h2><p>%s</p><div class="tiles">%s</div>%s'
            '<small class="note">Calculated from the listings shown on this page at the latest hourly update. Current bids can rise before an auction ends, '
            'and asking prices are set by sellers, so these are not valuations.</small></section>'
            % (e(subject.capitalize()), e(" ".join(sent)), tiles_html, extra))


def page(path, title, desc, h1, intro, rows, total, home_q, updated, extra_links, canonical_path, noindex, stats="", body_html=None, theme=None, compact=False, after="", flt="", noads=False, lead_cards=0):
    global CARD_DETAIL
    CARD_DETAIL = bool(theme)
    extra_links = list(extra_links) + GUIDE_LINKS
    row_html = bottom_stats = ""
    if lead_cards and len(rows) > lead_cards and stats:
        row_html = '<h3 class="nwh">Newest listings</h3><ul class="grid nwrow">%s</ul>' % "".join(card(l) for l in rows[:lead_cards])
        rows = rows[lead_cards:]
        mt = re.search(r"<p>By type: .*?</p>", stats, re.S)
        mn = re.search(r'<small class="note">.*?</small>', stats, re.S)
        for m_ in (mt, mn):
            if m_:
                bottom_stats += m_.group(0)
                stats = stats.replace(m_.group(0), "", 1)
        stats = stats.replace("</p>", "</p>" + row_html, 1)
        bottom_stats = '<section class="stats nwbottom">%s</section>' % bottom_stats
    cards = "".join(card(l) for l in rows[:MAX_CARDS])
    CARD_DETAIL = False
    if cards:
        body = '<ul class="grid">%s</ul>' % cards
    else:
        body = '<div class="empty"><h2>No listings right now</h2><p>New listings are added every day. Try the <a href="/">full search</a>.</p></div>'
    if bottom_stats:
        body += bottom_stats
    more = ('<a class="cta" href="/?%s">Search and filter all %s listings</a>' % (e(home_q), format(total, ","))) if total else ""
    if body_html is not None:
        body, more = body_html, ""
    links = "".join('<li><a href="%s">%s</a></li>' % (e(u), e(t)) for u, t in extra_links)
    upd = ("Updated %s" % updated) if updated else ""
    below = ""
    if compact:
        lead = '<p class="lead">%s</p>' % e(intro[0]) if intro else ""
        below = '<section class="more-info">%s%s</section>' % ("".join("<p>%s</p>" % e(p) for p in intro[1:]), stats)
        stats = ""
        body = body + below
    else:
        lead = "".join('<p class="lead">%s</p>' % e(p) for p in intro)
    head_html = "<h1>%s</h1>%s" % (e(h1), lead)
    extra_css = ""
    if theme:
        nick, emoji, c1, c2 = theme
        c1, c2 = readable(c1), readable(c2)
        head_html = ('<header class="shero"><span class="semoji" aria-hidden="true">%s</span><span class="seyebrow">%s</span><h1>%s</h1>%s</header>'
                     % (emoji, e(nick), e(h1), lead))
        extra_css = STATE_CSS + ":root{--st:%s;--st2:%s}" % (c1, c2) + (TYPE_CSS if compact else "")
    doc = ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
           '%s<title>%s</title><meta name="description" content="%s"><link rel="canonical" href="%s%s">%s'
           '<meta property="og:type" content="website"><meta property="og:title" content="%s"><meta property="og:description" content="%s"><meta property="og:url" content="%s%s">'
           '%s<style>%s</style></head><body><div class="wrap%s">%s'
           '<p class="crumbs"><a href="/">Auctions</a> &rsaquo; %s</p>%s%s%s'
           '<!-- AD SPACE: top banner. Paste your ad code inside this div. --><div class="ad ad-top" aria-label="Advertisement">Ad space</div>'
           '<p class="meta-line">%s listing%s &middot; %s</p><p class="meta-line">Disclosure: some eBay links are affiliate links, so we may earn a commission if you buy, at no extra cost to you.</p>%s'
           '<!-- AD SPACE: bottom banner. Paste your ad code inside this div. --><div class="ad ad-bottom" aria-label="Advertisement">Ad space</div>'
           '<section class="links"><h2>More ways to browse</h2><ul>%s</ul></section>'
           '<footer>Deal1Cars is an independent site and is not affiliated with GSA, GSA Auctions or eBay. Listing details, prices and end times come from those sites and can change, so confirm on the original listing before you bid. <a href="/privacy-policy.html">Privacy Policy</a> &middot; <a href="/terms.html">Terms of Use</a> &middot; <a href="/guides/haulmark-trailers.html">Haulmark Trailer Guide</a> &middot; <a href="/guides/tohatsu-fuel-line-connector-set.html">Tohatsu Fuel Connector Guide</a></footer>'
           '<div class="mobnav"><a href="/">Auctions</a><a href="/browse/tools-and-parts.html">Tools &amp; Parts</a><a href="/auto-loan-calculator.html">Loan Calculator</a><a href="/scientific-calculator.html">Calculator</a></div></div></body></html>') % (
        HEAD_LINKS, e(title), e(desc), SITE, canonical_path, '<meta name="robots" content="noindex">' if noindex else "",
        e(title), e(desc), SITE, canonical_path, "", CSS + STAT_CSS + PARTS_CSS + PFEAT_CSS + (DET_CSS if theme else "") + extra_css + PHONE_CSS, " stateth" if theme else "", BAR, e(h1.split(":")[0]), head_html, more, stats, format(total, ","), "" if total == 1 else "s", e(upd), body, links)
    if after:
        doc = doc.replace("<!-- AD SPACE: bottom banner", after + "<!-- AD SPACE: bottom banner", 1)
    crumb = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Auctions", "item": SITE + "/"},
        {"@type": "ListItem", "position": 2, "name": h1.split(":")[0], "item": SITE + canonical_path}]}
    doc = doc.replace("<style>", '<script type="application/ld+json">%s</script><style>' % json.dumps(crumb, ensure_ascii=False).replace("</", "<\\/"), 1)
    if compact:  # type pages: listings first, no top ad, disclosure moves under the grid
        doc = re.sub(r'<!-- AD SPACE: top banner[^>]*-->\s*<div class="ad ad-top"[^>]*>Ad space</div>', "", doc)
        disc = '<p class="meta-line">Disclosure: some eBay links are affiliate links, so we may earn a commission if you buy, at no extra cost to you.</p>'
        doc = doc.replace(disc, "", 1).replace('<section class="links">', disc + '<section class="links">', 1)
    if body_html is not None:
        doc = doc.replace('<section class="links">', ad_banner() + '<section class="links">', 1).replace("</style>", AD_CSS + "</style>", 1)
    else:
        doc = re.sub(r'<div class="ad ad-(?:top|bottom)"[^>]*>Ad space</div>', (lambda m: "") if noads else (lambda m: ad_banner()), doc).replace("</style>", AD_CSS + "</style>", 1)
        if noads:
            doc = re.sub(r'<!-- AD SPACE:[^>]*-->', "", doc)
    if flt:
        doc = doc.replace('<ul class="grid">', flt + '<ul class="grid">', 1)
        doc = doc.replace('</body>', FLT_JS + '</body>', 1)
    doc = doc.replace('</body>', ENDS_JS + ((DET_HTML + DET_JS) if theme else '') + '</body>', 1)
    if body_html is not None:  # parts page: no ad placeholders, and the banner carries the page's h1
        doc = doc.replace("<h1>%s</h1>" % e(h1), "", 1)
        doc = re.sub(r'<!-- AD SPACE:[^>]*-->\s*<div class="ad [^"]*"[^>]*>Ad space</div>', "", doc)
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(doc)


PARTS_FILE = os.environ.get("PARTS_FILE", os.path.join(OUT_DIR, "parts-data.json"))
PARTS_SECTIONS = [
    ("tools", "Tools", "Hand tools, power tools and workshop equipment on eBay."),
    ("auto-parts", "Auto parts", "Car and truck parts and accessories on eBay Motors."),
    ("boat-parts", "Boat and outboard parts", "Boat and outboard motor parts on eBay Motors."),
    ("gov", "Government auction tools and parts", "Tools, engines, wheels and other parts from GSA Auctions lots."),
]
PARTS_TOTAL = int(os.environ.get("PARTS_TOTAL", "1700"))  # most listings shown on the Tools & Parts page
PARTS_ICON = {"tools": "\U0001F527", "auto-parts": "\U0001F699", "boat-parts": "\u26F5", "gov": "\U0001F3DB\uFE0F"}
PHONE_CSS = """
.postwrap{display:flex;flex-direction:column;align-items:flex-end;gap:3px;margin-left:auto}
.postbtn{display:inline-flex;align-items:center;gap:7px;padding:9px 18px;border-radius:999px;background:linear-gradient(135deg,#ffcf5a,#ff9a3c);color:#201303;font-weight:800;font-size:15px;text-decoration:none;box-shadow:0 0 0 3px rgba(255,170,60,.22),0 6px 16px rgba(255,150,40,.28);white-space:nowrap}
.postbtn span{font-size:30px;font-weight:800;line-height:.8;margin:-2px 2px 0 -2px;color:#201303}
.loginlnk{font-size:12.5px;color:var(--muted);text-decoration:none;padding:0 6px}.loginlnk:hover{color:var(--fg);text-decoration:underline}
@media(max-width:640px){.postbtn{padding:8px 14px;font-size:14px}}

:root,:root[data-theme="light"],:root[data-theme="dark"]{color-scheme:dark;--bg:#0f151b;--surface:#18212a;--fg:#eef3f6;--muted:#93a4b3;--line:rgba(255,255,255,.08);--accent:#43d3be;--accent-fg:#06211d;--soft:#1d2a33;--hi:#ffb35c;--gsa:#8db8f0;--gsa-bg:#162a45;--ebay:#eba4d2;--ebay-bg:#3a1830;--shadow:none;--shadow-up:0 10px 30px rgba(0,0,0,.35)}
html,body{background:var(--bg);color:var(--fg)}
.sitebar{border-radius:18px}.sitebar .brand img{border-radius:12px}
.card{border:0;border-radius:22px;box-shadow:none}.thumb{aspect-ratio:4/3}.body{padding:14px 16px 16px}
.view{background:rgba(67,211,190,.14);color:var(--accent);border-radius:14px}
.tile{border-radius:16px}.empty{border-radius:22px}
.links a{background:var(--surface);border-color:var(--line)}
.badge.dealer{color:#f0c46a;background:#3a2a0a}
.wrap.stateth{--accent:color-mix(in srgb,var(--st) 55%,#fff)}
.phero{border-radius:22px}.pbar{border-radius:20px}
.pchips .deal{color:#7be0a0;border-color:#7be0a0;background:rgba(123,224,160,.1)}.pchips .deal[aria-pressed="true"]{background:#7be0a0;color:#06211d}
.pbar input,.pbar select{background:#0f151b;color:var(--fg);border:1px solid var(--line);border-radius:14px}
@media(max-width:640px){
.wrap{padding:10px 14px 40px}
.sitebar{background:transparent;border:0;box-shadow:none;padding:4px 2px;justify-content:flex-start}
.sitebar .brand{font-size:21px;gap:10px;margin:0}.sitebar .brand img{width:38px;height:38px;border-radius:11px}
.ad{display:none}
}
"""

PFEAT_CSS = """.pfeat{display:none}@media(max-width:640px){.pfeat{display:grid;margin:0 0 14px}}"""
PARTS_CSS = """
.phero{position:relative;overflow:hidden;margin:6px 0 4px;padding:22px 24px;border-radius:20px;color:#1d1405;background:linear-gradient(135deg,#f6c15b,#f2994a 60%,#e8793a);box-shadow:var(--shadow)}
.phero:before{content:"";position:absolute;inset:0;background-image:radial-gradient(rgba(255,255,255,.35) 2.2px,transparent 2.6px);background-size:22px 22px;opacity:.55;pointer-events:none}
.phero>*{position:relative}.phero h1{font-family:var(--font-display);font-size:clamp(22px,3.6vw,32px);line-height:1.1;margin:0 0 6px}.phero p{margin:0 0 12px;max-width:62ch;font-weight:500}
.phero .pills{display:flex;flex-wrap:wrap;gap:8px}.phero .pills span{background:rgba(255,255,255,.55);border-radius:99px;padding:5px 13px;font-weight:600;font-size:14px}
.phero .big{position:absolute;right:18px;top:8px;font-size:74px;line-height:1;opacity:.9;transform:rotate(12deg);pointer-events:none}
.pbar{display:grid;grid-template-columns:2fr 1fr 1fr 1fr auto;gap:10px;align-items:end;background:var(--surface);border:1px solid var(--line);border-radius:16px;padding:14px;margin:16px 0 8px;box-shadow:var(--shadow)}
.pbar label{display:block;font-size:11.5px;font-weight:600;letter-spacing:.05em;text-transform:uppercase;color:var(--muted);margin-bottom:4px}
.pbar input,.pbar select{width:100%;min-width:0;font:inherit;color:var(--fg);background:var(--bg);border:1px solid var(--line);border-radius:10px;padding:10px 11px}
.pbar button{font:inherit;font-weight:600;font-size:14px;border:1px solid var(--accent);background:transparent;color:var(--accent);border-radius:10px;padding:10px 14px;cursor:pointer}
.pchips{display:flex;flex-wrap:wrap;gap:8px;margin:12px 0 4px}
.pchips button{font:inherit;font-size:14px;font-weight:500;padding:8px 15px;border-radius:99px;border:1px solid var(--line);background:var(--surface);color:var(--fg);cursor:pointer;transition:transform .15s}
.pchips button:hover{transform:translateY(-2px);border-color:var(--accent)}.pchips button[aria-pressed="true"]{background:var(--accent);border-color:var(--accent);color:var(--accent-fg)}
.pchips small{opacity:.7;margin-left:4px}
.pchips button.deal{border-color:#2f9e62;color:#1d7a47;font-weight:600}.pchips button.deal[aria-pressed="true"]{background:#2f9e62;border-color:#2f9e62;color:#fff}
.pcount{color:var(--muted);font-size:13.5px;margin:6px 0 0}.pnone{display:none;text-align:center;background:var(--surface);border:1px dashed var(--line);border-radius:14px;padding:26px;margin-top:14px}
.pmore[hidden]{display:none!important}.pmore{display:block;margin:16px auto 0;font:inherit;font-weight:600;cursor:pointer}.psec{margin:30px 0 8px}.psec[hidden],.card[hidden]{display:none!important}
.psec h2{display:flex;align-items:center;gap:10px;font-family:var(--font-display);font-size:26px;margin:0 0 2px}.psec h2 .ico{font-size:30px;display:inline-block}
.psec h2 .n{font-size:13px;font-weight:600;background:var(--soft);color:var(--accent);padding:3px 10px;border-radius:99px}.psec p{margin:0 0 12px;color:var(--muted);font-size:14px}
.psec .card{transition:transform .15s,box-shadow .15s;border-top:4px solid var(--kc,var(--accent))}.psec .card:hover{transform:translateY(-4px) rotate(-.3deg);box-shadow:var(--shadow-up,0 12px 28px rgba(20,32,43,.18))}
.psec:hover h2 .ico{animation:pwig .6s ease}
@keyframes pwig{0%,100%{transform:rotate(0)}25%{transform:rotate(-14deg)}75%{transform:rotate(14deg)}}
@media(prefers-reduced-motion:reduce){.psec .card,.pchips button{transition:none}.psec:hover h2 .ico{animation:none}}
.k-tools{--kc:#f2a03a}.k-auto-parts{--kc:#d94f4f}.k-boat-parts{--kc:#2aa7a0}.k-gov{--kc:#3a74c9}
.soon{position:absolute;top:10px;right:10px;background:#d94f4f;color:#fff;font-size:11px;font-weight:700;letter-spacing:.04em;text-transform:uppercase;padding:3px 9px;border-radius:99px}
@media(max-width:860px){.pbar{grid-template-columns:1fr 1fr}.pbar .kw{grid-column:1/-1}.phero .big{font-size:52px}}
@media(max-width:480px){.pbar{grid-template-columns:1fr}}
"""
PARTS_JS = """
(function(){
var $=function(i){return document.getElementById(i)},cards=[].slice.call(document.querySelectorAll('.psec .card')),secs=[].slice.call(document.querySelectorAll('.psec')),cat='',PAGE=48;
var q=$('pq'),mx=$('pmax'),ty=$('ptype'),so=$('psort'),cnt=$('pcount'),none=$('pnone');
function num(v){var n=parseFloat(v);return isNaN(n)?null:n}
function d1fz(q, hay, o) {
  var AL = { chevy: "chevrolet", chev: "chevrolet", vw: "volkswagen", merc: "mercury", benz: "mercedes", yami: "yamaha", jetski: "jet ski", fourwheeler: "atv" };
  if (!o._tk) { var h = String(hay).toLowerCase(); o._h = h; o._c = h.replace(/[^a-z0-9]/g, ""); o._tk = h.split(/[^a-z0-9]+/).filter(Boolean); }
  function lev(a, b) {
    var m = a.length, n = b.length, p = [], i, j, c;
    for (j = 0; j <= n; j++) p[j] = j;
    for (i = 1; i <= m; i++) { var prev = p[0]; p[0] = i; for (j = 1; j <= n; j++) { var t = p[j]; c = a.charAt(i - 1) === b.charAt(j - 1) ? 0 : 1; p[j] = Math.min(p[j] + 1, p[j - 1] + 1, prev + c); prev = t; } }
    return p[n];
  }
  function close(w, t) {
    if (t.length < 3 || /^\\d+$/.test(w)) return false;
    var stem = w.slice(0, Math.max(4, w.length - 1));
    if (t.indexOf(stem) === 0) return true;
    if (Math.abs(w.length - t.length) > 2) return false;
    if (w.length < 4 && w.charAt(0) !== t.charAt(0)) return false;
    return lev(w, t) <= (w.length >= 8 ? 2 : 1);
  }
  var words = String(q).toLowerCase().split(/\\s+/).filter(Boolean);
  for (var k = 0; k < words.length; k++) {
    var w = words[k].replace(/[^a-z0-9]/g, "");
    if (!w) continue;
    if (AL[w]) w = AL[w].replace(/\\s+/g, "");
    var alt = w.length > 4 ? w.replace(/(es|s)$/, "") : w;
    if (o._h.indexOf(w) > -1 || o._c.indexOf(w) > -1 || o._c.indexOf(alt) > -1) continue;
    if (w.length < 3) return false;
    var hit = false;
    for (var i = 0; i < o._tk.length && !hit; i++) hit = close(w, o._tk[i]) || (alt !== w && close(alt, o._tk[i]));
    if (!hit) return false;
  }
  return true;
}
function apply(){
 var qq=q.value.trim().toLowerCase(),m=num(mx.value),t=ty.value,shown=0;
 cards.forEach(function(c){var ok=true,d=c.dataset;
  if(cat&&d.kind!==cat)ok=false;
  if(ok&&qq&&!d1fz(qq,d.t,c))ok=false;
  if(ok&&m!==null){var p=num(d.price);if(p===null||p>m)ok=false}
  if(ok&&t&&d.type!==t)ok=false;
  c._ok=ok;if(ok)shown++});
 var vis=0;
 secs.forEach(function(s){var k=0,tot=0,lim=s._lim||PAGE;
  [].slice.call(s.querySelectorAll('.card')).forEach(function(c){if(c._ok){tot++;c.hidden=k>=lim;if(k<lim)k++}else c.hidden=true});
  vis+=k;s.hidden=!tot;var b=s.querySelector('.pmore');
  if(b){b.hidden=tot<=k;b.textContent='Show more ('+(tot-k)+' left)'}});
 cnt.textContent='Showing '+vis+' of '+shown+' matching listings ('+cards.length+' total)';none.style.display=shown?'none':'block'}
function sortAll(){
 var v=so.value;
 secs.forEach(function(s){var ul=s.querySelector('ul'),arr=[].slice.call(ul.children);
  arr.sort(function(a,b){var x=a.dataset,y=b.dataset;
   if(v==='end'){return (num(x.end)===null?9e15:num(x.end))-(num(y.end)===null?9e15:num(y.end))}
   if(v==='pl'){return (num(x.price)===null?9e12:num(x.price))-(num(y.price)===null?9e12:num(y.price))}
   if(v==='ph'){return (num(y.price)===null?-1:num(y.price))-(num(x.price)===null?-1:num(x.price))}
   return num(x.i)-num(y.i)});
  arr.forEach(function(li){ul.appendChild(li)})})}
[].slice.call(document.querySelectorAll('.pchips button[data-cat]')).forEach(function(b){b.addEventListener('click',function(){
 cat=b.dataset.cat;[].slice.call(document.querySelectorAll('.pchips button[data-cat]')).forEach(function(o){o.setAttribute('aria-pressed',String(o===b))});apply()})});
secs.forEach(function(s){var b=s.querySelector('.pmore');if(b)b.addEventListener('click',function(){s._lim=(s._lim||PAGE)+PAGE*2;apply()})});
var u50=$('pu50');
[q,mx].forEach(function(el){el.addEventListener('input',function(){u50.setAttribute('aria-pressed',String(mx.value==='50'));apply()})});u50.addEventListener('click',function(){var on=mx.value!=='50';mx.value=on?'50':'';u50.setAttribute('aria-pressed',String(on));apply()});ty.addEventListener('change',apply);so.addEventListener('change',function(){sortAll();apply()});
$('preset').addEventListener('click',function(){q.value='';mx.value='';ty.value='';so.value='mix';cat='';secs.forEach(function(s){s._lim=0});u50.setAttribute('aria-pressed','false');[].slice.call(document.querySelectorAll('.pchips button[data-cat]')).forEach(function(o,i){o.setAttribute('aria-pressed',String(i===0))});sortAll();apply()});
apply();
})();
"""


def parts_page(now, updated):
    try:
        with open(PARTS_FILE, encoding="utf-8") as f:
            items = json.load(f).get("items") or []
    except (OSError, ValueError):
        return None
    items = [l for l in items if l.get("title") and not re.search(r"smart[- ]?carts?", l["title"], re.I) and re.match(r"^https?://", l.get("url") or "", re.I) and is_future(l, now)
             and (l.get("image") or l.get("kind") == "gov")]
    by_kind = {}
    for kind, _n, _b in PARTS_SECTIONS:
        rows = [l for l in items if l.get("kind") == kind]
        rows.sort(key=lambda l: (0 if l.get("image") else 1, 1 if l.get("fixed") else 0, parse_end(l)))
        by_kind[kind] = rows
    # take turns between the categories until the total is reached, so one category cannot crowd out the rest
    chosen, idx = {k: [] for k in by_kind}, {k: 0 for k in by_kind}
    while sum(len(v) for v in chosen.values()) < PARTS_TOTAL:
        progressed = False
        for k in by_kind:
            if idx[k] < len(by_kind[k]) and sum(len(v) for v in chosen.values()) < PARTS_TOTAL:
                chosen[k].append(by_kind[k][idx[k]]); idx[k] += 1; progressed = True
        if not progressed:
            break
    total = sum(len(v) for v in chosen.values())
    if not total:
        return None
    soon_cut = now + datetime.timedelta(hours=48)
    sections, chips, n = [], ['<button type="button" data-cat="" aria-pressed="true">All<small>%d</small></button>' % total], 0
    for kind, name, blurb in PARTS_SECTIONS:
        rows = chosen[kind]
        if not rows:
            continue
        cards = []
        for l in rows:
            html_card = card(l)
            if not html_card:
                continue
            end = parse_end(l)
            price = l.get("price")
            attrs = ' data-kind="%s" data-i="%d" data-t="%s" data-price="%s" data-end="%s" data-type="%s"' % (
                kind, n, e((l.get("title") or "").lower()), "" if price is None else ("%g" % price),
                "" if (l.get("fixed") or end == datetime.datetime.max) else int(end.replace(tzinfo=datetime.timezone.utc).timestamp()),
                "buy" if l.get("fixed") else "auction")
            n += 1
            html_card = html_card.replace('<li class="card">', '<li class="card k-%s"%s>' % (kind, attrs), 1)
            if not l.get("fixed") and end != datetime.datetime.max and end <= soon_cut:
                html_card = html_card.replace('</div><div class="body">', '<span class="soon">Ending soon</span></div><div class="body">', 1)
            cards.append(html_card)
        chips.append('<button type="button" data-cat="%s" aria-pressed="false">%s %s<small>%d</small></button>' % (kind, PARTS_ICON[kind], e(name), len(cards)))
        sections.append('<section class="psec" id="%s"><h2><span class="ico" aria-hidden="true">%s</span>%s<span class="n">%d</span></h2><p>%s</p><ul class="grid">%s</ul><button type="button" class="pmore cta" hidden>Show more</button></section>'
                        % (kind, PARTS_ICON[kind], e(name), len(cards), e(blurb), "".join(cards)))
    bar = ('<div class="pbar" role="search" aria-label="Filter tools and parts">'
           '<div class="kw"><label for="pq">Search</label><input id="pq" type="search" placeholder="Wrench, brake pads, propeller..." autocomplete="off"></div>'
           '<div><label for="pmax">Max price</label><input id="pmax" type="number" min="0" step="10" inputmode="numeric" placeholder="No limit"></div>'
           '<div><label for="ptype">Type</label><select id="ptype"><option value="">Auctions and Buy It Now</option><option value="auction">Auctions only</option><option value="buy">Buy It Now only</option></select></div>'
           '<div><label for="psort">Sort by</label><select id="psort"><option value="mix">Mixed</option><option value="end">Ending soonest</option><option value="pl">Price: low to high</option><option value="ph">Price: high to low</option></select></div>'
           '<div><button type="button" id="preset">Reset</button></div></div>'
           '<div class="pchips" role="group" aria-label="Category">%s<button type="button" id="pu50" class="deal" aria-pressed="false">\U0001F4B5 Under $50</button></div><p class="pcount" id="pcount" aria-live="polite"></p>'
           '<div class="pnone" id="pnone"><b>Nothing matches those filters.</b><br>Try a different word or press Reset.</div>' % "".join(chips))
    feat = ""
    pool = [l for l in chosen.get("tools", []) if l.get("image")][:40]
    if pool:
        pick = pool[now.hour * 7 % len(pool)]  # changes with the hourly build
        fc = card(pick)
        if fc:
            feat = '<ul class="grid pfeat" aria-label="Featured tool">%s</ul>' % fc
    body = feat + bar + "".join(sections) + "<script>" + PARTS_JS + "</script>"
    hero = ('<div class="phero"><span class="big" aria-hidden="true">\U0001F527</span><h1>Tools and Parts</h1>'
            '<p>Tools, car parts, boat parts and government surplus finds in one place, refreshed every hour.</p>'
            '</div>')
    intro = []
    path = "/browse/tools-and-parts.html"
    page(os.path.join(OUT_DIR, "tools-and-parts.html"), "Tools and Parts at Auction and For Sale | Deal1Cars",
         "Tools, auto parts, boat and outboard parts, and government surplus tools from eBay and GSA Auctions. Filter and search. Updated hourly.",
         "Tools and Parts", intro, [], total, "", updated, [("/", "Vehicle and boat auctions"), ("/browse/boats-at-auction.html", "Boats at auction")],
         path, False, hero, body)
    return path


HM_PATH = "/guides/haulmark-trailers.html"


def haulmark_article(rows):
    """Long-form Haulmark guide. Real trailer listings are sprinkled in; nothing is invented."""
    it = iter(rows)

    def slot(title, n=3):
        cs = []
        for _ in range(n):
            l = next(it, None)
            if l is None:
                break
            cs.append(l)
        if not cs:
            return ""
        return ('<section class="hmbox"><h3>%s</h3><ul class="grid">%s</ul></section>' % (title, "".join(card(l) for l in cs)))

    none_note = ""
    if not rows:
        none_note = ('<p class="hmnote">No Haulmark trailers are listed right now. New listings arrive every hour, so check back, or '
                     '<a href="/browse/trailers-at-auction.html">browse all trailers</a>.</p>')
    return """
<nav class="toc" aria-label="In this guide"><b>In this guide</b><ol>
<li><a href="#size">What 8.5x34 means</a></li><li><a href="#about">About Haulmark</a></li><li><a href="#lines">Passport, Transport and Edge</a></li>
<li><a href="#edge">The 8.5x34 Edge up close</a></li><li><a href="#uses">Practical uses</a></li><li><a href="#towing">Towing and weight</a></li>
<li><a href="#used">Buying one used</a></li><li><a href="#faq">FAQ</a></li></ol></nav>
%(none)s
<h2 id="size">What &quot;8.5x34&quot; means</h2>
<p>Enclosed trailers are named by their width and length. An 8.5x34 is a full 8.5 feet wide (102 inches on the outside) and 34 feet long. That is a lot of trailer. A typical weekend cargo trailer runs 16 to 20 feet, so a 34-footer is the size people reach for when they need to carry a race car plus tools and spares, two or three vehicles, or a full shop&apos;s worth of equipment.</p>
<p>The extra width matters as much as the length. Standard 8.5-foot wide trailers have roughly 8 feet of room inside the walls, enough for most cars with space to open the doors, and that is why this width has become the standard for car haulers.</p>
%(s1)s
<h2 id="about">About Haulmark</h2>
<p>Haulmark Trailers is a division of American Cargo Group, headquartered in Elkhart, Indiana. The company says it has built enclosed trailers for more than 40 years, with plants in Indiana, Pennsylvania, Texas and Utah. Its trailers are sold through dealers, and there are plenty of used Haulmarks on the market, so they turn up often in auctions and private sales.</p>
<p>The brand&apos;s focus is value-driven enclosed trailers for specialty jobs and general cargo: moving, motorcycles, snowmobiles and ATVs, and show or antique cars. You will also see the sister brand Wells Cargo from the same family of companies.</p>
<h2 id="lines">Passport, Transport and Edge</h2>
<p>Haulmark organizes its enclosed trailers into lines. Knowing which line a trailer belongs to tells you most of what you need to know about how it was built.</p>
<table><thead><tr><th>Line</th><th>Best for</th><th>What stands out</th></tr></thead><tbody>
<tr><td>Passport</td><td>Moving, tools, weekend gear</td><td>Haulmark&apos;s entry-level line, with a V-nose that improves handling and mileage. 8.5-foot wide versions are commonly rated at 7,000 lb GVWR, with 9,990 lb on tandem 5.2K axle models.</td></tr>
<tr><td>Transport</td><td>Car hauling</td><td>The most popular car hauler line, sold in basic and deluxe versions that can be customized.</td></tr>
<tr><td>Edge</td><td>Race teams, classic cars, heavy loads</td><td>The premier &quot;classic&quot; race hauler: 102-inch wide body, usually a spread-axle design with drop skirting, and the heaviest framing in the lineup.</td></tr></tbody></table>
<p>Specifications change by year and model, so treat any number you read here, or in a listing, as a starting point and confirm it on the trailer itself.</p>
<h2 id="edge">The 8.5x34 Edge up close</h2>
<p>The 8.5x34 Edge is the trailer most people mean when they search this size. Dealer listings describe it as a 21,000 lb GVWR enclosed car hauler with about 7 feet 10 inches of interior height. Here is what typically sets it apart:</p>
<ul><li><b>Frame:</b> fully boxed tube main rails, 2x6 or 2x8 inches depending on length, the sturdiest in the line.</li>
<li><b>Walls and roof:</b> most Edge trailers use the Sportsman package, which means white aluminum walls and ceiling over a 3/8 inch PlexCore backing.</li>
<li><b>Running gear:</b> Goodyear radial tires on aluminum wheels, with a spread axle layout that spreads the weight over more of the trailer.</li>
<li><b>Protection:</b> a coating on the A-frame tongue and rear end rail to resist stone chips and rust.</li></ul>
<p>A trailer with this much capacity is a tool for serious loads. Expect a heavy-duty truck, and plan to check the hitch type (bumper pull or gooseneck) and the brake system before you buy.</p>
%(s2)s
<h2 id="uses">Practical uses for Haulmark trailers</h2>
<p>An enclosed trailer is a garage on wheels. These are the jobs people most often buy a Haulmark to do:</p>
<ul><li><b>Racing and car shows.</b> The classic use. Enclosed means weather, theft and road debris stay off your car, and a 34-footer holds the car plus tires, tools and a workbench.</li>
<li><b>Classic and collector cars.</b> Moving a restored vehicle in an enclosed trailer is the standard way to protect paint and chrome over long distances.</li>
<li><b>A mobile workshop.</b> Contractors, electricians and landscapers build out shelving, power and lighting and drive the shop to the job.</li>
<li><b>Moving and storage.</b> A used 16 to 20 foot Passport is a cheap alternative to renting a truck, and many people keep one as secure storage between moves.</li>
<li><b>Motorcycles, snowmobiles and ATVs.</b> Floor D-rings and wall rings make it simple to strap down toys, and the enclosed box keeps salt and snow off them.</li>
<li><b>Events and vending.</b> Craft shows, farmers markets and pop-up shops use enclosed trailers as both transport and storefront.</li>
<li><b>Hauling gear for work and play.</b> Hunting and fishing camps, equipment for a small business, even a trailer used as a rolling tool crib.</li></ul>
<h2 id="towing">Towing and weight</h2>
<p>GVWR is the most the trailer is rated to weigh when fully loaded. The trailer&apos;s own weight is its curb weight, and what is left is the payload. For example, an 8.5-foot wide Passport rated at 7,000 lb GVWR may have a payload between roughly 3,500 and 4,500 lb depending on length, because longer trailers weigh more empty.</p>
<p>Before you buy, compare the loaded trailer weight to your truck&apos;s towing rating, hitch rating and brake controller. If you are close to the limit, stop and run the numbers; most trailer problems start with a mismatch between the trailer and the tow vehicle.</p>
<h2 id="used">Buying a used Haulmark</h2>
<ol><li><b>Check the VIN plate and title.</b> The plate lists the GVWR, axle ratings and build date. Make sure it matches the title.</li>
<li><b>Look at the floor.</b> Press along the plywood or PlexCore floor, especially near the wheel wells and door. Soft spots mean water has been getting in.</li>
<li><b>Inspect the roof and seams.</b> Look for lifted sealant, dents and stains on the ceiling that show leaks.</li>
<li><b>Axles, brakes and bearings.</b> Spin each wheel, check brake operation and look for uneven tire wear that points to a bent axle.</li>
<li><b>Tire age.</b> Trailer tires often age out before they wear out. Check the date code.</li>
<li><b>Ramp door and springs.</b> The rear ramp should lift and lower without a fight, and the latches should seal.</li>
<li><b>Lights and wiring.</b> Test every light and the breakaway system.</li>
<li><b>Hitch.</b> Check the coupler or gooseneck for cracks and wear.</li></ol>
<p>If you are buying at auction, read our <a href="/guides/what-as-is-means-at-auction.html">guide to what &quot;as is&quot; means</a> and the <a href="/guides/auction-fees-and-hidden-costs.html">list of auction fees</a> first.</p>
%(s3)s
<h2 id="faq">Frequently asked questions</h2>
<h3>What size is a Haulmark 8.5x34?</h3><p>It is 8.5 feet (102 inches) wide and 34 feet long, usually an Edge or Transport car hauler.</p>
<h3>What does GVWR mean?</h3><p>Gross vehicle weight rating: the maximum weight of the trailer plus everything in it.</p>
<h3>Which Haulmark line should I pick?</h3><p>The Passport for moving and general cargo, the Transport for everyday car hauling, and the Edge for heavy loads and race use.</p>
<h3>Are older Haulmark trailers still worth buying?</h3><p>Often yes, if the floor, roof and axles are sound. Age matters less than how the trailer was stored and maintained.</p>
<h3>Where does this page get its trailer listings?</h3><p>From the same sources as the rest of Deal1Cars: GSA Auctions, eBay and seller posts. They are matched by the word &quot;Haulmark&quot; in the title, refreshed every hour, and always link to the original listing.</p>
<p class="hmnote">This guide is general information, not professional advice. Specifications and features vary by year and model, so confirm them with the seller or on the trailer&apos;s certification label before you buy.</p>
""" % {"none": none_note, "s1": slot("Haulmark trailers listed right now"), "s2": slot("More Haulmark trailers"), "s3": slot("Still looking? More Haulmark listings")}


HM_CSS = ".toc{background:var(--surface);border:1px solid var(--line);border-radius:14px;padding:14px 18px;margin:12px 0 18px}.toc ol{margin:6px 0 0 18px;columns:2;font-size:14px;line-height:1.8}.hmbox{background:var(--surface);border:1px solid var(--line);border-radius:14px;padding:12px 14px;margin:20px 0}.hmbox h3{margin:0 0 10px;font-size:16px}.hmnote{padding:12px 14px;border-left:4px solid #3dd6c0;background:var(--surface);border-radius:8px;margin:14px 0}.hmart h2{margin:28px 0 10px;font-size:24px}.hmart h3{margin:16px 0 6px;font-size:17px}.hmart p,.hmart li{line-height:1.7}.hmart table{width:100%;border-collapse:collapse;margin:12px 0;font-size:14.5px}.hmart th,.hmart td{padding:9px 10px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}@media(max-width:640px){.toc ol{columns:1}.hmart table{display:block;overflow-x:auto}}"


def build_haulmark(listings, updated, now):
    rows = [l for l in listings if (l.get("category") == "trailer") and re.search(r"haulmark", l.get("title") or "", re.I) and re.match(r"^https?://", l.get("url") or "")]
    rows.sort(key=lambda l: l.get("endAt") or "9999")
    body = '<div class="hmart"><style>%s</style>%s</div>' % (HM_CSS, haulmark_article(rows[:9]))
    page(os.path.join(os.path.dirname(OUT_DIR) or ".", "guides", "haulmark-trailers.html"),
         "Haulmark 8.5x34 Trailers: Models, Uses and Buying Guide | Deal1Cars",
         "An in-depth guide to Haulmark enclosed trailers, including the 8.5x34 Edge car hauler, the Passport and Transport lines, practical uses and a used-buying checklist.",
         "Haulmark 8.5x34 Trailers and What You Can Do With Them",
         ["An in-depth look at the Haulmark Edge 8.5x34 enclosed car hauler, the Passport and Transport lines, and the practical ways people put these trailers to work."],
         [], 0, "", updated, [], HM_PATH, False, "", body, None, False, "", "", False, 0)
    # tidy: this is an article, not a listing page
    fp = os.path.join(os.path.dirname(OUT_DIR) or ".", "guides", "haulmark-trailers.html")
    try:
        with open(fp, encoding="utf-8") as fh:
            doc = fh.read()
        doc = re.sub(r'<p class="meta-line">.*?</p>', "", doc, flags=re.S)
        if "<h1" not in doc:  # page() drops the h1 when body_html is used; this article needs it
            doc = doc.replace('<p class="lead">', "<h1>Haulmark 8.5x34 Trailers and What You Can Do With Them</h1>" + '<p class="lead">', 1)
        with open(fp, "w", encoding="utf-8") as fh:
            fh.write(doc)
    except OSError:
        pass
    return len(rows)



FC_PATH = "/guides/tohatsu-fuel-line-connector-set.html"
FC_FILE = os.environ.get("FUEL_FILE", os.path.join(OUT_DIR, "fuel-connector-data.json"))
FC_TITLE = "Tohatsu Fuel Line Connector Set (5HP to 90HP): Benefits, Drawbacks and Buying Guide"


def fuel_article(rows):
    """Long-form guide to the 2-piece Tohatsu/Nissan fuel line connector set. Real eBay listings are sprinkled in; nothing is invented."""
    it = iter(rows)

    def slot(title, n=3):
        cs = []
        for _ in range(n):
            l = next(it, None)
            if l is None:
                break
            cs.append(l)
        if not cs:
            return ""
        return '<section class="hmbox"><h3>%s</h3><ul class="grid">%s</ul></section>' % (title, "".join(card(l) for l in cs))

    none_note = ""
    if not rows:
        none_note = ('<p class="hmnote">No fuel connector listings are showing right now. They refresh every hour, so check back, or browse '
                     '<a href="/browse/tools-and-parts.html">tools and parts</a> and <a href="/browse/outboard-motors-at-auction.html">outboard motors</a>.</p>')
    return """
<nav class="toc" aria-label="In this guide"><b>In this guide</b><ol>
<li><a href="#what">What the set is</a></li><li><a href="#fit">Which motors it fits</a></li><li><a href="#benefits">Benefits</a></li><li><a href="#drawbacks">Disadvantages</a></li>
<li><a href="#oem">OEM or aftermarket?</a></li><li><a href="#check">How to check fit before you buy</a></li><li><a href="#install">Installing it safely</a></li><li><a href="#faq">FAQ</a></li></ol></nav>
%(none)s
<h2 id="what">What the Fuel Line Connector Set 2PCS is</h2>
<p>If you own a Tohatsu or Nissan outboard, you have probably seen a listing titled something like &quot;Fuel Line Connector Set 2PCS for Tohatsu Outboard Motor 5HP to 90HP NS30A3.&quot; It is a pair of small metal fittings, one female and one male, that make the quick-disconnect joint between your fuel hose and the engine. The female connector goes on the end of the hose that attaches to the motor. The male connector is the matching fitting on the engine side. Together they let you click the fuel line on and off without tools.</p>
<p>The model code in the title, NS30A3, is a 30 horsepower two-stroke from the Nissan and Tohatsu family. Sellers list it first because it is one of the motors the parts fit, along with many others in the 5 to 90 horsepower range.</p>
%(s1)s
<h2 id="fit">Which motors it fits</h2>
<p>Tohatsu&apos;s own parts list shows the female hose-end connector, part number 3B270-2501M, as an 8 mm (5/16 inch) fitting for 5 to 90 horsepower two-stroke models and the 40 to 90 horsepower TLDI models. Aftermarket sets are usually sold under the older Nissan and Tohatsu numbers 3B2-70250-1 for the female end and 3B2-70260-1 for the male end, and sellers list them as fitting models such as the NS30A3, NS25C2 and NSD50B2, and many more sizes in between.</p>
<p>Two cautions. First, some sellers say the same set fits four-stroke motors as well. Tohatsu&apos;s own hose assemblies for four-stroke models carry different part numbers, so do not assume. Second, the larger 115 and 140 horsepower two-strokes use a different male connector, and the biggest TLDI model does not use this hose-end fitting at all. When your motor is near the top or bottom of the range, confirm with your serial number or a parts diagram.</p>
<h2 id="benefits">Benefits of using the set</h2>
<ul>
<li><b>It is cheap insurance.</b> The connectors are small, simple parts, and a pair usually costs far less than the fuel you would waste, or the tow you would pay for, if one fails on the water.</li>
<li><b>It fixes leaks and hard-to-connect fuel lines.</b> The most common reasons to replace them are worn seals, cracked or corroded fittings, and bent latches that no longer lock.</li>
<li><b>It keeps the quick-disconnect convenience.</b> You can unplug the tank for storage, trailering or refueling ashore, and you can swap tanks in seconds.</li>
<li><b>It works across a wide range of motors.</b> The same 5/16 inch size covers many horsepower ratings, so one spare set can serve more than one boat, or a friend&apos;s.</li>
<li><b>It is easy to carry as a spare.</b> It takes up almost no room in a tackle box or glove compartment, and it is exactly the kind of part you only need when you really need it.</li>
<li><b>No special tools for most installs.</b> If your hose is in good shape, it mostly takes hose clamps and a screwdriver. A seller of a similar set describes it as easy to install with no modifications required, though you should always check this for your own setup.</li></ul>
%(s2)s
<h2 id="drawbacks">Disadvantages and risks</h2>
<ul>
<li><b>Quality varies a lot.</b> Many sets are sold unbranded and described only as &quot;metal alloy.&quot; A cheap fitting can have rough machining, weak springs or seals that harden quickly. Fuel is flammable, so this is not the place to gamble.</li>
<li><b>Fitment claims can be loose.</b> Listings often show very long compatibility lists, and some overreach. A set that is right for your two-stroke may be wrong for a four-stroke, or for a 115 horsepower TLDI.</li>
<li><b>Hose size matters.</b> This set is a 5/16 inch (8 mm) design. Other connectors made for the same motors, sold by marine stores, use a 3/8 inch barb. A connector that does not match your hose will leak, or will not seal at all.</li>
<li><b>It will not fix other problems.</b> If your hose is cracked, your primer bulb is soft or your tank fitting is worn, new connectors only move the leak somewhere else. Tohatsu sells a complete hose assembly with primer bulb and fittings for 5 to 90 horsepower two-strokes, and replacing everything at once is often smarter than patching.</li>
<li><b>The seals still wear.</b> The O-rings and springs inside any quick connector age, especially with ethanol-blended fuel and sun exposure, so plan to inspect them every season.</li>
<li><b>Prices vary widely.</b> The same-looking set shows up at very different prices from different sellers, and some listings show a &quot;was&quot; price far above what the part is worth. Compare before you buy.</li></ul>
<h2 id="oem">OEM or aftermarket?</h2>
<table><thead><tr><th></th><th>OEM Tohatsu</th><th>Aftermarket 2-piece set</th></tr></thead><tbody>
<tr><td>Fit</td><td>Made for the motor, with published part numbers</td><td>Usually matches the same dimensions, but claims should be checked</td></tr>
<tr><td>Price</td><td>Often more per piece, since you may buy the female and male separately</td><td>Often cheaper as a pair, but a wide range</td></tr>
<tr><td>Materials</td><td>Known factory specification</td><td>Often unbranded metal alloy, quality depends on the maker</td></tr>
<tr><td>Best for</td><td>Motors you plan to keep and rely on, offshore or remote trips</td><td>Spares, older motors, and budget repairs</td></tr></tbody></table>
<p>A reasonable approach many boaters take: use an OEM connector on the motor you depend on, and keep an aftermarket set as a cheap spare.</p>
<h2 id="check">How to check fit before you buy</h2>
<ol><li><b>Find your motor&apos;s model and year.</b> It is on the serial plate on the transom bracket or the engine cover.</li>
<li><b>Look at the existing connector.</b> Photograph it, and look for a part number stamped on it.</li>
<li><b>Measure the hose.</b> The inside diameter should be 5/16 inch (8 mm) for this set.</li>
<li><b>Match the end.</b> A set is female plus male. You need to know which end you are replacing: the hose end (female) or the engine side (male).</li>
<li><b>Compare part numbers.</b> OEM 3B270-2501M, or the older 3B2-70250-1 and 3B2-70260-1, are the ones to look for.</li>
<li><b>Read the return policy.</b> If the connector does not click in firmly, you want to be able to send it back.</li></ol>
%(s3)s
<h2 id="install">Installing it safely</h2>
<p>This is a fuel system, so slow down. Work outdoors or in a well-ventilated space, with no flames or sparks nearby, and disconnect the tank first.</p>
<ol><li>Cut the old connector off the hose with a clean, square cut. If the hose is stiff, cracked or swollen near the end, cut back to good hose, or replace it.</li>
<li>Push the hose fully onto the barb. Warming the hose end with hot water can help it slide on.</li>
<li>Use a proper fuel-rated clamp, ideally stainless, tightened firmly but not enough to cut the hose.</li>
<li>Connect to the engine, squeeze the primer bulb and check every joint for a seep or drip.</li>
<li>Run the motor and look again, with the engine warm.</li></ol>
<p>If you are not comfortable working on fuel lines, a marine mechanic can do it quickly for a modest fee.</p>
<h2 id="faq">Frequently asked questions</h2>
<h3>Does the set include a male and a female connector?</h3><p>Most 2-piece sets do: one female connector for the hose end and one male connector for the engine. Check each listing, because some sellers sell two of the same kind.</p>
<h3>Will it fit my 25 or 30 horsepower motor?</h3><p>It is commonly listed for the NS25C2 and NS30A3 two-strokes, but confirm with your serial number or the old part.</p>
<h3>Is it safe to use aftermarket fuel connectors?</h3><p>Many people do, but quality varies. Inspect it, test for leaks, and carry a spare.</p>
<h3>How often should I replace them?</h3><p>There is no fixed interval. Inspect the seals and latches every season, and replace them at the first sign of a leak, cracking or a loose fit.</p>
<h3>Where do these listings come from?</h3><p>They come from eBay searches that run every hour and always link to the seller&apos;s original listing. Deal1Cars does not sell parts and has no control over a seller&apos;s description, price or shipping.</p>
<p class="hmnote">This guide is general information, not professional advice. Part numbers and fitment change by model and year, so confirm them with your motor&apos;s manual, a Tohatsu dealer or the seller before you buy. Working with gasoline is dangerous, so follow your motor&apos;s service instructions.</p>
""" % {"none": none_note, "s1": slot("Fuel connector sets listed right now"), "s2": slot("More Tohatsu fuel connectors"), "s3": slot("Still shopping? A few more listings")}


def build_fuel_guide(updated, now):
    try:
        with open(FC_FILE, encoding="utf-8") as fh:
            items = json.load(fh).get("items") or []
    except (OSError, ValueError):
        items = []
    rows = [l for l in items if l.get("title") and re.match(r"^https?://", l.get("url") or "") and l.get("image") and is_future(l, now)]
    rows.sort(key=lambda l: (1 if l.get("fixed") else 0, parse_end(l)))
    rows = rows[:9]
    body = '<div class="hmart"><style>%s</style>%s</div>' % (HM_CSS, fuel_article(rows))
    fp = os.path.join(os.path.dirname(OUT_DIR) or ".", "guides", "tohatsu-fuel-line-connector-set.html")
    h1 = "Tohatsu Fuel Line Connector Set: Benefits, Drawbacks and Buying Guide"
    page(fp, FC_TITLE + " | Deal1Cars",
         "What the 2-piece fuel line connector set for Tohatsu and Nissan 5 to 90 HP outboards is, the benefits and disadvantages of using it, OEM vs aftermarket, how to check fit and install it safely.",
         h1, ["A plain-English look at the 2-piece fuel line connector set sold for Tohatsu and Nissan outboards from 5 to 90 horsepower, including the NS30A3: what it does, where it helps, where it can let you down."],
         [], 0, "", updated, [], FC_PATH, False, "", body, None, False, "", "", False, 0)
    try:
        with open(fp, encoding="utf-8") as fh:
            doc = fh.read()
        doc = re.sub(r'<p class="meta-line">.*?</p>', "", doc, flags=re.S)
        if "<h1" not in doc:
            doc = doc.replace('<p class="lead">', "<h1>%s</h1>" % h1 + '<p class="lead">', 1)
        with open(fp, "w", encoding="utf-8") as fh:
            fh.write(doc)
    except OSError:
        pass
    return len(rows)



# ---- Funny guide: Milwaukee 12" spline thick wall core bit adapter -------------------------------
CB_PATH = "/guides/milwaukee-12-inch-spline-core-bit-adapter.html"
CB_FILE = os.environ.get("CORE_FILE", os.path.join(os.path.dirname(PARTS_FILE) or ".", "core-adapter-data.json"))
CB_TITLE = "My Wife Said I Needed a Couple More Inches: The Milwaukee 12\" Spline Core Bit Adapter"


def core_article(rows):
    """Light-hearted guide to the Milwaukee 48-03-3564 12 inch spline thick wall adapter shank. Facts come from Milwaukee's own product pages; listings are real eBay results."""
    it = iter(rows)

    def slot(title, n=3):
        cs = []
        for _ in range(n):
            l = next(it, None)
            if l is None:
                break
            cs.append(l)
        if not cs:
            return ""
        return '<section class="hmbox"><h3>%s</h3><ul class="grid">%s</ul></section>' % (title, "".join(card(l) for l in cs))

    none_note = ""
    if not rows:
        none_note = ('<p class="hmnote">No adapter listings are showing right now. They refresh every hour, so check back, or browse '
                     '<a href="/browse/tools-and-parts.html">tools and parts</a>.</p>')
    return """
<nav class="toc" aria-label="In this guide"><b>In this guide</b><ol>
<li><a href="#problem">The problem</a></li><li><a href="#what">What it actually is</a></li><li><a href="#why">Why more reach helps</a></li><li><a href="#family">Know the family</a></li>
<li><a href="#fine">The fine print</a></li><li><a href="#safe">Using it without a trip to the ER</a></li><li><a href="#faq">FAQ</a></li></ol></nav>
%(none)s
<h2 id="problem">The problem</h2>
<p>Every tradesman knows the moment. You are standing there with a perfectly good core drill and a perfectly good core bit, and the wall, slab or footing is just a little deeper than your gear. You are a few inches short. Your drill gives you its best look. The wall does not care.</p>
<p>Enter the Milwaukee 12&quot; Spline Thick Wall Core Bit Adapter Shank, item number 48-03-3564. It exists for one reason: so that when somebody says you need a couple more inches, you can calmly reply, &quot;I brought a twelve-inch adapter.&quot;</p>
<p><i>(Yes, that joke was always going to happen. Moving on, like professionals.)</i></p>
%(s1)s
<h2 id="what">What it actually is</h2>
<p>According to Milwaukee&apos;s own product page, it is a <b>12-inch spline adapter shank for thick wall core bits</b>, and it <b>includes the shank only</b>. Read that last part twice. It does not come with a core bit. It is not a drill. It is not a sandwich. It is the long, serious-looking piece of steel that sits between your spline rotary hammer and your thick wall core bit.</p>
<p>Milwaukee lists its job as extending your reach so you can drill in <b>tight and hard-to-reach spaces</b>, and says to use it with Milwaukee thick wall core bits.</p>
<p>Think of it like a longer fishing rod for a drill: it does not make the fish bigger, but it gets your line where the fish are. Salmon anglers will understand. Everyone else, trust us.</p>
<h2 id="why">Why more reach helps</h2>
<ul>
<li><b>Deeper holes.</b> Thick walls, footings and slabs sometimes need a hole longer than a core bit alone can deliver.</li>
<li><b>Awkward spots.</b> A bit on a short shank can leave the drill body bumping into a joist, a pipe or your own knuckles. A longer shank moves the drill farther from the work.</li>
<li><b>Fewer weird body positions.</b> Not having to contort yourself into a pretzel is a safety feature that has no price tag.</li>
<li><b>It reuses what you own.</b> If you already have thick wall core bits, an adapter can be cheaper than buying a whole new setup.</li></ul>
%(s2)s
<h2 id="family">Know the family</h2>
<p>Before you buy, make sure you are buying the right cousin. These are the neighbors in Milwaukee&apos;s lineup, as listed on its site:</p>
<table><thead><tr><th>Item number</th><th>What it is</th></tr></thead><tbody>
<tr><td>48-03-3564</td><td>12&quot; spline adapter shank, thick wall (the star of this article)</td></tr>
<tr><td>48-03-3565</td><td>18&quot; spline adapter shank, thick wall (for when a couple more inches isn&apos;t enough)</td></tr>
<tr><td>48-03-3572</td><td>12&quot; SDS Max adapter shank, thick wall</td></tr>
<tr><td>48-03-3573</td><td>18&quot; SDS Max adapter shank, thick wall</td></tr>
<tr><td>48-03-3540</td><td>12&quot; spline adapter shank, thin wall (for Milwaukee&apos;s thin wall 5&quot; and 6&quot; bits)</td></tr>
<tr><td>48-95-6085</td><td>7-1/2&quot; extension for thick wall core bits</td></tr></tbody></table>
<p>The big lesson: <b>spline and SDS Max are not the same connection</b>, and <b>thick wall and thin wall are not the same bit</b>. Match all three things (connection, wall style, length) or the part will not do its job.</p>
<h2 id="fine">The fine print</h2>
<ul>
<li><b>Check the item number carefully.</b> Sellers sometimes mistype it. The correct number is 48-03-3564, and a listing with an extra digit or a different last number may be a different part.</li>
<li><b>It is the shank only.</b> No bit, no guide plate, no centering pin. Budget for those separately.</li>
<li><b>Your drill must take a spline shank.</b> If your tool is SDS Max, you want the SDS Max version instead.</li>
<li><b>Used or &quot;new other&quot;?</b> On eBay, look at the photos. Check the splines at the drill end and the threads at the bit end for wear, burrs or damage.</li>
<li><b>Genuine or lookalike?</b> Some listings are not Milwaukee brand. That may be fine for you, but make sure the listing says what it is.</li></ul>
%(s3)s
<h2 id="safe">Using it without a trip to the ER</h2>
<p>A longer shank means more leverage working against you if the bit snags. So please be a boring, careful grown-up about it:</p>
<ol><li>Check what is in the wall first. Rebar, pipes and electrical lines are all bad surprises.</li>
<li>Wear eye and hearing protection, gloves and a dust mask or respirator. Core drilling throws dust or slurry.</li>
<li>Use the side handle and a firm stance. If your drill kicks, you want both hands on it, not one hand and a prayer.</li>
<li>Do not lean on a long setup at an angle. Keep it straight and let the bit do the cutting.</li>
<li>Follow your drill&apos;s manual and Milwaukee&apos;s instructions, including any limits on bit size and length. When in doubt, ask a pro.</li></ol>
<h2 id="faq">Frequently asked questions</h2>
<h3>Does it come with a core bit?</h3><p>No. Milwaukee describes it as shank only.</p>
<h3>Will it fit my SDS Max drill?</h3><p>Not this one. It is a spline adapter. Milwaukee makes SDS Max versions with different item numbers.</p>
<h3>Can I use it with a thin wall bit?</h3><p>This item is for thick wall core bits. Milwaukee makes a separate 12&quot; spline adapter for its thin wall 5&quot; and 6&quot; bits.</p>
<h3>Is it OK to use used tools?</h3><p>Often, yes. Look closely at the connection ends, and buy from a seller with a return policy.</p>
<h3>Where do these listings come from?</h3><p>They come from eBay searches that run every hour and always link to the seller&apos;s original listing. Deal1Cars does not sell tools and has no control over a seller&apos;s description, price or shipping.</p>
<p class="hmnote">This is a light-hearted article with general information, not professional advice. Specifications come from Milwaukee&apos;s published product pages and can change, so check the current item and your tool&apos;s manual before you buy or use it. Deal1Cars is not affiliated with Milwaukee Tool. Milwaukee is a trademark of its owner. Core drilling can be dangerous, so use proper safety gear and follow the manufacturer&apos;s instructions.</p>
""" % {"none": none_note, "s1": slot("Adapters listed right now"), "s2": slot("More spline adapters"), "s3": slot("Still shopping? A few more listings")}


def build_core_guide(updated, now):
    try:
        with open(CB_FILE, encoding="utf-8") as fh:
            items = json.load(fh).get("items") or []
    except (OSError, ValueError):
        items = []
    rows = [l for l in items if l.get("title") and re.match(r"^https?://", l.get("url") or "") and l.get("image") and is_future(l, now)]
    rows.sort(key=lambda l: (1 if l.get("fixed") else 0, parse_end(l)))
    rows = rows[:9]
    body = '<div class="hmart"><style>%s</style>%s</div>' % (HM_CSS, core_article(rows))
    fp = os.path.join(os.path.dirname(OUT_DIR) or ".", "guides", "milwaukee-12-inch-spline-core-bit-adapter.html")
    h1 = CB_TITLE
    page(fp, "Milwaukee 12\" Spline Core Bit Adapter 48-03-3564: A Light-Hearted Guide | Deal1Cars",
         "A funny, plain-English guide to the Milwaukee 48-03-3564 12 inch spline thick wall core bit adapter shank: what it is, what it fits, the related models, and how to use it safely.",
         h1, ["Every tradesman hits a wall that is a few inches deeper than their gear. Here is the 12-inch Milwaukee spline adapter that fixes it, with some jokes and real eBay listings along the way."],
         [], 0, "", updated, [], CB_PATH, False, "", body, None, False, "", "", False, 0)
    try:
        with open(fp, encoding="utf-8") as fh:
            doc = fh.read()
        doc = re.sub(r'<p class="meta-line">.*?</p>', "", doc, flags=re.S)
        if "<h1" not in doc:
            doc = doc.replace('<p class="lead">', "<h1>%s</h1>" % h1 + '<p class="lead">', 1)
        with open(fp, "w", encoding="utf-8") as fh:
            fh.write(doc)
    except OSError:
        pass
    return len(rows)


def main():
    try:
        with open(LISTINGS, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        print("No listings.json, nothing to build.")
        return 0
    now = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
    junk = re.compile(r"\b(?:oil cans?|glass bottles?|brochures?|toys?|bottles?|tins?)\b", re.I)
    listings = [l for l in data.get("listings", []) if l.get("title") and not VEHICLE_JUNK_RE.search(l["title"]) and is_future(l, now)
                and not junk.search("%s %s" % (l.get("title") or "", l.get("desc") or ""))]
    listings.sort(key=parse_end)
    updated = ""
    if data.get("updated"):
        try:
            updated = datetime.datetime.fromisoformat(data["updated"].replace("Z", "")).strftime("%b %d, %Y").replace(" 0", " ")
        except ValueError:
            pass
    if not listings:
        print("No listings, leaving existing pages and sitemap unchanged.")
        return 0

    # state pages
    by_state = {}
    for l in listings:
        st = (l.get("state") or "").upper()
        if st in STATES:
            by_state.setdefault(st, []).append(l)
    states = sorted([s for s, v in by_state.items() if len(v) >= MIN_STATE], key=lambda s: -len(by_state[s]))[:60]
    state_links = [("/browse/government-surplus-vehicles-%s.html" % slugify(STATES[s]), "%s (%d)" % (STATES[s], len(by_state[s]))) for s in states]
    state_links.sort(key=lambda x: x[1])
    type_links = [("/browse/%s.html" % t[0], t[1].replace(" at Auction", "").replace(": Government Surplus and eBay Motors", "").replace(": Government Surplus", "")) for t in TYPES]

    written = []
    built_types = 0
    for slug, h1, short, cat, rx, intro, home_q in TYPES:
        rows = [l for l in listings if (not cat or (l.get("category") or "vehicle") == cat)]
        if rx:
            rows = [l for l in rows if rx.search(l.get("title") or "")]
        n = len(rows)
        title = "%s | Deal1Cars" % h1
        desc = "%s %s listed now from GSA Auctions and eBay Motors. Updated hourly." % (format(n, ","), short.capitalize()) if n else \
            "Browse %s from GSA Auctions and eBay Motors on Deal1Cars." % short
        path = "/browse/%s.html" % slug
        page(os.path.join(OUT_DIR, slug + ".html"), title, desc, h1, intro, rows, n, home_q, updated,
             [l for l in type_links if l[0] != path] + [("/", "All auctions")] + state_links[:12], path, n == 0,
             stats_block(rows, short, now, "", show_states=True), None, TYPE_THEME.get(slug), True)
        if n:
            written.append(path)
            built_types += 1

    # state x type pages ("Boats at Auction in Texas")
    st_type_links = {}
    for s in states:
        for cat in CAT_SLUG:
            rws = [l for l in by_state[s] if (l.get("category") or "vehicle") == cat]
            if len(rws) < MIN_ST_TYPE:
                continue
            name = STATES[s]
            h1 = "%s at Auction in %s" % (CAT_PLURAL[cat], name)
            path = st_type_path(cat, s)
            page(os.path.join(OUT_DIR, os.path.basename(path)), "%s | Deal1Cars" % h1,
                 "%d %s at auction in %s from GSA Auctions and eBay Motors, with current bids and end dates. Updated hourly." % (len(rws), CAT_PLURAL[cat].lower(), name),
                 h1, ["%d %s currently listed in %s on GSA Auctions and eBay Motors." % (len(rws), CAT_PLURAL[cat].lower(), name),
                      "Each button opens the original listing with photos, pickup location and bid details."],
                 rws, len(rws), "state=%s&type=%s" % (s, cat), updated,
                 [("/browse/government-surplus-vehicles-%s.html" % slugify(name), "All auctions in %s" % name), ("/", "All auctions")] + type_links,
                 path, False, stats_block(rws, CAT_PLURAL[cat].lower(), now, " in " + name), None, STATE_THEME.get(s), False, state_type_after(cat, s, rws))
            written.append(path)
            st_type_links.setdefault(s, []).append((path, "%s (%d)" % (CAT_PLURAL[cat], len(rws))))

    for s in states:
        name, rows = STATES[s], by_state[s]
        slug = "government-surplus-vehicles-%s" % slugify(name)
        cnt = {}
        for l in rows:
            cnt[l.get("category") or "vehicle"] = cnt.get(l.get("category") or "vehicle", 0) + 1
        topc = [CAT_PLURAL[k] for k, _v in sorted(cnt.items(), key=lambda kv: -kv[1]) if k in CAT_PLURAL][:3]
        h1 = "%s at Auction in %s" % (" and ".join([", ".join(topc[:-1]), topc[-1]] if len(topc) > 2 else topc) or "Vehicles and Boats", name)
        intro = ["%d vehicle, boat and trailer auction%s currently listed in %s on GSA Auctions and eBay Motors." % (len(rows), "" if len(rows) == 1 else "s", name),
                 "Each button opens the original listing, where you can see photos, pickup location and bid details. Check inspection and pickup rules before you bid."]
        path = "/browse/%s.html" % slug
        page(os.path.join(OUT_DIR, slug + ".html"), "%s | Deal1Cars" % h1,
             "%d government surplus and eBay Motors auctions in %s: cars, trucks, boats and more. Updated hourly." % (len(rows), name),
             h1, intro, rows, len(rows), "state=%s" % s, updated, type_links + [("/", "All auctions")], path, False,
             stats_block(rows, "listings", now, " in " + name, show_types=True), None, STATE_THEME.get(s), False, state_info(s, name, rows, set(states), st_type_links.get(s, [])))
        written.append(path)

    # New this week
    cutoff = (now - datetime.timedelta(days=7)).strftime("%Y-%m-%d")
    fresh = [l for l in listings if (l.get("firstSeen") or "") >= cutoff]
    fresh.sort(key=lambda l: l.get("firstSeen") or "", reverse=True)
    nw_path = "/browse/new-this-week.html"
    nw_stats = stats_block(fresh, "new listings", now, " this week", show_types=True)
    page(os.path.join(OUT_DIR, "new-this-week.html"), "New Auction Listings This Week | Deal1Cars",
         "%d auction and for-sale listings added in the last 7 days: vehicles, boats, outboards, trailers and more. Updated hourly." % len(fresh),
         "New Listings This Week", ["Auctions and sales added to Deal1Cars in the last 7 days, newest first. Each button opens the original listing.",
                                    "This page updates every hour, so check back often for fresh deals."],
         fresh, len(fresh), "", updated, type_links + [("/", "All auctions")], nw_path, len(fresh) < 5, nw_stats, None, None, False, "", filter_bar(fresh) if fresh else "", True, 4)
    if len(fresh) >= 5:
        written.append(nw_path)

    hm_n = build_haulmark(listings, updated, now)
    print("Haulmark guide: %d Haulmark trailer listings shown" % min(hm_n, 9))
    fc_n = build_fuel_guide(updated, now)
    print("Fuel connector guide: %d fuel connector listings shown" % fc_n)
    cb_n = build_core_guide(updated, now)
    print("Core adapter guide: %d adapter listings shown" % cb_n)

    # GSA listing pages
    listing_urls = []
    try:
        with open("gsa_details.json", encoding="utf-8") as fh:
            details = json.load(fh)
    except (OSError, ValueError):
        details = {}
    if os.path.isdir(LISTING_DIR):
        for fn in os.listdir(LISTING_DIR):
            if fn.endswith(".html"):
                os.remove(os.path.join(LISTING_DIR, fn))
    gsa_rows = [l for l in listings if l.get("source") == "gsa" and l.get("id") and re.match(r"^https?://", l.get("url") or "")]
    for l in gsa_rows:
        l["_d"] = details.get(l["id"]) or {}
    for l in gsa_rows:
        cat = l.get("category") or "vehicle"
        pool = [s2 for s2 in gsa_rows if s2 is not l and (s2.get("category") or "vehicle") == cat]
        pool.sort(key=lambda s2: (0 if s2.get("state") == l.get("state") else 1, parse_end(s2)))
        similar = pool[:5]
        lots = (l["_d"].get("lots") or [l.get("desc") or ""])
        thin = sum(len(t) for t in lots) < 150
        loc = ", ".join(x for x in (l.get("city"), l.get("state")) if x)
        path = "/listing/%s.html" % listing_slug(l)
        ttl = ("%s%s | Deal1Cars" % (l["title"], (" in " + loc) if loc else ""))[:110]
        dsc = ("%s%s. %s Government auction on GSA Auctions, listed by Deal1Cars." % (l["title"], (", " + loc) if loc else "",
               ("Current bid $%s." % format(int(l["price"]), ",")) if (l.get("price") and not low_nobid(l)) else "No bids yet."))[:300]
        page(os.path.join(LISTING_DIR, os.path.basename(path)), ttl, dsc, l["title"], [], [], 0, "", updated, [("/", "All auctions")], path, thin,
             "", "<h1>%s</h1>%s" % (e(l["title"]), listing_page_html(l, similar, now)), None, False)
        fp = os.path.join(LISTING_DIR, os.path.basename(path))
        with open(fp, encoding="utf-8") as fh:
            htm = fh.read()
        with open(fp, "w", encoding="utf-8") as fh:
            htm = re.sub(r'<p class="meta-line">.*?</p>', "", htm, flags=re.S)
            fh.write(htm.replace("</style>", LISTING_CSS + "</style>", 1))
        if not thin:
            listing_urls.append(path)
    written.extend(listing_urls)
    print("GSA listing pages: %d built, %d indexable." % (len(gsa_rows), len(listing_urls)))

    tp = parts_page(now, updated)
    if tp:
        written.append(tp)

    # sitemap
    today = now.strftime("%Y-%m-%d")
    fixed = ["/", "/auto-loan-calculator.html", "/more-auction-sites.html", "/guides/how-to-buy-government-surplus-vehicle.html", "/guides/auction-fees-and-hidden-costs.html", "/guides/how-to-buy-a-boat-at-auction.html", "/guides/inspect-a-government-surplus-truck.html", "/guides/how-to-buy-at-a-gsa-auction.html", "/guides/what-as-is-means-at-auction.html", "/guides/move-a-boat-you-won-at-auction.html", "/guides/outboard-motor-buying-checklist.html", "/tax-return.html", "/scientific-calculator.html", "/privacy-policy.html", "/terms.html", "/about.html", "/guides/haulmark-trailers.html", "/guides/tohatsu-fuel-line-connector-set.html", "/guides/milwaukee-12-inch-spline-core-bit-adapter.html"]
    urls = [(u, "1.0" if u == "/" else None) for u in fixed] + [(u, None) for u in written]
    xml = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u, pr in urls:
        xml.append("  <url>\n    <loc>%s%s</loc>\n    <lastmod>%s</lastmod>%s\n  </url>" % (SITE, u, today, ("\n    <priority>%s</priority>" % pr) if pr else ""))
    xml.append("</urlset>\n")
    with open(SITEMAP, "w", encoding="utf-8") as f:
        f.write("\n".join(xml))

    # refresh the home page link block
    try:
        with open(INDEX, encoding="utf-8") as f:
            idx = f.read()
        block = "<!--BROWSE-LINKS-->%s<!--/BROWSE-LINKS-->" % "".join(
            '<li><a href="%s">%s</a></li>' % (e(u), e(t)) for u, t in type_links + state_links + GUIDE_LINKS + [("/auto-loan-calculator.html", "Auto loan calculator"), ("/scientific-calculator.html", "Scientific calculator"), ("/more-auction-sites.html", "More auction sites"), ("/about.html", "About Deal1Cars"), ("/browse/new-this-week.html", "New this week")])
        new = re.sub(r"<!--BROWSE-LINKS-->.*?<!--/BROWSE-LINKS-->", lambda m: block, idx, flags=re.S)
        if new != idx:
            with open(INDEX, "w", encoding="utf-8") as f:
                f.write(new)
    except OSError:
        pass
    print("Tools and parts page: %s." % ("built" if tp else "skipped (no data yet)"))
    print("Built %d pages (%d type pages with listings, %d state pages)." % (len(written), built_types, len(states)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
