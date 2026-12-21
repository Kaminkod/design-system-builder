# The design system page

One HTML file in `PROJ` that documents everything. It's the master: Figma mirrors it.

Anatomy (from `scripts/ds_skeleton.py`):

- sidebar: project name, a status box ("N of M updated" + bar + legend), nav grouped by section group,
  each entry with its status (To do / Old / Updated, or `2/5` for sections with several items),
  a light/dark switch;
- main: an intro, then one `<section id>` per nav entry, eyebrow = group, `<h2>`, optional lede, then
  either `<h3>` items or a single item on the `<h2>`;
- every item heading carries `data-ds-item`, `data-ds-sec`, `data-ds-default` (todo | old);
- `var DS_STATUS = {…}` (JSON) in `<script id="ds-status">` is the tracker data:
  `"item-id": {"status": "todo|old|review|updated", "figma": "done|partial", "review": "<url>", "note": "…"}`.
  Items not listed use their `data-ds-default`. The marks, nav counts, the sidebar summary and the
  Tracker section are all computed from it. Never hand-edit it with string replaces; use `ds_track.py`;
- the **Tracker** section (right after the intro, linked from the sidebar summary): a table of every
  item grouped by section group, filters (All, To do, Old, In review, Updated, Not in Figma), search,
  links to each item and to its review page;
- a search box in the left panel (`scripts/ds_search.py`; `ds_skeleton.py` adds it, run it on older pages): finds sections
  and items by title, Enter jumps to the first match, Esc clears, "/" focuses it;
- the sidebar summary: "N of M updated", a bar, "In review n · In Figma n", the legend, "Open the tracker";
- placeholders: `.ds-todo` boxes ("Not built yet", or for Old items "not redone yet, see it in the
  existing design system →" linking to the old page's anchor).

Dark mode: `html.dark` toggles the page tokens. Specimen blocks moved from review pages use
`html.dark .nb-scope` for their dark values (ds_insert converts this).

## structure.json

```json
{
 "project": "Northwind",
 "subtitle": "Design system, rebuilt from the prototype",
 "intro": "Tokens, components and patterns, each added here once its review is approved.",
 "reference": {"label": "the old design system", "href": "file:///Users/me/Northwind/old-ds.html"},
 "sections": [
  {"id": "color", "group": "Foundations", "title": "Color", "lede": "Light and dark values for every token.",
   "items": [{"id": "color-surfaces", "title": "Surfaces"}, {"id": "color-text", "title": "Text"}]},
  {"id": "type", "group": "Foundations", "title": "Typography"},
  {"id": "buttons", "group": "Components", "title": "Buttons",
   "items": [{"id": "buttons-primary", "title": "Button"}, {"id": "buttons-icon", "title": "Icon button"}]},
  {"id": "chat", "group": "AI", "title": "Chat", "nav": "Chat components"}
 ]
}
```

- `reference` is optional; with it, items can be `"status": "old"` and get "see the existing version" links
  (`"ref": "#anchor"` per item, else the section id).
- `nav` overrides the sidebar label.
- Ids are permanent once reviewers start referring to them: pick readable, stable kebab-case.

Build: `python3 scripts/ds_skeleton.py structure.json PROJ/<name>-design-system.html`

## Starting from an existing HTML design system

`python3 scripts/import_existing_ds.py old-ds.html structure.json --project "Northwind" [--href file:///…]`

It takes top-level `<section>`s with an h1/h2 as sections, their direct h3s as items (status "old"), the
group from an eyebrow/kicker/overline child, and skips sections nested inside others (product markup in
specimens). No sections? It falls back to the h2/h3 outline. Always show the person the printed list
and fix names, merges and groups in `structure.json` before building. Then `ds_skeleton.py`.

## The basic design system (starter)

`assets/starter-structure.json` is a ready structure: Foundations (colour groups, type, shape/elevation/
spacing/motion, icons), Components (buttons, badges, form controls, navigation, feedback and overlays,
display), AI and chat, and Patterns (shell, page header, list page, detail drawer, chat). Names only, no
styles, no client content; every item starts To do. The `match` keys (regexes) are used by
`migrate_components.py` to place old components; drop them when copying the file by hand. Use it for intake
`ds_start` = "Default design system structure, empty": copy it into `PROJ`, set `project`/`subtitle`,
remove groups not ticked in `ds_sections`, add items the inventory found (and drop ones the product
doesn't have), show the person the list, then `ds_skeleton.py`. Keep it generic: never add a project's
names or content to the asset itself.

Ways to use an existing page (intake `ds_start`); option 3 is the usual pick when the person already has
a real design system and wants the new page (left panel, tracker):

1. **Structure built from my sources** – ignore the old page's structure.
2. **My existing page's sections, empty** – import as above. New page, same nav and titles, everything
   starts "Old" with links back to the old page; components are redone one by one. No style clashes.
3. **Default design system structure + copy my components into it** (recommended when one exists) –
   `scripts/migrate_components.py`. New page with the left panel and tracker, in the default structure;
   every existing component is copied into its matching place as it is, marked Old.
   - `plan` renders the old page in headless Chrome (JS-built pages work; form state such as checked
     boxes is kept), turns h2s into sections and h3s into parts, and merges parts whose titles share the
     text before " — " into one item ("Button — Variant=Default" + "Button — Live" → Button).
   - It then maps each item into the default structure (`match` rules): it merges into the default item
     its title starts with, else becomes a NEW item in the closest section, else goes to "More
     components". Default items left empty stay To do. `--own-structure` keeps the old sections instead.
     Writes `structure.json` (+ `.parts.json`).
   - Show the person the printed list (what went where, NEW items, what's still To do) before building.
     Fix placements in `structure.json` only; each item's `migrate` list travels with it.
   - `ds_skeleton.py`, then `apply`: each item's parts go in with `ds_insert.py --no-mark` inside
     `<ds-legacy>`, a shadow root carrying the old page's CSS (`:root`/`html`/`body` → `:host`), so
     neither page's styles reach the other. Old JavaScript doesn't come over: live demos turn static
     (CSS hover still works) until the component's review inserts the real one over it.
4. **Keep my existing page and layout, just add the tracker** ("in place") – copy the old file and upgrade it. Only when the person wants the old look kept.
   Add to each item heading `data-ds-item="<id>" data-ds-sec="<section-id>" data-ds-default="old"`,
   to section headings with items `data-ds-group="<section-id>"`, to nav links `data-nav-sec` +
   `<span class="ds-nav-st"></span>`, then append the `CSS` mark styles and the `JS` status script from
   `ds_skeleton.py` (and the status box markup). Expect clashes: old utility classes (`.outline`,
   `.live`, `.active`…) will leak into new blocks. Always run `check_clash.py` and rename; if old global
   rules still win, add a small `<style id="<prefix>-fix">` override and verify computed styles.

## Inserting an approved component (step 4)

```bash
python3 scripts/check_clash.py PROJ/ds.html PROJ/button-review.html
python3 scripts/ds_insert.py PROJ/ds.html --item buttons-primary --prefix bt \
    --from-review PROJ/button-review.html --sections states,live,context \
    --html PROJ/tools/button-note.html --rename live=bt-live
python3 scripts/browser_check.py PROJ/ds.html --shot /tmp/x.png --anchor buttons-primary [--dark]
```

- `--html` is for a short spec note above the specimens: the key values and tokens in one paragraph.
- `--prefix` names the CSS/JS blocks (`<style id="bt-css">`); use one prefix per component.
- New group or item not in the skeleton: `--new-section chat --group AI --title Chat --after buttons`
  and/or `--new-item --section chat --item-title Composer`.
- Re-running replaces the block (safe after more fixes). A `.bak.html` backup is written each time.
- The script prints the item and updated counts: sanity-check them.

Then the **placeholder sweep**: grep the page for the component's older stand-ins (simplified copies
inside patterns, screens or other components, e.g. a fake composer inside the chat example) and swap in
the approved markup. Screenshot and look at both themes before saying it's done.

## Updating the tracker

```bash
python3 scripts/ds_track.py PROJ/ds.html buttons-primary --status review --review https://claude.ai/artifact/…   # step 1
python3 scripts/ds_track.py PROJ/ds.html buttons-primary --figma done                                             # step 4, Figma checked
python3 scripts/ds_track.py PROJ/ds.html buttons-primary --note "Small size waits for Space/2-5"
python3 scripts/ds_track.py PROJ/ds.html --add tooltip --section overlays --title Tooltip                          # found later
python3 scripts/ds_track.py PROJ/ds.html --list                                                                    # where everything stands
```

An item "In review" shows a link to its review page in its placeholder too.

## Verifying

- `browser_check.py --test t.js` for behaviour and computed styles (hover colours, disabled states,
  "does the click close it"). Prefer this over assuming: leaked old CSS is invisible in the source.
- `node --check` on any JS you wrote separately.
- Look at the screenshot yourself; crop with `sips` to inspect details.
