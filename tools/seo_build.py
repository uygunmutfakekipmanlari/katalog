# -*- coding: utf-8 -*-
"""Arama motorları için statik sayfalar üretir.

Canlı katalogdan (Apps Script ?a=catalog) her ürüne /urun/<slug>/ ve her kategoriye
/kategori/<slug>/ sayfası, sitemap.xml ve robots.txt yazar; index.html'deki
"Tüm ürün listesi" bölümünü bu sayfalara bağlantılı hâle getirir.

Kullanım (depo kökünde):  python tools/seo_build.py [canli.json]
Dosya verilmezse canlı katalog indirilir. GitHub Actions her gün çalıştırır.
"""
import html, json, os, re, shutil, sys, urllib.request

SITE = "https://uygunmutfakekipmanlari.com"
NAME = "Uygun Mutfak Ekipmanları"
WA = "905326038025"
TEL1, TEL2 = "0532 603 80 25", "0216 590 05 60"
ADDR = "Necip Fazıl Mah. Alemdağ Cd. No: 868/A, Ümraniye / İstanbul"
KDV = 0.20
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

E = html.escape


def esc(s):
    return E(str(s or ""), quote=True)


def slug(s):
    s = str(s)
    for a, b in (("İ", "i"), ("I", "ı")):
        s = s.replace(a, b)
    s = s.lower()
    for a, b in zip("çğıöşüâîû", "cgiosuaiu"):
        s = s.replace(a, b)
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s[:80].rstrip("-") or "urun"


def tl(n):
    n = round(float(n), 2)
    if n == int(n):
        t = f"{int(n):,}".replace(",", ".")
    else:
        t = f"{n:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return t + " ₺"


def read(p):
    return open(os.path.join(ROOT, p), encoding="utf-8", newline="").read()


def write(p, s):
    full = os.path.join(ROOT, p)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    open(full, "w", encoding="utf-8", newline="\n").write(s)


# ---------- veri ----------
INDEX = read("index.html")
live_url = re.search(r'var LIVE_URL="([^"]+)"', INDEX).group(1)
if len(sys.argv) > 1:
    live = json.load(open(sys.argv[1], encoding="utf-8"))
else:
    with urllib.request.urlopen(live_url + "?a=catalog", timeout=120) as r:
        live = json.loads(r.read().decode("utf-8"))
assert live.get("ok") and len(live.get("p", [])) > 500, "canlı katalog alınamadı"


def jsvar(name):
    line = [l for l in INDEX.split("\n") if l.startswith("var " + name + "=")][0]
    return json.loads(line[len(name) + 5:].rstrip().rstrip(";"))


IMAGES = jsvar("IMAGES")
EK = {p[0]: p[4] for p in jsvar("DATA")["p"]}
try:
    BILGI = json.load(open(os.path.join(ROOT, "bilgi.json"), encoding="utf-8"))
except Exception:
    BILGI = {}

cats, P = [], []
for r in live["p"]:
    if not r[4]:
        continue
    c = r[3] or "Diğer"
    if c not in cats:
        cats.append(c)
    img = r[7] if len(r) > 7 and r[7] else IMAGES.get(r[0], "")
    P.append(dict(id=r[0], kod=r[1] or "", marka=r[2] or "", kat=c, ad=str(r[4]).strip(),
                  fiyat=float(r[5] or 0), stok=int(r[6] or 0), img=img, ek=EK.get(r[0], "")))
for p in P:
    p["slug"] = slug(p["id"] + " " + (p["marka"] + " " if p["marka"] else "") + p["ad"])
    p["url"] = "/urun/" + p["slug"] + "/"
CS = {c: slug(c) for c in cats}


def absimg(i):
    if not i:
        return SITE + "/logo.jpg"
    return i if i.startswith("http") else SITE + "/" + i.lstrip("/")


def relimg(i):
    if not i:
        return "/logo.jpg"
    return i if i.startswith("http") else "/" + i.lstrip("/")


def full(p):
    return (p["marka"] + " " if p["marka"] and p["marka"].lower() not in p["ad"].lower() else "") + p["ad"]


# ---------- ortak şablon ----------
CSS = """*{box-sizing:border-box}body{margin:0;font:16px/1.55 Barlow,system-ui,sans-serif;color:#18232C;background:#F4F6F7}
a{color:#B30C15}header{background:#fff;border-bottom:3px solid #D50F1A}header .w{display:flex;align-items:center;gap:14px;padding:10px 16px}
header img{height:44px}header b{font:700 22px 'Barlow Condensed',sans-serif;letter-spacing:.2px}header a{color:inherit;text-decoration:none}
header nav{margin-left:auto;font-weight:600}.w{max-width:1100px;margin:0 auto;padding:0 16px}main{padding:18px 0 40px}
.cr{font-size:14px;color:#56636D;margin:0 0 14px}.cr a{color:#56636D}
.pd{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:28px;background:#fff;border-radius:10px;padding:22px}
.pd img{width:100%;max-height:440px;object-fit:contain;background:#fff}h1{font:700 32px/1.15 'Barlow Condensed',sans-serif;margin:4px 0 10px}
.br{color:#56636D;font-weight:600}.pr{font:700 30px 'Barlow Condensed',sans-serif;color:#D50F1A;margin:10px 0 0}.pr small{font:500 15px Barlow,sans-serif;color:#56636D}
dl{display:grid;grid-template-columns:auto 1fr;gap:6px 16px;margin:16px 0}dt{color:#56636D}dd{margin:0;font-weight:600}
.bt{display:flex;flex-wrap:wrap;gap:10px;margin-top:18px}.bt a{display:inline-block;padding:12px 18px;border-radius:8px;font-weight:700;text-decoration:none}
.b1{background:#D50F1A;color:#fff}.b2{background:#1FA855;color:#fff}.b3{background:#E6EAED;color:#18232C}
h2{font:700 24px 'Barlow Condensed',sans-serif;margin:30px 0 12px}
.g{display:grid;grid-template-columns:repeat(auto-fill,minmax(190px,1fr));gap:12px;list-style:none;padding:0;margin:0}
.g li{background:#fff;border-radius:8px;padding:10px}.g a{color:#18232C;text-decoration:none;display:block}.g img{width:100%;height:150px;object-fit:contain}
.g span{display:block;font-weight:600;line-height:1.3;margin-top:6px}.g em{display:block;font-style:normal;color:#D50F1A;font-weight:700;margin-top:4px}
.ct{display:flex;flex-wrap:wrap;gap:8px;list-style:none;padding:0}.ct a{display:block;background:#fff;border-radius:20px;padding:7px 14px;text-decoration:none;color:#18232C;font-weight:600}
.in{max-width:75ch;color:#36434D}footer{background:#18232C;color:#C9D1D7;padding:22px 0;font-size:14px}footer a{color:#fff}
@media(max-width:720px){.pd{grid-template-columns:1fr;padding:14px}h1{font-size:26px}}"""


def page(title, desc, path, body, ld, img=None, ogtype="website"):
    url = SITE + path
    lds = "".join('<script type="application/ld+json">' + json.dumps(x, ensure_ascii=False).replace("</", "<\\/") + "</script>" for x in ld)
    return f"""<!doctype html>
<html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title><meta name="description" content="{esc(desc)}"><link rel="canonical" href="{url}">
<meta name="robots" content="index,follow,max-image-preview:large"><meta name="theme-color" content="#D50F1A">
<meta property="og:type" content="{ogtype}"><meta property="og:locale" content="tr_TR"><meta property="og:site_name" content="{NAME}">
<meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}"><meta property="og:url" content="{url}">
<meta property="og:image" content="{esc(img or SITE + '/logo.jpg')}"><meta name="twitter:card" content="summary_large_image">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@700&family=Barlow:wght@400;600;700&display=swap" rel="stylesheet">
<style>{CSS}</style>{lds}</head><body>
<header><div class="w"><a href="/"><img src="/logo.jpg" alt="{NAME}" width="44" height="44"></a><a href="/"><b>{NAME}</b></a>
<nav><a href="/#urunler">Tüm ürünler</a></nav></div></header>
<main><div class="w">{body}</div></main>
<footer><div class="w"><p><b>{NAME}</b> · {ADDR}</p><p>Telefon: <a href="tel:+905326038025">{TEL1}</a> · <a href="tel:+902165900560">{TEL2}</a> · <a href="https://wa.me/{WA}">WhatsApp</a></p>
<p>Fiyatlar KDV hariç gösterilir; KDV dahil tutar ayrıca yazılıdır. Online siparişte ödeme tutarı KDV dahildir.</p></div></footer>
</body></html>
"""


def dz(p):
    return p["kat"] == "Çatal, Kaşık & Sofra Bıçağı"


def pk(p):
    return p["kat"] == "Tepsi, Tabak & Servis" and any(w in (p["ad"] + " " + (p["marka"] or "")).lower() for w in ("porselen", "thermoset", "termoset"))


PKN = " 12'li paketlerde satılır."


def birim(p):
    return " / düzine" if dz(p) else ""


def card(p):
    pr = f"<em>{tl(p['fiyat'])} + KDV{birim(p)}</em>" if p["fiyat"] > 0 else "<em>Fiyat için sorun</em>"
    return f'<li><a href="{p["url"]}"><img loading="lazy" src="{esc(relimg(p["img"]))}" alt="{esc(full(p))}"><span>{esc(full(p))}</span>{pr}</a></li>'


def crumbs_ld(items):
    return {"@context": "https://schema.org", "@type": "BreadcrumbList",
            "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": SITE + u} for i, (n, u) in enumerate(items)]}


# ---------- ürün sayfaları ----------
out = []
bycat = {c: [p for p in P if p["kat"] == c] for c in cats}
for p in P:
    fn, c = full(p), p["kat"]
    curl = "/kategori/" + CS[c] + "/"
    kd = p["fiyat"] * (1 + KDV)
    title = f"{fn}{' ' + p['kod'] if p['kod'] and p['kod'].lower() not in fn.lower() else ''} Fiyatı | {NAME}"
    if p["fiyat"] > 0:
        desc = f"{fn} {'düzine fiyatı' if dz(p) else 'fiyatı'} {tl(p['fiyat'])} + KDV ({tl(kd)} KDV dahil).{PKN if pk(p) else ''} {c} kategorisinde; online sipariş verin ya da Ümraniye mağazamızdan alın."
    else:
        desc = f"{fn}: güncel fiyat için WhatsApp'tan yazın. {c} kategorisinde; Ümraniye mağazamızdan ya da online sipariş."
    facts = ""
    if p["marka"]:
        facts += f"<dt>Marka</dt><dd>{esc(p['marka'])}</dd>"
    if p["kod"]:
        facts += f"<dt>Ürün kodu</dt><dd>{esc(p['kod'])}</dd>"
    facts += f'<dt>Kategori</dt><dd><a href="{curl}">{esc(c)}</a></dd>'
    bi = BILGI.get(p["id"]) or []
    if len(bi) > 2 and bi[2]:
        facts += f"<dt>Ölçüler</dt><dd>{esc(bi[2])}</dd>"
    if p["ek"]:
        facts += f"<dt>Not</dt><dd>{esc(p['ek'])}</dd>"
    facts += "<dt>Stok</dt><dd>" + ("Az kaldı" if p["stok"] == 2 else "Stokta") + "</dd>"
    price = (f'<p class="pr">{tl(p["fiyat"])} <small>+ KDV{birim(p)} · KDV dahil {tl(kd)}</small></p>' + ('<p>12\'li paketlerde satılır; adet 12 ve katları olarak seçilir.</p>' if pk(p) else '') if p["fiyat"] > 0
             else '<p class="pr">Fiyat için sorun</p>')
    wa = "https://wa.me/" + WA + "?text=" + urllib.request.quote(f"Merhaba, {fn} ({p['id']}) hakkında bilgi almak istiyorum.")
    rel = [x for x in bycat[c] if x is not p][:12]
    body = (f'<p class="cr"><a href="/">Ana sayfa</a> › <a href="{curl}">{esc(c)}</a> › {esc(p["ad"])}</p>'
            f'<div class="pd"><div><img src="{esc(absimg(p["img"]))}" alt="{esc(fn)}"></div><div>'
            + (f'<div class="br">{esc(p["marka"])}</div>' if p["marka"] else "")
            + f"<h1>{esc(p['ad'])}</h1>{price}<dl>{facts}</dl>"
            f'<div class="bt"><a class="b1" href="/#urun/{esc(p["id"])}">Sepete ekle ve sipariş ver</a>'
            f'<a class="b2" href="{esc(wa)}" rel="nofollow">WhatsApp\'tan sor</a><a class="b3" href="tel:+905326038025">Ara: {TEL1}</a></div>'
            f'<p class="in">{esc(fn)}, {NAME} kataloğundaki {esc(c.lower())} ürünlerinden biridir. Ümraniye Alemdağ Caddesi\'ndeki mağazamızdan '
            f'alabilir, sitemizden online sipariş verebilir ya da toptan ve kurumsal alım için bize yazabilirsiniz.</p></div></div>'
            + (f'<h2>{esc(c)} kategorisinden diğer ürünler</h2><ul class="g">' + "".join(card(x) for x in rel) + "</ul>" if rel else ""))
    prod = {"@context": "https://schema.org", "@type": "Product", "name": fn, "sku": p["id"], "image": [absimg(p["img"])],
            "category": c, "url": SITE + p["url"], "description": desc}
    if p["kod"]:
        prod["mpn"] = p["kod"]
    if p["marka"]:
        prod["brand"] = {"@type": "Brand", "name": p["marka"]}
    if p["fiyat"] > 0:
        prod["offers"] = {"@type": "Offer", "url": SITE + p["url"], "priceCurrency": "TRY", "price": f"{kd:.2f}",
                          "availability": "https://schema.org/InStock", "itemCondition": "https://schema.org/NewCondition",
                          "seller": {"@type": "Organization", "name": NAME},
                          "priceSpecification": {"@type": "UnitPriceSpecification", "price": f"{kd:.2f}", "priceCurrency": "TRY", "valueAddedTaxIncluded": True}}
    ld = [prod, crumbs_ld([("Ana sayfa", "/"), (c, curl), (p["ad"], p["url"])])]
    out.append((p["url"], page(title, desc, p["url"], body, ld, absimg(p["img"]), "product")))

# ---------- kategori sayfaları ----------
for c in cats:
    l, u = bycat[c], "/kategori/" + CS[c] + "/"
    brands = sorted({x["marka"] for x in l if x["marka"]})
    pr = [x["fiyat"] for x in l if x["fiyat"] > 0]
    title = f"{c} Fiyatları | Dudullu, Ümraniye | {NAME}"
    desc = (f"{c}: {len(l)} ürün" + (f", {tl(min(pr))} + KDV'den başlayan fiyatlarla" if pr else "")
            + (f". Markalar: {', '.join(brands[:5])}" if brands else "") + ". Ümraniye mağazası ve online sipariş.")
    others = "".join(f'<li><a href="/kategori/{CS[x]}/">{esc(x)}</a></li>' for x in cats if x != c)
    body = (f'<p class="cr"><a href="/">Ana sayfa</a> › {esc(c)}</p><h1>{esc(c)}</h1>'
            f'<p class="in">{NAME} kataloğunda {esc(c.lower())} kategorisinde {len(l)} ürün var'
            + (f"; markalar arasında {esc(', '.join(brands[:6]))} bulunuyor" if brands else "")
            + '. Fiyatlar KDV hariçtir. Sipariş için ürüne tıklayın, toptan alım için WhatsApp\'tan yazın.</p>'
            f'<ul class="g">' + "".join(card(x) for x in l) + f'</ul><h2>Diğer kategoriler</h2><ul class="ct">{others}</ul>')
    il = {"@context": "https://schema.org", "@type": "CollectionPage", "name": c, "url": SITE + u,
          "mainEntity": {"@type": "ItemList", "numberOfItems": len(l),
                         "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": SITE + x["url"]} for i, x in enumerate(l[:100])]}}
    out.append((u, page(title, desc, u, body, [il, crumbs_ld([("Ana sayfa", "/"), (c, u)])])))

# ---------- arama açılış sayfaları ----------
# Genel aramalar ("ucuz mutfak aletleri", "mutfak aletleri", "mutfakçı" vb.) için
# her biri kendi ürün seçkisi ve metni olan sayfalar. Ürünler canlı katalogdan gelir.
MAPS = "https://maps.app.goo.gl/PDfty8vGmhS6p3137"
NOT_TOOLS = {"Ocak & Çay Kazanı Yedek Parçaları", "Rezistans & Elektrik Parçaları", "Makine Yedek Parçaları", "TAMİR"}
TOOL_CATS = ["Mutfak El Aletleri", "Kepçe, Kevgir & Servis Aletleri", "Süzgeç, Elek & Tel Kevgir",
             "Bıçaklar & Masatlar", "Kesme & Servis Tahtaları", "Tencere, Tava & Kazan"]
LANDING = []  # (yol, başlık)


def catlinks(names):
    return '<ul class="ct">' + "".join(f'<li><a href="/kategori/{CS[x]}/">{esc(x)} ({len(bycat[x])})</a></li>'
                                       for x in names if x in CS) + "</ul>"


def faq(qs):
    html_ = "<h2>Sık sorulanlar</h2>" + "".join(f"<h3>{esc(q)}</h3><p class=\"in\">{esc(a)}</p>" for q, a in qs)
    ld = {"@context": "https://schema.org", "@type": "FAQPage",
          "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in qs]}
    return html_, ld


AREAS = ["Dudullu", "Ümraniye", "Çekmeköy", "Ataşehir", "Sancaktepe", "Anadolu Yakası"]
STORE_LD = {"@context": "https://schema.org", "@type": "Store", "name": NAME, "alternateName": ["Uygun Mutfak", "Uygun Mutfakçı"],
            "url": SITE + "/", "image": SITE + "/logo.jpg",
            "areaServed": [{"@type": "Place", "name": a + ", İstanbul"} for a in AREAS],
            "telephone": ["+905326038025", "+902165900560"], "priceRange": "₺", "hasMap": MAPS,
            "address": {"@type": "PostalAddress", "streetAddress": "Necip Fazıl Mah. Alemdağ Cd. No: 868/A",
                        "addressLocality": "Ümraniye", "addressRegion": "İstanbul", "postalCode": "34773", "addressCountry": "TR"},
            "geo": {"@type": "GeoCoordinates", "latitude": 41.0178948, "longitude": 29.1679404},
            "openingHoursSpecification": [
                {"@type": "OpeningHoursSpecification", "dayOfWeek": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"], "opens": "09:00", "closes": "18:30"},
                {"@type": "OpeningHoursSpecification", "dayOfWeek": "Saturday", "opens": "09:30", "closes": "18:00"}]}
CTA = (f'<div class="bt"><a class="b1" href="/#urunler">Tüm ürünleri gör</a>'
       f'<a class="b2" href="https://wa.me/{WA}" rel="nofollow">WhatsApp\'tan sor</a><a class="b3" href="tel:+905326038025">Ara: {TEL1}</a></div>')


def landing(path, title, desc, h1, body, extra_ld=()):
    LANDING.append((path, h1))
    crumbs = crumbs_ld([("Ana sayfa", "/"), (h1, path)])
    out.append((path, page(title, desc, path, f'<p class="cr"><a href="/">Ana sayfa</a> › {esc(h1)}</p><h1>{esc(h1)}</h1>' + body,
                           [crumbs, *extra_ld])))


priced = [p for p in P if p["fiyat"] > 0]

# 1) Ucuz mutfak aletleri
cheap = sorted([p for p in priced if p["kat"] not in NOT_TOOLS], key=lambda x: x["fiyat"])
bands = [("100 ₺ ve altı", 0, 100), ("100 – 250 ₺", 100, 250), ("250 – 500 ₺", 250, 500)]
bh = ""
for lab, lo, hi in bands:
    l = [x for x in cheap if lo < x["fiyat"] <= hi][:24]
    if l:
        bh += f'<h2>{lab} + KDV mutfak aletleri</h2><ul class="g">' + "".join(card(x) for x in l) + "</ul>"
n100 = len([x for x in cheap if x["fiyat"] <= 100])
fq, fld = faq([
    ("Fiyatlar KDV dahil mi?", "Sitedeki fiyatlar KDV hariçtir; her ürün sayfasında KDV dahil tutar da yazılıdır."),
    ("Toptan alımda fiyat değişir mi?", "Koli ya da çok adetli alımlarda WhatsApp'tan yazın, adet ve ürüne göre fiyat verelim."),
    ("Ürünleri mağazadan alabilir miyim?", f"Evet. Mağazamız {ADDR} adresindedir; Pazartesi–Cuma 09:00–18:30, Cumartesi 09:30–18:00 açığız."),
])
landing("/ucuz-mutfak-aletleri/",
        f"Ucuz Mutfak Aletleri ve Uygun Fiyatlı Mutfak Malzemeleri | {NAME}",
        f"Ucuz mutfak aletleri: {tl(cheap[0]['fiyat'])} + KDV'den başlayan fiyatlarla {len(cheap)} ürün; 100 ₺ altında {n100} seçenek. "
        f"Kepçe, bıçak, süzgeç, tencere, tepsi. Ümraniye mağazası ve WhatsApp sipariş.",
        "Ucuz mutfak aletleri",
        f'<p class="in">Ucuz mutfak aleti arıyorsanız doğru yerdesiniz: {NAME} kataloğunda {len(cheap)} mutfak aleti ve gereci '
        f'{tl(cheap[0]["fiyat"])} + KDV\'den başlayan fiyatlarla satışta; bunların {n100} tanesi 100 ₺\'nin altında. '
        f'Ürünlerin çoğu restoran, lokanta ve kafe mutfakları için üretilmiş endüstriyel kalitede ürünlerdir; '
        f'yani ev mutfağında da uzun yıllar kullanılır. Aşağıda fiyata göre sıralı seçkiyi bulabilirsiniz; fiyatlar KDV hariçtir ve stokta olan ürünler gösterilir.</p>'
        + CTA + bh + "<h2>Kategoriye göre mutfak aletleri</h2>" + catlinks([c for c in cats if c not in NOT_TOOLS]) + fq,
        [fld])

# 2) Mutfak aletleri
sec = ""
for c in TOOL_CATS:
    if c in bycat:
        sec += f'<h2><a href="/kategori/{CS[c]}/">{esc(c)}</a></h2><ul class="g">' + "".join(card(x) for x in bycat[c][:8]) + "</ul>"
ntools = sum(len(bycat[c]) for c in TOOL_CATS if c in bycat)
landing("/mutfak-arac-gerecleri/",
        f"Mutfak Araç Gereçleri ve Mutfak Aletleri Fiyatları | {NAME}",
        f"Mutfak araç gereçleri: kepçe, kevgir, rende, bıçak, süzgeç, kesme tahtası, tencere ve tava; {ntools} ürün, güncel fiyatlarla. "
        f"Ümraniye'deki mağazamızdan alın ya da WhatsApp'tan sipariş verin.",
        "Mutfak araç gereçleri ve mutfak aletleri",
        f'<p class="in">Mutfak araç gereçleri seçerken dayanıklılık fiyat kadar önemlidir. {NAME} olarak profesyonel mutfaklara '
        f'sağladığımız mutfak araç gereçlerini herkese aynı fiyatla satıyoruz: kepçe ve kevgirden rendeye, şef bıçağından süzgece, '
        f'kesme tahtasından tencere ve tavaya kadar {ntools} ürün. Paslanmaz çelik, alüminyum, polietilen ve melamin ürünleri '
        f'Boğaziçi, Eyüboğlu, Pirge, Utlular, Cemalettin gibi markalardan bulabilirsiniz.</p>' + CTA + sec
        + "<h2>Diğer kategoriler</h2>" + catlinks([c for c in cats if c not in TOOL_CATS]))

# 3) Endüstriyel mutfak malzemeleri
sec = ""
for c in cats:
    if c == "TAMİR":
        continue
    sec += f'<h2><a href="/kategori/{CS[c]}/">{esc(c)}</a> <small>({len(bycat[c])} ürün)</small></h2><ul class="g">' + "".join(card(x) for x in bycat[c][:4]) + "</ul>"
nb = len({p["marka"] for p in P if p["marka"]})
landing("/endustriyel-mutfak-malzemeleri/",
        f"Endüstriyel Mutfak Malzemeleri ve Ekipmanları | Ümraniye | {NAME}",
        f"Endüstriyel mutfak malzemeleri: {len(P)} ürün, {nb} marka. Ocak, döner ocağı, çay ocağı, GN küvet, tencere, bıçak, "
        f"kıyma ve soğan makinesi, yedek parça. Ümraniye mağazası, aynı gün teslimat seçeneği.",
        "Endüstriyel mutfak malzemeleri",
        f'<p class="in">Restoran, lokanta, kafe, pastane, otel, döner ve kebap salonu mutfakları için {len(P)} endüstriyel mutfak '
        f'malzemesi ve {nb} marka tek katalogda. Yeni açılan bir işletmenin bütün mutfağını da, eksik kalan tek bir parçayı da '
        f'hazırlıyoruz; montaj ve onarım hizmeti veriyoruz. Fiyatlar KDV hariçtir; kesin fiyat ve stok WhatsApp\'ta teyit edilir.</p>'
        + CTA + sec, [STORE_LD])

# 4) Ümraniye mutfakçı (yerel aramalar: "mutfakçı", "mutfak malzemecisi", "en iyi mutfakçı")
fq, fld = faq([
    ("Mağazanız nerede?", f"{ADDR}. Alemdağ Caddesi üzerindeyiz; girişimiz tekerlekli sandalyeye uygundur."),
    ("Çalışma saatleriniz nedir?", "Pazartesi–Cuma 09:00–18:30, Cumartesi 09:30–18:00. Pazar kapalıyız."),
    ("Adrese teslimat yapıyor musunuz?", "Evet. Dudullu, Çekmeköy, Ataşehir, Sancaktepe dahil Anadolu Yakası'na ve İstanbul'un her yerine gönderiyoruz; aynı gün teslimat seçeneği var, uygunluğu sipariş teyidinde bildiriyoruz."),
    ("Montaj ve tamir yapıyor musunuz?", "Evet, ocak ve mutfak ekipmanları için montaj ve onarım hizmeti veriyoruz."),
])
landing("/umraniye-mutfakci/",
        f"Ümraniye Mutfakçı – Anadolu Yakası Mutfak Malzemeleri, Alemdağ Cd. | {NAME}",
        f"Ümraniye'de mutfakçı: {NAME}, Alemdağ Cd. No: 868/A. {len(P)} ürün, montaj ve onarım, aynı gün teslimat seçeneği. "
        f"Google'da 4,9 puan. WhatsApp: {TEL1}.",
        "Ümraniye'de mutfakçı: Uygun Mutfak Ekipmanları",
        f'<p class="in">Ümraniye\'de güvenilir bir mutfakçı ya da mutfak malzemecisi arıyorsanız Alemdağ Caddesi\'ndeki mağazamıza '
        f'bekleriz; bölgede bizi "Uygun Mutfak" ya da "Uygun Mutfakçı" diye bilirler. Restoran, lokanta, kafe, pastane ve otel mutfakları için {len(P)} ürünü stokta tutuyor; tencere ve tavadan '
        f'çay ocağına, döner ocağından yedek parçaya kadar ihtiyacınızı aynı gün karşılıyoruz. Müşterilerimiz Google\'da bize '
        f'4,9 puan verdi. Ümraniye\'den Dudullu, Çekmeköy, Ataşehir, Sancaktepe ve tüm Anadolu Yakası\'na mutfak malzemesi gönderiyoruz.</p>'
        f'<dl><dt>Adres</dt><dd>{ADDR} · <a href="{MAPS}" rel="noopener">Yol tarifi</a></dd>'
        f'<dt>Telefon</dt><dd><a href="tel:+902165900560">{TEL2}</a></dd><dt>WhatsApp</dt><dd><a href="https://wa.me/{WA}">{TEL1}</a></dd>'
        f'<dt>Saatler</dt><dd>Pzt–Cum 09:00–18:30 · Cmt 09:30–18:00 · Pazar kapalı</dd>'
        f'<dt>Hizmetler</dt><dd>Mağazadan satış, adrese teslimat (aynı gün seçeneği), montaj, onarım</dd></dl>'
        + CTA + "<h2>Mağazamızda neler var</h2>" + catlinks([c for c in cats if c != "TAMİR"])
        + '<h2>Stoğu bol ürünler</h2><ul class="g">' + "".join(card(x) for x in P[:12]) + "</ul>" + fq,
        [STORE_LD, fld])

# 5) Dudullu mutfakçı ("dudullu mutfakçı", "dudullu mutfak ekipmanları", "dudullu mutfak malzemeleri", "dudullu züccaciye")
EQUIP_CATS = ["Isıtma ve Pişirme Ekipmanları", "Mutfak Makineleri", "Çay Ocağı, Semaver & Demlik", "Mangal & Ocakbaşı",
              "Gastronom Küvetler", "Fırın, Baklava & Künefe Tepsileri", "Terazi & Tartı"]
ZUC_CATS = ["Tepsi, Tabak & Servis", "Bardak, Fincan & Sürahi", "Çatal, Kaşık & Sofra Bıçağı", "Sofra Aksesuarları",
            "Saklama, Taşıma & Hijyen", "Güveç & Toprak Ürünler"]
def pick(names, n):
    l = []
    for c in names:
        l += [x for x in bycat.get(c, []) if x["fiyat"] > 0][:n]
    return l
fq, fld = faq([
    ("Dudullu'ya yakın mısınız?", f"Evet. Mağazamız Alemdağ Caddesi üzerinde, Necip Fazıl Mahallesi'nde, Dudullu'nun hemen yanındadır: {ADDR}."),
    ("Dudullu'ya teslimat yapıyor musunuz?", "Evet. Yukarı Dudullu, Aşağı Dudullu ve Dudullu OSB'deki işletmelere adrese teslimat yapıyoruz; aynı gün teslimat seçeneği var."),
    ("Hangi ürünleri satıyorsunuz?", f"Mutfak ekipmanları, mutfak aletleri, züccaciye ve yedek parça: {len(P)} ürün. Tencere, tava, bıçak, ocak, çay ocağı, döner ocağı, GN küvet, porselen ve thermoset tabak, kıyma ve soğan makinesi."),
    ("Çalışma saatleriniz nedir?", "Pazartesi–Cuma 09:00–18:30, Cumartesi 09:30–18:00. Pazar kapalıyız."),
])
landing("/dudullu-mutfakci/",
        f"Dudullu Mutfakçı – Dudullu Mutfak Ekipmanları ve Malzemeleri | {NAME}",
        f"Dudullu'da mutfakçı: {NAME} (Uygun Mutfakçı), Alemdağ Cd. 868/A. Mutfak ekipmanları, mutfak aletleri, züccaciye; "
        f"{len(P)} ürün, Dudullu'ya aynı gün teslimat. WhatsApp: {TEL1}.",
        "Dudullu mutfakçı: mutfak ekipmanları ve malzemeleri",
        f'<p class="in">Dudullu\'da mutfakçı arıyorsanız Alemdağ Caddesi\'ndeki mağazamız Dudullu\'nun hemen yanında. {NAME} '
        f'(bölgede bilinen adıyla Uygun Mutfak) Yukarı Dudullu, Aşağı Dudullu ve Dudullu OSB\'deki restoran, lokanta, kafe, fabrika yemekhanesi '
        f've ev mutfaklarına {len(P)} ürünle hizmet veriyor: ocak, çay ocağı ve döner ocağı gibi mutfak ekipmanları, kepçe, bıçak ve süzgeç gibi '
        f'mutfak aletleri, porselen ve thermoset tabak gibi züccaciye ürünleri ile ocak ve makine yedek parçaları. '
        f'Fiyatlar KDV hariçtir; mağazadan alabilir ya da adrese teslimat isteyebilirsiniz.</p>'
        f'<dl><dt>Adres</dt><dd>{ADDR} · <a href="{MAPS}" rel="noopener">Yol tarifi</a></dd>'
        f'<dt>Telefon</dt><dd><a href="tel:+902165900560">{TEL2}</a></dd><dt>WhatsApp</dt><dd><a href="https://wa.me/{WA}">{TEL1}</a></dd>'
        f'<dt>Saatler</dt><dd>Pzt–Cum 09:00–18:30 · Cmt 09:30–18:00 · Pazar kapalı</dd>'
        f'<dt>Hizmetler</dt><dd>Mağazadan satış, Dudullu\'ya adrese teslimat (aynı gün seçeneği), montaj, onarım</dd></dl>'
        + CTA + '<h2>Dudullu mutfak ekipmanları</h2><ul class="g">' + "".join(card(x) for x in pick(EQUIP_CATS, 2)) + "</ul>"
        + '<h2>Mutfak aletleri</h2><ul class="g">' + "".join(card(x) for x in pick(TOOL_CATS, 2)) + "</ul>"
        + '<h2>Züccaciye</h2><ul class="g">' + "".join(card(x) for x in pick(ZUC_CATS, 2)) + "</ul>"
        + "<h2>Tüm kategoriler</h2>" + catlinks([c for c in cats if c != "TAMİR"]) + fq,
        [STORE_LD, fld])

# 6) Mutfak ekipmanları ("mutfak ekipmanları", "restoran mutfak ekipmanları", "endüstriyel mutfak ekipmanları")
sec, neq = "", 0
for c in EQUIP_CATS:
    if c in bycat:
        neq += len(bycat[c])
        sec += f'<h2><a href="/kategori/{CS[c]}/">{esc(c)}</a> <small>({len(bycat[c])} ürün)</small></h2><ul class="g">' + "".join(card(x) for x in bycat[c][:8]) + "</ul>"
fq, fld = faq([
    ("Restoran açıyorum, tüm mutfak ekipmanını sizden alabilir miyim?", "Evet. Ocak, çay ocağı, döner ocağı, benmari, mutfak makineleri, GN küvet ve tüm mutfak aletleriyle yeni işletmenin mutfağını tek seferde hazırlıyoruz; montaj da yapıyoruz."),
    ("Ekipmanlar LPG mi doğalgaz mı?", "Gazlı ürünlerin çoğunun LPG ve doğalgaz modeli var; siparişte gaz tipini belirtin."),
    ("Yedek parça ve tamir var mı?", "Evet. Ocak, çay kazanı ve makine yedek parçaları stokta; onarım hizmeti veriyoruz."),
])
landing("/mutfak-ekipmanlari/",
        f"Mutfak Ekipmanları Fiyatları – Restoran ve Endüstriyel Mutfak Ekipmanları | {NAME}",
        f"Mutfak ekipmanları: ocak, çay ocağı, döner ocağı, benmari, fritöz, kıyma ve soğan makinesi, GN küvet; {neq} ürün güncel fiyatlarla. "
        f"Dudullu/Ümraniye mağazası, montaj ve yedek parça.",
        "Mutfak ekipmanları",
        f'<p class="in">Restoran, lokanta, kafe, döner salonu ve otel mutfakları için mutfak ekipmanları: set üstü ocaklar, kuzine, benmari, '
        f'fritöz ve pleyt ızgaradan çay ocağı ve semavere, kıyma ve soğan makinesinden GN küvete kadar {neq} ürün. Akcan, Ersöz, Üret, '
        f'Özlem, Külsan gibi markalarla çalışıyoruz; montaj, onarım ve yedek parça da bizden. Fiyatlar KDV hariçtir.</p>'
        + CTA + sec + "<h2>Diğer kategoriler</h2>" + catlinks([c for c in cats if c not in EQUIP_CATS and c != "TAMİR"]) + fq,
        [STORE_LD, fld])

# 7) Züccaciye ("uygun züccaciye", "toptan züccaciye", "ümraniye/dudullu züccaciye")
sec, nz = "", 0
for c in ZUC_CATS:
    if c in bycat:
        nz += len(bycat[c])
        sec += f'<h2><a href="/kategori/{CS[c]}/">{esc(c)}</a> <small>({len(bycat[c])} ürün)</small></h2><ul class="g">' + "".join(card(x) for x in bycat[c][:8]) + "</ul>"
fq, fld = faq([
    ("Toptan züccaciye satıyor musunuz?", "Evet. Porselen ve thermoset tabaklar 12'li paketlerle, çatal-kaşık-bıçak düzineyle satılır; çok adetli alımda WhatsApp'tan fiyat isteyin."),
    ("Ev için de alabilir miyim?", "Evet, herkese aynı fiyatla satıyoruz; tek ürün de alabilirsiniz (tabaklar 12'li pakettir)."),
    ("Mağazanız nerede?", f"{ADDR}, Dudullu'nun hemen yanında."),
])
landing("/zuccaciye/",
        f"Uygun Züccaciye – Porselen Tabak, Bardak, Çatal Kaşık, Tepsi | Dudullu, Ümraniye | {NAME}",
        f"Uygun züccaciye: porselen ve thermoset tabak, bardak, fincan, çatal-kaşık-bıçak, tepsi ve sofra aksesuarları; {nz} ürün. "
        f"Toptan ve perakende, Dudullu/Ümraniye mağazası.",
        "Uygun züccaciye",
        f'<p class="in">Uygun fiyatlı züccaciye arıyorsanız: Güral Porselen ve Külsan thermoset tabaklar, Gültaş melamin, bardak, fincan, '
        f'sürahi, çatal-kaşık-bıçak takımları, tepsi, tuzluk, peçetelik ve saklama kapları dahil {nz} ürün. Restoran ve kafeler için '
        f'toptan, ev için perakende satıyoruz. Fiyatlar KDV hariçtir; çatal-kaşık-bıçak fiyatları düzine, porselen ve thermoset tabaklar 12\'li pakettir.</p>'
        + CTA + sec + "<h2>Diğer kategoriler</h2>" + catlinks([c for c in cats if c not in ZUC_CATS and c != "TAMİR"]) + fq,
        [STORE_LD, fld])

# Açılış sayfaları birbirine bağlanır
lnk = '<h2>İlgili sayfalar</h2><ul class="ct">' + "".join(f'<li><a href="{u}">{esc(h)}</a></li>' for u, h in LANDING) + "</ul>"
out = [(u, s.replace("</div></main>", lnk + "</div></main>", 1) if u in dict(LANDING) else s) for u, s in out]

# ---------- eski ürün adresleri ----------
# Kalkan ya da adı değişen ürünün eski /urun/<slug>/ adresi 404 olmasın: aynı kodlu ürün
# varsa ona, yoksa son bilinen kategorisine, o da yoksa ana sayfaya yönlendiren noindex sayfa.
EJ = os.path.join(ROOT, "tools", "eski_urunler.json")
eski = json.load(open(EJ, encoding="utf-8")) if os.path.exists(EJ) else {}
udir = os.path.join(ROOT, "urun")
if os.path.isdir(udir):
    for s in os.listdir(udir):
        f = os.path.join(udir, s, "index.html")
        if os.path.exists(f) and "noindex" not in read(f)[:3000]:
            m = re.search(r'class="cr">.*?href="/kategori/([^/"]+)/"', read(f))
            if m:
                eski[s] = m.group(1)
cur = {p["slug"] for p in P}
byid = {p["slug"].split("-", 1)[0]: p["url"] for p in P}
catslugs = set(CS.values())


def yonlendir(hedef):
    h = esc(SITE + hedef)
    return (f'<!doctype html><html lang="tr"><head><meta charset="utf-8"><title>{NAME}</title>'
            f'<meta name="robots" content="noindex,follow"><link rel="canonical" href="{h}">'
            f'<meta http-equiv="refresh" content="0; url={h}"></head><body>'
            f'<p>Bu ürün sayfası taşındı: <a href="{h}">{h}</a></p>'
            f'<script>location.replace({json.dumps(hedef)})</script></body></html>\n')


yon = []
for s, cs in sorted(eski.items()):
    if s in cur:
        continue
    hedef = byid.get(s.split("-", 1)[0]) or ("/kategori/" + cs + "/" if cs in catslugs else "/")
    yon.append(("/urun/" + s + "/", yonlendir(hedef)))
json.dump(dict(sorted(eski.items())), open(EJ, "w", encoding="utf-8"), ensure_ascii=False, indent=0)

# ---------- yaz ----------
for d in ("urun", "kategori"):
    shutil.rmtree(os.path.join(ROOT, d), ignore_errors=True)
for u, s in out + yon:
    write(u.strip("/") + "/index.html", s)

urls = [("/", "1.0")] + [(u, "0.9") for u, _ in LANDING] + [("/kategori/" + CS[c] + "/", "0.8") for c in cats] + [(p["url"], "0.6") for p in P]
write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
      + "".join(f"<url><loc>{SITE}{u}</loc></url>\n" for u, pr in urls) + "</urlset>\n")
write("robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n")
if not os.path.exists(os.path.join(ROOT, ".nojekyll")):
    write(".nojekyll", "")

# index.html: "Tüm ürün listesi" bölümü bağlantılı
parts = []
for c in cats:
    items = "".join(f'<li><a href="{p["url"]}">{esc(full(p))}{(" – " + esc(p["kod"])) if p["kod"] else ""}</a>'
                    + (f" – {tl(p['fiyat'])} + KDV" if p["fiyat"] > 0 else "") + "</li>" for p in bycat[c])
    parts.append(f'<h2><a href="/kategori/{CS[c]}/">{esc(c)}</a></h2><ul>{items}</ul>')
m = re.search(r'(<details class="all"><summary>.*?</summary>)(.*?)(</details>)', INDEX, re.S)
new = INDEX[:m.start()] + m.group(1) + "".join(parts) + m.group(3) + INDEX[m.end():]
if new != INDEX:
    open(os.path.join(ROOT, "index.html"), "w", encoding="utf-8", newline="").write(new)
print(f"{len(P)} ürün, {len(cats)} kategori sayfası, sitemap {len(urls)} adres, {len(yon)} eski adres yönlendirmesi")
