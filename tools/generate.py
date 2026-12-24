#!/usr/bin/env python3
"""Generate the static 109 Dental HTML pages. Run from repo root: python3 tools/generate.py"""

import argparse
import json
import re
from xml.etree import ElementTree as ET
from pathlib import Path
import hashlib
from launch_content import EXTRA_PAGES, SERVICE_ADDITIONS, CDCP_FAQS, CDCP_BODY
from audit_content import RETAINED_PAGES
from patient_guides import Guide, NEW_GUIDES
EXTRA_PAGES = EXTRA_PAGES + RETAINED_PAGES

ROOT = Path(__file__).resolve().parents[1]
CANON = "https://109dental.ca"
PREVIEW = True
GENERATED_PATHS = []
SOURCE_ROOT = ROOT


def u(path: str) -> str:
    """Site path as a <base>-relative URL."""
    if not path or path == "/":
        return "./"
    if path.startswith(("#", "tel:", "mailto:", "http://", "https://")):
        return path
    return path.lstrip("/")


def rebase_html(html: str) -> str:
    """Convert leftover path-absolute href/src to base-relative URLs."""

    def repl(match: re.Match[str]) -> str:
        attr, quote, url = match.group(1), match.group(2), match.group(3)
        if url.startswith("/") and not url.startswith("//"):
            url = "./" if url == "/" else url.lstrip("/")
        return f"{attr}={quote}{url}{quote}"

    return re.sub(r"\b(href|src)=([\"'])([^\"']+)\2", repl, html)
PHONE_DISPLAY = "(780) 435-5300"
PHONE_TEL = "+17804355300"
# Public clinic contact. Footer, contact page, and JSON-LD keep this address.
EMAIL = "dental_appointment@shaw.ca"
# Appointment form delivery only. Not the public mailto or clinic schema email.
BOOKING_EMAIL = "109dentaloffice@gmail.com"
NAP_NAME = "109 Dental"
NAP_STREET = "Suite 204, 7125 109 St NW"
NAP_CITY = "Edmonton, AB T6G 1B9"
ENTITY = (
    "109 Dental is a family dental clinic in Suite 204 at 7125 109 Street NW "
    "in Edmonton's Queen Alexandra neighbourhood, near Strathcona and the University of Alberta."
)
MAP_EMBED = "https://www.google.com/maps?q=7125+109+St+NW,+Edmonton,+AB,+Canada&amp;z=16&amp;output=embed"
MAP_LINK = (
    "https://www.google.com/maps/place/109+Dental/"
    "@53.508273,-113.5113761,15z/data=!4m6!3m5!1s0x53a021ff735aaf45:0x2c79bd58134a09ae"
    "!8m2!3d53.508273!4d-113.5113761"
)
FB = "https://www.facebook.com/109Dental"
IG = "https://www.instagram.com/109Dental"

SERVICES = [
    ("/services/family-dentistry/", "Family Dentistry"),
    ("/services/childrens-dentistry/", "Children's Dentistry"),
    ("/services/emergency-dentist/", "Emergency Dentist"),
    ("/services/wisdom-teeth/", "Wisdom Teeth"),
    ("/services/dental-implants/", "Dental Implants"),
    ("/services/cosmetic-dentistry/", "Cosmetic Dentistry"),
    ("/services/orthodontics-invisalign/", "Orthodontics & Invisalign"),
    ("/services/root-canals/", "Root Canals"),
    ("/services/crowns-bridges/", "Crowns & Bridges"),
]

# The four original articles have established URLs but no confirmed publication dates.
GUIDES = NEW_GUIDES + tuple(
    Guide(path, title, "Treatment questions", intro,
          content + f'<p class="form-note">Further reading from the <a href="{source}">American Dental Association</a>.</p>',
          "operatory.webp", "A treatment room at 109 Dental", (related,))
    for path, title, intro, content, source, _, related in EXTRA_PAGES
    if not path.startswith("/services/")
)
CARE_LABELS = {
    **dict(SERVICES), "/new-patients/": "Your first appointment",
    "/cdcp-insurance/": "CDCP and dental insurance",
    "/services/teeth-cleaning/": "Teeth cleaning", "/services/dental-checkups/": "Dental checkups",
}
FEED_LINK = '<link rel="alternate" type="application/rss+xml" title="109 Dental patient guides" href="blog/feed.xml">'

def esc(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


# Small, shared line drawings keep controls consistent without an icon font.
ICONS = {
    "calendar": '<rect x="3" y="5" width="18" height="16" rx="3"/><path d="M7 3v4m10-4v4M3 10h18m-13 5 3 3 5-5"/>',
    "phone": '<path d="M7 3H4.5C3 3 2.6 4.3 3 6a20 20 0 0 0 15 15c1.7.4 3-.1 3-1.6V17l-5-2.5-2 2a17 17 0 0 1-6.5-6.6l2-2Z"/>',
    "pin": '<path d="M20 10c0 5.6-8 12-8 12S4 15.6 4 10a8 8 0 1 1 16 0Z"/><circle cx="12" cy="10" r="2.9"/>',
    "arrow": '<path d="M3 12h18m-7-7 7 7-7 7"/>',
    "diagonal": '<path d="M5 19 19 5M6 5h13v13"/>',
    "down": '<path d="m6 9 6 6 6-6"/>',
    "menu": '<path d="M2 8h20M2 16h20"/>',
    "close": '<path d="m5 5 14 14M5 19 19 5"/>',
    "urgent": '<path d="M13 5c-3 0-4-2-7-1C2 5 2 9 4 13c1 3 2 8 4 8s1-7 4-7 2 7 4 7c1.8 0 3.4-6.6 4-9M18 2v7m-3.5-3.5h7"/>',
    "coverage": '<path d="M12 2.1c2.2 1.8 5.7 3 8.4 3.7v5.4c0 5.3-4.8 9-8.4 10.7-3.6-1.7-8.4-5.4-8.4-10.7V5.8C6.3 5.1 9.8 3.9 12 2.1Z"/><path d="m8.4 11.5 2.6 2.6 5-5"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 6v6l4 2"/>',
    "search": '<circle cx="10" cy="10" r="7"/><path d="m15 15 6 6"/>',
}


def icon(key):
    return f'<svg class="icon icon-{key}" aria-hidden="true" viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">{ICONS[key]}</svg>'


def nav_html(current: str) -> str:
    def item(href, label):
        cur = ' aria-current="page"' if current == href else ""
        return f'<li><a href="{u(href)}"{cur}>{label}</a></li>'

    links = "".join(item(href, label) for href, label in SERVICES)
    services_current = ' aria-current="page"' if current == "/services/" else ""
    return f"""
    <nav class="nav" id="site-nav" data-nav aria-label="Primary">
      <ul class="nav-list">
        {item("/about/", "Our dentists")}
        <li class="has-sub">
          <a href="{u('/services/')}"{services_current}>Services</a>
          <button type="button" data-submenu-toggle aria-expanded="false" aria-controls="care-menu" aria-label="Show services">{icon("down")}</button>
          <ul class="submenu" id="care-menu" hidden>
            {links}
            <li><a href="{u('/services/')}">All dental services {icon("arrow")}</a></li>
          </ul>
        </li>
        {item("/new-patients/", "New patients")}
        {item("/contact/", "Contact")}
      </ul>
    </nav>
    """


def footer_html() -> str:
    service_lis = "\n".join(f'<li><a href="{u(href)}">{label}</a></li>' for href, label in SERVICES)
    return f"""
<footer class="site-footer">
  <div class="container footer-grid">
    <div>
      <div class="footer-wordmark">109 <em>Dental</em></div>
      <address class="nap">
        <p>{NAP_STREET}<br>{NAP_CITY}</p>
        <p><a href="tel:{PHONE_TEL}">{PHONE_DISPLAY}</a></p>
        <p><a href="mailto:{EMAIL}">{EMAIL}</a></p>

      </address>
      <p><a href="{MAP_LINK}">Get directions {icon("diagonal")}</a></p>
      <img class="office-drawing" src="assets/109-street.svg" loading="lazy" width="540" height="200" alt="Line drawing of our building at 7125 109 Street NW">
    </div>
    <div>
      <div class="footer-title">Visit</div>
      <ul class="footer-links">
        <li><a href="{u('/')}">Home</a></li>
        <li><a href="{u('/about/')}">About</a></li>
        <li><a href="{u('/new-patients/')}">New patients</a></li>
        <li><a href="{u('/cdcp-insurance/')}">CDCP &amp; insurance</a></li>
        <li><a href="{u('/blog/')}">Patient guides</a></li>
        <li><a href="{u('/reviews/')}">Reviews</a></li>
        <li><a href="{u('/contact/')}">Contact</a></li>
        <li><a href="{u('/privacy/')}">Privacy</a></li>
        <li><a href="{u('/accessibility/')}">Accessibility</a></li>
      </ul>
    </div>
    <div>
      <div class="footer-title">Services</div>
      <ul class="footer-links">
        {service_lis}
      </ul>
    </div>
  </div>
  <div class="container footer-bottom"><span>© <span data-year>2026</span> 109 Dental</span><span>Queen Alexandra · Edmonton</span></div>
</footer>
"""


def sticky_bar() -> str:
    return f"""
<div class="sticky-bar" aria-label="Mobile contact actions">
  <a class="btn btn-secondary" href="tel:{PHONE_TEL}">{icon("phone")} Call the clinic</a>
  <a class="btn btn-primary" data-appointment href="{u('/contact/#book')}">{icon("calendar")} Book a visit</a>
</div>
"""


def booking_form(default_reason: str = "other", heading: str = "Request an appointment", *, first_visit=False) -> str:
    dentist_options = "\n    ".join(f'<option value="{slug}">{esc(name)}</option>' for slug, name, _ in DENTISTS
                                    if not first_visit or slug in FEATURED_DENTISTS)
    reason = """<input type="hidden" name="reason" value="appointment">""" if first_visit else """<label for="reason">What can we help you with? <span>(required)</span></label>
  <select id="reason" name="reason" required>
    <option value="">Please choose</option>
    <option value="appointment">Request an appointment</option>
    <option value="change">Change an appointment</option>
    <option value="call">Please call me</option>
    <option value="office">General office question</option>
  </select>"""
    comments = """<input type="hidden" name="comments" value="New patient appointment requested from the welcome page.">""" if first_visit else """<label for="comments">Comments <span>(optional)</span></label>
  <textarea id="comments" name="comments" maxlength="2000" aria-describedby="comments-help"></textarea>
  <p class="form-note" id="comments-help">Please don’t include medical, dental, insurance or other sensitive details.</p>"""
    return f"""
<form class="form-card" data-booking-form action="{u('/api/enquiry.php')}" method="POST">
  <h2>{'Request your first visit' if first_visit else 'How can we help?'}</h2>
  <p class="form-note">{'Leave your contact details and we’ll be in touch to arrange a time.' if first_visit else 'Leave a few details and our team will get in touch.'}</p>
  <input type="hidden" name="csrf" value="">
  <input type="hidden" name="request_id" value="">
  <div class="hp" aria-hidden="true"><label for="website">Website</label><input id="website" name="website" type="text" tabindex="-1" autocomplete="off"></div>
  <div class="form-fields">
  <label for="name">Your name <span>(required)</span></label>
  <input id="name" name="name" type="text" maxlength="120" required autocomplete="name">
  <div>
  <label for="phone">Phone number <span>(required)</span></label>
  <input id="phone" name="phone" type="tel" inputmode="tel" maxlength="40" required autocomplete="tel">
  </div><div>
  <label for="email">Email address <span>(required)</span></label>
  <input id="email" name="email" type="email" inputmode="email" maxlength="254" required autocomplete="email">
  </div></div>
  {reason}
  <label for="dentist">Do you have a preferred dentist? <span>(optional)</span></label>
  <select id="dentist" name="dentist" autocomplete="off">
    <option value="">No preference</option>
    {dentist_options}
  </select>
  {comments}
  <button class="btn btn-primary" type="submit" disabled>{'Send appointment request' if first_visit else 'Send enquiry'}</button>
  <p data-form-status role="status" aria-live="polite" aria-atomic="true">Preparing secure form…</p>
  <noscript><p>Please enable JavaScript to use the secure form, or contact us by phone or email below.</p></noscript>
  <p class="form-note">For urgent concerns, please call <a href="tel:{PHONE_TEL}">{PHONE_DISPLAY}</a>. Sending this form does not confirm an appointment. Our team will follow up with you.</p>
  <p class="form-note form-alternative">If you cannot send the form, call <a href="tel:{PHONE_TEL}">{PHONE_DISPLAY}</a> or email <a href="mailto:{BOOKING_EMAIL}">{BOOKING_EMAIL}</a>. Please keep emails to general office enquiries. <a href="{u('/privacy/')}">Privacy information</a></p>
</form>
"""


def photo(label: str, min_height: str | None = None, src: str | None = None, eager: bool = False) -> str:
    style = f' style="min-height:{min_height}"' if min_height else ""
    if src:
        dimensions = {
            "reception.webp": (1400, 934), "dr-steve-barkwell.png": (566, 767), "dr-kareem.png": (1179, 2556),
            "dr-guy-girtel.webp": (566, 768), "treatment-room.webp": (768, 1152),
            "waiting-room.webp": (1100, 1650), "clinical-team.webp": (1000, 1498),
        }
        width, height = dimensions.get(Path(src).name, (768, 512))
        return (
            f'<figure class="photo"{style}>'
            f'<img src="{u(src)}" alt="{esc(label)}" width="{width}" height="{height}" '
            f'loading="{"eager" if eager else "lazy"}" {"fetchpriority=high" if eager else ""} decoding="async">'
            f"</figure>"
        )
    return f'<div class="photo-ph"{style}><span>Photo placeholder: {esc(label)}</span></div>'


def faq_block(items: list[tuple[str, str]]) -> str:
    parts = ['<div class="faq">']
    for i, (q, a) in enumerate(items, 1):
        parts.append(
            f"""
            <div class="faq-item">
              <details><summary>{esc(q)}</summary>
              <div class="faq-panel"><p>{a}</p></div></details>
            </div>
            """
        )
    parts.append("</div>")
    return "\n".join(parts)


def crumbs(items: list[tuple[str, str]]) -> str:
    bits = []
    for i, (href, label) in enumerate(items):
        if i == len(items) - 1:
            bits.append(f"<span>{esc(label)}</span>")
        else:
            bits.append(f'<a href="{u(href)}">{esc(label)}</a>')
    return f'<nav class="crumbs" aria-label="Breadcrumb">{" / ".join(bits)}</nav>'


def dentist_schema() -> str:
    return f"""
{{
  "@context": "https://schema.org",
  "@type": "Dentist",
  "@id": "{CANON}/#clinic",
  "name": "{NAP_NAME}",
  "url": "{CANON}/",
  "telephone": "{PHONE_TEL}",
  "email": "{EMAIL}",
  "image": "{CANON}/assets/photos/exterior.webp",
  "address": {{
    "@type": "PostalAddress",
    "streetAddress": "{NAP_STREET}",
    "addressLocality": "Edmonton",
    "addressRegion": "AB",
    "postalCode": "T6G 1B9",
    "addressCountry": "CA"
  }},
  "geo": {{
    "@type": "GeoCoordinates",
    "latitude": 53.508273,
    "longitude": -113.5113761
  }},
  "openingHoursSpecification": [
    {{"@type":"OpeningHoursSpecification","dayOfWeek":["Monday","Tuesday"],"opens":"08:30","closes":"16:30"}},
    {{"@type":"OpeningHoursSpecification","dayOfWeek":["Wednesday","Thursday"],"opens":"07:30","closes":"15:30"}}
  ],
  "sameAs": ["{MAP_LINK}"],
  "areaServed": ["Queen Alexandra", "Strathcona", "University of Alberta", "Whyte Avenue", "Edmonton"],
  "isAcceptingNewPatients": true
}}
"""


def faq_schema(items: list[tuple[str, str]]) -> str:
    return json.dumps(
        {
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "mainEntity": [
                {
                    "@type": "Question",
                    "name": q,
                    "acceptedAnswer": {"@type": "Answer", "text": a},
                }
                for q, a in items
            ],
        }
    )


def team_schema() -> str:
    return json.dumps({
        '@context': 'https://schema.org',
        '@graph': [
            {'@type': 'Person', '@id': CANON + '/about/#' + slug,
             'name': name, 'jobTitle': 'Dentist',
             'url': CANON + '/about/#' + slug,
             'image': CANON + '/assets/photos/' + filename,
             'worksFor': {'@id': CANON + '/#clinic'}}
            for slug, name, filename in DENTISTS
        ]
    })


def service_schema(name: str, url: str, desc: str) -> str:
    return json.dumps(
        {
            "@context": "https://schema.org",
            "@type": "Service",
            "name": name,
            "serviceType": name,
            "url": CANON + url,
            "description": desc,
            "areaServed": ["Queen Alexandra", "Strathcona", "University of Alberta", "Edmonton"],
            "provider": {
                "@id": CANON + "/#clinic",
                "@type": "Dentist",
                "name": NAP_NAME,
                "telephone": PHONE_TEL,
                "address": {
                    "@type": "PostalAddress",
                    "streetAddress": NAP_STREET,
                    "addressLocality": "Edmonton",
                    "addressRegion": "AB",
                    "postalCode": "T6G 1B9",
                    "addressCountry": "CA",
                },
            },
        }
    )


def breadcrumb_schema(items: list[tuple[str, str]]) -> str:
    return json.dumps(
        {
            "@context": "https://schema.org",
            "@type": "BreadcrumbList",
            "itemListElement": [
                {
                    "@type": "ListItem",
                    "position": i,
                    "name": label,
                    "item": CANON + href,
                }
                for i, (href, label) in enumerate(items, 1)
            ],
        }
    )


def gift_photos():
    return '''<div class="gift-photos" aria-hidden="true">
        <div><img src="assets/photos/electric-toothbrush.webp" alt="Electric toothbrush" width="788" height="1400"></div>
        <div><img src="assets/photos/water-flosser.webp" alt="Cordless water flosser" width="933" height="1400"></div>
      </div>'''


def visit_offer():
    return f'''<dialog class="visit-offer" aria-labelledby="offer-title" aria-describedby="offer-terms">
    <div class="offer-layout">
      {gift_photos()}
      <div class="offer-copy">
        <p class="kicker">A gift from 109 Dental</p>
        <h2 id="offer-title">Free electric toothbrush <em>or water flosser</em></h2>
        <p id="offer-terms">Choose one with your new patient exam and cleaning.</p>
        <a class="btn btn-primary" data-appointment href="{u('/contact/#book')}" autofocus>Book a Visit {icon("arrow")}</a>
      </div>
      <button class="offer-close" type="button" aria-label="Close offer">{icon("close")}</button>
    </div>
  </dialog>'''


def page(
    path: str,
    title: str,
    description: str,
    current: str,
    body: str,
    schemas: list[str],
    extra_head: str = "",
    article: Guide | None = None,
) -> None:
    base_href = "../" * len(path.strip("/").split("/")) if path not in ("/", "404.html") else "./"
    if path == "404.html":
        base_href = "/"
    GENERATED_PATHS.append(path if path.startswith('/') else '/' + path)
    canonical = CANON + "/" + path.lstrip("/")
    if path == "/":
        canonical = CANON + "/"
    schema_tags = "\n".join(
        f'<script type="application/ld+json">{s.strip()}</script>' for s in schemas
    )
    robots = '<meta name="robots" content="noindex, follow">' if PREVIEW or path in ("/thank-you/", "404.html", "/welcome/") else ""
    banner = '<div class="preview-banner">Website preview <span>·</span> Prepared for 109 Dental</div>' if PREVIEW else ""
    # Qualify fragment links because the shared base points to the site root.
    body = re.sub(r'href="(#[^\"]+)"', lambda m: f'href="{u(path)}{m.group(1)}"', body)
    html = f"""<!DOCTYPE html>
<html lang="en-CA">
<head>
  <meta charset="utf-8">
  <base href="{base_href}">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(description)}">
  {robots}
  <link rel="canonical" href="{canonical}">
  <meta property="og:site_name" content="{NAP_NAME}">
  <meta property="og:title" content="{esc(title)}">
  <meta property="og:description" content="{esc(description)}">
  <meta property="og:type" content="{'article' if article else 'website'}">
  <meta property="og:url" content="{canonical}">
  <meta property="og:locale" content="en_CA">
  <meta property="og:image" content="{CANON}/assets/photos/{article.photo if article else 'exterior.webp'}">
  <meta name="theme-color" content="#123f3c">
  <link rel="icon" href="{u('/assets/favicon.svg')}" type="image/svg+xml">
  <link rel="preload" href="{u('/assets/fonts/newsreader-latin-standard-normal.woff2')}" as="font" type="font/woff2" crossorigin>
  <link rel="preload" href="{u('/assets/fonts/dm-sans-latin-wght-normal.woff2')}" as="font" type="font/woff2" crossorigin>
  <link rel="stylesheet" href="{u('/css/styles.css')}?v={hashlib.sha256((SOURCE_ROOT / 'css/styles.css').read_bytes()).hexdigest()[:12]}">
  {extra_head + (FEED_LINK if path in ("/", "/blog/") or article else "")}
  {schema_tags}
</head>
<body class="{'home' if path == '/' else 'interior'}">
  <a class="skip-link" href="{u(path)}#main">Skip to content</a>
  {banner}
  <header class="site-header">
    <div class="container header-inner">
      <a class="logo" href="{u('/')}"><img src="{u('/assets/brand-logo.png')}" width="406" height="154" alt="109 Dental"></a>
      {nav_html(current) if path != '/welcome/' else ''}
      <div class="header-cta">
        <a class="header-phone" href="tel:{PHONE_TEL}" aria-label="Call {PHONE_DISPLAY}">{icon("phone")}<span>{PHONE_DISPLAY}</span></a>
        <a class="btn btn-primary" data-appointment href="{u('/contact/#book')}">{icon("calendar")} Book a visit</a>
        <button class="nav-toggle" type="button" data-nav-toggle aria-expanded="false" aria-controls="site-nav" aria-label="Menu">{icon("menu")}{icon("close")}</button>
      </div>
    </div>
  </header>
  <main id="main">
    {body}
  </main>
  {footer_html()}
  {sticky_bar()}
{visit_offer() if path not in ('/privacy/', '/accessibility/', '/thank-you/', '404.html', '/welcome/') else ''}
  <script src="{u('/js/main.js')}?v={hashlib.sha256((SOURCE_ROOT / 'js/main.js').read_bytes()).hexdigest()[:12]}" defer></script>
</body>
</html>
"""
    html = re.sub(r"[ \t]+\n", "\n", rebase_html(html))
    if path == "/":
        out = ROOT / "index.html"
    elif path.endswith(".html"):
        out = ROOT / path.lstrip("/")
    else:
        out = ROOT / path.strip("/") / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    print("wrote", out.relative_to(ROOT))


HOME_FAQS = [
    (
        "Do you accept the Canadian Dental Care Plan?",
        "Yes. 109 Dental accepts the Canadian Dental Care Plan. Bring your CDCP details to your visit and we will help you understand what is covered. Confirm any remaining balance with our team before treatment.",
    ),
    (
        "Are you accepting new patients?",
        "Yes. We welcome new patients of all ages, including students near the University of Alberta and families in Queen Alexandra and Strathcona.",
    ),
    (
        "Can I be seen for a dental emergency?",
        "Call (780) 435-5300 during office hours. We do our best to see emergency patients the same day when we can. If bleeding will not stop or you have facial swelling that affects breathing, go to a hospital emergency department.",
    ),
    (
        "Is there parking near the clinic?",
        "Yes. Patients have free parking at the building. The clinic is also reachable by Edmonton transit along 109 Street, close to Whyte Avenue and the University of Alberta.",
    ),
    (
        "What insurance plans do you accept?",
        "We accept most major dental insurance plans and can often direct bill. Call with your plan details if you want us to check coverage before your appointment.",
    ),
]


DENTISTS = [
    ("dr-kareem", "Dr. Kareem Sewidan", "dr-kareem.png"),
    ("dr-steve-barkwell", "Dr. Steve Barkwell", "dr-steve-barkwell.png"),
    ("dr-guy-girtel", "Dr. Guy Girtel", "dr-guy-girtel.webp"),
]

FEATURED_DENTISTS = {
    "dr-kareem": ("Dr. Kareem", "A Dalhousie graduate, Dr. Kareem enjoys getting to know his patients and helping them feel at ease."),
    "dr-steve-barkwell": ("Dr. Steve", "Dr. Steve has practised in Alberta for over 11 years. His work includes implants and Invisalign."),
}


def dentist_button(slug):
    short_name, _ = FEATURED_DENTISTS[slug]
    return f'<a class="btn btn-primary" href="#book" data-appointment data-dentist="{slug}">Book with {short_name} {icon("arrow")}</a>'


def featured_dentists():
    rows = []
    for slug, name, filename in DENTISTS:
        if slug not in FEATURED_DENTISTS:
            continue
        _, intro = FEATURED_DENTISTS[slug]
        first, last = name.rsplit(" ", 1)
        rows.append(f'''<article class="dentist-intro">
          <a class="dentist-portrait" href="about/#{slug}" aria-label="Read about {name}">
            {photo(name, src="/assets/photos/" + filename)}
          </a>
          <div>
            <h3>{first} <span>{last}</span></h3>
            <p>{esc(intro)}</p>
            {dentist_button(slug)}
          </div>
        </article>''')
    return "".join(rows)


CARE_PATHS = [
    ("Checkups & cleanings", "Book an exam, a cleaning or both. If it’s been a while, let us know when you call.",
     [("Dental checkups", "dental-checkups"), ("Teeth cleaning", "teeth-cleaning"), ("Family dentistry", "family-dentistry")]),
    ("Pain or a broken tooth", "Call during office hours so we can ask what happened and check how soon we can see you.",
     [("Emergency visits", "emergency-dentist"), ("Wisdom teeth", "wisdom-teeth"), ("Root canals", "root-canals")]),
    ("Children’s visits", "Planning a first visit? Find out what to bring and how to help your child feel ready.",
     [("Children’s dentistry", "childrens-dentistry"), ("Family appointments", "family-dentistry")]),
    ("Repairing or replacing teeth", "Learn about the options for a chipped, damaged or missing tooth before your appointment.",
     [("Fillings & bonding", "dental-fillings-and-bonding"), ("Crowns & bridges", "crowns-bridges"), ("Implants", "dental-implants")]),
    ("Whitening & straightening", "Read about the differences between whitening, veneers and clear aligners.",
     [("Teeth whitening", "teeth-whitening"), ("Veneers", "dental-veneers"), ("Invisalign", "orthodontics-invisalign")]),
]


def care_paths():
    rows = []
    for index, (title, intro, routes) in enumerate(CARE_PATHS):
        links = "".join(f'<a href="services/{path}/">{esc(label)} {icon("diagonal")}</a>' for label, path in routes)
        rows.append(f'''<details name="care" {"open" if index == 0 else ""}>
          <summary>{esc(title)}</summary><p>{esc(intro)}</p><div class="care-links">{links}</div>
        </details>''')
    return "".join(rows)


def home():
    body = f"""
    <section class="home-hero" aria-labelledby="home-title">
      <div class="tour" data-tour>
        <img class="tour-slide is-current" src="assets/photos/front-desk.webp" width="768" height="512" fetchpriority="high" alt="A visitor talking with our team at the front desk" data-caption="Front desk">
        <img class="tour-slide" src="assets/photos/reception.webp" width="1400" height="934" fetchpriority="low" alt="The waiting area and reception desk at 109 Dental" data-caption="Reception" aria-hidden="true">
        <img class="tour-slide" src="assets/photos/operatory.webp" width="768" height="512" fetchpriority="low" alt="A treatment chair in our sunlit clinic" data-caption="Treatment rooms" aria-hidden="true">
      </div>
      <div class="container hero-inner">
        <div class="hero-copy">
          <p class="kicker">{icon("pin")} Queen Alexandra, Edmonton</p>
          <h1 id="home-title">Family dentistry<br>on <em>109 Street.<svg class="smile" aria-hidden="true" viewBox="0 0 340 24" preserveAspectRatio="none"><path d="M3 3Q141 34 337 2Q153 40 3 3Z" fill="currentColor"/></svg></em></h1>
          <p class="hero-intro">From your child’s first checkup to a toothache that can’t wait, we see the whole family. New patients are welcome.</p>
          <div class="hero-actions">
            <a class="btn btn-light" data-appointment href="#book">Request an appointment {icon("arrow")}</a>
            <a class="text-link" href="#care">Our services {icon("down")}</a>
          </div>
        </div>
        <div class="tour-controls" role="group" aria-label="Clinic photos" hidden>
          <button type="button" data-step="-1" aria-label="Previous clinic photo">{icon("arrow")}</button>
          <button type="button" data-step="1" aria-label="Next clinic photo">{icon("arrow")}</button>
          <span class="tour-line" aria-hidden="true"></span>
          <span data-tour-caption aria-live="polite" aria-atomic="true">01 / 03 &#160; Front desk</span>
        </div>
      </div>
    </section>
    <nav class="visit-strip" aria-label="Clinic information">
      <div class="container">
        <a href="services/emergency-dentist/">{icon("urgent")}<span><strong>Emergency care</strong>Tooth pain or an injury?</span>{icon("diagonal")}</a>
        <a href="cdcp-insurance/">{icon("coverage")}<span><strong>CDCP &amp; insurance</strong>Coverage and direct billing</span>{icon("diagonal")}</a>
        <a href="#visit">{icon("pin")}<span><strong>Hours &amp; directions</strong>{NAP_STREET}</span>{icon("diagonal")}</a>
      </div>
    </nav>
    <section class="section care-section" id="care">
      <div class="container two-col">
        <div class="care-intro">
          <p class="kicker">Our services</p>
          <h2>What brings <em>you in?</em></h2>
          {photo("A member of the 109 Dental team explaining clear aligners in the treatment room", src="/assets/photos/treatment-room.webp")}
        </div>
        <div class="care-index">{care_paths()}
          <a class="text-link" href="services/">All services and treatments {icon("arrow")}</a>
        </div>
      </div>
    </section>
    <section class="section section-alt team-preview" id="dentists">
      <div class="container">
        <h2>Meet <em>your dentists.</em></h2>
        <p class="lede">New patients are welcome at 109 Dental.</p>
        <div class="featured-pair">{featured_dentists()}</div>
        <a class="text-link" href="about/">Meet our entire dental team {icon("arrow")}</a>
      </div>
    </section>
    <section class="section" id="first-visit">
      <div class="container two-col question-grid">
        <div><p class="kicker">New patients</p><h2>Before your <em>first visit.</em></h2>
          <p>Bring photo ID, your insurance or CDCP details and a list of medications. If you have recent dental records, bring those too.</p>
          <a class="text-link" href="new-patients/">Plan your first visit {icon("arrow")}</a>
        </div>
        {faq_block(HOME_FAQS)}
      </div>
    </section>
    <section class="section section-alt guide-preview">
      <div class="container two-col">
        <div><p class="kicker">Patient guides</p><h2>From the <em>front desk.</em></h2>
          <a class="text-link" href="/blog/">All patient guides {icon("arrow")}</a>
        </div>
        {guide_rows(NEW_GUIDES[:4])}
      </div>
    </section>
    <section class="section section-teal" id="visit">
      <div class="container location-grid">
        <div>
          <p class="kicker">Queen Alexandra · Edmonton</p>
          <h2>Find <em>109 Dental.</em></h2>
          <address>{NAP_STREET}<br>{NAP_CITY}</address>
          <p>Near Whyte Avenue and the University of Alberta, with free parking at the building and bus stops on 109 Street.</p>
          {office_hours()}
          <div class="cta-row"><a class="btn btn-light" href="{MAP_LINK}">Get directions {icon("diagonal")}</a><a class="text-link" href="contact/">Contact us {icon("arrow")}</a></div>
        </div>
        <iframe class="map-frame" title="Map of 109 Dental in Edmonton" src="{MAP_EMBED}" loading="lazy" referrerpolicy="no-referrer-when-downgrade"></iframe>
      </div>
    </section>
    <section class="section" id="book">
      <div class="container two-col booking-section">
        <div>
          <p class="kicker">Appointments</p><h2>Request <em>a visit.</em></h2>
          <p>Send us a request and our front desk will get in touch to arrange a time. For a sore or broken tooth, please call us directly.</p>
          <a class="phone-link" href="tel:{PHONE_TEL}">{icon("phone")} {PHONE_DISPLAY}</a>
          {photo("The waiting area at 109 Dental", src="/assets/photos/waiting-room.webp")}
        </div>
        {booking_form().strip()}
      </div>
    </section>
    """
    website = json.dumps({
        "@context": "https://schema.org", "@type": "WebSite", "@id": CANON + "/#website",
        "name": NAP_NAME, "url": CANON + "/", "inLanguage": "en-CA",
        "publisher": {"@id": CANON + "/#clinic"},
    })
    page("/", "Family Dentist on 109 Street, Edmonton | 109 Dental",
         "Family dental care in Queen Alexandra, near Strathcona and the University of Alberta. Call 109 Dental at (780) 435-5300 to book a visit.",
         "/", body, [dentist_schema(), website, faq_schema(HOME_FAQS)])


def about():
    body = f"""
    <section class="section">
      <div class="container">
        {crumbs([("/", "Home"), ("/about/", "About")])}
        <h1>Meet <em>your dentists.</em></h1>
        <p class="lede">New to 109 Dental? You can request a dentist by name or leave the choice open. Our team will call or email to arrange a time.</p>
      </div>
    </section>
    <section class="section section-alt team-profiles" aria-label="Dentist profiles">
      <div class="container">
        <article class="dentist-profile" id="dr-kareem">
          {photo("Dr. Kareem Sewidan of 109 Dental", src="/assets/photos/dr-kareem.png", eager=True)}
          <div>
            <h2>Dr. Kareem <em>Sewidan</em></h2>
            <p>Dr. Kareem studied dentistry at Dalhousie University. One of his favourite parts of the job is getting to know the person in the chair. He wants each visit to be as comfortable and enjoyable as possible.</p>
            <p>He loves hearing about other places and cultures. Outside the clinic, he plays sports, works out and spends time with his family.</p>
            {dentist_button("dr-kareem")}
          </div>
        </article>
        <article class="dentist-profile" id="dr-steve-barkwell">
          {photo("Dr. Steve Barkwell of 109 Dental", src="/assets/photos/dr-steve-barkwell.png")}
          <div>
            <h2>Dr. Steve <em>Barkwell</em></h2>
            <p>Born in Edmonton, Dr. Steve earned degrees in biochemistry and dentistry at the University of British Columbia. He has practised in Alberta for more than 11 years.</p>
            <p>Dr. Steve sees children and adults. His work includes dental implants, Invisalign, wisdom teeth and treatment for jaw joint problems.</p>
            {dentist_button("dr-steve-barkwell")}
          </div>
        </article>
        <article class="dentist-profile" id="dr-guy-girtel">
          {photo("Dr. Guy Girtel of 109 Dental", src="/assets/photos/dr-guy-girtel.webp")}
          <div>
            <h2>Dr. Guy <em>Girtel</em></h2>
            <p>Dr. Girtel has served Edmonton patients for more than 25 years, with a focus on general and family dentistry. Many patients know him from the practice on 109 Street.</p>
            <p>He is known for a calm, careful approach.</p>
          </div>
        </article>
      </div>
    </section>
    <section class="section">
      <div class="container two-col">
        <div class="about-visit">
          <h2>What to expect</h2>
          <p>We are a general dental clinic for families, students, and long-time patients. We accept new patients and the Canadian Dental Care Plan. Direct billing is available for many insurance plans.</p>
          <p>Visit us at Suite 204, 7125 109 St NW.</p>
          <div class="cta-row">
            <a class="btn btn-primary" href="tel:{PHONE_TEL}">Call {PHONE_DISPLAY}</a>
            <a class="btn btn-secondary" href="/new-patients/">New patient information</a>
          </div>
          {photo("Reception at 109 Dental, with the curved front desk and waiting chairs", src="/assets/photos/reception.webp")}
        </div>
        <div id="book">{booking_form()}</div>
      </div>
    </section>
    """
    page(
        "/about/",
        "Meet Our Dentists | 109 Dental Queen Alexandra",
        "Meet Dr. Kareem Sewidan, Dr. Steve Barkwell and Dr. Guy Girtel at 109 Dental in Queen Alexandra, near the University of Alberta.",
        "/about/",
        body,
        [dentist_schema(), team_schema(), breadcrumb_schema([("/", "Home"), ("/about/", "About")])],
    )


CONTACT_FAQS = [
    (
        "Where is 109 Dental?",
        "Suite 204, 7125 109 St NW, Edmonton, AB T6G 1B9, in Queen Alexandra near the University of Alberta and Whyte Avenue.",
    ),
    (
        "What are your hours?",
        "Monday and Tuesday 8:30 AM to 4:30 PM. Wednesday and Thursday 7:30 AM to 3:30 PM. Friday 9:00 AM to 3:00 PM. Saturday and Sunday closed. Please confirm Friday hours when you book.",
    ),
    (
        "How do I book?",
        "Call (780) 435-5300 or send the short form on this page. We respond during business hours.",
    ),
]


def office_hours():
    return """<div class="hours-grid">
            <div>Monday to Tuesday</div><div>8:30 AM to 4:30 PM</div>
            <div>Wednesday to Thursday</div><div>7:30 AM to 3:30 PM</div>
            <div>Friday</div><div>9:00 AM to 3:00 PM</div>
            <div>Saturday and Sunday</div><div>Closed</div>
          </div>
          <p class="form-note">Please call to confirm Friday hours before your visit.</p>"""


def welcome():
    portraits = []
    for slug, name, filename in DENTISTS:
        if slug not in FEATURED_DENTISTS:
            continue
        short, _ = FEATURED_DENTISTS[slug]
        portraits.append(f"""<a href="#book" class="choose-dentist" data-appointment data-dentist="{slug}" aria-label="Request a visit with {name}">
        <img src="assets/photos/{slug}-welcome.webp" alt="{name}" width="560" height="700" fetchpriority="high">
        <span>{short} <small>{name.split()[-1]}</small></span>{icon("arrow")}
      </a>""")
    body = f"""
    <section class="welcome-intro container">
      <div>
        <p class="kicker">Queen Alexandra · Edmonton</p>
        <h1>New patients <em>welcome.</em></h1>
        <p class="lede">Join Dr. Kareem Sewidan and Dr. Steve Barkwell at 109 Dental, just south of Whyte Avenue.</p>
        <div class="welcome-actions">
          <a class="btn btn-primary" data-appointment href="#book">Request a visit {icon("arrow")}</a>
          <a class="text-link" href="tel:{PHONE_TEL}">{icon("phone")} {PHONE_DISPLAY}</a>
        </div>
      </div>
      <div class="welcome-pair">{''.join(portraits)}</div>
    </section>
    <section class="welcome-details">
      <div class="container welcome-grid">
        <div class="welcome-gift">
          {gift_photos()}
          <div><p class="kicker">A gift from 109 Dental</p>
          <h2>Free electric toothbrush <em>or water flosser</em></h2>
          <p>Choose one with your new patient exam and cleaning.</p></div>
        </div>
        <div id="book">{booking_form(first_visit=True)}</div>
        <div class="welcome-access">
          <h2>Before you visit</h2>
          <h3>{icon("pin")} Free patient parking</h3>
          <p>Park at the building. You’ll find us in {NAP_STREET}, Edmonton.</p>
          <a class="text-link" href="{MAP_LINK}">Get directions {icon("diagonal")}</a>
          <h3>{icon("coverage")} Insurance and CDCP</h3>
          <p>We accept the Canadian Dental Care Plan and can bill many insurance plans directly. Call us to check your plan.</p>
          <details><summary>Office hours</summary>{office_hours()}</details>
        </div>
      </div>
    </section>"""
    version = hashlib.sha256((SOURCE_ROOT / 'css/welcome.css').read_bytes()).hexdigest()[:12]
    page("/welcome/", "Request your first visit | 109 Dental Edmonton",
         "Meet Dr. Kareem Sewidan and Dr. Steve Barkwell. Request a new patient visit near Whyte Avenue in Edmonton. Free patient parking at the building.",
         "welcome", body, [], extra_head=f'<link rel="stylesheet" href="css/welcome.css?v={version}">')


def contact():
    body = f"""
    <section class="section">
      <div class="container">
        {crumbs([("/", "Home"), ("/contact/", "Contact")])}
        <h1>Contact <em>109 Dental.</em></h1>
        <p class="lede">Call us at <a href="tel:{PHONE_TEL}">{PHONE_DISPLAY}</a> or <a href="#book" data-appointment>request an appointment</a>. You’ll find us in Queen Alexandra, just south of Whyte Avenue.</p>
      </div>
    </section>
    <section class="section section-alt">
      <div class="container two-col">
        <div class="panel">
          <h2>Clinic details</h2>
          <address class="nap">
            <p><strong>{NAP_NAME}</strong></p>
            <p>{NAP_STREET}<br>{NAP_CITY}</p>
            <p>Phone: <a href="tel:{PHONE_TEL}">{PHONE_DISPLAY}</a></p>
            <p>Email: <a href="mailto:{EMAIL}">{EMAIL}</a></p>
          </address>
          <h3>Hours</h3>
          {office_hours()}
          <h3>Parking and transit</h3>
          <p>Free patient parking at the building. Transit runs along 109 Street. We are near Whyte Avenue and a short trip from the University of Alberta.</p>
          <div class="cta-row">
            <a class="btn btn-primary" href="tel:{PHONE_TEL}">Call {PHONE_DISPLAY}</a>
            <a class="btn btn-secondary" href="{MAP_LINK}">Open in Google Maps</a>
          </div>
        </div>
        <div id="book">
          {booking_form("other", "Request an appointment")}
        </div>
      </div>
    </section>
    <section class="section">
      <div class="container two-col">
        {photo("The 109 Dental building at 7125 109 Street NW, Edmonton", src="/assets/photos/exterior.webp")}
        <div>
          <h2>Find us in Edmonton</h2>
          <iframe class="map-frame" title="Google Map of 109 Dental at 7125 109 Street NW, Edmonton" src="{MAP_EMBED}" loading="lazy" referrerpolicy="no-referrer-when-downgrade"></iframe>
        </div>
      </div>
    </section>
    <section class="section">
      <div class="container narrow">
        <h2>Questions before you visit</h2>
        {faq_block(CONTACT_FAQS)}
      </div>
    </section>
    """
    page(
        "/contact/",
        "Contact 109 Dental | Queen Alexandra",
        "Call (780) 435-5300 or book at Suite 204, 7125 109 St NW, Edmonton. Map, hours, parking, and transit for our Queen Alexandra clinic.",
        "/contact/",
        body,
        [dentist_schema(), faq_schema(CONTACT_FAQS), breadcrumb_schema([("/", "Home"), ("/contact/", "Contact")])],
    )


NP_FAQS = [
    (
        "What should I bring to my first appointment?",
        "Bring government photo ID, dental insurance or CDCP information, a list of medications, and any recent dental records if you have them.",
    ),
    (
        "Do you accept CDCP?",
        "Yes. We accept the Canadian Dental Care Plan. We will help you use your coverage and explain any portion that may not be covered.",
    ),
    (
        "Do you take new patients who live near campus?",
        "Yes. Our clinic is near the University of Alberta, with free parking at the building.",
    ),
]


def new_patients():
    body = f"""
    <section class="section">
      <div class="container hero-grid">
        <div>
          {crumbs([("/", "Home"), ("/new-patients/", "New patients")])}
          <p class="kicker">First visit</p>
          <h1>Your first visit <em>to 109 Dental.</em></h1>
          <p class="lede">{ENTITY} If you need a new family dentist, start with a phone call or the form on this page.</p>
          <div class="hero-actions">
            <a class="btn btn-primary" href="tel:{PHONE_TEL}">Call {PHONE_DISPLAY}</a>
            <a class="btn btn-secondary" data-appointment href="#book">Request an appointment</a>
          </div>
        </div>
        {photo("A team member at the 109 Dental front desk", src="/assets/photos/front-desk.webp")}
      </div>
    </section>
    <section class="section section-alt">
      <div class="container two-col">
        <div>
          <h2>What to expect</h2>
          <p>Your first visit is usually a conversation, a review of your health history, and an exam. X-rays are taken when they are needed, not by default for every person.</p>
          <ul class="list">
            <li>Tell us about pain, sensitivity, or overdue care</li>
            <li>Share insurance or CDCP details so we can estimate coverage</li>
            <li>Ask about cleanings, wisdom teeth, or a second opinion</li>
          </ul>
          <h2>What to bring</h2>
          <ul class="list">
            <li>Photo ID</li>
            <li>Insurance card or CDCP information</li>
            <li>Medication list and medical history</li>
            <li>Previous dental records, if you have them</li>
          </ul>
          {related_guides("/new-patients/")}
        </div>
        <div>
          <h2>Insurance, CDCP, parking</h2>
          <p><a href="/cdcp-insurance/">CDCP, coverage, and questions to ask before treatment</a></p>
          <p>We accept most major dental plans and the Canadian Dental Care Plan. We can often direct bill. Coverage still depends on your plan and the treatment recommended.</p>
          <p>Free parking is available at 7125 109 St NW. Transit along 109 Street is a straightforward option if you are coming from campus or Whyte Avenue.</p>
          <p><a href="/contact/">See hours and the Edmonton map</a> or <a href="/services/family-dentistry/">read about family dentistry</a>.</p>
        </div>
      </div>
    </section>
    <section class="section">
      <div class="container two-col first-appointment">
        <div>
          <h2>Who would you <em>like to see?</em></h2>
          <p>Choose a dentist below or leave “No preference” on the form. We’ll get in touch to confirm a time.</p>
          {featured_dentists()}
          <a class="text-link" href="about/">Meet our entire dental team {icon("arrow")}</a>
        </div>
        <div id="book">{booking_form("new-patient", "Book as a new patient")}</div>
      </div>
    </section>
    <section class="section section-alt">
      <div class="container two-col question-grid">
        <h2>Questions new patients ask</h2>
        {faq_block(NP_FAQS)}
      </div>
    </section>
    """
    page(
        "/new-patients/",
        "New Patients in Edmonton Near U of A | 109 Dental",
        "New patients are welcome at 109 Dental in Queen Alexandra. Learn what to bring, CDCP and insurance notes, parking, and how to book.",
        "/new-patients/",
        body,
        [faq_schema(NP_FAQS), breadcrumb_schema([("/", "Home"), ("/new-patients/", "New patients")])],
    )


def reviews():
    body = f"""
    <section class="section"><div class="container hero-grid"><div>
      {crumbs([("/", "Home"), ("/reviews/", "Reviews")])}
      <p class="kicker">From our patients</p><h1>Read about their visits.</h1>
      <p class="lede">You can find patient reviews on our Google listing. If you have a question about your own visit, please call the clinic.</p>
      <div class="cta-row"><a class="btn btn-primary" href="{MAP_LINK}">Visit our Google listing ↗</a><a class="text-link" href="tel:{PHONE_TEL}">{PHONE_DISPLAY}</a></div>
      <p class="review-note">Looking for a new dentist? <a href="/new-patients/">Here's what to bring to your first visit.</a></p>
    </div>{photo("The reception area at 109 Dental", src="/assets/photos/reception.webp", eager=True)}</div></section>
    """
    page("/reviews/", "Patient Reviews | 109 Dental Edmonton", "Read patient reviews on the 109 Dental Google listing or call our Edmonton clinic with questions about your visit.", "/reviews/", body, [breadcrumb_schema([("/", "Home"), ("/reviews/", "Reviews")])])


def services_hub():
    # Group the existing treatment pages by the language people use when booking.
    groups = [
        ("Everyday care", [
            ("family-dentistry", "Family dentistry"), ("dental-checkups", "Dental checkups"),
            ("teeth-cleaning", "Teeth cleaning"), ("periodontal-disease-therapy", "Gum disease"),
            ("gum-grafting", "Receding gums & grafting")]),
        ("Pain & urgent care", [
            ("emergency-dentist", "Emergency visits"), ("wisdom-teeth", "Wisdom teeth"),
            ("root-canals", "Root canals"), ("tmj-tmd-therapy", "Jaw pain & TMJ")]),
        ("Children & families", [
            ("childrens-dentistry", "Children’s dentistry"), ("infant-frenectomies", "Infant tongue-tie & feeding"),
            ("frenulopasty-and-frenectomy", "Tongue-tie & frenectomy"), ("jaw-development-therapy", "Jaw development")]),
        ("Repair & replacement", [
            ("dental-fillings-and-bonding", "Fillings & bonding"), ("crowns-bridges", "Crowns & bridges"),
            ("dental-crowns", "Dental crowns"), ("dental-bridges", "Dental bridges"),
            ("dental-implants", "Dental implants"), ("bone-augmentation-and-grafting", "Bone grafting"),
            ("dentures", "Dentures")]),
        ("Cosmetic dentistry", [
            ("cosmetic-dentistry", "Cosmetic options"), ("teeth-whitening", "Teeth whitening"),
            ("dental-veneers", "Veneers"), ("gum-lift-procedure", "Gum contouring")]),
        ("Orthodontics & appliances", [
            ("orthodontics-invisalign", "Invisalign & clear aligners"), ("dental-braces", "Braces"),
            ("itero-dental", "Digital scans"), ("sleep-dentistry", "Sleep apnea & dental appliances")]),
    ]
    # Plain-language alternatives used only by the in-page filter.
    search_terms = {
        "dental-checkups": "exam check up first visit",
        "teeth-cleaning": "hygiene hygienist scaling polishing",
        "periodontal-disease-therapy": "bleeding gums gingivitis",
        "emergency-dentist": "toothache tooth ache broken tooth chipped tooth knocked out tooth injury",
        "wisdom-teeth": "wisdom tooth removal extraction",
        "childrens-dentistry": "kids first visit baby toddler",
        "infant-frenectomies": "baby tongue tie",
        "dental-fillings-and-bonding": "cavity cavities decay chipped tooth",
        "dental-crowns": "cap broken tooth",
        "dental-bridges": "missing tooth missing teeth",
        "dental-implants": "missing tooth missing teeth",
        "dentures": "missing teeth",
        "teeth-whitening": "stains bleaching",
    }
    sections = []
    for heading, entries in groups:
        links = "".join(
            f'<li data-terms="{esc(search_terms.get(slug, ""))}"><a href="services/{slug}/">{esc(label)} {icon("diagonal")}</a></li>'
            for slug, label in entries
        )
        sections.append(f'<section class="care-group"><h2>{esc(heading)}</h2><ul>{links}</ul></section>')
    body = f"""
    <section class="section">
      <div class="container">
        {crumbs([("/", "Home"), ("/services/", "Services")])}
        <h1>Dental services <em>in Edmonton.</em></h1>
        <p class="lede">Explore care and treatment options at 109 Dental. For a toothache or a broken tooth, call <a href="tel:{PHONE_TEL}">{PHONE_DISPLAY}</a> during office hours.</p>
        <div class="service-search" data-service-search hidden>
          <label for="find-treatment">{icon("search")} Find a service or topic</label>
          <input id="find-treatment" type="search" placeholder="Try toothache, cleaning or braces" autocomplete="off" maxlength="80">
          <p role="status" aria-live="polite"></p>
        </div>
        <div class="directory">{''.join(sections)}</div>
        <div class="cta-row">
          <a class="btn btn-primary" data-appointment href="/contact/#book">Request an appointment {icon("arrow")}</a>
          <a class="text-link" href="/blog/">Browse patient guides {icon("arrow")}</a>
        </div>
      </div>
    </section>
    """
    page(
        "/services/",
        "Dental Services in Edmonton | 109 Dental Edmonton",
        "Family dentistry, emergency care, wisdom teeth, implants, Invisalign, and more at 109 Dental in Queen Alexandra near U of A.",
        "/services/", body, [breadcrumb_schema([("/", "Home"), ("/services/", "Services")])],
    )


def service_page(
    slug: str,
    title: str,
    description: str,
    h1: str,
    intro: str,
    more: str,
    reason: str,
    faqs: list[tuple[str, str]],
    related: list[tuple[str, str]],
    extra_head: str = "",
    extra_top: str = "",
    include_map: bool = False,
    photo_src: str | None = None,
    photo_alt: str | None = None,
):
    url = f"/services/{slug}/"
    more += SERVICE_ADDITIONS.get(slug, '')
    more += '<p><a href="/cdcp-insurance/">CDCP and insurance information</a> · <a href="/about/">Meet the dentists</a></p>'
    related_html = "".join(f'<li><a href="{href}">{label}</a></li>' for href, label in related)
    body = f"""
    <section class="section">
      <div class="container">
        {crumbs([("/", "Home"), ("/services/", "Services"), (url, h1)])}
        <p class="kicker">109 Dental · Edmonton</p>
        <h1>{h1}</h1>
        <p class="lede">{intro}</p>
        {extra_top}
        <div class="hero-actions">
          <a class="btn btn-primary" href="tel:{PHONE_TEL}">Call {PHONE_DISPLAY}</a>
          <a class="btn btn-secondary" data-appointment href="#book">Request an appointment</a>
        </div>
      </div>
    </section>
    <section class="section section-alt">
      <div class="container two-col guide-grid">
        <div>
          {more}
          <h2>Related care</h2>
          <ul class="list">{related_html}</ul>
          {related_guides(url)}
        </div>
        {photo(photo_alt or f"{h1} at 109 Dental", src=photo_src)}
      </div>
    </section>
    <section class="section" id="book">
      <div class="container two-col">
        {booking_form(reason, "Request this visit")}
        <div>
          <h2>Questions</h2>
          {faq_block(faqs)}
          <p style="margin-top:1rem"><a href="/contact/">Hours, parking, and Edmonton map</a></p>
        </div>
      </div>
    </section>
    {f'''
    <section class="section section-alt">
      <div class="container two-col">
        <div>
          <h2>Find 109 Dental in Edmonton</h2>
          <address class="nap">
            <p><strong>{NAP_NAME}</strong></p>
            <p>{NAP_STREET}<br>{NAP_CITY}</p>
            <p><a href="tel:{PHONE_TEL}">{PHONE_DISPLAY}</a></p>
          </address>
          <p>Free parking at the building. Transit along 109 Street, near Whyte Avenue and the University of Alberta.</p>
        </div>
        <iframe class="map-frame" title="Map of 109 Dental in Edmonton" src="{MAP_EMBED}" loading="lazy" referrerpolicy="no-referrer-when-downgrade"></iframe>
      </div>
    </section>
    ''' if include_map else ''}
    """
    schemas = [
        service_schema(h1, url, description),
        breadcrumb_schema([("/", "Home"), ("/services/", "Services"), (url, h1)]),
        faq_schema(faqs),
    ]
    page(url, title, description, url, body, schemas, extra_head=extra_head)


def wisdom():
    extra = """
    <!-- STOCKWISE: Meta Pixel placeholder. Replace PIXEL_ID before ads. Do not enable until StockWise installs the real pixel.
    <script>
    !function(f,b,e,v,n,t,s){if(f.fbq)return;n=f.fbq=function(){n.callMethod?
    n.callMethod.apply(n,arguments):n.queue.push(arguments)};if(!f._fbq)f._fbq=n;
    n.push=n;n.loaded=!0;n.version='2.0';n.queue=[];t=b.createElement(e);t.async=!0;
    t.src=v;s=b.getElementsByTagName(e)[0];s.parentNode.insertBefore(t,s)}(window, document,'script',
    'https://connect.facebook.net/en_US/fbevents.js');
    fbq('init', 'PIXEL_ID');
    fbq('track', 'PageView');
    </script>
    -->
    """
    faqs = [
        (
            "How do I know if my wisdom teeth need to come out?",
            "Pain, swelling, food traps, or an x-ray that shows crowding or impaction are common reasons to assess third molars. The dentists review your mouth and images with you before recommending removal.",
        ),
        (
            "Can students near U of A book a wisdom teeth visit?",
            "Yes. The clinic is on 109 Street in Queen Alexandra, a short trip from campus. Call (780) 435-5300 or use the form on this page.",
        ),
        (
            "Does CDCP or insurance cover wisdom teeth removal?",
            "Sometimes. Coverage depends on your plan and the procedure required. Bring CDCP or insurance details and we will help you estimate benefits.",
        ),
        (
            "Is wisdom teeth removal always surgical?",
            "No. Erupted teeth may be a simpler extraction. Impacted teeth can need a surgical approach. We explain that after we see you. The approach depends on the position of your teeth.",
        ),
    ]
    more = """
    <h2>Time to have them checked?</h2>
    <p>Students and adults near the University of Alberta, Whyte Avenue, and Strathcona who have sore or erupting wisdom teeth, or who were told to have them checked.</p>
    <h2>What to expect</h2>
    <p>We look at the teeth, the gums around them, and current x-rays. Removal is recommended only when it is the better option for your mouth. Some wisdom teeth stay and are monitored.</p>
    <p>If removal is planned, the visit can range from a straightforward extraction with local anaesthetic to a more involved appointment for teeth still in the bone. Aftercare instructions cover swelling, eating, and when to call us. Your dentist will explain what recovery may involve and how to care for the area.</p>
    <h2>Planning your visit</h2>
    <ul class="list">
      <li>Suite 204, 7125 109 Street NW</li>
      <li>Near the University of Alberta and Whyte Avenue</li>
      <li>New patients welcome, including CDCP</li>
      <li>Free patient parking at the building</li>
    </ul>
    """
    extra_top = f"""
    <p>Sore back molars, swelling, or a referral for third molars? Call {PHONE_DISPLAY}. We will tell you if you should come in now or book a planned assessment.</p>
    """
    service_page(
        "wisdom-teeth",
        "Wisdom Teeth Removal Near U of A | 109 Dental",
        "Wisdom teeth assessment and removal in Edmonton / near U of A. Call (780) 435-5300 or request a visit at 109 Dental.",
        "Wisdom teeth care, close to campus.",
        "If a wisdom tooth is sore, swollen, or overdue for a look, 109 Dental can assess it at Suite 204, 7125 109 St NW. We explain options in plain language and book removal only when it makes sense.",
        more,
        "wisdom",
        faqs,
        [("/services/emergency-dentist/", "Emergency dentist"), ("/new-patients/", "New patients"), ("/contact/", "Contact and map")],
        extra_head=extra,
        extra_top=extra_top,
        include_map=True,
        photo_src="/assets/photos/operatory.webp",
        photo_alt="A treatment room at 109 Dental, where wisdom teeth are assessed",
    )


def remaining_services():
    service_page(
        "family-dentistry",
        "Family Dentistry in Queen Alexandra | 109 Dental",
        "Family dentistry in Queen Alexandra near U of A. Checkups, cleanings, and restorative care for all ages.",
        "Family dentistry in Queen Alexandra",
        f"{ENTITY} We see children and adults for checkups, fillings, and ongoing care.",
        """
        <h2>What family care includes</h2>
        <p>Exams, cleanings, fillings, and the everyday work that keeps kids and adults comfortable. When someone needs a crown, implant, or Invisalign, we discuss that on a dedicated visit.</p>
        <p>We accept new patients and the Canadian Dental Care Plan. Direct billing is available for many insurance plans.</p>
        """,
        "new-patient",
        [
            ("Can the whole family come here?", "Yes. We see children, students, and adults. Book each person a time that fits, or ask about same-day family blocks when the schedule allows."),
            ("Do you offer regular cleanings?", "Yes. Hygiene visits are a core part of family dentistry. Frequency depends on your gums and history."),
        ],
        [("/services/childrens-dentistry/", "Children's dentistry"), ("/new-patients/", "New patients")],
        photo_src="/assets/photos/waiting-room.webp",
        photo_alt="The waiting room at 109 Dental in Queen Alexandra",
    )
    service_page(
        "emergency-dentist",
        "Emergency Dentist Near U of A | 109 Dental",
        "Emergency dentist in Edmonton near U of A. Call (780) 435-5300 for toothache, broken teeth, or injuries during office hours.",
        "Emergency dentist in Edmonton",
        "If you have sudden tooth pain, a broken tooth, or a dental injury near Whyte Avenue or campus, call 109 Dental first. We help you decide how soon you need to be seen.",
        """
        <h2>Call us during office hours</h2>
        <p>Phone (780) 435-5300. We try to see emergencies the same day when the schedule allows. For urgent problems outside office hours, seek emergency care. If bleeding will not stop, or swelling affects breathing or an eye, go to emergency care.</p>
        <h2>Until you arrive</h2>
        <ul class="list">
          <li>Toothache: rinse with warm water, floss gently, use a cold compress on the cheek. Do not put aspirin on the gum.</li>
          <li>Broken tooth: rinse, keep any fragments, and call us.</li>
          <li>Knocked-out adult tooth: hold it by the crown, keep it moist in milk, and seek dental care immediately. Do not reinsert a baby tooth.</li>
        </ul>
        <p>New patients with an emergency are welcome to call. <a href="/new-patients/">See first-visit notes</a> if you also need to join the practice.</p>
        """,
        "emergency",
        [
            ("Do you see emergency patients who are new to the clinic?", "Yes. Call and describe the problem. We will do our best to fit you in during open hours."),
            ("What if it is after hours?", "We are closed Saturday and Sunday. For severe bleeding, trouble breathing, or facial trauma, use a hospital emergency department."),
        ],
        [("/services/wisdom-teeth/", "Wisdom teeth"), ("/contact/", "Contact")],
        include_map=True,
        photo_src="/assets/photos/reception.webp",
        photo_alt="The 109 Dental reception desk, where emergency patients check in",
    )
    service_page(
        "cosmetic-dentistry",
        "Cosmetic Dentistry in Edmonton | 109 Dental Edmonton",
        "Cosmetic dentistry in Edmonton near Whyte Avenue: whitening, veneers, and bonding discussed after an exam.",
        "Cosmetic dentistry in Edmonton",
        "If you want a brighter or more even smile, start with an exam at our 109 Street clinic. Whitening, bonding, and veneers are options we discuss after we see your teeth.",
        """
        <h2>What we can talk through</h2>
        <p>Whitening, bonding, and veneers are the usual cosmetic requests. Some smiles need a crown or orthodontics first. We will explain the options after examining your teeth.</p>
        <p>Ask us about the expected results, upkeep, and cost of each option.</p>
        """,
        "other",
        [
            ("Can I book whitening as a new patient?", "Yes, but we still need a checkup first so we are not bleaching over decay or gum disease."),
            ("Do you offer veneers?", "Veneers can be discussed when they are a fit. They are not the first answer for every chip or colour concern."),
        ],
        [("/services/orthodontics-invisalign/", "Invisalign"), ("/services/crowns-bridges/", "Crowns and bridges")],
        photo_src="/assets/photos/treatment-room.webp",
        photo_alt="A team member in a treatment room at 109 Dental",
    )
    service_page(
        "dental-implants",
        "Dental Implants Near U of A | 109 Dental Edmonton",
        "Dental implants at 109 Dental in Edmonton near U of A. A consult first, then a plan if an implant is the right replacement.",
        "Dental implants near U of A",
        "Missing a tooth and want a fixed replacement? 109 Dental can assess whether an implant is a sound option for your bone and bite.",
        """
        <h2>How implants work in plain terms</h2>
        <p>An implant is a titanium post placed in the jaw, then a connector and a crown. It can replace one tooth or support more than one, if your health and bone allow it.</p>
        <p>Not every patient is a candidate on the first visit. We explain that after x-rays and a health review. Healing takes time. We will explain the stages of treatment before you decide.</p>
        """,
        "other",
        [
            ("Do you place implants at this clinic?", "Dr. Barkwell provides implant care as part of general dentistry. A consult tells us whether you can be treated here or need a specialist."),
            ("Does CDCP cover dental implants?", "CDCP does not cover dental implants or implant-related procedures. Private insurance benefits vary. Bring your plan details so we can help you check your coverage."),
        ],
        [("/services/crowns-bridges/", "Crowns and bridges"), ("/services/family-dentistry/", "Family dentistry")],
        photo_src="/assets/photos/operatory.webp",
        photo_alt="A treatment room at 109 Dental",
    )
    service_page(
        "orthodontics-invisalign",
        "Invisalign in Edmonton Near U of A | 109 Dental",
        "Invisalign and orthodontic options in Edmonton near U of A. A consult first to see if clear aligners fit your bite.",
        "Invisalign and orthodontics in Edmonton",
        "Crooked teeth or a bite that bothers you? We can talk through Invisalign and other orthodontic options at our Queen Alexandra clinic.",
        """
        <h2>Clear aligners and when they fit</h2>
        <p>Invisalign-style aligners suit many mild to moderate cases. Some bites need a different plan. We will not start aligners until we have records and a clear goal.</p>
        <p>Adults and older teens near campus often ask about this. Wear time and retainers matter. Results depend on following the plan.</p>
        """,
        "other",
        [
            ("Can I get Invisalign as a student near U of A?", "Yes, if the case is a fit. Book a consult and bring any previous ortho records."),
            ("Do you also treat kids who may need braces?", "We watch growth and crowding in children and discuss timing. See our children's dentistry page for younger visits."),
        ],
        [("/services/childrens-dentistry/", "Children's dentistry"), ("/services/cosmetic-dentistry/", "Cosmetic dentistry")],
        photo_src="/assets/photos/treatment-room.webp",
        photo_alt="A 109 Dental team member in a treatment room with a smile example on the monitor",
    )
    service_page(
        "childrens-dentistry",
        "Children's Dentistry in Edmonton | 109 Dental",
        "Children's dentist in Queen Alexandra near U of A. Calm first visits, checkups, and family follow-up care.",
        "Children's dentistry near Whyte Ave",
        "Looking for a kids' dentist close to Strathcona and the University of Alberta? 109 Dental sees children for checkups and everyday treatment.",
        """
        <h2>First visits</h2>
        <p>We keep first appointments simple: a look, a conversation with the parent or caregiver, and treatment only when it is needed. Tell us if your child is anxious.</p>
        <p>For a dental injury, call (780) 435-5300 during office hours so we can help with next steps.</p>
        """,
        "new-patient",
        [
            ("What age do you see children?", "We see children for routine care. If you are unsure whether your child is ready, call and ask."),
            ("Do you accept CDCP for kids?", "Yes, when the child is covered. Bring CDCP details to the visit."),
        ],
        [("/services/family-dentistry/", "Family dentistry"), ("/services/emergency-dentist/", "Emergency dentist")],
        photo_src="/assets/photos/waiting-room.webp",
        photo_alt="The 109 Dental waiting room for family and children's visits",
    )
    service_page(
        "root-canals",
        "Root Canal Treatment in Edmonton | 109 Dental",
        "Root canal treatment in Edmonton near U of A. We assess the tooth and explain whether a root canal or another option is next.",
        "Root canals in Queen Alexandra",
        "A toothache that lingers, or a tooth the dentist flagged, may need a root canal. We assess first and explain the plan before we start.",
        """
        <h2>What a root canal is for</h2>
        <p>The goal is to keep a tooth that would otherwise be lost to infection or deep decay. Some teeth need a crown afterward. Some need extraction instead. Your dentist will explain which options are suitable for the tooth.</p>
        """,
        "other",
        [
            ("Does a root canal always save the tooth?", "Not always. We tell you if the tooth is a poor candidate and talk about extraction or an implant if that is safer."),
            ("Can this wait if I am in pain?", "Call us. Waiting with an infection can make the visit harder. Use the emergency page if you need same-day advice."),
        ],
        [("/services/emergency-dentist/", "Emergency dentist"), ("/services/crowns-bridges/", "Crowns and bridges")],
        photo_src="/assets/photos/operatory.webp",
        photo_alt="A treatment room at 109 Dental",
    )
    service_page(
        "crowns-bridges",
        "Crowns and Bridges in Edmonton | 109 Dental",
        "Crowns and bridges in Queen Alexandra. Restore a broken or missing tooth after a clear exam and estimate.",
        "Crowns and bridges in Edmonton",
        "A cracked, heavily filled, or missing tooth may need a crown or a bridge. We explain the difference after we see the tooth and your bite.",
        """
        <h2>Crowns versus bridges</h2>
        <p>A crown covers one tooth. A bridge replaces a gap by using neighbouring teeth. Implants are another way to fill a space. We compare those options with cost and upkeep in mind.</p>
        """,
        "other",
        [
            ("How long does a crown take?", "Often more than one visit. Timing depends on the tooth and the lab work. We will outline that before you book treatment."),
            ("Is a bridge better than an implant?", "It depends on the bone, the neighbouring teeth, and your budget. We can compare the options at your appointment."),
        ],
        [("/services/dental-implants/", "Dental implants"), ("/services/family-dentistry/", "Family dentistry")],
        photo_src="/assets/photos/reception.webp",
        photo_alt="Reception at 109 Dental",
    )


def legal():
    page(
        "/privacy/",
        "Privacy Policy | 109 Dental Edmonton",
        "How 109 Dental handles appointment requests and contact details sent through this website.",
        "/privacy/",
        f"""
        <section class="section"><div class="container narrow">
        {crumbs([("/", "Home"), ("/privacy/", "Privacy")])}
        <h1>Privacy</h1>
        <p>We collect your name, phone number, email address and enquiry type so the office can respond to your request. If you choose a preferred dentist or leave comments, we include those in the email to the office. Please do not include medical, dental, insurance or other sensitive details.</p>
        <p>Enquiries are processed on our Hostinger website server and sent by email to {BOOKING_EMAIL}. Your email address is used as the reply-to address. FormSubmit is no longer used by this form. Sending an enquiry does not confirm an appointment.</p>
        <p>We use session storage in your browser to show the checkup and cleaning offer once per tab. It records only that the offer has appeared.</p>
        <p>The form uses a secure session cookie to prevent forged requests. For spam and duplicate protection, the server keeps keyed hashes, timestamps and delivery outcomes for up to 24 hours of active use; expired records are removed when the next enquiry is processed. These records do not contain the enquiry text or raw contact details. The form does not put enquiry content into URLs, analytics or application logs.</p>
        <p>Hostinger and the email provider process the request and email. Hosting access logs may contain technical information such as IP addresses. Email copies may remain in the clinic inbox, provider systems and backups according to their retention settings. Email delivery is not a guarantee of confidentiality or receipt.</p>
        <p>For questions about access to or correction of information you submitted, or the clinic’s retention practices, call {PHONE_DISPLAY}. Use the phone for sensitive or urgent matters.</p>
        </div></section>
        """,
        [breadcrumb_schema([("/", "Home"), ("/privacy/", "Privacy")])],
    )
    page(
        "/accessibility/",
        "Accessibility | 109 Dental Edmonton",
        "Accessibility notes for the 109 Dental website and Queen Alexandra clinic.",
        "/accessibility/",
        f"""
        <section class="section"><div class="container narrow">
        {crumbs([("/", "Home"), ("/accessibility/", "Accessibility")])}
        <h1>Accessibility</h1>
        <p>This website is built in plain HTML with keyboard-visible controls and a skip link. If a page is hard to use, email {EMAIL} and tell us the page URL.</p>
        <p>The clinic is at Suite 204, 7125 109 St NW. Ask us about building access and parking when you book so we can prepare for your visit.</p>
        </div></section>
        """,
        [breadcrumb_schema([("/", "Home"), ("/accessibility/", "Accessibility")])],
    )
    page(
        "/thank-you/",
        "Request Received | 109 Dental",
        "Thank you for contacting 109 Dental. Our team will confirm your appointment during office hours.",
        "/thank-you/",
        f"""
        <section class="section"><div class="container narrow">
        <h1>Thank you for getting in touch.</h1>
        <p>Your appointment is not confirmed until the office agrees on a time with you.</p>
        <p>The office reviews messages during open hours. If you are in pain, call <a href="tel:{PHONE_TEL}">{PHONE_DISPLAY}</a> instead of waiting on email.</p>
        <p><a href="/">Back to the homepage</a></p>
        </div></section>
        """,
        [],
    )
    page(
        "404.html",
        "Page Not Found | 109 Dental",
        "That page is not on the 109 Dental site. Use the menu or call the clinic.",
        "/",
        f"""
        <section class="section"><div class="container narrow">
        <h1>This page is not here</h1>
        <p>Try <a href="/">Home</a>, <a href="/services/">Services</a>, or <a href="/contact/">Contact</a>. Or call {PHONE_DISPLAY}.</p>
        </div></section>
        """,
        [],
    )


def write_support_files():
    urls = [p for p in GENERATED_PATHS if p not in ('/404.html', '/thank-you/', '/welcome/')]
    last_modified = {g.path: f"<lastmod>{g.updated or g.published}</lastmod>" for g in GUIDES if g.updated or g.published}
    urlset = "\n".join(
        f"  <url><loc>{CANON}{u}</loc>{last_modified.get(u, '')}</url>" for u in urls
    )
    (ROOT / "sitemap.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urlset}\n</urlset>\n',
        encoding="utf-8",
    )
    (ROOT / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\nSitemap: {CANON}/sitemap.xml\n",
        encoding="utf-8",
    )
    guide_links = "\n".join(f"- [{g.title}]({CANON}{g.path})" for g in GUIDES)
    (ROOT / "llms.txt").write_text(
        f"""# 109 Dental

{ENTITY}

## Clinic information
- [Contact, directions and office hours]({CANON}/contact/)
- [Our dentists]({CANON}/about/) — Dr. Kareem Sewidan, Dr. Steve Barkwell and Dr. Guy Girtel.
- [First visits and appointment requests]({CANON}/new-patients/)
- [CDCP and dental insurance]({CANON}/cdcp-insurance/)
- Name: 109 Dental
- Address: {NAP_STREET}, {NAP_CITY}
- Phone: {PHONE_DISPLAY}
- Email: {EMAIL}
- CDCP: accepted (confirm coverage at the visit)
- Hours: Mon–Tue 8:30–16:30, Wed–Thu 7:30–15:30, Fri 9:00–15:00, Sat–Sun closed. Please confirm Friday hours.
- Free patient parking at the building. New patients are welcome.

## Services
- [Dental services]({CANON}/services/)
- [Family dentistry]({CANON}/services/family-dentistry/)
- [Children’s dentistry]({CANON}/services/childrens-dentistry/)
- [Dental checkups]({CANON}/services/dental-checkups/)
- [Teeth cleaning]({CANON}/services/teeth-cleaning/)
- [Emergency dental care]({CANON}/services/emergency-dentist/) — For urgent concerns call {PHONE_DISPLAY}.
- [Wisdom teeth]({CANON}/services/wisdom-teeth/)
- [Dental implants]({CANON}/services/dental-implants/)
- [Cosmetic dentistry]({CANON}/services/cosmetic-dentistry/)
- [Orthodontics and Invisalign]({CANON}/services/orthodontics-invisalign/)
- [Root canals]({CANON}/services/root-canals/)
- [Crowns and bridges]({CANON}/services/crowns-bridges/)

## Patient guides
- [All guides]({CANON}/blog/)
{guide_links}
""",
        encoding="utf-8",
    )
    (ROOT / ".htaccess").write_text(
        """RewriteEngine On
RewriteCond %{HTTPS} !=on
RewriteCond %{HTTP:X-Forwarded-Proto} !https
RewriteRule ^ https://%{HTTP_HOST}%{REQUEST_URI} [L,R=301]

ErrorDocument 404 /404.html

<IfModule mod_expires.c>
  ExpiresActive On
  ExpiresByType text/css "access plus 1 month"
  ExpiresByType application/javascript "access plus 1 month"
  ExpiresByType image/svg+xml "access plus 1 month"
  ExpiresByType image/png "access plus 1 month"
  ExpiresByType image/jpeg "access plus 1 month"
</IfModule>

<IfModule mod_headers.c>
  Header set X-Content-Type-Options "nosniff"
  Header set Referrer-Policy "strict-origin-when-cross-origin"
  Header set X-Frame-Options "SAMEORIGIN"
</IfModule>
""",
        encoding="utf-8",
    )
    print("wrote support files")


def guide_rows(guides):
    rows = "".join(
        f'<li><a href="{g.path}"><span>{esc(g.title)}</span>{icon("arrow")}</a></li>'
        for g in guides
    )
    return f'<ul class="guide-rows">{rows}</ul>'


def related_guides(path):
    guides = [g for g in GUIDES if path in g.related]
    if not guides:
        return ""
    return f'<aside class="further-reading"><p class="kicker">Patient guides</p>{guide_rows(guides)}</aside>'


def write_guide_feed():
    feed = ET.Element("rss", version="2.0")
    channel = ET.SubElement(feed, "channel")
    ET.SubElement(channel, "title").text = "109 Dental patient guides"
    ET.SubElement(channel, "link").text = CANON + "/blog/"
    ET.SubElement(channel, "description").text = "Answers to dental questions for Edmonton patients."
    ET.SubElement(channel, "language").text = "en-CA"
    for guide in GUIDES:
        item = ET.SubElement(channel, "item")
        ET.SubElement(item, "title").text = guide.title
        ET.SubElement(item, "link").text = CANON + guide.path
        ET.SubElement(item, "guid", isPermaLink="true").text = CANON + guide.path
        ET.SubElement(item, "description").text = guide.intro
    ET.indent(feed)
    ET.ElementTree(feed).write(ROOT / "blog/feed.xml", encoding="utf-8", xml_declaration=True)


def guide_article(guide):
    trail = [("/", "Home"), ("/blog/", "Patient guides"), (guide.path, guide.title)]
    url = CANON + guide.path
    image = "/assets/photos/" + guide.photo
    clinic = {"@type": "Organization", "@id": CANON + "/#clinic", "name": NAP_NAME, "url": CANON + "/"}
    posting = {
        "@context": "https://schema.org", "@type": "BlogPosting", "@id": url + "#article",
        "mainEntityOfPage": url, "url": url, "headline": guide.title, "description": guide.intro,
        "articleSection": guide.topic, "image": CANON + image, "inLanguage": "en-CA",
        "author": clinic, "publisher": clinic, "isPartOf": {"@id": CANON + "/blog/#guides"},
    }
    stamp = ""
    if guide.published:
        posting["datePublished"] = guide.published.isoformat()
        label = guide.published.strftime("%B %d, %Y").replace(" 0", " ")
        stamp = f' · <time datetime="{guide.published.isoformat()}">{label}</time>'
    if guide.updated:
        posting["dateModified"] = guide.updated.isoformat()
        label = guide.updated.strftime("%B %d, %Y").replace(" 0", " ")
        stamp += f' · Updated <time datetime="{guide.updated.isoformat()}">{label}</time>'
    care = "".join(f'<li><a href="{p}">{esc(CARE_LABELS[p])}</a></li>' for p in guide.related)
    invitation = ('<p>For urgent concerns, please call. Online requests are for routine visits.</p>'
                  if "/services/emergency-dentist/" in guide.related else
                  f'<a class="btn btn-primary" href="/contact/#book">Request a visit {icon("arrow")}</a>')
    body = f"""
    <article class="patient-article">
      <header class="section section-alt">
        <div class="container">
          {crumbs(trail)}
          <div class="guide-heading">
            <div>
              <p class="kicker">{esc(guide.topic)}</p>
              <h1>{esc(guide.title)}</h1>
              <p class="lede">{esc(guide.intro)}</p>
              <p class="guide-byline">By <a href="/about/">109 Dental</a> · Edmonton{stamp}</p>
            </div>
            {photo(guide.alt, src=image, eager=True)}
          </div>
        </div>
      </header>
      <div class="container section guide-columns">
        <div class="guide-copy">
          {guide.body}
          <a class="text-link" href="/blog/">More patient guides {icon("arrow")}</a>
        </div>
        <aside class="guide-more">
          <p class="kicker">At 109 Dental</p>
          <ul class="list">{care}</ul>
          {invitation}
          <p><a class="phone-link" href="tel:{PHONE_TEL}">{icon("phone")} {PHONE_DISPLAY}</a></p>
        </aside>
      </div>
    </article>"""
    page(guide.path, guide.title + " | 109 Dental", guide.intro, "/blog/", body,
         [breadcrumb_schema(trail), json.dumps(posting, ensure_ascii=False)], article=guide)


def guide_index():
    trail = [("/", "Home"), ("/blog/", "Patient guides")]
    featured, *others = NEW_GUIDES
    collection = {
        "@context": "https://schema.org", "@type": "CollectionPage", "@id": CANON + "/blog/#guides",
        "isPartOf": {"@type": "WebSite", "@id": CANON + "/#website", "name": NAP_NAME, "url": CANON + "/"},
        "name": "Patient guides", "url": CANON + "/blog/", "inLanguage": "en-CA",
        "mainEntity": {"@type": "ItemList", "itemListElement": [
            {"@type": "ListItem", "position": i, "name": g.title, "url": CANON + g.path}
            for i, g in enumerate(GUIDES, 1)
        ]},
    }
    body = f"""
    <section class="section guide-index">
      <div class="container">
        {crumbs(trail)}
        <h1>Patient <em>guides.</em></h1>
        <article class="guide-heading guide-feature">
          {photo(featured.alt, src="/assets/photos/" + featured.photo, eager=True)}
          <div>
            <p class="kicker">{esc(featured.topic)}</p>
            <h2><a href="{featured.path}">{esc(featured.title)}</a></h2>
            <p class="lede">{esc(featured.intro)}</p>
            <a class="text-link" href="{featured.path}">Read the guide {icon("arrow")}</a>
          </div>
        </article>
      </div>
    </section>
    <section class="section section-alt">
      <div class="container two-col">
        <div><h2>Planning <em>a visit.</em></h2>{guide_rows(others)}</div>
        <div><h2>Treatment <em>questions.</em></h2>{guide_rows(GUIDES[len(NEW_GUIDES):])}</div>
      </div>
      <div class="container guide-links">
        <a class="text-link" href="/services/">Explore dental services {icon("arrow")}</a>
        <a href="blog/feed.xml">Subscribe via RSS</a>
      </div>
    </section>"""
    page("/blog/", "Dental Blog & Patient Guides | 109 Dental Edmonton",
         "How to read an Alberta dental estimate, transfer X-rays, use a U of A student plan and plan your child’s first visit. Patient guides from 109 Dental in Edmonton.",
         "/blog/", body, [breadcrumb_schema(trail), json.dumps(collection, ensure_ascii=False)])
    write_guide_feed()


def launch_pages():
    path = '/cdcp-insurance/'
    body = f'''<section class="section"><div class="container narrow">
    {crumbs([('/', 'Home'), (path, 'CDCP & insurance')])}
    <p class="kicker">Planning your visit</p><h1>CDCP and dental insurance.</h1>
    <p class="lede">109 Dental accepts the Canadian Dental Care Plan. Bring your coverage details and ask about your estimated share of the cost before treatment.</p>
    {CDCP_BODY}<h2>Questions about coverage</h2>{faq_block(CDCP_FAQS)}
    {related_guides(path)}
    <p><a class="btn btn-primary" href="/contact/#book">Request a visit</a></p>
    </div></section>'''
    page(path, 'CDCP & Dental Insurance in Edmonton | 109 Dental', 'Plan your visit to 109 Dental: CDCP, private insurance, estimates, and what to bring. Call (780) 435-5300 with coverage questions.', path, body, [faq_schema(CDCP_FAQS), breadcrumb_schema([('/', 'Home'), (path, 'CDCP & insurance')])])
    for item in EXTRA_PAGES:
        path, title, intro, content, source, source_name, related = item
        if not path.startswith('/services/'):
            continue
        trail = [('/', 'Home'), ('/services/', 'Services'), (path, title)]
        body = f'''<section class="section"><div class="container">
        {crumbs(trail)}
        <p class="kicker">Dental services</p><h1>{esc(title)}</h1><p class="lede">{intro}</p>
        </div></section><section class="section section-alt"><div class="container two-col guide-grid">
        <div>{content}<h2>Planning a visit to 109 Dental</h2>
        <p>Call (780) 435-5300 to ask which appointment to book and whether the care you need is available at the clinic. Bring any referral, recent dental records, medication list, and coverage details. An assessment helps determine the next step, including whether a referral is needed.</p>
        <p><a href="{related}">Related care at 109 Dental</a> · <a href="/cdcp-insurance/">CDCP and insurance</a></p>
        <p class="form-note">General information, not a personal treatment plan. <a href="{source}">{esc(source_name)}</a>.</p>
        {related_guides(path)}
        <a class="btn btn-primary" href="/contact/#book">Request an appointment</a></div>
        {photo('A treatment room at 109 Dental', src='/assets/photos/operatory.webp')}
        </div></section>'''
        page(path, title + ' | 109 Dental Edmonton', intro, path, body, [breadcrumb_schema(trail)])
    for guide in GUIDES:
        guide_article(guide)
    guide_index()


def write_migration():
    migration = json.loads((SOURCE_ROOT / 'tools/migration.json').read_text(encoding='utf-8'))
    rules = []
    for row in migration:
        if row['from'] != row['to']:
            pattern = re.escape(row['from'].strip('/'))
            rules.append(f"RewriteRule ^{pattern}/?$ {row['to']} [R=301,L,NE]")
    path = ROOT / '.htaccess'
    config = path.read_text(encoding='utf-8')
    config = config.replace('RewriteEngine On', 'RewriteEngine On\n\n# Preserve old website URLs. Exact matches only; no homepage catch-all.\n' + '\n'.join(rules), 1)
    if not PREVIEW:
        config = config.replace('RewriteEngine On', 'RewriteEngine On\n# Canonical host, only for the approved production domain.\nRewriteCond %{HTTP_HOST} ^www\\.109dental\\.ca$ [NC]\nRewriteRule ^ https://109dental.ca%{REQUEST_URI} [R=301,L]', 1)
    config = config.replace('  Header set X-Content-Type-Options', '  <FilesMatch "\\.html$">\n    Header set Cache-Control "no-cache"\n  </FilesMatch>\n  Header set X-Content-Type-Options')
    path.write_text(config, encoding='utf-8')
    (ROOT / 'build-manifest.json').write_text(json.dumps({'mode': 'preview' if PREVIEW else 'production', 'pages': GENERATED_PATHS}, indent=2), encoding='utf-8')


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--production", action="store_true", help="Remove preview banner and allow indexing; use only for an approved launch.")
    parser.add_argument('--output-dir', type=Path, help='Build into a separate directory, leaving the review build intact.')
    args = parser.parse_args()
    if args.output_dir:
        import shutil
        ROOT = args.output_dir.resolve()
        ROOT.mkdir(parents=True, exist_ok=True)
        for folder in ('assets', 'css', 'js', 'api'):
            shutil.copytree(SOURCE_ROOT / folder, ROOT / folder, dirs_exist_ok=True)
    PREVIEW = not args.production
    home()
    about()
    contact()
    new_patients()
    welcome()
    reviews()
    services_hub()
    wisdom()
    remaining_services()
    launch_pages()
    legal()
    write_support_files()
    write_migration()
