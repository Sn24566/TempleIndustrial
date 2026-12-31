# templeindustrial.com

The site is built from one file: `data/site.json`. Every property page, table, flyer, structured-data block, `llms.txt` and marketplace listing is generated from it.

## Change a fact or mark a property leased

1. Edit `data/site.json`. For a leased property, set `"status": "leased"`.
2. Set that property's `"last_updated"` to today's date.
3. Commit to `main`. GitHub builds and publishes the site.

Statuses: `available`, `coming`, `leased`.

Only add facts that are confirmed. Leave unknown facts out. This repository is public, so keep tenant, negotiation and security information out of it.

## Build locally

    pip install fpdf2 pillow
    python build.py

Output goes to `_site/`. Copy for Crexi, CommercialCafe, CoStar and LoopNet is written to `marketplace-listings/`; commit it after a change.

## Old version

The site before the redesign is on the `pre-redesign-backup` branch.
