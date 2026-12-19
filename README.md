# 109 Dental website

Plain HTML, CSS and JavaScript for 109 Dental in Edmonton. The Python generator is the source of truth for shared templates and page copy. The committed build serves https://109dental.ca/ through Hostinger.

## Publishing patient guides

Add each article to the front of `NEW_GUIDES` in `tools/patient_guides.py`. Use a stable path, an accurate publication date, the original source links, an existing clinic photo and the relevant clinic pages. Use the optional `updated` date for substantive revisions. The first guide is featured and the first four appear on the homepage. The generator creates the article, links, sitemap, article metadata, feed and directory. The original articles keep their original addresses.

Before publishing, check source links, benefits and fee guide years. Avoid quoting plan amounts as a clinic price or suggesting an unverified network affiliation. Only name a clinician as a reviewer after they review the text.

Run `python tools/generate.py --production` and `python tools/check_site.py --production` for the live build. Confirm the new content on the public domain after the Hostinger deployment from `cursor/booking-form-gmail-2808`. Keep the preview build separate from the live files.

## Build and check

```sh
python tools/generate.py
python tools/check_site.py
node tools/check_base_paths.mjs
node --check js/main.js
python -m http.server 8099
```

The default build includes a small preview banner and `noindex, follow` on every page. Generated HTML is committed with the generator. Do not edit generated pages alone.

Only after an approved launch:

```sh
python tools/generate.py --production
```

Production mode removes the preview banner and general noindex rule. Thank-you and 404 pages remain noindex. The review validator intentionally expects a review build. A deployment must use the correct build mode and verify effective HTTP headers/robots on the actual hostname.

## Design and interactions

- The homepage pairs existing clinic photographs with a manual photo tour. The building illustration is in `assets/109-street.svg`. Newsreader and DM Sans are hosted locally with their licences in `assets/fonts/`.
- The checkup and cleaning offer uses session storage to appear once per tab. Direct links to a section such as the booking form bypass the offer. The offer copy lives in `visit_offer()` and the illustration in `assets/visit-gift.svg`.
- The treatment directory filters on the device using service labels and patient wording in `services_hub()`. The full directory and question panels remain available without JavaScript.
- Booking shortcuts use the current page's form when available. The forms send requests to `api/enquiry.php` over HTTPS for delivery to 109dentaloffice@gmail.com. The public contact address remains dental_appointment@shaw.ca.

## Base paths and review links

Assets and navigation are base-relative. Keep GitHub's `/109-dental-site/` prefix and the root-domain behavior intact.

Content pages use relative base paths so links and assets work without JavaScript on Hostinger, the production domain, localhost and GitHub project previews. The custom 404 uses the host root, as configured for production.

Local review: http://127.0.0.1:8099/ after starting the server above.

A separate 109-dental-review GitHub Pages project is supported by the base-path code but has not been created or published. Public review publication needs AJ's approval. The source of truth remains stockwise-support/109-dental-site.

Preview locations:

- https://stockwise-support.github.io/109-dental-site/
- https://blueviolet-rhinoceros-423405.hostingersite.com/

GitHub Pages builds main and still shows the older build. Hostinger auto-deploys cursor/booking-form-gmail-2808, confirmed in its deployment dashboard. Do not force-push or change DNS to publish a review.

## Clinic facts awaiting confirmation

- Friday hours. The existing site's 9 AM to 3 PM hours remain visible with a call-to-confirm note; Friday is omitted from schema until confirmed.
- Direct billing and new-patient availability. Existing pages already say CDCP is accepted; that copy was left unchanged.
- Steve/Steven Barkwell spelling, both dentists' bios, offered services and emergency arrangements.
- Parking/building-access instructions and official social accounts.
- PHP enquiry delivery to 109dentaloffice@gmail.com was accepted by Hostinger on November 12. One authorized synthetic enquiry was sent; inbox receipt and staff response ownership still need confirmation. FormSubmit is no longer used.
- Any patient quote needs the appropriate approval and consent. The review page only links to the clinic's Google listing.

The implant FAQ distinguishes CDCP exclusions from private coverage, based on Health Canada's CDCP Dental Benefits Guide: https://www.canada.ca/en/services/benefits/dental/dental-care-plan/guide.html

## Launch hold

The November 10 migration map accounts for all 42 current production sitemap URLs: 29 retained paths and 13 exact permanent redirects. See tools/migration.json and docs/LAUNCH.md. Clinical sign-off, booking inbox delivery, account-level checks, and approved production deployment remain launch gates.

Verify production robots.txt directly. The Hostinger temporary hostname served a Googlebot block that differed from the repository file during the audit. Preview noindex must not accidentally remain on production, and robots must allow crawlers to read noindex on review hosts.

AJ authorized the DNS cutover on November 12; see docs/LAUNCH.md for the applied changes and remaining live checks. Do not submit additional test enquiries without authorization.

## Identity and assets

109 Dental, Suite 204, 7125 109 St NW, Edmonton, AB T6G 1B9.
Phone: (780) 435-5300. Public email: dental_appointment@shaw.ca. Booking form delivery: 109dentaloffice@gmail.com.

Use the existing clinic images in assets/photos and original logo in assets/brand-logo.png. See assets/photos/SOURCES.txt. Do not mix Vista or Redwater content, tracking or assets into this repository. Do not invent clinic facts, medical claims or awards. Keep copy direct, with no em dashes.

## Launch preparation

See [launch handoff](docs/LAUNCH.md) for production packaging, validation, migration decisions, and remaining checks. `tools/launch_content.py` holds the supplemental patient copy and primary references. `tools/prepare_release.py` builds and validates an isolated production ZIP without changing the review files.

November 12: the current blueviolet-rhinoceros preview serves the latest website and PHP form. The previous palevioletred-ant address was obsolete. DNS remains unchanged. Hostinger rewrites canonical links on the temporary preview; production canonicals must be checked again after launch. See docs/LAUNCH.md for mail and privacy follow-up.
