"""Tell Bing and other IndexNow search engines about the site's pages (reads sitemap.xml)."""
import json, os, re, sys, urllib.request

HOST = "deal1cars.com"
KEY = "d2e3a80ec8d8a27be61fe71dee2f0eea"
SITEMAP = os.environ.get("SITEMAP", "_site/sitemap.xml")
ENDPOINT = os.environ.get("INDEXNOW_ENDPOINT", "https://api.indexnow.org/indexnow")


def main():
    try:
        xml = open(SITEMAP, encoding="utf-8").read()
    except OSError as err:
        print("IndexNow: no sitemap (%s); skipped." % err)
        return
    urls = [u for u in re.findall(r"<loc>([^<]+)</loc>", xml) if u.startswith("https://" + HOST + "/")][:10000]
    if not urls:
        print("IndexNow: no URLs in the sitemap; skipped.")
        return
    body = json.dumps({"host": HOST, "key": KEY, "keyLocation": "https://%s/%s.txt" % (HOST, KEY), "urlList": urls}).encode()
    if "--dry-run" in sys.argv:
        print("IndexNow dry run: would send %d URLs to %s" % (len(urls), ENDPOINT))
        return
    req = urllib.request.Request(ENDPOINT, data=body, headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            print("IndexNow: sent %d URLs, response %s" % (len(urls), r.status))
    except Exception as err:  # never fail the site publish over this
        print("IndexNow: could not send (%s); the site is unaffected." % err)


if __name__ == "__main__":
    main()
