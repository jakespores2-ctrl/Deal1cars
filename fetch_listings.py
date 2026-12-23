#!/usr/bin/env python3
"""Daily listings update for deal1cars.com.

Reads vehicle auctions from GSA Auctions (federal surplus) and, when keys are set, eBay Motors,
then writes listings.json next to index.html. Uses only the Python standard library.

Secrets (set in the repo under Settings > Secrets and variables > Actions):
  GSA_API_KEY         free key from https://api.data.gov/signup/        (needed for GSA)
  EBAY_CLIENT_ID      eBay developer keyset, production                 (optional)
  EBAY_CLIENT_SECRET  eBay developer keyset, production                 (optional)
  EBAY_CAMPAIGN_ID    eBay Partner Network campaign id for commissions  (optional)
"""
import base64
import datetime
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

OUT = os.environ.get("LISTINGS_FILE", "listings.json")
GSA_URL = "https://api.gsa.gov/assets/gsaauctions/v2/auctions"
MAX_PER_SOURCE = 5000
EBAY_PAGES = int(os.environ.get("EBAY_PAGES", "8"))  # 50 listings per page, per search type

MAKES = ("FORD CHEVROLET CHEVY DODGE JEEP TOYOTA HONDA NISSAN GMC RAM CHRYSLER BUICK CADILLAC LINCOLN HYUNDAI KIA SUBARU "
         "MAZDA VOLKSWAGEN VW BMW MERCEDES VOLVO AUDI LEXUS ACURA INFINITI MITSUBISHI PONTIAC SATURN MERCURY OLDSMOBILE TESLA "
         "INTERNATIONAL FREIGHTLINER KENWORTH PETERBILT MACK ISUZU HINO HARLEY HARLEY-DAVIDSON POLARIS KAWASAKI YAMAHA SUZUKI "
         "LAND ROVER RANGE PORSCHE MINI FIAT GENESIS").split()
BODIES = ("SEDAN SUV PICKUP TRUCK VAN MINIVAN COUPE WAGON CROSSOVER HATCHBACK CONVERTIBLE BUS AUTOMOBILE VEHICLE "
          "MOTORCYCLE AMBULANCE CUTAWAY").split()
BAD = ("PARTS PART TIRE TIRES ENGINE ENGINES BATTERY BATTERIES WHEEL WHEELS SEAT SEATS SCRAP GENERATOR GENERATORS").split()
CATS = [  # checked in this order; first match wins
    ("trailer", "TRAILER TRAILERS SEMITRAILER SEMI-TRAILER"),
    ("boat", "BOAT BOATS VESSEL YACHT SAILBOAT PONTOON KAYAK KAYAKS CANOE CANOES WATERCRAFT SKIFF BARGE TUGBOAT FERRY HOVERCRAFT CATAMARAN DINGHY LAUNCH CUTTER RAFT JETSKI JET-SKI MARINE"),
    ("aircraft", "AIRCRAFT AIRPLANE AIRPLANES HELICOPTER HELICOPTERS CESSNA PIPER BEECHCRAFT MOONEY CIRRUS GYROCOPTER ULTRALIGHT"),
    ("rv", "RV MOTORHOME MOTOR-HOME CAMPER"),
    ("motorcycle", "MOTORCYCLE MOTORCYCLES ATV ATVS UTV UTVS SCOOTER MOPED SNOWMOBILE SNOWMOBILES GATOR SIDE-BY-SIDE CART SNOW-MOBILE SNOWCAT"),
]
EQUIP = "TRACTOR BULLDOZER DOZER EXCAVATOR LOADER BACKHOE FORKLIFT GRADER CRANE SKID ROLLER SWEEPER PAVER MOWER MOWERS ZTR"

def word_re(words):
    return re.compile(r"\b(?:" + "|".join(re.escape(w) for w in words) + r")\b")


MAKE_RE, BODY_RE, BAD_RE = word_re(MAKES), word_re(BODIES), word_re(BAD)

# Listings whose title or description holds any of these phrases are dropped, whatever the source.
# To remove more unrelated items, add the words to this list (capital letters not needed).
JUNK_PHRASES = ["oil can", "oil cans", "glass bottle", "glass bottles", "brochure", "brochures", "toy", "toys", "bottle", "bottles", "tin", "tins", "smart cart", "smart carts", "a-smart cart system"]
JUNK_RE = re.compile(r"\b(?:" + "|".join(re.escape(p) for p in JUNK_PHRASES) + r")\b", re.I)


# Words to keep out of the vehicle, boat and aircraft pages (checked on the title only, so a boat description
# that says "ships on a pallet" is not lost). The Tools & Parts page is not affected.
VEHICLE_JUNK_RE = re.compile(r"(?<!\w)(?:a[- ]system|pallets?|mini[- ]?computers?|service[- ]?carts?|cpap|bipap|ventilators?|oxygen[- ]concentrators?|defibrillators?|infusion[- ]pumps?|hospital[- ]beds?|dental[- ]chairs?)(?!\w)", re.I)


def is_junk(rec):
    return bool(JUNK_RE.search("%s %s" % (rec.get("title") or "", rec.get("desc") or "")))
CAT_RES = [(c, word_re(w.split())) for c, w in CATS]
EQUIP_RE = word_re(EQUIP.split())
YEAR_RE = re.compile(r"\b(19[5-9]\d|20[0-3]\d)\b")


STATE_ABBR = {n.rsplit(" ", 1)[0].lower(): n.rsplit(" ", 1)[1] for n in "Alabama AL|Alaska AK|Arizona AZ|Arkansas AR|California CA|Colorado CO|Connecticut CT|Delaware DE|District of Columbia DC|Washington DC DC|Florida FL|Georgia GA|Hawaii HI|Idaho ID|Illinois IL|Indiana IN|Iowa IA|Kansas KS|Kentucky KY|Louisiana LA|Maine ME|Maryland MD|Massachusetts MA|Michigan MI|Minnesota MN|Mississippi MS|Missouri MO|Montana MT|Nebraska NE|Nevada NV|New Hampshire NH|New Jersey NJ|New Mexico NM|New York NY|North Carolina NC|North Dakota ND|Ohio OH|Oklahoma OK|Oregon OR|Pennsylvania PA|Rhode Island RI|South Carolina SC|South Dakota SD|Tennessee TN|Texas TX|Utah UT|Vermont VT|Virginia VA|Washington WA|West Virginia WV|Wisconsin WI|Wyoming WY|Puerto Rico PR|Guam GU".split("|")}


def norm_state(v):
    """eBay gives 'California' or 'CA' (sometimes in other forms). Return a 2-letter US code, or ''."""
    t = re.sub(r"[^A-Za-z ]", "", str(v or "")).strip()
    if re.fullmatch(r"[A-Za-z]{2}", t):
        return t.upper()
    return STATE_ABBR.get(re.sub(r"\s+", " ", t).lower(), "")


def zip3(v):
    """eBay often masks the ZIP (e.g. '945**'). Keep the first 3 digits, which still means a region."""
    m = re.match(r"^\s*(\d{3})", str(v or ""))
    return m.group(1) if m else ""


def zip5(v):
    m = re.match(r"^\s*(\d{5})(?:-\d{4})?\s*$", str(v or ""))
    return m.group(1) if m else ""


def log(msg):
    print(msg, flush=True)


def http_json(url, headers=None, data=None, method=None, timeout=90):
    req = urllib.request.Request(url, headers=headers or {}, data=data, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        if err.code == 404:
            raise
        try:
            body = err.read().decode("utf-8", "replace")[:300]
        except Exception:
            body = ""
        raise RuntimeError("HTTP %s %s | %s" % (err.code, err.reason, body))


def nice_title(text):
    words = []
    for w in re.split(r"(\s+)", text.strip()):
        if not w.strip():
            words.append(" ")
        elif len(w) <= 3 or any(c.isdigit() for c in w):
            words.append(w.upper())
        else:
            words.append(w.capitalize())
    return re.sub(r"\s+", " ", "".join(words)).strip()


def to_number(v):
    try:
        n = float(v)
        return n if n == n else None
    except (TypeError, ValueError):
        return None


def classify(name, desc=""):
    """Return a category for vehicles, boats, trailers etc., or None to skip the lot."""
    up = (name or "").upper().replace("SNOW MOBILE", "SNOWMOBILE").replace("JET SKI", "JETSKI").replace("SIDE BY SIDE", "SIDE-BY-SIDE").replace("FOUR WHEELER", "ATV")
    if re.search(r"\bOUTBOARDS?\b", up) and not re.search(r"\bPARTS?\b", up):
        return "outboard"  # outboard motors
    if not up or BAD_RE.search(up):
        return None
    for cat, rx in CAT_RES:
        if rx.search(up):
            return cat
    if MAKE_RE.search(up) or BODY_RE.search(up):
        return "vehicle"
    if EQUIP_RE.search(up):
        return "equipment"
    d = (desc or "").upper()
    if re.search(r"\bVIN\b|\bODOMETER\b|\bMILEAGE\b", d) or MAKE_RE.search(d):
        return "vehicle"
    return None


def lower_keys(d):
    return {str(k).lower(): v for k, v in d.items()} if isinstance(d, dict) else {}


GSA_DETAILS = {}  # full lot text for the GSA listing pages (written to gsa_details.json, not listings.json)
GSA_OTHER = []  # GSA lots that are not vehicles (tools, parts and so on); the Tools & Parts page uses them


def transform_gsa(results, today):
    del GSA_OTHER[:]
    out, seen, rejected = [], set(), []
    for r in results or []:
        r = lower_keys(r)
        name = (r.get("itemname") or "").strip()
        lots = r.get("lotinfo") or []
        desc = (lower_keys(lots[0]).get("lotdescript") or "").strip() if lots and isinstance(lots[0], dict) else ""
        cat = classify(name, desc)
        if not cat:
            rejected.append(name)
            GSA_OTHER.append(r)
            continue
        end = (r.get("aucenddt") or "").strip()[:10]
        if end and end < today.isoformat():
            continue
        key = "%s-%s" % (r.get("saleno"), r.get("lotno"))
        if key in seen:
            continue
        seen.add(key)
        city = (r.get("propertycity") or r.get("locationcity") or "").strip()
        state = (r.get("propertystate") or r.get("locationst") or "").strip().upper()
        bid = to_number(r.get("highbidamount"))
        url = (r.get("itemdescurl") or "").strip()
        if not url.lower().startswith("http"):
            url = "https://gsaauctions.gov/"
        image = (r.get("imageurl") or "").strip()
        if image and not image.lower().startswith("http"):
            image = ""
        year = YEAR_RE.search(name)
        lot_texts = []
        for lt in lots[:6]:
            if isinstance(lt, dict):
                t = (lower_keys(lt).get("lotdescript") or "").strip()
                if t:
                    lot_texts.append(t[:1500])
        GSA_DETAILS["gsa-" + key] = {"lots": lot_texts, "sale": str(r.get("saleno") or ""), "lot": str(r.get("lotno") or ""),
                                     "start": (r.get("aucstartdt") or "").strip()[:10]}
        out.append({
            "id": "gsa-" + key,
            "source": "gsa",
            "category": cat,
            "title": nice_title(name),
            "year": int(year.group(1)) if year else None,
            "price": bid if bid and bid > 0 else None,
            "bids": int(to_number(r.get("bidderscount")) or 0),
            "endDate": end or None,
            "endAt": None,
            "zip": zip5(r.get("propertyzip") or r.get("locationzip")),
            "city": nice_title(city) if city else "",
            "state": norm_state(state) or state[:2],
            "image": image,
            "url": url,
            "desc": desc[:160],
            "seller": (r.get("agencyname") or "").strip(),
            "status": (r.get("auctionstatus") or "").strip() or "S",
        })
    log("Skipped %d lots that did not look like vehicles. First 40: %s" % (len(rejected), "; ".join(n[:40] for n in rejected[:40])))
    return out[:MAX_PER_SOURCE]


def ebay_token(client_id, secret):
    auth = base64.b64encode(("%s:%s" % (client_id, secret)).encode()).decode()
    data = urllib.parse.urlencode({"grant_type": "client_credentials",
                                   "scope": "https://api.ebay.com/oauth/api_scope"}).encode()
    resp = http_json("https://api.ebay.com/identity/v1/oauth2/token",
                     {"Authorization": "Basic " + auth, "Content-Type": "application/x-www-form-urlencoded"},
                     data, "POST")
    return resp["access_token"]


PARTS_RE = re.compile(r"\b(FOR PARTS|PARTS ONLY|PARTS?|MANUAL|COVER|PROPELLER|PROP|LOWER UNIT|CARBURETOR|GASKET|FUEL TANK|BRACKET|KIT)\b", re.I)


HINT_CATEGORY = {"rv": "rv", "motorcycle": "motorcycle", "trailer": "trailer", "pwc": "boat", "aircraft": "aircraft"}
WATERCRAFT_RE = re.compile(r"\b(JET ?SKI|JETSKI|WAVERUNNER|WAVE RUNNER|SEA-?DOO|PWC|PERSONAL WATERCRAFT)\b", re.I)


def transform_ebay(resp, fixed=False, hint=None):
    """hint: None = cars and trucks, 'boat' = Boats category, 'outboard' = outboard motor search,
    'rv' / 'motorcycle' / 'trailer' / 'pwc' = the matching eBay Motors category."""
    out = []
    for it in (resp or {}).get("itemSummaries") or []:
        title = (it.get("title") or "").strip()
        if not title:
            continue
        bid = to_number((it.get("currentBidPrice") or {}).get("value")) or to_number((it.get("price") or {}).get("value"))
        loc = it.get("itemLocation") or {}
        if (loc.get("country") or "US").strip().upper() != "US":
            continue  # US listings only
        year = YEAR_RE.search(title)
        category = "vehicle"
        if hint == "boat":
            if PARTS_RE.search(title) and not YEAR_RE.search(title):
                continue  # boat covers, kits, props and other accessories
            category = "outboard" if (re.search(r"\bOUTBOARDS?\b", title, re.I) and not re.search(r"\bBOATS?\b|\bPONTOON\b|\bTRAILER\b", title, re.I)) else "boat"
        elif hint == "outboard":
            if PARTS_RE.search(title) or classify(title) != "outboard" or re.search(r"\b(BOATS?|PONTOON|TRAILER|JON|SKIFF|KAYAK|CANOE)\b", title, re.I):
                continue  # keep motors only, not whole boats that happen to include one
            category = "outboard"
        elif hint in HINT_CATEGORY:
            if PARTS_RE.search(title) and not YEAR_RE.search(title):
                continue  # accessories and parts
            category = HINT_CATEGORY[hint]
            if category == "motorcycle" and WATERCRAFT_RE.search(title):
                category = "boat"  # jet skis sit in the powersports category
        url = it.get("itemAffiliateWebUrl") or it.get("itemWebUrl") or ""
        if not url.lower().startswith("http"):
            continue
        out.append({
            "id": "ebay-" + str(it.get("itemId") or url),
            "source": "ebay",
            "category": category,
            "title": title,
            "year": int(year.group(1)) if year else None,
            "price": bid,
            "bids": int(to_number(it.get("bidCount")) or 0),
            "endDate": None if fixed else (it.get("itemEndDate") or "")[:10] or None,
            "endAt": None if fixed else (it.get("itemEndDate") or None),
            "zip": zip5(loc.get("postalCode")),
            "zip3": zip3(loc.get("postalCode")),
            "city": (loc.get("city") or "").strip(),
            "state": norm_state(loc.get("stateOrProvince")),
            "image": ((it.get("image") or {}).get("imageUrl") or ""),
            "url": url,
            "desc": (it.get("shortDescription") or "")[:160],
            "seller": "",
            "status": "F" if fixed else "A",
        })
        if fixed:
            out[-1]["fixed"] = True
            out[-1]["bids"] = 0
    return out


AUTODEV_URL = "https://api.auto.dev/listings"
AUTODEV_LIMIT = int(os.environ.get("AUTODEV_LIMIT", "20"))          # free plan caps each call at 20 listings
AUTODEV_MAX_CALLS = int(os.environ.get("AUTODEV_MAX_CALLS", "25"))  # calls per refresh
AUTODEV_MIN_HOURS = float(os.environ.get("AUTODEV_MIN_HOURS", "22"))  # refresh at most about once a day (free plan: 1,000 calls/month)


def flat(d, prefix=""):
    out = {}
    if isinstance(d, dict):
        for k, v in d.items():
            key = prefix + str(k)
            if isinstance(v, dict):
                out.update(flat(v, key + "."))
            else:
                out[key] = v
    return out


def pick(f, *names):
    """First non-empty value whose key equals, or ends with '.', one of the names (case-insensitive)."""
    low = {k.lower(): v for k, v in f.items()}
    for n in names:
        n = n.lower()
        for k, v in low.items():
            if (k == n or k.endswith("." + n)) and v not in (None, "", [], {}):
                return v
    return None


def first_url(v):
    if isinstance(v, str):
        return v
    if isinstance(v, list) and v:
        return first_url(v[0])
    if isinstance(v, dict):
        return first_url(v.get("url") or v.get("src") or v.get("href"))
    return ""


def transform_autodev(items):
    out, seen = [], set()
    for it in items or []:
        f = flat(it)
        vin = str(pick(f, "vin") or "").strip()
        year, make, model, trim = pick(f, "year"), pick(f, "make"), pick(f, "model"), pick(f, "trim")
        title = " ".join(str(x) for x in (year, make, model, trim) if x)
        price = to_number(pick(f, "price"))
        url = first_url(pick(f, "vdp", "vdpUrl", "listingUrl", "url"))
        if not title or not price or not url.lower().startswith("http"):
            continue
        key = vin or url
        if key in seen:
            continue
        seen.add(key)
        loc = pick(f, "location")
        lat, lon = to_number(pick(f, "lat", "latitude")), to_number(pick(f, "lon", "lng", "longitude"))
        if lat is None and isinstance(loc, (list, tuple)) and len(loc) == 2:  # GeoJSON order is [lon, lat]
            lon, lat = to_number(loc[0]), to_number(loc[1])
        elif lat is None and isinstance(loc, str) and "," in loc:
            a, b = loc.split(",", 1)
            lat, lon = to_number(a), to_number(b)
        image = first_url(pick(f, "primaryImage", "primaryPhoto", "photoUrl", "image", "photos", "images"))
        yr = to_number(year)
        rec = {
            "id": "dealer-" + key,
            "source": "dealer",
            "category": "vehicle",
            "title": title,
            "year": int(yr) if yr else None,
            "price": price,
            "bids": 0,
            "endDate": None,
            "endAt": None,
            "zip": zip5(pick(f, "zip", "zipcode", "postalCode")),
            "city": str(pick(f, "city") or "").strip(),
            "state": norm_state(pick(f, "state")),
            "image": image if image.lower().startswith("http") else "",
            "url": url,
            "desc": "",
            "seller": str(pick(f, "dealer.name", "dealerName", "dealer") if not isinstance(pick(f, "dealer"), dict) else "").strip()[:60],
            "status": "F",
        }
        miles = to_number(pick(f, "miles", "mileage"))
        if miles:
            rec["miles"] = int(miles)
        if lat is not None and lon is not None and -90 <= lat <= 90 and -180 <= lon <= 180:
            rec["lat"], rec["lon"] = round(lat, 3), round(lon, 3)
        out.append(rec)
    return out


def fetch_autodev(api_key):
    headers = {"Authorization": "Bearer " + api_key, "Content-Type": "application/json", "Accept": "application/json"}
    items, calls = [], 0
    for page in range(1, AUTODEV_MAX_CALLS + 1):
        params = urllib.parse.urlencode({"page": page, "limit": AUTODEV_LIMIT, "sort": "updatedAt.desc"})
        resp = http_json(AUTODEV_URL + "?" + params, headers)
        calls += 1
        data = resp.get("data") if isinstance(resp, dict) else resp
        data = data or []
        if page == 1:
            log("Auto.dev sample fields: %s" % sorted(flat(data[0]).keys())[:60] if data else "Auto.dev returned no listings on page 1.")
        items.extend(data)
        if len(data) < AUTODEV_LIMIT:
            break
    out = transform_autodev(items)
    log("Auto.dev: %d raw listings, %d usable, %d calls." % (len(items), len(out), calls))
    return out, calls


def fetch_gsa(api_key):
    resp = http_json(GSA_URL, {"X-API-KEY": api_key, "Accept": "application/json"})
    results = resp if isinstance(resp, list) else (lower_keys(resp).get("results") or [])
    results = results or []
    log("GSA API returned %d auction lots in total." % len(results))
    if not results:
        log("Raw response (first 300 chars): %s" % json.dumps(resp)[:300])
    for r in results[:5]:
        r = lower_keys(r)
        log("  sample: %r | end %r | status %r" % ((r.get("itemname") or "")[:60], r.get("aucenddt"), r.get("auctionstatus")))
    return transform_gsa(results, datetime.datetime.now(datetime.timezone.utc).date())


EBAY_BOAT_CATEGORY = os.environ.get("EBAY_BOAT_CATEGORY", "26429")  # eBay Motors > Boats
EBAY_BOAT_PAGES = int(os.environ.get("EBAY_BOAT_PAGES", "6"))
OUTBOARD_BRANDS = [b.strip() for b in os.environ.get("EBAY_OUTBOARD_BRANDS", "Yamaha,Mercury,Suzuki,Honda,Evinrude,Johnson,Tohatsu,Mariner").split(",") if b.strip()]
OUTBOARD_BRAND_PAGES = int(os.environ.get("EBAY_OUTBOARD_BRAND_PAGES", "1"))  # pages per brand and buying type
EBAY_TRUCK_PAGES = int(os.environ.get("EBAY_TRUCK_PAGES", "2"))  # extra "truck" searches, pages of 50 for auctions and for Buy It Now
OUTBOARD_TOP_BRANDS = [b.strip() for b in os.environ.get("EBAY_OUTBOARD_TOP_BRANDS", "Yamaha,Mercury,Suzuki,Honda").split(",") if b.strip()]
OUTBOARD_TOP_PAGES = int(os.environ.get("EBAY_OUTBOARD_TOP_PAGES", "2"))  # pages for the biggest outboard brands
EBAY_OTHER_PAGES = int(os.environ.get("EBAY_OTHER_PAGES", "3"))  # outboards, RVs, motorcycles, trailers, jet skis


def _walk_categories(node, trail, out):
    cat = (node or {}).get("category") or {}
    name = cat.get("categoryName") or ""
    path = trail + [name] if name else trail
    if cat.get("categoryId"):
        out.append((name, str(cat["categoryId"]), " > ".join(path)))
    for ch in (node or {}).get("childCategoryTreeNodes") or []:
        _walk_categories(ch, path, out)


def resolve_ebay_categories(headers):
    """Find the eBay Motors category numbers by name, so none has to be guessed. Falls back to known numbers."""
    found = {"rv": "50054", "motorcycle": "6024", "powersports": "66466", "trailer": None, "pwc": None, "aircraft": None}
    wanted = {"rv": ["RVs & Campers"], "motorcycle": ["Motorcycles"], "powersports": ["Powersports"],
              "trailer": ["Trailers"], "pwc": ["Personal Watercraft"], "aircraft": ["Aircraft"]}
    try:
        tree = http_json("https://api.ebay.com/commerce/taxonomy/v1/category_tree/100/get_category_subtree?category_id=6000", headers)
        nodes = []
        _walk_categories((tree or {}).get("categorySubtreeNode") or {}, [], nodes)
        log("eBay category list: read %d Motors categories." % len(nodes))
        for key, names in wanted.items():
            hits = [n for n in nodes if n[0].lower() in [x.lower() for x in names] and "part" not in n[2].lower() and "accessor" not in n[2].lower()]
            if hits:
                found[key] = hits[0][1]
                log("eBay category %s -> %s (%s)" % (key, hits[0][1], hits[0][2]))
            else:
                log("eBay category %s: not found by name%s." % (key, ", using %s" % found[key] if found[key] else ", skipping"))
    except Exception as e:
        log("eBay category lookup failed (using known numbers where there are any): %s" % e)
    for key, env in (("rv", "EBAY_CAT_RV"), ("motorcycle", "EBAY_CAT_MOTORCYCLE"), ("powersports", "EBAY_CAT_POWERSPORTS"),
                     ("trailer", "EBAY_CAT_TRAILER"), ("pwc", "EBAY_CAT_PWC"), ("aircraft", "EBAY_CAT_AIRCRAFT")):
        if os.environ.get(env, "").strip():
            found[key] = os.environ[env].strip()
    return found


def fetch_ebay(client_id, secret, campaign):
    token = ebay_token(client_id, secret)
    headers = {"Authorization": "Bearer " + token, "X-EBAY-C-MARKETPLACE-ID": "EBAY_MOTORS_US", "Accept": "application/json"}
    if campaign:
        headers["X-EBAY-C-ENDUSERCTX"] = "affiliateCampaignId=" + campaign
    items, seen = [], set()
    # (label, search filters, buying option, sort, fixed price?, hint, pages, must succeed?)
    passes = [
        ("auctions", {"category_ids": "6001"}, "AUCTION", "endingSoonest", False, None, EBAY_PAGES, True),
        ("Buy It Now", {"category_ids": "6001"}, "FIXED_PRICE", "newlyListed", True, None, EBAY_PAGES, False),
        ("boat auctions", {"category_ids": EBAY_BOAT_CATEGORY}, "AUCTION", "endingSoonest", False, "boat", EBAY_BOAT_PAGES, False),
        ("boats for sale", {"category_ids": EBAY_BOAT_CATEGORY}, "FIXED_PRICE", "newlyListed", True, "boat", EBAY_BOAT_PAGES, False),
        ("outboard motor auctions", {"q": "outboard motor"}, "AUCTION", "endingSoonest", False, "outboard", 4, False),
        ("outboard motors for sale", {"q": "outboard motor"}, "FIXED_PRICE", "newlyListed", True, "outboard", 4, False),
    ]
    # Brand searches pull in outboards the general search misses (the API returns at most 50 per page for each search).
    for brand in OUTBOARD_BRANDS:
        bp = OUTBOARD_TOP_PAGES if brand in OUTBOARD_TOP_BRANDS else OUTBOARD_BRAND_PAGES
        passes.append(("%s outboard auctions" % brand, {"q": brand + " outboard motor"}, "AUCTION", "endingSoonest", False, "outboard", bp, False))
        passes.append(("%s outboards for sale" % brand, {"q": brand + " outboard motor"}, "FIXED_PRICE", "newlyListed", True, "outboard", bp, False))
    # More trucks: the general Cars & Trucks search is mixed, so add a search that asks for trucks.
    if EBAY_TRUCK_PAGES > 0:
        passes.append(("truck auctions", {"category_ids": "6001", "q": "truck"}, "AUCTION", "endingSoonest", False, None, EBAY_TRUCK_PAGES, False))
        passes.append(("trucks for sale", {"category_ids": "6001", "q": "truck"}, "FIXED_PRICE", "newlyListed", True, None, EBAY_TRUCK_PAGES, False))
    cats = resolve_ebay_categories({"Authorization": "Bearer " + token, "Accept": "application/json"})
    for key, label, hint in (("rv", "RV", "rv"), ("motorcycle", "motorcycle", "motorcycle"), ("pwc", "personal watercraft", "pwc"),
                             ("powersports", "powersports", "motorcycle"), ("trailer", "trailer", "trailer"), ("aircraft", "aircraft", "aircraft")):
        if cats.get(key):
            passes.append(("%s auctions" % label, {"category_ids": cats[key]}, "AUCTION", "endingSoonest", False, hint, EBAY_OTHER_PAGES, False))
            passes.append(("%s for sale" % label, {"category_ids": cats[key]}, "FIXED_PRICE", "newlyListed", True, hint, EBAY_OTHER_PAGES, False))
    for label, base, buying, sort, fixed, hint, pages, must in passes:
        got = 0
        for offset in range(0, 50 * pages, 50):
            p = dict(base)
            p.update({"filter": "buyingOptions:{%s}" % buying, "sort": sort, "limit": "50", "offset": str(offset)})
            try:
                resp = http_json("https://api.ebay.com/buy/browse/v1/item_summary/search?" + urllib.parse.urlencode(p), headers)
            except Exception as e:
                if must:
                    raise  # the car auction pass is the main one
                log("eBay %s search failed (other searches are unaffected): %s" % (label, e))
                break
            if offset == 0 and label == "auctions":
                log("eBay sample locations: %r" % [(it.get("itemLocation") or {}) for it in ((resp or {}).get("itemSummaries") or [])[:4]])
            for rec in transform_ebay(resp, fixed, hint):
                if rec["id"] not in seen:  # an auction that also offers Buy It Now stays an auction
                    seen.add(rec["id"])
                    items.append(rec)
                    got += 1
            if len((resp or {}).get("itemSummaries") or []) < 50:
                break
        log("eBay %s: %d listings." % (label, got))
    return items[:MAX_PER_SOURCE]


# ---- State top-up ---------------------------------------------------------------------------
# eBay has no "state" search filter, so for any state with fewer than STATE_MIN listings we search
# around a ZIP code in that state (local pickup within a radius). It is a best effort: a state with
# little for sale on eBay can still end up short, and nothing is made up to fill the gap.
STATE_MIN = int(os.environ.get("EBAY_STATE_MIN", "30"))
FILL_MAX_CALLS = int(os.environ.get("EBAY_FILL_MAX_CALLS", "120"))  # most extra eBay calls per run
FILL_RADIUS = os.environ.get("EBAY_FILL_RADIUS", "100")             # miles around the ZIP
STATE_ZIPS = {
    "AL": "35203", "AK": "99501", "AZ": "85004", "AR": "72201", "CA": "93721", "CO": "80202", "CT": "06103",
    "DE": "19901", "DC": "20001", "FL": "32801", "GA": "30303", "HI": "96813", "ID": "83702", "IL": "62701",
    "IN": "46204", "IA": "50309", "KS": "67202", "KY": "40202", "LA": "70801", "ME": "04101", "MD": "21201",
    "MA": "02108", "MI": "48933", "MN": "55401", "MS": "39201", "MO": "65101", "MT": "59101", "NE": "68102",
    "NV": "89101", "NH": "03301", "NJ": "08608", "NM": "87102", "NY": "12207", "NC": "27601", "ND": "58501",
    "OH": "43215", "OK": "73102", "OR": "97204", "PA": "17101", "RI": "02903", "SC": "29201", "SD": "57104",
    "TN": "37203", "TX": "78701", "UT": "84101", "VT": "05602", "VA": "23219", "WA": "98101", "WV": "25301",
    "WI": "53703", "WY": "82001",
}


def fill_states(client_id, secret, campaign, listings):
    """Return extra eBay listings for states that are below STATE_MIN. Never raises."""
    try:
        token = ebay_token(client_id, secret)
    except Exception as e:
        log("State top-up skipped (eBay sign-in failed): %s" % e)
        return []
    headers = {"Authorization": "Bearer " + token, "X-EBAY-C-MARKETPLACE-ID": "EBAY_MOTORS_US", "Accept": "application/json"}
    if campaign:
        headers["X-EBAY-C-ENDUSERCTX"] = "affiliateCampaignId=" + campaign
    counts = {}
    for l in listings:
        st = (l.get("state") or "").strip().upper()
        if st:
            counts[st] = counts.get(st, 0) + 1
    seen = {l.get("id") for l in listings}
    names = sorted(STATE_ZIPS)
    turn = datetime.datetime.now(datetime.timezone.utc).hour  # rotate ties so the same states are not always last in line
    order = sorted((st for st in names if counts.get(st, 0) < STATE_MIN),
                   key=lambda s: (counts.get(s, 0), (names.index(s) - turn * 2) % len(names)))
    if not order:
        log("State top-up: every state already has %d or more listings." % STATE_MIN)
        return []
    log("State top-up: %d states are below %d listings (fewest first: %s)." % (
        len(order), STATE_MIN, ", ".join("%s %d" % (s, counts.get(s, 0)) for s in order[:8])))
    combos = [("cars", "6001", "AUCTION", "endingSoonest", False, None),
              ("cars", "6001", "FIXED_PRICE", "newlyListed", True, None),
              ("boats", EBAY_BOAT_CATEGORY, "AUCTION", "endingSoonest", False, "boat"),
              ("boats", EBAY_BOAT_CATEGORY, "FIXED_PRICE", "newlyListed", True, "boat")]
    extra, calls, errors = [], 0, 0
    for st in order:
        if counts.get(st, 0) >= STATE_MIN:
            continue  # earlier searches nearby already covered it
        for label, cat, buying, sort, fixed, hint in combos:
            if calls >= FILL_MAX_CALLS or errors >= 3:
                break
            filt = ("buyingOptions:{%s},deliveryOptions:{SELLER_ARRANGED_LOCAL_PICKUP},pickupCountry:US,"
                    "pickupPostalCode:%s,pickupRadius:%s,pickupRadiusUnit:mi") % (buying, STATE_ZIPS[st], FILL_RADIUS)
            p = {"category_ids": cat, "filter": filt, "sort": sort, "limit": "50"}
            calls += 1
            try:
                resp = http_json("https://api.ebay.com/buy/browse/v1/item_summary/search?" + urllib.parse.urlencode(p), headers)
            except Exception as e:
                errors += 1
                log("State top-up search failed (%s %s %s): %s" % (st, label, buying, e))
                continue
            for rec in transform_ebay(resp, fixed, hint):
                if rec["id"] not in seen and not is_junk(rec):
                    seen.add(rec["id"])
                    extra.append(rec)
                    s2 = (rec.get("state") or "").upper()
                    if s2:
                        counts[s2] = counts.get(s2, 0) + 1
        if calls >= FILL_MAX_CALLS or errors >= 3:
            break
    short = sorted(s for s in STATE_ZIPS if counts.get(s, 0) < STATE_MIN)
    log("State top-up: %d extra listings from %d calls. Still under %d: %s" % (
        len(extra), calls, STATE_MIN, ", ".join("%s %d" % (s, counts.get(s, 0)) for s in short) or "none"))
    return extra


# ---- Tools & Parts page data ----------------------------------------------------------------
# Kept apart from listings.json: a separate file, so a problem here can never affect the vehicle listings.
PARTS_FILE = os.environ.get("PARTS_FILE", "browse/parts-data.json")
PARTS_PAGES = int(os.environ.get("EBAY_PARTS_PAGES", "2"))
TOOLS_PAGES = int(os.environ.get("EBAY_TOOLS_PAGES", "12"))  # tools only: 12 pages x 50 x (auction + buy it now)  # 50 per page, for each search
TOOLS_CATEGORY = os.environ.get("EBAY_TOOLS_CATEGORY", "631")        # eBay > Home & Garden > Tools & Workshop Equipment
AUTOPARTS_CATEGORY = os.environ.get("EBAY_AUTOPARTS_CATEGORY", "6028")  # eBay Motors > Parts & Accessories
GOV_TOOL_RE = word_re(("TOOL TOOLS WRENCH WRENCHES SOCKET SOCKETS DRILL DRILLS SAW SAWS COMPRESSOR WELDER WELDERS GRINDER JACK JACKS HOIST "
                       "LADDER LADDERS TOOLBOX SANDER ROUTER PLANER VISE LATHE WASHER GENERATOR GENERATORS CHAINSAW TRIMMER BLOWER "
                       "PARTS PART ENGINE ENGINES TRANSMISSION TIRE TIRES WHEEL WHEELS BATTERY BATTERIES AXLE BUMPER RADIATOR MUFFLER").split())


def ebay_parts_records(resp, kind, fixed, label):
    out = []
    for it in (resp or {}).get("itemSummaries") or []:
        title = (it.get("title") or "").strip()
        if ((it.get("itemLocation") or {}).get("country") or "US").strip().upper() != "US":
            continue  # US listings only
        url = it.get("itemAffiliateWebUrl") or it.get("itemWebUrl") or ""
        image = ((it.get("image") or {}).get("imageUrl") or "")
        if not title or not url.lower().startswith("http") or not image:
            continue
        price = to_number((it.get("currentBidPrice") or {}).get("value")) or to_number((it.get("price") or {}).get("value"))
        rec = {"id": "ebayp-" + str(it.get("itemId") or url), "source": "ebay", "kind": kind, "label": label, "title": title,
               "price": price, "image": image, "url": url}
        if fixed:
            rec["fixed"] = True
        else:
            rec["bids"] = int(to_number(it.get("bidCount")) or 0)
            rec["endAt"] = it.get("itemEndDate") or None
            rec["endDate"] = (it.get("itemEndDate") or "")[:10] or None
        if is_junk(rec):
            continue
        out.append(rec)
    return out


def fetch_parts_ebay(client_id, secret, campaign):
    token = ebay_token(client_id, secret)
    passes = [("tools", "Tools", "EBAY_US", "eBay", {"category_ids": TOOLS_CATEGORY}),
              ("auto-parts", "Auto parts", "EBAY_MOTORS_US", "eBay Motors", {"category_ids": AUTOPARTS_CATEGORY, "q": "car truck part"}),
              ("boat-parts", "Boat and outboard parts", "EBAY_MOTORS_US", "eBay Motors", {"q": "boat parts"})]
    items, seen = [], set()
    for kind, name, market, label, base in passes:
        headers = {"Authorization": "Bearer " + token, "X-EBAY-C-MARKETPLACE-ID": market, "Accept": "application/json"}
        if campaign:
            headers["X-EBAY-C-ENDUSERCTX"] = "affiliateCampaignId=" + campaign
        pages = TOOLS_PAGES if kind == "tools" else PARTS_PAGES
        for buying, sort, fixed in (("AUCTION", "endingSoonest", False), ("FIXED_PRICE", "newlyListed", True)):
            got = 0
            for offset in range(0, 50 * pages, 50):
                p = dict(base)
                p.update({"filter": "buyingOptions:{%s}" % buying, "sort": sort, "limit": "50", "offset": str(offset)})
                try:
                    resp = http_json("https://api.ebay.com/buy/browse/v1/item_summary/search?" + urllib.parse.urlencode(p), headers)
                except Exception as e:
                    log("Tools & Parts: eBay %s %s search failed (the rest is unaffected): %s" % (name, "auctions" if not fixed else "for sale", e))
                    break
                for rec in ebay_parts_records(resp, kind, fixed, label):
                    if rec["id"] not in seen:
                        seen.add(rec["id"])
                        items.append(rec)
                        got += 1
                if len((resp or {}).get("itemSummaries") or []) < 50:
                    break
            log("Tools & Parts: eBay %s %s: %d with photos." % (name, "auctions" if not fixed else "for sale", got))
    return items


def gsa_parts(today):
    out, seen = [], set()
    for r in GSA_OTHER:
        r = lower_keys(r)
        name = (r.get("itemname") or "").strip()
        lots = r.get("lotinfo") or []
        desc = (lower_keys(lots[0]).get("lotdescript") or "").strip() if lots and isinstance(lots[0], dict) else ""
        if not name or not GOV_TOOL_RE.search(name.upper()):
            continue
        end = (r.get("aucenddt") or "").strip()[:10]
        if end and end < today.isoformat():
            continue
        key = "%s-%s" % (r.get("saleno"), r.get("lotno"))
        if key in seen:
            continue
        seen.add(key)
        url = (r.get("itemdescurl") or "").strip()
        if not url.lower().startswith("http"):
            url = "https://gsaauctions.gov/"
        image = (r.get("imageurl") or "").strip()
        if image and not image.lower().startswith("http"):
            image = ""
        bid = to_number(r.get("highbidamount"))
        rec = {"id": "gsap-" + key, "source": "gsa", "kind": "gov", "label": "GSA Auctions", "title": nice_title(name),
               "price": bid if bid and bid > 0 else None, "bids": int(to_number(r.get("bidderscount")) or 0),
               "endDate": end or None, "image": image, "url": url,
               "city": nice_title((r.get("propertycity") or r.get("locationcity") or "").strip()),
               "state": norm_state((r.get("propertystate") or r.get("locationst") or "").strip().upper())}
        if is_junk(rec):
            continue
        out.append(rec)
    return out


def write_parts(cid, sec, campaign, prev_parts):
    """Build browse/parts-data.json. Never raises; keeps the last good data for a source that fails."""
    try:
        items = []
        today = datetime.datetime.now(datetime.timezone.utc).date()
        if cid and sec:
            ebay_items = fetch_parts_ebay(cid, sec, campaign)
            if not ebay_items:
                ebay_items = [x for x in prev_parts if x.get("source") == "ebay"]
                log("Tools & Parts: no new eBay items, keeping %d saved ones." % len(ebay_items))
            items.extend(ebay_items)
        gsa_items = gsa_parts(today) if GSA_OTHER else [x for x in prev_parts if x.get("source") == "gsa"]
        items.extend(gsa_items)
        if not items:
            log("Tools & Parts: nothing to write.")
            return
        os.makedirs(os.path.dirname(PARTS_FILE) or ".", exist_ok=True)
        tmp = PARTS_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump({"updated": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "items": items},
                      fh, ensure_ascii=False, separators=(",", ":"))
        os.replace(tmp, PARTS_FILE)
        log("Tools & Parts: wrote %d items (%d from GSA lots that are not vehicles)." % (len(items), len(gsa_items)))
    except Exception as e:
        log("Tools & Parts skipped: %s" % e)



# ---- Fuel connector guide data ----------------------------------------------------------------
# A small separate file for the Tohatsu fuel connector article. Never raises, and never touches listings.json or parts-data.json.
FUEL_FILE = os.environ.get("FUEL_FILE", os.path.join(os.path.dirname(PARTS_FILE) or ".", "fuel-connector-data.json"))
FUEL_TITLE_RE = re.compile(r"(?=.*\bfuel\b)(?=.*\b(connectors?|couplers?|fittings?)\b)(?=.*\b(tohatsu|nissan)\b)", re.I | re.S)
FUEL_BAD_RE = re.compile(r"\b(tank only|primer bulb|hose assy|assembly only|yamaha|mercury|evinrude|johnson|suzuki|honda|motor only)\b", re.I)


def write_fuel_connectors(cid, sec, campaign):
    try:
        if not (cid and sec):
            return
        token = ebay_token(cid, sec)
        headers = {"Authorization": "Bearer " + token, "X-EBAY-C-MARKETPLACE-ID": "EBAY_MOTORS_US", "Accept": "application/json"}
        if campaign:
            headers["X-EBAY-C-ENDUSERCTX"] = "affiliateCampaignId=" + campaign
        items, seen = [], set()
        for buying, fixed in (("FIXED_PRICE", True), ("AUCTION", False)):
            p = {"q": "tohatsu fuel line connector", "filter": "buyingOptions:{%s}" % buying, "limit": "50"}
            try:
                resp = http_json("https://api.ebay.com/buy/browse/v1/item_summary/search?" + urllib.parse.urlencode(p), headers)
            except Exception as e:
                log("Fuel connector guide: eBay search failed (nothing else is affected): %s" % e)
                continue
            for rec in ebay_parts_records(resp, "fuel-connector", fixed, "eBay Motors"):
                if rec["id"] in seen or not FUEL_TITLE_RE.search(rec["title"]) or FUEL_BAD_RE.search(rec["title"]):
                    continue
                seen.add(rec["id"])
                items.append(rec)
        if not items:
            log("Fuel connector guide: no matching items, keeping the saved file.")
            return
        items = items[:24]
        os.makedirs(os.path.dirname(FUEL_FILE) or ".", exist_ok=True)
        tmp = FUEL_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump({"updated": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "items": items}, fh, ensure_ascii=False, separators=(",", ":"))
        os.replace(tmp, FUEL_FILE)
        log("Fuel connector guide: wrote %d listings." % len(items))
    except Exception as e:
        log("Fuel connector guide skipped: %s" % e)


# ---- Core bit adapter guide data (Milwaukee 12 inch spline thick wall adapter) ----
CORE_FILE = os.environ.get("CORE_FILE", os.path.join(os.path.dirname(PARTS_FILE) or ".", "core-adapter-data.json"))
CORE_TITLE_RE = re.compile(r"(?=.*\bmilwaukee\b)(?=.*\bspline\b)(?=.*\b(adapters?|shanks?|extensions?)\b)(?=.*\bcore\b)", re.I | re.S)
CORE_BAD_RE = re.compile(r"\b(sds[- ]?max)\b|\bthin[- ]?wall\b", re.I)


def write_core_adapters(cid, sec, campaign):
    try:
        if not (cid and sec):
            return
        token = ebay_token(cid, sec)
        headers = {"Authorization": "Bearer " + token, "X-EBAY-C-MARKETPLACE-ID": "EBAY_US", "Accept": "application/json"}
        if campaign:
            headers["X-EBAY-C-ENDUSERCTX"] = "affiliateCampaignId=" + campaign
        items, seen = [], set()
        for buying, fixed in (("FIXED_PRICE", True), ("AUCTION", False)):
            p = {"q": "milwaukee spline thick wall core bit adapter shank", "filter": "buyingOptions:{%s}" % buying, "limit": "50"}
            try:
                resp = http_json("https://api.ebay.com/buy/browse/v1/item_summary/search?" + urllib.parse.urlencode(p), headers)
            except Exception as e:
                log("Core adapter guide: eBay search failed (nothing else is affected): %s" % e)
                continue
            for rec in ebay_parts_records(resp, "core-adapter", fixed, "eBay"):
                t = rec["title"]
                if rec["id"] in seen or not CORE_TITLE_RE.search(t) or CORE_BAD_RE.search(t) or not re.search(r"\b12\b", t):
                    continue
                seen.add(rec["id"])
                items.append(rec)
        if not items:
            log("Core adapter guide: no matching items, keeping the saved file.")
            return
        items = items[:24]
        os.makedirs(os.path.dirname(CORE_FILE) or ".", exist_ok=True)
        tmp = CORE_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump({"updated": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "items": items}, fh, ensure_ascii=False, separators=(",", ":"))
        os.replace(tmp, CORE_FILE)
        log("Core adapter guide: wrote %d listings." % len(items))
    except Exception as e:
        log("Core adapter guide skipped: %s" % e)


def load_previous_parts():
    try:
        with open(PARTS_FILE, encoding="utf-8") as fh:
            d = json.load(fh)
        return d.get("items") or []
    except (OSError, ValueError):
        return []


GEO_FILE = os.environ.get("GEO_CACHE_FILE", "geo_cache.json")
MAX_NEW_GEO = 400


def geocode(listings):
    """Add lat/lon to each listing from its ZIP code (free zippopotam.us lookups, cached in geo_cache.json)."""
    try:
        with open(GEO_FILE, encoding="utf-8") as f:
            cache = json.load(f)
    except (OSError, ValueError):
        cache = {}
    def old_entry(z):  # cached before town names were stored
        c = cache.get(z)
        return isinstance(c, list) and len(c) < 4
    need = sorted({l.get("zip") for l in listings if l.get("zip") and (l["zip"] not in cache or (not l.get("city") and old_entry(l["zip"])))})[:MAX_NEW_GEO]
    done = 0
    for z in need:
        try:
            d = http_json("https://api.zippopotam.us/us/" + z, timeout=20)
            pl = (d.get("places") or [{}])[0]
            cache[z] = [round(float(pl["latitude"]), 3), round(float(pl["longitude"]), 3), (pl.get("state abbreviation") or ""), (pl.get("place name") or "").strip()]
        except urllib.error.HTTPError as e:
            if e.code == 404:
                cache[z] = None  # not a real ZIP, do not ask again
        except Exception:
            pass  # network hiccup, try again on the next run
        done += 1
        time.sleep(0.1)
    for l in listings:
        c = cache.get(l.get("zip") or "")
        if c:
            l["lat"], l["lon"] = c[0], c[1]
            if not l.get("state") and len(c) > 2 and c[2]:
                l["state"] = c[2]
            if not l.get("city") and len(c) > 3 and c[3]:
                l["city"] = c[3]  # the town that ZIP belongs to
    # listings with no usable ZIP (eBay often hides it): fall back to city + state
    def ckey(l):
        city, st = (l.get("city") or "").strip().lower(), (l.get("state") or "").strip().upper()
        return ("c:%s|%s" % (city, st)) if city and re.match(r"^[A-Z]{2}$", st) else ""
    need_c = sorted({ckey(l) for l in listings if "lat" not in l and ckey(l) and ckey(l) not in cache})[:MAX_NEW_GEO]
    for k in need_c:
        city, st = k[2:].split("|")
        try:
            d = http_json("https://api.zippopotam.us/us/%s/%s" % (st.lower(), urllib.parse.quote(city)), timeout=20)
            pl = (d.get("places") or [{}])[0]
            cache[k] = [round(float(pl["latitude"]), 3), round(float(pl["longitude"]), 3)]
        except urllib.error.HTTPError as e:
            if e.code == 404:
                cache[k] = None
        except Exception:
            pass
        done += 1
        time.sleep(0.1)
    for l in listings:
        if "lat" not in l and ckey(l):
            c = cache.get(ckey(l))
            if c:
                l["lat"], l["lon"] = c
    # last resort: only a 3-digit ZIP prefix is known. Look up a real ZIP that starts with it (about 30-60 mile accuracy).
    def z3key(l):
        return ("z3:" + l["zip3"]) if l.get("zip3") and "lat" not in l else ""
    need_z = sorted({z3key(l) for l in listings if z3key(l) and z3key(l) not in cache})[:MAX_NEW_GEO]
    for k in need_z:
        found = None
        for tail in ("01", "10", "00", "20", "30", "50"):
            try:
                d = http_json("https://api.zippopotam.us/us/" + k[3:] + tail, timeout=20)
                pl = (d.get("places") or [{}])[0]
                found = [round(float(pl["latitude"]), 3), round(float(pl["longitude"]), 3), (pl.get("state abbreviation") or "")]
                break
            except urllib.error.HTTPError as e:
                if e.code != 404:
                    break
            except Exception:
                break
            time.sleep(0.1)
        if found:
            cache[k] = found
        done += 1
    for l in listings:
        if z3key(l):
            c = cache.get(z3key(l))
            if c:
                l["lat"], l["lon"] = c[0], c[1]
                if not l.get("state") and len(c) > 2 and c[2]:
                    l["state"] = c[2]
    n_ebay = [x for x in listings if x.get("source") == "ebay"]
    log("Locations: %d of %d eBay listings have coordinates." % (sum(1 for x in n_ebay if "lat" in x), len(n_ebay)))
    try:
        with open(GEO_FILE, "w", encoding="utf-8") as f:
            json.dump(cache, f, separators=(",", ":"), sort_keys=True)
    except OSError:
        pass
    log("Locations: looked up %d new ZIPs, %d listings have coordinates." % (done, sum(1 for l in listings if "lat" in l)))


def load_previous():
    try:
        with open(OUT, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


# The page only needs part of each record. Leaving out empty values and fields it never reads keeps listings.json small.
SLIM_DROP = {"status", "zip", "zip3"}  # used while building the file (locations), never by the page
SLIM_DESC_MAX = 200


def slim(rec):
    out = {}
    for k, v in rec.items():
        if k in SLIM_DROP:
            continue
        if v is None or v is False or v == "" or v == []:
            continue
        if k == "bids" and not v:
            continue
        if k in ("lat", "lon") and isinstance(v, (int, float)):
            v = round(v, 3)  # about 100 m, plenty for a ZIP radius search
        if k == "desc" and isinstance(v, str):
            v = v[:SLIM_DESC_MAX]
        out[k] = v
    return out


TOWNS_PER_RUN = int(os.environ.get("EBAY_TOWNS_PER_RUN", "40"))  # eBay item lookups per hourly run (keeps the daily call count low)


def enrich_towns(listings, client_id, secret, campaign):
    """eBay search results hide the town (only a masked ZIP). The single-item call has it, so look up a few
    listings per run, soonest-ending first, and remember them in geo_cache.json (keys "i:<itemId>")."""
    try:
        with open(GEO_FILE, encoding="utf-8") as f:
            cache = json.load(f)
    except (OSError, ValueError):
        cache = {}
    ebay = [l for l in listings if l.get("source") == "ebay" and str(l.get("id", "")).startswith("ebay-")]
    live = {"i:" + l["id"][5:] for l in ebay}
    for k in [k for k in cache if k.startswith("i:") and k not in live]:
        del cache[k]  # listing is gone
    for l in ebay:
        c = cache.get("i:" + l["id"][5:])
        if c and not l.get("city"):
            l["city"] = c[0]
            if c[1] and not l.get("state"):
                l["state"] = c[1]
    todo = [l for l in ebay if not l.get("city") and ("i:" + l["id"][5:]) not in cache]
    todo.sort(key=lambda l: (l.get("endAt") or "9999"))
    todo = todo[:TOWNS_PER_RUN]
    done = 0
    if todo:
        headers = {"Authorization": "Bearer " + ebay_token(client_id, secret), "X-EBAY-C-MARKETPLACE-ID": "EBAY_MOTORS_US", "Accept": "application/json"}
        if campaign:
            headers["X-EBAY-C-ENDUSERCTX"] = "affiliateCampaignId=" + campaign
        for l in todo:
            iid = l["id"][5:]
            try:
                d = http_json("https://api.ebay.com/buy/browse/v1/item/" + urllib.parse.quote(iid, safe=""), headers, timeout=30)
            except urllib.error.HTTPError as e:
                if e.code in (404, 410):
                    cache["i:" + iid] = ["", ""]  # gone or hidden, do not ask again
                elif e.code == 429:
                    log("Town lookup: eBay asked us to slow down, stopping for this run.")
                    break
                continue
            except Exception:
                continue
            loc = (d or {}).get("itemLocation") or {}
            city = (loc.get("city") or "").strip()
            st = norm_state(loc.get("stateOrProvince")) or ""
            if done < 2:
                log("Town lookup sample: %r" % loc)
            cache["i:" + iid] = [nice_title(city) if city else "", st]
            if city:
                l["city"] = nice_title(city)
            if st and not l.get("state"):
                l["state"] = st
            done += 1
            time.sleep(0.1)
    have = sum(1 for l in ebay if l.get("city"))
    log("Town lookup: %d new, %d of %d eBay listings now have a town." % (done, have, len(ebay)))
    try:
        with open(GEO_FILE, "w", encoding="utf-8") as f:
            json.dump(cache, f, separators=(",", ":"), sort_keys=True)
    except OSError:
        pass


def stamp_first_seen(listings):
    """Remember the first day each listing was seen (geo_cache.json keys "f:<id>") so the New this week page can sort by it.
    The first run has no history, so listings that already exist are stamped "boot" and never count as new."""
    try:
        with open(GEO_FILE, encoding="utf-8") as fh:
            cache = json.load(fh)
    except (OSError, ValueError):
        cache = {}
    today = datetime.date.today().isoformat()
    first_run = not any(k.startswith("f:") for k in cache)
    ids = set()
    for l in listings:
        i = l.get("id")
        if not i:
            continue
        ids.add(i)
        k = "f:" + i
        if k not in cache:
            cache[k] = "boot" if first_run else today
        if cache[k] != "boot":
            l["firstSeen"] = cache[k]
    for k in [k for k in cache if k.startswith("f:") and k[2:] not in ids]:
        del cache[k]
    tmp = GEO_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(cache, fh, separators=(",", ":"), sort_keys=True)
    os.replace(tmp, GEO_FILE)


def main():
    prev = load_previous()
    prev_items = prev.get("listings") if isinstance(prev.get("listings"), list) else []
    sources, listings = {}, []

    gsa_key = os.environ.get("GSA_API_KEY", "").strip()
    if gsa_key:
        try:
            items = fetch_gsa(gsa_key)
            listings.extend(items)
            sources["gsa"] = {"ok": True, "count": len(items)}
            log("GSA: %d vehicles" % len(items))
        except Exception as e:  # keep the last good data for this source
            log("GSA failed: %s" % e)
            old = [x for x in prev_items if x.get("source") == "gsa"]
            listings.extend(old)
            sources["gsa"] = {"ok": False, "count": len(old), "error": str(e)[:200]}
    else:
        log("GSA_API_KEY is not set, skipping GSA.")

    cid, sec = os.environ.get("EBAY_CLIENT_ID", "").strip(), os.environ.get("EBAY_CLIENT_SECRET", "").strip()
    campaign = os.environ.get("EBAY_CAMPAIGN_ID", "").strip()
    if cid and sec:
        try:
            items = fetch_ebay(cid, sec, campaign)
            listings.extend(items)
            sources["ebay"] = {"ok": True, "count": len(items)}
            log("eBay: %d vehicles" % len(items))
        except Exception as e:
            log("eBay failed: %s" % e)
            old = [x for x in prev_items if x.get("source") == "ebay"]
            listings.extend(old)
            sources["ebay"] = {"ok": False, "count": len(old), "error": str(e)[:200]}
    else:
        log("EBAY_CLIENT_ID / EBAY_CLIENT_SECRET not set, skipping eBay.")

    # Auto.dev dealer listings were removed from the site. Any dealer listings saved earlier are not carried forward.

    if not sources:
        log("No sources configured. Leaving %s unchanged." % OUT)
        return 0
    if not any(s.get("ok") for s in sources.values()) and not listings:
        log("Every source failed and there is no earlier data. Leaving %s unchanged." % OUT)
        return 1

    before = len(listings)
    listings = [l for l in listings if not is_junk(l) and not VEHICLE_JUNK_RE.search(l.get("title") or "")]
    if len(listings) != before:
        log("Removed %d unrelated listings (oil cans, glass bottles, brochures and similar)." % (before - len(listings)))

    try:
        geocode(listings)
    except Exception as e:
        log("Location lookup skipped: %s" % e)
    if cid and sec and sources.get("ebay", {}).get("ok") and STATE_MIN > 0:
        try:
            more = fill_states(cid, sec, campaign, listings)
            if more:
                listings.extend(more)
                geocode(listings)
        except Exception as e:
            log("State top-up skipped: %s" % e)
    if cid and sec and sources.get("ebay", {}).get("ok") and TOWNS_PER_RUN > 0:
        try:
            enrich_towns(listings, cid, sec, campaign)
        except Exception as e:
            log("Town lookup skipped: %s" % e)
    try:
        stamp_first_seen(listings)
    except Exception as ex:
        log("First-seen dates skipped: %s" % ex)
    doc = {
        "updated": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "affiliate": bool(campaign and "ebay" in sources and sources["ebay"].get("ok")),
        "sources": sources,
        "listings": [slim(l) for l in listings],
    }
    tmp = OUT + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, OUT)
    log("Wrote %d listings to %s" % (len(listings), OUT))
    try:
        keep = {l["id"]: GSA_DETAILS[l["id"]] for l in listings if l.get("id") in GSA_DETAILS}
        with open("gsa_details.json", "w", encoding="utf-8") as fh:
            json.dump(keep, fh, ensure_ascii=False, separators=(",", ":"))
        log("Wrote details for %d GSA lots." % len(keep))
    except Exception as ex:
        log("GSA details skipped: %s" % ex)
    write_parts(cid, sec, campaign, load_previous_parts())
    write_fuel_connectors(cid, sec, campaign)
    write_core_adapters(cid, sec, campaign)
    return 0


if __name__ == "__main__":
    sys.exit(main())
