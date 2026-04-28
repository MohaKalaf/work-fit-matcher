# Survey App

A single-file, dependency-free survey app that renders the M2 question bank.

## What it does

Walks a candidate through 50+ questions, applies skip logic (physical environment is skipped if location is fully remote), captures their priority ranking and deal-breakers, and renders a profile page with a radar chart, per-category attribute breakdowns, and a JSON download.

## What's in the file

`index.html` is a single self-contained file:

- All survey data embedded as JSON (~36 KB)
- Vanilla JS, no framework or build step
- CSS variables for theming
- Two web fonts loaded from Google Fonts (Fraunces + Be Vietnam Pro)
- ~80 KB total

No backend. No tracking. State lives in memory only — refreshing the page clears responses.

## Hosting it

**On any static host (your website, Netlify, Vercel, etc.):**
Upload `index.html`. That's it.

**On GitHub Pages:**
Drop it in your repo, enable Pages on the branch, link to `index.html`.

**Locally:**
Open `index.html` in any modern browser. The Google Fonts request needs internet; everything else works offline.

## What it isn't

- Not a matching engine. That's M4 / M5 — this only captures the candidate-side profile.
- Not persistent. Refresh and you start over. M3 deliberately keeps state in memory; persistence would need a backend.
- Not piloted. Every question is a hypothesis until tested with real respondents.

## Known small things

- The two web fonts are CDN-loaded; if you want to fully self-contain the file, swap to system fonts or inline the fonts as base64.
- The radar shows preference *strength* (distance from midpoint), not preference *direction*. This is deliberate — a directional radar would imply "more is better" which the whole project argues against.
- For a candidate who picks all midpoints, the radar polygon collapses to the centre. That's correct (no defined preferences) but visually empty.

## Re-generating the file

If you change `taxonomy.yaml` or `questions.yaml`, rebuild with:

```bash
python3 -c "
import json, yaml
# (the small build script in build.py)
"
```

The build pipeline lives in the repo's commit history rather than as a permanent script — for a v1 with infrequent updates, hand-running is fine.
