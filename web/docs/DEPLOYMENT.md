# Deployment record — Railway

**Public URL:** https://trafficsim-web-production.up.railway.app
**Join link (encoded in the QR code):** https://trafficsim-web-production.up.railway.app/?join

## What runs where

| Item | Value |
|---|---|
| Platform | Railway, project `TrafficSim`, service `trafficsim-web`, environment `production` |
| Region | europe-west4 (as reported by Railway for the deployment) |
| Source | GitHub `mohammadNafia/TrafficSim-`, branch `main` (first deployment: commit `ad35aa7`) |
| Build | `web/Dockerfile` (repo root as build context): Node 22 builds the frontend, Python 3.13-slim runs it |
| Process | `uvicorn app.main:app --workers 1 --proxy-headers`, non-root user, listens on Railway's `PORT` (8080) |
| Replicas | 1 (required: the live city lives in the memory of one process; see [REALTIME.md](REALTIME.md) §9) |
| Health check | `GET /api/health`, 60 s window; restart policy ON_FAILURE, 5 retries |
| TLS | Railway edge, Let's Encrypt certificate for `*.up.railway.app`; plain HTTP answers 301 to HTTPS |
| WebSocket | `wss://trafficsim-web-production.up.railway.app/api/live/ws` |

## Service variables

| Name | Purpose | Secret? |
|---|---|---|
| `RAILWAY_DOCKERFILE_PATH` | `web/Dockerfile` | no |
| `TRAFFICSIM_ROOM_NAME` | `Al-Nahrain Live City` | no |
| `TRAFFICSIM_HOST_KEY` | key that makes a browser the host (pause, speed, reset, new city) | **yes** — kept only in Railway's variables and given to the team privately; never committed |

Nothing else is needed: there is no database, no API key and no paid add-on.

## How to redeploy

Push to `main`, then start a deployment of the latest commit from the Railway dashboard (service →
Deployments → Deploy). A later documentation-only push did **not** start a deployment by itself, so do
not rely on automatic deploys unless the Railway GitHub app is installed on the repository. Railway
builds the Dockerfile and swaps the deployment after `/api/health` answers.
A redeploy restarts the process, so the shared city starts again from a fresh showcase city; connected
browsers reconnect automatically.

## Becoming the host on presentation day

Open `https://trafficsim-web-production.up.railway.app/?host=<the key>` once on the presenting laptop.
The key is saved in that browser and removed from the address bar. The live pill then shows a crown.

## Verification (11 December 2026)

Checks run from a Windows machine against the public URL after the first deployment.

| Check | Result |
|---|---|
| `GET /api/health` | 200 `{"status":"ok","engine":"TrafficSim"}` |
| `GET /api/live` | 200, room "Al-Nahrain Live City", clock running |
| `GET /` and `/?join` | 200 HTML |
| `http://` → `https://` | 301 |
| Certificate | Let's Encrypt, CN `*.up.railway.app`, valid until 24 Feb 2027 |
| Multi-client WSS test, 8 clients + host + extra clients | **16 / 16 checks passed** — see [`deliverables/assets/verification/production-multiclient-test.json`](../deliverables/assets/verification/production-multiclient-test.json) |
| Browser, desktop, Arabic | Live drawer, presence, "Send a car" → vehicle and feed item appear (screenshot `prod-live-desktop-ar.jpg`) |
| Browser, two 390 px phone-size views side by side | Both connected, presence "3 online", same minute on both (screenshot `prod-live-phone-ar.jpg`) |
| QR code | Decoded independently with OpenCV from the PNG (2048 px and down-scaled to 300 px) and from the rasterised SVG: all give `https://trafficsim-web-production.up.railway.app/?join`, which answers 200 |

Measured in the multi-client test (from the test machine to the europe-west4 deployment):

* join (TLS + WebSocket + first full state): median 701 ms, max 749 ms for 8 clients joining at once
* action acknowledged: 91 ms; vehicle visible on the other 7 clients: median 100 ms, max 103 ms
* state broadcasts: 5 in 5 s at speed 1×, about 53 KB each (uncompressed JSON)
* welcome message: about 48 KB

These numbers depend on the network between the viewer and Railway; they are measurements from one
location on one day, not guarantees.
