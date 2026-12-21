# Figma

Figma mirrors the approved HTML. It holds the variables, styles and the components designers use in
screens: lean, accurate, bound to tokens. Build in Figma only at step 4, after approval.

Before any `use_figma` call, load the `figma:figma-use` skill, and `figma:figma-generate-library` for
components and variables (include both in `skillNames`). Call `create_session` with the file key first and
reuse the session id. Never run `use_figma` calls in parallel when they write.

Keep a ledger at `PROJ/figma-state.json`: file key, collection ids, variable ids by name, text/effect
style ids, page ids, component set ids. Re-read it at the start of each Figma step; never guess ids.

## Choose the mode (intake `figma_reuse`, or ask per component)

| Mode | When | How |
|---|---|---|
| **Build new** | no components yet, or existing ones don't match the approved HTML | build from the review spec; variables first |
| **Reuse existing** | the file or a library already has a matching component | inventory it (properties, variants, bindings); if it matches the approved spec, rebind to the project's variables if needed, rename to convention, and use it as is. Record it in the ledger |
| **Modify and add what's missing** | an existing component is close | keep its id and instances; add the missing variants/states/properties, fix values to the spec, bind hard-coded values to variables. Never delete a variant that screens use without asking |

Discovery for reuse/modify (read-only): list pages, component sets with their `componentPropertyDefinitions`
(read on the set, never on a variant), variant names, and which fills/paddings are bound vs raw. Also
`get_libraries` then `search_design_system` for library components. Compare with the review spec and tell
the person the plan per component ("reuse Badge as is; modify Button: add Focus and Small; build Composer new")
before mutating, unless the intake already said "decide per component with me" → then ask.

## Pages

- Build each component on the page whose name matches its DS title (check all page names, including
  ones prefixed with emoji or "✅ "). If none matches, create a page with the DS title.
- After the component is built and checked, prefix the page name with "✅ " so progress shows in the
  page list.
- On each page: a heading frame (title + one line of description), the component set(s), and an
  overview frame with instances in realistic combinations. Main components outside the overview.
- Kits often come with placeholder pages; keep them as structure unless the person says delete.

## Variables and styles (phase 2, once)

- Collections: `Color` (modes Light, Dark), `Spacing`, `Radius`, `Typography` (font family, sizes, line
  heights, weights), optionally `Layout`, `Motion` (as numbers/strings).
- Names `Group/Name` matching the DS page; `codeSyntax.WEB = "var(--group-name)"`.
- Scopes, never ALL_SCOPES: surfaces `FRAME_FILL, SHAPE_FILL`; text `TEXT_FILL`; borders `STROKE_COLOR`;
  spacing `GAP` (+ `WIDTH_HEIGHT` for sizes); radius `CORNER_RADIUS`; font size `FONT_SIZE`; line height
  `LINE_HEIGHT`; weight `FONT_WEIGHT`; family `FONT_FAMILY`; effect colours `EFFECT_COLOR`.
- Text styles named like the type tokens (`Body/Regular`, `Title/Semi-Bold`), each bound to the
  typography variables. Set `textCase = "ORIGINAL"` explicitly (duplicated kits can leave TITLE).
- Effect styles for shadows, colour bound to an `EFFECT_COLOR` variable.
- Old collections or styles from a duplicated kit: list them and ask before deleting; anything bound to
  them breaks.

## Component conventions

- Every fill, stroke, padding, gap and radius bound to a variable; text uses a text style. Exceptions:
  icon geometry, 1px hairlines if there's no token. Missing token (e.g. a 10px gap with no Space/2-5)?
  Snap to the nearest token, note it, and offer to add the token.
- Variant axes `Property=Value` (`Variant=Primary, Size=Medium, State=Hover`). Cap matrices around 30;
  split sizes or special cases into their own component.
- Component properties: TEXT for labels, BOOLEAN for optional icons/parts, INSTANCE_SWAP for icons
  (default = a real icon component, preferred values = the icon set).
- Focus ring: an absolute child frame named `Focus ring`, offset -4 on all sides (or -2/-3 per spec),
  constraints STRETCH both ways, stroke bound to the focus token, radius = parent + offset. Visible only
  in `State=Focus`.
- Auto layout everywhere; text that should fill: append first, then `layoutSizingHorizontal = "FILL"`;
  fixed-width inputs: `primaryAxisSizingMode = "FIXED"` + FILL on the inner text.
- Set `component.description` on sets: one line of purpose + the DS section name.
- Positions: after `combineAsVariants`, lay variants out in a grid (they stack at 0,0) and resize the set;
  remove the dashed set outline (`dashPattern = []`) if the kit style adds one.

## Pitfalls seen in practice

- Text layers rename themselves when you set characters: set `autoRename = false` before naming.
- Load every font style before touching text (`listAvailableFontsAsync` to get exact style names such as
  "Semi Bold"). Brand fonts may not be in the Figma org: check before promising.
- A TEXT property's default overrides per-variant texts: on variants that need different text, remove
  the property reference or set the instance text explicitly.
- A shared INSTANCE_SWAP default can override per-variant icons; swap the nested instance directly
  (`instance.swapComponent(icon)`) when `setProperties` doesn't take.
- Imported vector icons may carry strokes on filled shapes: clear `strokes` on the vector.
- `figma.loadAllPagesAsync` may be unavailable: read pages one call per page (in parallel for reads).
- Page context resets each call: `await figma.setCurrentPageAsync(page)` once per script.
- Return every created/changed id and write it to the ledger right away.

## Checking (before reporting step 4 done)

Screenshot the component set and the overview frame (`get_screenshot`), compare with the approved review:
every variant present, colours right in Light and Dark (switch the frame's variable mode), spacing and
radius bound (spot-check `boundVariables`), text styles applied. Fix, re-screenshot only what changed.
Then tell the person the page name and what's there.
