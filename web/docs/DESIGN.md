# Design research and design system

This page records how the visual direction of the TrafficSim web app was chosen. It covers which Framer
pages were actually opened, how the candidates compare, why one was picked, and which design
tokens were adapted. The screenshots in `design-research/` were taken during the research.
The screenshots in `screenshots/` show the finished app.

## 1. Where I looked

All pages below were opened in a real browser during this project:

| Source | URL |
| --- | --- |
| Marketplace templates (searched "dashboard") | https://www.framer.com/marketplace/templates/?search=dashboard |
| Templates, SaaS category | https://www.framer.com/marketplace/templates/categories/saas/ |
| Marketplace search "dashboard" | https://www.framer.com/marketplace/search/?q=dashboard |
| Marketplace search "analytics" | https://www.framer.com/marketplace/search/?q=analytics |
| Marketplace search "data" | https://www.framer.com/marketplace/search/?q=data |
| Marketplace search "map" | https://www.framer.com/marketplace/search/?q=map |
| Gallery (redirects to /community/gallery/) | https://www.framer.com/gallery/ |
| Gallery, SaaS category | https://www.framer.com/community/gallery/categories/saas/ |

The Gallery shows real customer websites. These are marketing sites, not templates you can
license. I used them only to calibrate taste and did not adopt anything from them. The candidates
below are all Marketplace templates, because a template's listing states how it may be used.

## 2. Templates evaluated (9)

Each listing page was opened. The description in the table is a summary of the listing text, and the
screenshot is the one I took.

| # | Template | Listing | Category / price shown | What it is | Fit for a live traffic simulator |
| - | --- | --- | --- | --- | --- |
| 1 | **Caliper** | https://www.framer.com/marketplace/templates/caliper/ (live: https://caliper.framer.website/) | SaaS · Free ("Remix for Free") | A clean, data-heavy template for SaaS analytics. Cool grey surfaces, sharp type with an italic accent, and a hero chart with a hover "lens". | **High.** Cool neutrals keep a dense map readable. A single cobalt accent plus orange maps naturally to normal versus priority/alert. The mono "Fig. 1" captions suit a technical tool. `caliper-*.{png,jpg}` |
| 2 | **Sightline** | https://www.framer.com/marketplace/templates/sightline/ | SaaS · $129 | An analytics dashboard: 8 pages, 11 interactive code components, KPIs, charts, tables and a live activity feed. | **High for layout** (sidebar app shell, KPI row, activity feed). It is paid, so only the general layout idea is used. `sightline.png` |
| 3 | **Logit** | https://www.framer.com/marketplace/templates/logit/ | AI · Free | A site for an "AI data analyst". Bold black type, a yellow highlight, and the rows behind every number. | **Medium-high.** The idea that every number links to its source matches the spec's "real data only" rule. The loud yellow and black would fight the traffic-light colours. `logit.png` |
| 4 | **Tessel Analytics** | https://www.framer.com/marketplace/templates/tessel-analytics/ | AI · Free | Light template for AI/data startups: a soft sky backdrop, a tilting dashboard and live cursors. | Medium. Attractive, but built for marketing; the gradients would add noise behind a map. `tessel-analytics.png` |
| 5 | **Revenue** | https://www.framer.com/marketplace/templates/revenue/ | SaaS · Free | A premium dark landing page for revenue analytics. | Low-medium. A fully dark UI cuts the contrast of red, amber and green signals and is tiring for long sessions. `revenue.png` |
| 6 | **ORQENTA** | https://www.framer.com/marketplace/templates/orqenta/ | SaaS · Free | Light fintech dashboard with warm coral accents. | Medium-low. The warm coral accent clashes with the red/orange simulation states. `orqenta.png` |
| 7 | **Record** | https://www.framer.com/marketplace/templates/record/ | AI · Free | Dark "chat with your data" platform. | Low. Dark and chat-focused; it has no data-visualisation vocabulary to borrow. `record.png` |
| 8 | **Yardline** | https://www.framer.com/marketplace/templates/yardline/ | Portfolio · Free | A 3D map portfolio: a truck drives lanes, waits for traffic and backs into bays. | Low as a design system (it is a portfolio). Thematically close to this project, and it confirmed that vehicles should keep to their lane and animate between real positions. `yardline.png` |
| 9 | **Clario** | https://www.framer.com/marketplace/templates/clario/ | Fintech · Free | Dark SaaS/fintech page with a neon-green accent. | Low. Neon green would be confused with a green light. `clario.png` |

## 3. Shortlist

| | Caliper | Sightline | Logit |
| --- | --- | --- | --- |
| Map readability (calm, cool background) | ✅ cool grey canvas, white cards | ✅ light | ⚠️ warm off-white, heavy black |
| Accent colours free of conflicts with red, amber and green | ✅ cobalt plus one orange | ✅ blue | ❌ yellow highlight |
| Data vocabulary (mono labels, captions, charts) | ✅ mono eyebrows, "Fig." captions, lens tooltip | ✅ KPI and chart cards | ✅ "rows behind the number" |
| App-shell pattern | — (marketing site) | ✅ sidebar and dashboard | — |
| Licence for this use | Free remix | Paid ($129) | Free remix |
| Arabic/RTL friendliness | ✅ simple geometric sans; pairs well with IBM Plex Sans Arabic | ✅ | ⚠️ display type is Latin-only in character |

## 4. Choice: Caliper

**Reference:** https://www.framer.com/marketplace/templates/caliper/ (live preview https://caliper.framer.website/)

Why:

1. **The palette fits the domain.** The palette is cool grey, navy ink, one cobalt accent and one orange.
   Traffic lights need red, amber and green to read without competition. Caliper's palette leaves
   those three colours free, so: cobalt marks regular vehicles and routes, orange marks priority
   vehicles and roadworks, and signal colours appear only on lights.
2. **It is an instrument, not a poster.** Mono uppercase eyebrows, "Fig. 1 —" captions and the
   hover "lens" card fit a simulator where every number comes from the engine.
3. **It suits long sessions.** Light surfaces with soft shadows stay readable for long periods.
   Dark templates (Revenue, Record, Clario) were rejected for this reason.
4. **The licence is clear.** The template is listed as free to remix. Only design *tokens* were
   adapted (colour values, type choices, radii, a shadow recipe), and those are not copyrightable
   expression. All components, layout, copy, icons (Lucide, ISC) and illustrations were written
   from scratch for this project. No Framer code, images or text were copied.

From **Sightline** I took only the general idea of a sidebar app shell with a KPI row and an
activity feed. That layout pattern is common in dashboards. None of Sightline's components or
styling were used.

## 5. Tokens extracted from the live Caliper site

These values were measured from the computed styles of https://caliper.framer.website/ in the
browser:

| Token | Caliper value | Used as (`frontend/src/styles.css`) |
| --- | --- | --- |
| Ink | `rgb(11,16,32)` `#0B1020` | `--color-ink`: text, navy surfaces (playback bar, console) |
| Ink 2 | `rgb(90,98,117)` `#5A6275` | `--color-ink-2`: secondary text |
| Ink 3 | `rgb(154,162,181)` `#9AA2B5` | `--color-ink-3`: hints, units |
| Canvas | `rgb(236,238,242)` `#ECEEF2` | `--color-canvas`: page background |
| Subtle | `rgb(244,245,248)` `#F4F5F8` | `--color-subtle`: inner panels |
| Cobalt | `rgb(36,66,255)` `#2442FF` | `--color-cobalt`: vehicles, routes, primary buttons |
| Cobalt soft | `rgb(125,141,255)` `#7D8DFF` | `--color-cobalt-soft`: low road load |
| Orange | `rgb(255,106,26)` `#FF6A1A` / `rgba(255,106,26,.12)` | `--color-orange`: priority, roadworks |
| Display type | Instrument Sans 500, tight tracking (56px at −2.52px) | Page titles, KPI labels |
| Accent type | Instrument Serif italic | One italic word per title ("City *workspace*") |
| Labels | IBM Plex Mono 12px | Eyebrows, coordinates, numbers |
| Radii | 999 / 20 / 16 / 12 | Pills / cards / – / inner panels |
| Lens shadow | `0 18px 40px -18px rgba(11,16,32,.45), 0 1px 2px rgba(11,16,32,.08)` | Hover cards, dialogs, playback bar |

These were added for the simulation and are not taken from Caliper:

- Signal colours: go `#12A150`, caution `#F0A500`, stop `#E5484D`.
- **IBM Plex Sans Arabic** for Arabic text.

Fonts are self-hosted from `@fontsource` packages under the SIL Open Font License.

## 6. Screenshots

**Research** (`design-research/`):
- `caliper-marketplace-hero.png` and `caliper-live-{hero,cards,metrics}.jpg`
- `sightline.png`, `logit.png`, `tessel-analytics.png`, `revenue.png`
- `orqenta.png`, `record.png`, `yardline.png`, `clario.png`

**Finished app** (`screenshots/`):

| File | View |
| --- | --- |
| `en-workspace-inspector.jpg` | Workspace with the inspector and hover lens |
| `en-shortest-path.jpg` | Shortest-path tool |
| `en-scenarios.jpg` | Demo scenarios |
| `en-analytics.jpg` | Analytics |
| `en-guide.jpg` | Guide |
| `ar-workspace.jpg` | Workspace in Arabic (RTL) |
| `ar-command-mode.jpg` | Command mode in Arabic |
| `ar-workspace-20x20.jpg` | 20×20 grid with 80 vehicles |
| `en-responsive-mobile-tablet.jpg` | Phone and tablet widths |
