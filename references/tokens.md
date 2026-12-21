# Tokens

Tokens come before components: every component spec names its tokens, and Figma components bind to
variables. Do this phase once, then add tokens only when a component needs one (flag it, ask, add it in
both the DS page and Figma).

## 1. Draft the list

Read the source of truth and collect every colour, font size/line height/weight, spacing, radius,
shadow, motion value and layout width actually used. Group and name them:

- Title Case groups with a slash in Figma, kebab in CSS: `Surface/Primary` ↔ `--surface-primary`,
  `Text/Secondary` ↔ `--text-secondary`, `Space/4` ↔ `--space-4`, `Radius/MD` ↔ `--radius-md`.
- Semantic names (what it's for), not values (`Surface/Inverse`, not `Gray/900`). Keep a primitive
  layer only if the source has a real palette.
- Light and dark value for each colour. If the source has only light, propose dark values and mark
  them "decide".
- Reuse before adding: a near-duplicate colour (a 2% different grey) is a decision for the person, not a
  new token.
- If the project already has token names (intake `token_names` = keep), keep them and only fill gaps.

Write a working list to `PROJ/<name>-tokens-draft.md` (group, token, light, dark, status, note). It's
the human-readable record of draft numbers and decisions.

## 2. Token review page

Turn the draft into `tokens.json` (format: `assets/tokens-example.json`) and run
`python3 scripts/token_review.py tokens.json PROJ/<name>-token-review.html`. Publish with
`{"db": {}, "user": {}}`, icon `palette`.

Colour items: `[token, light, dark, status, note, base?]`, status = keep | rename | new | decide.
Put the open questions in `changes` (or as `decide` rows) so the person can answer them in one place.

Read feedback: `ArtifactData list collection=edits` → `{token, kind, light/dark or value, original, comment}`.
Write decisions back in the chat (or add a Decisions list in `changes` on the next draft), apply them,
bump `draft`, regenerate to the same path and republish (a second round can use `"collection": "edits2"`
so the new page starts clean).

## 3. Into the DS page

Foundation sections (Color, Typography, Shape/spacing/radius/shadow/motion, Icons) are inserted like any
component (`ds_insert.py`), with token cards: name, CSS variable, light + dark swatch, note. The skeleton
has `.nt-*` card styles ready:

```html
<div class="nt-grid">
  <div class="nt-tok">
    <div class="nt-duo"><div style="background:#F4F4F4"><span style="background:#FFFFFF"></span></div>
                        <div style="background:#111214"><span style="background:#1C1D21"></span></div></div>
    <div class="nt-meta"><b>Surface/Primary</b><code>--surface-primary</code><span>#FFFFFF · #1C1D21</span><em>Cards, controls</em></div>
  </div>
</div>
```

Also define the tokens as real CSS variables at the top of the DS page (`:root` and `html.dark`), so
specimens can use `var(--surface-primary)` directly.

## 4. Into Figma

See `references/figma.md` → "Variables and styles". One collection per kind (Color with Light/Dark
modes; Spacing; Radius; Typography), scopes set, WEB code syntax `var(--…)` on every variable; text styles
bound to the typography variables; effect styles with colour bound to variables.
