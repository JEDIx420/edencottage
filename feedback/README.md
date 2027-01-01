# Private feedback for Eden Cottage

The [public viewer](https://jedix420.github.io/edencottage/#feedback) sends feedback to the `design-review` form in the dedicated Netlify project `eden-cottage-inbox`. The team owner can read submissions under **Forms → design-review** in the signed-in Netlify dashboard. Check the spam view if a submission is missing. Access follows project team permissions. Never commit responses, downloaded inbox files or administrative tokens.

## Submission flow

1. A visitor types a suggestion or chooses to include saved drawing pins. Each included pin has the sheet name, note text and a position link. The link encodes coordinates only. The reviewer name is optional.
2. Only pressing **Submit feedback** creates the hidden Netlify form frame. The viewer and frame check each other's origin and window before sending data. The viewer accepts the receipt for its current submission reference only.
3. The form sends a URL-encoded POST to Netlify Forms with the optional reviewer name, suggestion, sheet IDs, included notes, drawing revision and reference. No PDF or survey is transmitted. A successful response from the receipt page confirms acceptance by the form service. The reference helps match retries. It is not a password or a public retrieval link.
4. The browser keeps pinned drafts in revision-specific local storage until cleared. An unsubmitted general comment lasts in the current tab. The public site has no API for reading feedback.

## Deployment

The main site is published by GitHub Pages. Keep Netlify form detection enabled. The separate Netlify deployment uses only this directory, with `public/` as its publish directory. It contains the form declaration, relay, success page, index and response headers. If the form or relay changes, redeploy this folder independently to the existing project. Keep `.netlify` state out of Git. Changes to the viewer alone only need the GitHub Pages build.

Run `node web/check-feedback.mjs` from the repository root after rebuilding the viewer. The test browser uses local fixtures and blocks network access. It checks general comments, pin inclusion, opt-out, receipts, retries and duplicate-click handling. Use the project dashboard to verify genuine submissions. Do not forward private comments into public issues.
