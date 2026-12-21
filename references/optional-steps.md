# Optional steps

Ways of working that sit around the core loop (intake → tokens → one review per component → DS page + Figma).
Offer them when they fit; none is required. All input pages follow the same rules as review pages:
db for answers, "Send to Claude" / Review button, a mock-db save test before publishing
(see `working-rules.md`).

## A. Component map (before building anything)

When the designer starts from a list of wishes rather than a source of truth, or wants to cut scope first.

- One question per component, answered **Must have / Later / Not needed**, grouped (basics, forms, menus,
  content, table, frame, chat, overlays…).
- Each question carries a small inert picture of the component (`intake_page.py` supports a per-question
  `"example"` HTML string, styled with its built-in `.ux-*` example classes), so the designer judges a
  picture, not a name.
- Export the answers into the project; "Must" becomes the build list, "Later" a parked list.

## B. Review by group

Instead of one review page per component, one page per **group** (e.g. Basics = button, icon button, badge,
avatar). Same review page features (spec, states, comments, decisions), one section per component with its
own Approve / Needs changes. Faster for small atoms; keep big composites (table, app frame, drawer) on their
own page or section. Track each component separately in the DS tracker.

## C. Style options (A / B / C)

When the designer wants to choose between looks, or keep several looks available (e.g. a kit used for
different clients).

- Same markup, different looks: build the components once, then add style overrides scoped by an attribute
  (`[data-v="b"] .btn{…}`), so every component exists in each style without separate markup.
- Each style comes from a named source (the approved one, another design system, a reference the designer
  sent). Never name a client's or another product's system on pages for someone else: call them A / B / C
  plus a one-word character (Soft, Solid…).
- **Comparison page per group:** each component in A, B and C side by side, with spec chips per style
  (height, corners, text, fills) and one "How they differ" line. The question is "are they different enough,
  and good?" Approve / Needs changes per component.
- Wide parts (tables, app frames, side panels) stack the three styles full width instead of in columns.
- If the designer sends their own inspirations for a component, build the styles from those instead.

## D. Adjusters (tuners)

After styles are approved: one page per group where the designer adjusts each component (size, corners,
fill / outline, density, specific style keys) with live previews, starting from preset A / B / C.

- Save picks per component in a `tune` collection: `{size, radius, <style keys>, preset, note}`.
- Linked parts that must agree (toolbar + table + pagination; sidebar + page header) share one preview.
- The picks feed a "tuned" style: a fourth preset built from the saved values. Build it as CSS variables on
  the same markup, not as new markup.

## E. Kit page with a control panel

A page that shows the approved components assembled into base screens (e.g. chat home, table, cards, blank),
with a control panel: screen, frame (sidebar / collapsed / two sidebars / top bar), font, density, chat panel
on/off, and **style per part or for the whole kit**. State in localStorage.

- Scope the style overrides to the stage by part (`.stage[data-s-forms="b"] …`), so the designer can mix
  styles per group.
- Use it to answer "does it work as a whole?" before the DS page, and as the designer's playground later.

## F. Component library page

When the designer wants one page listing everything approved, like a design system page, before (or instead
of) the full DS page with its tracker.

- Left panel: search (`/` focuses), a style switch (All / A / B / C), sections grouped, current section
  highlighted while scrolling.
- Foundations first: colour (scale + roles + any single accent), typography (fonts + size table), icons
  (every icon used, with names), sizes and fixed rules.
- Then every component: group eyebrow, name, one line on what it's for, spec chips per style, live preview
  per style.
- Generate it from the **same functions as the approved comparison pages**, so it can't drift from what was
  approved. Rebuild it after every approval.
- Later, the description line becomes the component's purpose from its harness contract (`harness.md`).

## G. A builder on top (later)

An approved library can feed a screen builder (chat on one side, the screen on the other) that only assembles
approved parts and marks anything new for approval before it joins the system. That's a product of its own;
the rule for this skill is only: anything new a builder makes goes through the normal review loop before it
enters the DS page.
