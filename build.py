#!/usr/bin/env python3
"""Builds the whole site from data/site.json into _site/.

Every property fact lives in data/site.json and nowhere else. To mark a property
leased, set its "status" to "leased" and update "last_updated"; every page, table,
flyer, structured-data block, llms.txt and marketplace listing follows.
Statuses: available, coming, leased.
"""
import html, json, os, shutil, sys
from urllib.parse import quote

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "_site")
D = json.load(open(os.path.join(ROOT, "data", "site.json"), encoding="utf-8"))
C, P = D["company"], D["properties"]
URL = C["url"]
ORG = URL + "/#organization"
e = html.escape
STATUS = {"available": "Available", "coming": "Coming available", "leased": "Leased - not available"}
CITY = f'{C["locality"]}, {C["region"]}'
MAIN, SECOND = C["contacts"][0], C["contacts"][1]


def money(v): return f"${v:,.2f}"
def is_open(p): return p["status"] != "leased"
def canon(p): return f'{URL}/{p["slug"]}/'
def inquire_url(p): return f'{URL}/inquire/{p["slug"]}/'
def cityzip(p): return f'{CITY} {p["zip"]}'.strip()
def address(p): return f'{p["street"]}, {cityzip(p)}'
def nice(d):
    y, m, dd = d.split("-")
    return ["January","February","March","April","May","June","July","August","September","October","November","December"][int(m)-1] + f" {int(dd)}, {y}"


def size(p):
    if "size_sf" in p: return f'{p["size_sf"]:,} SF'
    if "size_acres" in p: return f'{p["size_acres"]} acres'
    return p["size_text"]


def availability(p):
    return {"available": "Available", "leased": STATUS["leased"],
            "coming": "Coming available. The space is occupied now and no move-in date has been set."}[p["status"]]


def headline(p):
    """Type, deal, size, city, state and ZIP in plain words."""
    if not is_open(p): return f'{p["name"]}: {size(p)} {p["property_type"]} in {cityzip(p)} (Leased - not available)'
    return f'{p["name"]}: {size(p)} {p["property_type"]} {p["deal"].replace("for lease","for Lease").replace("for sale","for Sale")} in {cityzip(p)}'


def people(p):
    if p["contact"] == "company":
        return [dict(MAIN, company=C["name"]), dict(SECOND, company=C["name"])]
    if p["contact"] in D["brokers"]:
        b = D["brokers"][p["contact"]]
        return [dict(x, company=b["company"]) for x in b["people"]]
    return []


def mailto(p):
    a, b = people(p)[:2]
    body = f'Hello,\r\n\r\nI am interested in {address(p)}.\r\n\r\nCompany:\r\nIntended use:\r\nMove-in date:\r\nPhone:\r\n'
    return f'mailto:{a["email"]}?cc={b["email"]}&subject={quote("Inquiry: " + address(p))}&body={quote(body)}'


def call_label(): return "Call or text" if C["phone_accepts_texts"] else "Call"


def facts(p):
    """The property facts table: one fact per row, confirmed facts only."""
    r = [("Status", STATUS[p["status"]]), ("Address", address(p))]
    if p.get("park"): r.append(("Industrial park", p["park"]))
    r += [("Property type", p["property_type"]), ("Offered", p["deal"][0].upper() + p["deal"][1:])]
    if p.get("offered_as"): r.append(("Offered as", p["offered_as"]))
    r.append(("Size", size(p) if "size_sf" not in p else f'{p["size_sf"]:,} square feet'))
    if p.get("building_sf"): r.append(("Total building size", f'{p["building_sf"]:,} square feet'))
    if p.get("lot_acres"): r.append(("Site size", f'{p["lot_acres"]} acres'))
    if is_open(p) and p.get("rent_sf_year"):
        n, s = p["rent_sf_year"], p["size_sf"]
        r += [("Asking rent", f"{money(n)} per square foot per year"),
              ("Lease type", p["lease_type"]),
              ("Estimated taxes, insurance and maintenance", f'{money(p["nnn_sf_year"])} per square foot per year, paid by the tenant in addition to rent'),
              ("Asking rent for the full space", f"${n*s:,.0f} per year, before taxes, insurance and maintenance")]
    r.append(("Availability", availability(p)))
    if p.get("clear_height_ft"): r.append(("Clear height", f'{p["clear_height_ft"]} feet'))
    if p.get("loading"): r.append(("Loading", p["loading"]))
    r += [tuple(x) for x in p["extra_facts"]]
    if p.get("highway"): r.append(("Highway access", p["highway"]))
    if p.get("uses"): r.append(("Suitable uses", p["uses"]))
    if p.get("brokers_welcome"): r.append(("Tenant brokers", "Welcome"))
    for i, x in enumerate(people(p) if is_open(p) else []):
        r.append(("Contact" if i == 0 else "Second contact", f'{x["name"]}, {x["company"]}, {x["phone"]}, {x["email"]}'))
    return r


def summary(p):
    """Opening paragraph. Written to stand alone when quoted."""
    if not is_open(p):
        return f'{address(p)} is a {size(p)} {p["property_type"].lower()} property owned by {C["name"]}. It is leased and not available.'
    where = f' in {p["park"]}' if p.get("park") else ""
    if p["group"] == "warehouse":
        s = (f'{address(p)} is a {p["size_sf"]:,} SF warehouse for lease{where}, with {p["clear_height_ft"]}-foot clear height and truck loading docks. '
             f'The asking rent is {money(p["rent_sf_year"])} per SF per year, {p["lease_type"]}, plus an estimated {money(p["nnn_sf_year"])} per SF per year for taxes, insurance and maintenance. ')
        s += {"available": "It is available now.", "coming": "It is coming available: the space is occupied now and no move-in date has been set."}[p["status"]]
        return s
    if p["group"] == "building":
        x = dict(map(tuple, p["extra_facts"]))
        return (f'{address(p)} is a {p["size_sf"]:,} SF flex and industrial building for lease on {p["lot_acres"]} acres{where}. '
                f'It has {p["clear_height_ft"]}-foot clear height and {x["Power"]} power, and was built in {x["Year built"]}. It can be leased whole or as two suites.')
    s = f'{address(p)}: {size(p).lower() if "size_text" in p else size(p)} of {p["property_type"].lower()} {p["deal"]}{where}. ' if "size_text" not in p else f'The {p["name"]} are {p["size_text"].lower()} of land on {address(p)}, {p["deal"]}. '
    return s + f'Suited to {p["uses"][0].lower() + p["uses"][1:]}' + (f' {p["highway"]}' if p.get("highway") else "")


def inquire_sentence(p, linked=False):
    if p["contact"] == "land_broker_pending":
        return "A listing broker represents this property. The broker's name and contact details will be added to this page."
    a = people(p)[0]
    ph = f'<a href="tel:{a["phone_e164"]}">{a["phone"]}</a>' if linked else a["phone"]
    em = f'<a href="{e(mailto(p))}">{a["email"]}</a>' if linked else a["email"]
    s = f'How to inquire: contact {a["name"]} of {a["company"]} at {ph} or {em}'
    if p["contact"] == "company":
        u = f'<a href="{inquire_url(p)}">{inquire_url(p)}</a>' if linked else inquire_url(p)
        s += f', or use {u}'
    return s + "."


def faq(p):
    if not is_open(p) or p["contact"] != "company": return []
    n, x, s = p["rent_sf_year"], p["nnn_sf_year"], p["size_sf"]
    a = MAIN
    return [
        ("What is the asking rent?", f'{money(n)} per square foot per year, NNN. For {s:,} SF that is ${n*s:,.0f} per year before taxes, insurance and maintenance.'),
        ("What does the tenant pay on top of rent?", f'The lease is triple net, so the tenant also pays property taxes, insurance and maintenance. These are estimated at {money(x)} per square foot per year, or ${x*s:,.0f} per year for {s:,} SF.'),
        ("When is it available?", availability(p)),
        ("Can I lease part of the space?", f'No. The {s:,} SF is offered to one tenant.'),
        ("How do I arrange a tour?", f'Call {a["name"]} at {a["phone"]} or email {a["email"]}.'),
        ("Do you work with tenant brokers?", "Yes. We work with tenant representation brokers and with companies that come to us directly."),
        ("Who will I be dealing with?", f'{C["name"]} owns and manages the building. No listing broker is involved.'),
    ]


def ld_listing(p):
    a = {"@type": "PostalAddress", "streetAddress": p["street"], "addressLocality": C["locality"], "addressRegion": C["region"], "addressCountry": "US"}
    if p["zip"]: a["postalCode"] = p["zip"]
    skip = {"Status", "Address", "Contact", "Second contact"}
    place = {"@type": "Place", "name": p["name"], "address": a,
             "additionalProperty": [{"@type": "PropertyValue", "name": k, "value": v} for k, v in facts(p) if k not in skip]}
    o = {"@type": "RealEstateListing", "@id": canon(p) + "#listing", "url": canon(p), "name": headline(p), "description": summary(p),
         "dateModified": p["last_updated"], "about": place, "provider": {"@id": ORG}}
    if p["photos"]: o["image"] = [f'{URL}/assets/img/{x["file"]}' for x in p["photos"]]
    if is_open(p):
        of = {"@type": "Offer", "url": canon(p), "description": f'{p["deal"][0].upper()+p["deal"][1:]}. {availability(p)}'}
        if p["deal"] == "for lease": of["businessFunction"] = "http://purl.org/goodrelations/v1#LeaseOut"
        if p["status"] == "available": of["availability"] = "https://schema.org/InStock"
        if p.get("rent_sf_year"):
            of["priceSpecification"] = {"@type": "UnitPriceSpecification", "price": p["rent_sf_year"], "priceCurrency": "USD", "unitText": "square foot per year, NNN"}
        if p["contact"] == "company": of["offeredBy"] = {"@id": ORG}
        o["offers"] = of
    return o


def ld_org():
    return {"@type": "Organization", "@id": ORG, "name": C["name"], "url": URL + "/", "logo": URL + "/assets/logo.svg", "telephone": C["phone_e164"], "email": MAIN["email"],
            "address": {"@type": "PostalAddress", "addressLocality": C["locality"], "addressRegion": C["region"], "postalCode": C["postal_code"], "addressCountry": "US"},
            "contactPoint": [{"@type": "ContactPoint", "name": x["name"], "contactType": "leasing", "telephone": x["phone_e164"], "email": x["email"]} for x in C["contacts"]]}


def crumbs(trail):
    return {"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": u} for i, (n, u) in enumerate(trail)]}


def table(rows, cls="facts"):
    return f'<table class="{cls}"><tbody>' + "".join(f'<tr><th scope="row">{e(str(k))}</th><td>{e(str(v))}</td></tr>' for k, v in rows) + "</tbody></table>"


NAV = [("Warehouses for lease", "/"), ("All available", "/available-properties/"), ("Track record", "/track-record/"), ("About", "/about/"), ("Contact", "/contact/")]
PAGES = []


def page(path, title, desc, body, graph, lastmod, image=None, index=True):
    full = URL + path
    img = f'<meta property="og:image" content="{URL}/assets/img/{image}">' if image else ""
    nav = "".join(f'<a href="{u}"{" aria-current=page" if u == path else ""}>{n}</a>' for n, u in NAV)
    doc = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{full}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{full}">
<meta property="og:type" content="website">
{img}
<link rel="icon" type="image/svg+xml" href="/assets/logo.svg">
<link rel="stylesheet" href="/assets/style.css">
<script type="application/ld+json">{json.dumps({"@context": "https://schema.org", "@graph": [ld_org()] + graph}, ensure_ascii=False).replace("</", "<\\/")}</script>
</head>
<body>
<header class="top">
<p class="brand"><a href="/"><img src="/assets/logo.svg" alt="" width="36" height="36"> {C["name"]}</a></p>
<p class="reach">{call_label()} <a href="tel:{C["phone_e164"]}">{C["phone"]}</a> or email <a href="mailto:{MAIN["email"]}">{MAIN["email"]}</a></p>
<nav aria-label="Main">{nav}</nav>
</header>
<main>
{body}
</main>
<footer>
<p><strong>{C["name"]}</strong><br>{CITY} {C["postal_code"]}<br><a href="tel:{C["phone_e164"]}">{C["phone"]}</a><br><a href="mailto:{MAIN["email"]}">{MAIN["email"]}</a></p>
</footer>
{C["analytics_html"]}
</body>
</html>
'''
    write(path.strip("/") + "/index.html" if path != "/" else "index.html", doc)
    if index: PAGES.append((full, lastmod))


def write(rel, text):
    f = os.path.join(OUT, rel); os.makedirs(os.path.dirname(f), exist_ok=True)
    open(f, "w", encoding="utf-8").write(text)


def redirect(rel, to):
    write(rel, f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Page moved</title><link rel="canonical" href="{URL}{to}"><meta http-equiv="refresh" content="0; url={to}"></head><body><p>This page has moved to <a href="{to}">{URL}{to}</a>.</p></body></html>\n')


def photo(x):
    from PIL import Image
    w, h = Image.open(os.path.join(ROOT, "assets", "img", x["file"])).size
    return f'<figure><img src="/assets/img/{x["file"]}" alt="{e(x["alt"])}" width="{w}" height="{h}" loading="lazy"><figcaption>{e(x["caption"])}</figcaption></figure>'


def compare(ps, warehouses_only=False):
    cols = [("Property", None), ("Status", lambda p: STATUS[p["status"]]), ("Type", lambda p: p["property_type"]), ("Size", size)]
    if not warehouses_only: cols.append(("Offered", lambda p: p["deal"][0].upper() + p["deal"][1:]))
    cols += [("Asking rent" if warehouses_only else "Asking price or rent", lambda p: f'{money(p["rent_sf_year"])}/SF/yr NNN' if p.get("rent_sf_year") and is_open(p) else "Not published"),
             ("Clear height", lambda p: f'{p["clear_height_ft"]} ft' if p.get("clear_height_ft") else ("Not applicable" if p["group"] == "land" else "Not published"))]
    if warehouses_only:
        cols.insert(6, ("Est. taxes, insurance, maintenance", lambda p: f'{money(p["nnn_sf_year"])}/SF/yr'))
        cols.append(("Loading", lambda p: p["loading"]))
    h = "".join(f"<th scope=col>{n}</th>" for n, _ in cols)
    b = "".join("<tr>" + f'<th scope="row"><a href="/{p["slug"]}/">{e(p["name"])}</a><br><span>{e(cityzip(p))}</span></th>' + "".join(f'<td data-label="{e(n)}">{e(f(p))}</td>' for n, f in cols[1:]) + "</tr>" for p in ps)
    return f'<table class="compare"><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table>'


def build_property(p):
    parts = [f'<p class="crumbs"><a href="/available-properties/">Available properties</a> / {e(p["name"])}</p>', f"<h1>{e(headline(p))}</h1>",
             f'<p class="status {p["status"]}">Status: {STATUS[p["status"]]}</p>', f'<p class="updated">Last updated: {nice(p["last_updated"])}</p>',
             f'<p class="lead">{e(summary(p))}</p>']
    if is_open(p):
        parts.append(f"<p>{inquire_sentence(p, True)}</p>")
        if p["contact"] == "company":
            parts.append(f'<p><a class="button" href="{e(mailto(p))}">Email to request a tour</a></p>')
    parts += ["<h2>Property facts</h2>", table(facts(p))]
    if p["miles"]:
        parts += ["<h2>Location</h2>"]
        if p.get("highway"): parts.append(f"<p>{e(p['highway'])}</p>")
        parts += [table([(k, f"{v} miles") for k, v in p["miles"].items()], "facts miles"),
                  "<p class=note>Driving distances by road to city centers and airports, calculated with OpenStreetMap routing data.</p>"]
    if p.get("uses") and is_open(p): parts += ["<h2>Suitable uses</h2>", f"<p>{e(p['uses'])}</p>"]
    if p["photos"]: parts += ["<h2>Photos</h2>"] + [photo(x) for x in p["photos"]]
    q = faq(p)
    if q: parts += ["<h2>Questions tenants ask</h2>"] + [f"<h3>{e(a)}</h3><p>{e(b)}</p>" for a, b in q]
    if is_open(p) and p["contact"] == "company":
        parts += ["<h2>Flyer</h2>", f'<p><a href="/flyers/{p["slug"]}.pdf">Download the {e(p["name"])} flyer (PDF)</a>. Every fact in it is also on this page.</p>']
    g = [ld_listing(p), crumbs([("Available properties", URL + "/available-properties/"), (p["name"], canon(p))])]
    if q: g.append({"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": a, "acceptedAnswer": {"@type": "Answer", "text": b}} for a, b in q]})
    page(f'/{p["slug"]}/', headline(p), summary(p)[:300], "\n".join(parts), g, p["last_updated"], p["photos"][0]["file"] if p["photos"] else None)


def build_inquire(p):
    a, b = people(p)[:2]
    if C["form_endpoint"]:
        form = f'<form action="{e(C["form_endpoint"])}" method="post"><input type="hidden" name="_subject" value="{e("Inquiry: " + address(p))}">'
        note = f"Your message goes to {a['name']} and {b['name']}."
    else:
        form = f'<form action="mailto:{a["email"]}?cc={b["email"]}&amp;subject={quote("Inquiry: " + address(p))}" method="post" enctype="text/plain">'
        note = f"Sending opens your email app with the message filled in, addressed to {a['name']} and {b['name']}."
    form += '<label>Name<input name="Name" autocomplete="name" required></label><label>Email or phone<input name="Email or phone" required></label><label>Message<textarea name="Message" rows="4" required></textarea></label><label>How did you find us? (optional)<input name="How did you find us"></label><button class="button" type="submit">Send inquiry</button></form>'
    body = f'''<h1>Inquire about {e(address(p))}</h1>
<p class="status {p["status"]}">Status: {STATUS[p["status"]]}</p>
<p class="lead">{e(summary(p))}</p>
<p>{call_label()} {a["name"]} at <a href="tel:{a["phone_e164"]}">{a["phone"]}</a>, or email <a href="{e(mailto(p))}">{a["email"]}</a>. You can also reach {b["name"]} at <a href="tel:{b["phone_e164"]}">{b["phone"]}</a> or <a href="mailto:{b["email"]}">{b["email"]}</a>.</p>
{form}
<p class="note">{note}</p>
<p><a href="/{p["slug"]}/">See all facts about {e(p["name"])}</a></p>'''
    page(f'/inquire/{p["slug"]}/', f'Inquire: {address(p)}', f'Contact {a["name"]} about {address(p)}. {a["phone"]}, {a["email"]}.', body, [], p["last_updated"])


def flyer(p):
    from fpdf import FPDF
    f = FPDF(format="Letter"); f.set_title(headline(p)); f.set_author(C["name"]); f.set_margins(16, 14); f.set_auto_page_break(True, 12); f.add_page()
    f.set_font("Helvetica", "B", 11); f.set_text_color(94, 75, 120); f.cell(0, 6, C["name"], new_x="LMARGIN", new_y="NEXT")
    f.set_font("Helvetica", "B", 17); f.set_text_color(42, 39, 51); f.multi_cell(0, 8, headline(p), align="L", new_x="LMARGIN", new_y="NEXT")
    f.set_font("Helvetica", "", 10); f.ln(1); f.multi_cell(0, 5, f'Status: {STATUS[p["status"]]}. Last updated: {nice(p["last_updated"])}.', new_x="LMARGIN", new_y="NEXT"); f.ln(1)
    f.multi_cell(0, 5, summary(p), align="L", new_x="LMARGIN", new_y="NEXT"); f.ln(2)
    if p["photos"]:
        f.image(os.path.join(ROOT, "assets", "img", p["photos"][0]["file"]), x=16, w=98); f.ln(3)
    f.set_font("Helvetica", "", 9)
    with f.table(col_widths=(32, 68), line_height=4.6, first_row_as_headings=False, text_align="LEFT") as t:
        for k, v in facts(p):
            r = t.row(); r.cell(k); r.cell(str(v))
    f.ln(3); f.set_font("Helvetica", "B", 10); f.multi_cell(0, 5, inquire_sentence(p), align="L", new_x="LMARGIN", new_y="NEXT")
    f.multi_cell(0, 5, canon(p), new_x="LMARGIN", new_y="NEXT")
    os.makedirs(os.path.join(OUT, "flyers"), exist_ok=True); f.output(os.path.join(OUT, "flyers", p["slug"] + ".pdf"))


def listing_copy(p):
    a, b = people(p)[:2]
    desc = summary(p) + " " + p["highway"] + " Suited to " + p["uses"][0].lower() + p["uses"][1:] + " Tenant brokers welcome. Offered directly by the owner. Full facts: " + canon(p)
    base = [("Property name", f'{p["name"]}, {p["park"]}'), ("Street address", p["street"]), ("City, state, ZIP", cityzip(p)), ("Property type", "Industrial"), ("Subtype", "Warehouse / Distribution"),
            ("Transaction", "For lease"), ("Building size", f'{p.get("building_sf", p["size_sf"]):,} SF'), ("Space available", f'{p["size_sf"]:,} SF'), ("Divisible", "No"),
            ("Asking rent", f'{money(p["rent_sf_year"])} per SF per year'), ("Lease type", "NNN"), ("Estimated expenses", f'{money(p["nnn_sf_year"])} per SF per year'),
            ("Availability", availability(p)), ("Clear height", f'{p["clear_height_ft"]} ft'), ("Loading", p["loading"]), ("Headline", headline(p)), ("Description", desc),
            ("Website", canon(p)), ("Company", C["name"]), ("Contact 1", f'{a["name"]}, {a["phone"]}, {a["email"]}'), ("Contact 2", f'{b["name"]}, {b["phone"]}, {b["email"]}'), ("Flyer", f'{URL}/flyers/{p["slug"]}.pdf')]
    return "\n".join(f"**{k}:** {v}\n" for k, v in base)


def main():
    if os.path.isdir(OUT): shutil.rmtree(OUT)
    shutil.copytree(os.path.join(ROOT, "assets"), os.path.join(OUT, "assets"))
    shutil.copy(os.path.join(ROOT, "CNAME"), OUT); open(os.path.join(OUT, ".nojekyll"), "w").close()
    newest = max(p["last_updated"] for p in P)
    wh = [p for p in P if p["group"] == "warehouse"]; openp = [p for p in P if is_open(p)]
    openwh = [p for p in wh if is_open(p)]; closed = [p for p in P if not is_open(p)]
    for p in P: build_property(p)
    for p in P:
        if p["contact"] == "company":
            if is_open(p): build_inquire(p); flyer(p)
            else: redirect(f'inquire/{p["slug"]}/index.html', f'/{p["slug"]}/')

    # Home: the warehouses, and nothing else competing with them
    if openwh:
        sizes = " and ".join(f'{p["size_sf"]:,} SF' for p in openwh)
        h1 = f'Warehouse{"s" if len(openwh) > 1 else ""} for Lease in {CITY} {C["postal_code"]}: {sizes}'
        lead = f'{C["name"]} has {"two warehouses" if len(openwh) == 2 else str(len(openwh)) + " warehouse"} for lease in {openwh[0]["park"]}, {CITY} {C["postal_code"]}, near I-35 and Loop 363: ' + "; ".join(f'{p["name"]} ({p["size_sf"]:,} SF, {STATUS[p["status"]].lower()})' for p in openwh) + ". We own and manage the buildings, so you deal with the landlord directly."
        body = [f"<h1>{h1}</h1>", f'<p class="lead">{e(lead)}</p>', compare(openwh, True)]
        for p in openwh:
            body += [f'<h2><a href="/{p["slug"]}/">{e(address(p))}</a></h2>', f'<p class="status {p["status"]}">Status: {STATUS[p["status"]]}</p>', f"<p>{e(summary(p))}</p>", f"<p>{inquire_sentence(p, True)}</p>", f'<p><a class="button" href="{e(mailto(p))}">Email to request a tour</a> <a href="/{p["slug"]}/">All facts, photos and flyer</a></p>']
        body.append(photo(openwh[0]["photos"][0]))
    else:
        h1 = f"Industrial Property in {CITY} {C['postal_code']}"; lead = "Our warehouses are leased. Other properties are listed below."; body = [f"<h1>{h1}</h1>", f"<p class=lead>{lead}</p>"]
    others = [p for p in openp if p["group"] != "warehouse"]
    body += ["<h2>Also available in Temple</h2>", compare(others), '<p><a href="/available-properties/">Compare all available properties</a></p>']
    page("/", h1, lead[:300], "\n".join(body), [{"@type": "WebSite", "@id": URL + "/#website", "url": URL + "/", "name": C["name"], "publisher": {"@id": ORG}},
         {"@type": "ItemList", "name": h1, "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": canon(p), "name": headline(p)} for i, p in enumerate(openwh)]}], newest, openwh[0]["photos"][0]["file"] if openwh else None)

    title = f"Available Industrial Properties in {CITY}: Warehouses, Buildings and Land"
    page("/available-properties/", title, f"All {len(openp)} properties {C['name']} has available in {CITY}, in one table with size, status, rent and terms.",
         f"<h1>{title}</h1><p class=updated>Last updated: {nice(newest)}</p><p class=lead>{C['name']} has {len(openp)} properties available in {CITY}. Select a property for its full facts.</p>" + compare(openp),
         [{"@type": "ItemList", "name": title, "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": canon(p), "name": headline(p)} for i, p in enumerate(openp)]}], newest)

    done = [dict(x) for x in D["leased"]] + [{"name": p["name"], "park": p.get("park", ""), "size_sf": p["size_sf"], "type": p["property_type"]} for p in closed if "size_sf" in p]
    tot = sum(x["size_sf"] for x in done)
    rows = "".join(f'<tr><th scope="row">{e(x["name"])}<br><span>{e(x["park"])}</span></th><td data-label="Status">{STATUS["leased"]}</td><td data-label="Type">{e(x["type"])}</td><td data-label="Size">{x["size_sf"]:,} SF</td></tr>' for x in done)
    page("/track-record/", f"Leased Industrial Buildings in {CITY}: {C['name']} Track Record", f"{tot:,} SF of leased industrial and office space owned by {C['name']} in {CITY}. None of it is available.",
         f'<h1>Track Record: {tot:,} SF Leased in {CITY}</h1><p class="lead">These spaces are leased and not available. They are listed to show what we own and manage. For open space, see <a href="/available-properties/">available properties</a>.</p><table class="compare"><thead><tr><th scope=col>Property</th><th scope=col>Status</th><th scope=col>Type</th><th scope=col>Size</th></tr></thead><tbody>{rows}</tbody></table>'
         + photo({"file": "range-road-industrial-park-aerial-temple-tx.jpg", "alt": "Aerial view of Range Road Industrial Park, Temple, TX", "caption": "Range Road Industrial Park, five buildings."})
         + photo({"file": "2002-w-scott-blvd-exterior-temple-tx.jpg", "alt": "Front exterior of the leased office building at 2002 W Scott Blvd, Temple, TX", "caption": "2002 W Scott Blvd, a 12,000 SF office building. Leased - not available."}), [], newest)

    total = sum(x["size_sf"] for x in D["leased"]) + sum(p["size_sf"] for p in P if "size_sf" in p)
    page("/about/", f"About {C['name']}: Industrial Landlord in {CITY}", f"{C['name']} owns and manages {total:,} SF of industrial, warehouse and office space in {CITY}.",
         f'<h1>About {C["name"]}</h1><p class="lead">{C["name"]} owns and manages industrial, warehouse and office buildings in {CITY}. The buildings listed on this site total {total:,} SF, and {tot:,} SF of that is leased.</p>'
         + table([("Company", C["name"]), ("Location", f'{CITY} {C["postal_code"]}'), ("Building space on this site", f"{total:,} SF"), ("Leased", f"{tot:,} SF"), ("Phone", C["phone"]), ("Email", MAIN["email"])])
         + "<h2>Who you will talk to</h2>" + "".join(f'<p><strong>{x["name"]}</strong>, {x["role"].lower()}. <a href="tel:{x["phone_e164"]}">{x["phone"]}</a>, <a href="mailto:{x["email"]}">{x["email"]}</a></p>' for x in C["contacts"])
         + '<p>We work with tenant representation brokers as well as companies that contact us directly. See our <a href="/track-record/">leased buildings</a>.</p>', [], newest)

    page("/contact/", f"Contact {C['name']}, {CITY}", f"Call {MAIN['name']} at {MAIN['phone']} or {SECOND['name']} at {SECOND['phone']}.",
         f"<h1>Contact {C['name']}</h1>" + "".join(f'<h2>{x["name"]}</h2><p>{x["role"]}<br>{call_label()} <a href="tel:{x["phone_e164"]}">{x["phone"]}</a><br>Email <a href="mailto:{x["email"]}">{x["email"]}</a></p>' for x in C["contacts"])
         + "<h2>Inquire about a warehouse</h2><ul>" + "".join(f'<li><a href="/inquire/{p["slug"]}/">{e(address(p))}, {size(p)}</a></li>' for p in openwh) + "</ul><p>It helps to include your company name, the space you need, your intended use and your move-in date. If you have a broker, bring them in.</p>", [], newest)

    redirect("properties.html", "/available-properties/"); redirect("contact.html", "/contact/")
    redirect("warehouse-space-temple-tx/index.html", "/"); redirect("industrial-land-temple-tx/index.html", "/available-properties/")
    write("404.html", f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Page not found | {C["name"]}</title><link rel="stylesheet" href="/assets/style.css"></head><body><main><h1>Page not found</h1><p>See <a href="/available-properties/">available properties</a> or call <a href="tel:{C["phone_e164"]}">{C["phone"]}</a>.</p></main></body></html>')

    bots = ["GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-SearchBot", "Claude-User", "PerplexityBot", "Perplexity-User", "Googlebot", "Bingbot", "*"]
    write("robots.txt", "\n".join(f"User-agent: {b}\nAllow: /\n" for b in bots) + f"\nSitemap: {URL}/sitemap.xml\n")
    write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(f"<url><loc>{u}</loc><lastmod>{d}</lastmod></url>\n" for u, d in PAGES) + "</urlset>\n")
    ll = [f"# {C['name']}", "", f"> {C['name']} owns and manages industrial property in {CITY}. Contact: {MAIN['name']}, {C['phone']}, {MAIN['email']}.", ""]
    for t, ps in [("Warehouses for lease", openwh), ("Other available property", others), ("Leased - not available", closed)]:
        if ps: ll += [f"## {t}", ""] + [f"- [{p['name']}]({canon(p)}): {summary(p)}" for p in ps] + [""]
    ll += ["## Company", "", f"- [Available properties]({URL}/available-properties/)", f"- [Track record]({URL}/track-record/)", f"- [About]({URL}/about/)", f"- [Contact]({URL}/contact/)", ""]
    write("llms.txt", "\n".join(ll))

    # Marketplace copy is written beside the source, not published on the site
    out = os.path.join(ROOT, "marketplace-listings"); os.makedirs(out, exist_ok=True)
    for old in os.listdir(out): os.remove(os.path.join(out, old))
    for p in wh:
        text = f"# Marketplace listing: {address(p)}\n\nGenerated by build.py from data/site.json. Do not edit by hand.\n\n"
        text += listing_copy(p) if is_open(p) else f'{STATUS["leased"]}. Remove or mark this listing leased on every platform today.\n'
        open(os.path.join(out, p["slug"] + ".md"), "w", encoding="utf-8").write(text)
    print(f"Built {len(PAGES)} pages")


if __name__ == "__main__": main()
