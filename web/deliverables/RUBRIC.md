# Proposed internal rubric and self-check

> **This rubric is a proposal written for the team's own preparation.** It is not the department's
> official marking scheme, which was not provided. Replace the weights with the official ones if the
> supervisor shares them.

Each criterion: weight, what "excellent" looks like, the evidence in this repository, and an honest
status. "Open" items need the team, not code.

| # | Criterion | Weight | Excellent means | Evidence | Status |
|---|---|---|---|---|---|
| 1 | Problem understanding & objectives | 5 % | Clear problem, measurable goals, scope stated | Report §1; presentation slides 2–3 | Done |
| 2 | Model correctness (lights, queues, streets, priority, roadworks) | 15 % | Rules implemented as specified and tested | `TrafficSim/*.py`; 59 engine tests; `docs/ENGINE-AUDIT.md` A5–A8 | Done |
| 3 | Algorithm (Dijkstra) & complexity | 10 % | Correct, explained, complexity justified, measured | `shortest_path.py`; E4 timings; report §3 | Done |
| 4 | Code quality & structure | 10 % | Small classes, clear names, comments, no duplication; original untouched | UML (fig1); 25/25 original files unchanged | Done |
| 5 | Testing & verification | 10 % | Automated tests at every layer + production checks | 59 + 48 + 11 tests; production 16/16; QR decoded | Done |
| 6 | Experiments & analysis | 10 % | Reproducible experiments, real numbers, honest discussion | `assets/data/experiments.py`, `results.json`, 3 charts | Done |
| 7 | User interface & bilingual support | 10 % | Usable, accessible, EN/AR with RTL | 3D city, Lite 2D, `?classic`; screenshots | Done |
| 8 | Real-time shared simulation | 10 % | Server-authoritative, resilient, secure limits | `live.py`, `live/client.ts`, 13 live tests, `docs/REALTIME.md` | Done |
| 9 | Deployment & security | 5 % | HTTPS/WSS, health check, no secrets in Git, documented | `docs/DEPLOYMENT.md`; secret only in Railway variables | Done |
| 10 | Documentation (report, guide, README) | 10 % | Complete, accurate, referenced, matches the code | `02-scientific-report`, `03-team-defense-guide`, READMEs | Done (team to fill blanks) |
| 11 | Presentation & defence | 5 % | Every member explains any part of the code; live demo works; backup plan | `01-presentation`; guide §Q&A, demo script, rehearsal log | **Open — needs rehearsal by the team** |

## Known weaknesses to be ready for

1. Engine limitations A1–A3 (arrived vehicles kept, LIFO between ambulances, head-of-line blocking) —
   documented, not fixed, because the original project must stay unchanged.
2. The live city is in memory and single-process: a restart loses it; it cannot scale to several replicas.
3. 150 concurrent users was **not** load-tested (the production test used up to 12 connections).
4. Dijkstra uses travel time only, not waiting at lights.
5. Automatic redeploy on push is not set up; redeploys are started from the Railway dashboard.

## Blanks the team must fill before submission

Course name/code · student IDs · submission date · supervisor's full name · confirm the English
spelling of every name.
