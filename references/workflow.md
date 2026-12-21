# Workflow: from intake to a finished design system

Paths below are relative to the skill folder. `PROJ` = the project folder from the intake (`save_to`).
Keep everything for a project in `PROJ`: the DS page, review pages, `tools/` for generator scripts,
`figma-state.json` for Figma IDs. Never keep project work only in a temp folder.

## Phase 0: Intake

1. `python3 scripts/intake_page.py PROJ/intake.html` (no project folder yet? write it to the scratchpad,
   then move it once `save_to` is answered). If you already know answers (memory, the repo, earlier
   chats), write them to a JSON file and add `--prefill answers.json`: `{id: value}` or
   `{id: {"value": …, "guess": true, "note": "why"}}`. Mark anything you inferred as a guess. The page
   shows them as "Filled in by Claude" / "Claude's guess" with a "Looks right" button. Never seed
   answers by writing to the db: that hides which ones the person actually checked.
2. Publish with the Artifact tool, `capabilities: {"db": {}, "user": {}, "assets": {}}`, icon `list`.
   `assets` powers the "Add a file" button on questions marked `"files": true` (prototype, existing
   HTML DS, brand guidelines). Only people who can edit the artifact can add files.
3. Ask the person to fill it in and press "I'm done". When they say so, read
   `ArtifactData list collection=answers`. Each doc id is a question id, `value` is a string or an array.
   A doc with `prefilled: true` is a prefilled answer the person never changed or confirmed; treat it
   as accepted, but for one that was a guess, mention it in the summary.
   An answer can also carry `files: [{id, name, size, type}]`: fetch each with the Artifact tool,
   `action: "read"`, the intake `url`, `path` = the file `id`, `out_dir` = `PROJ/sources` — one file per
   call (`paths` doesn't take asset ids). It lands as `<id>.txt` (HTML is stored as text, byte for byte):
   rename it back to its `name`.
4. Summarise back in a few lines what you understood (sources, source of truth, where to build), and
   flag missing answers that block you. Don't re-ask what's answered.
5. Save a short project memory: paths, links, source of truth, Figma file, artifact URLs.

The questions live in `assets/intake-questions.json`. Add project-type specific questions there (a copy per
project is fine with `--questions`).

## Phase 1: Set up the design system page and the tracker

Pick the starting point from `ds_start` (see `references/ds-page.md`):

| Answer | Do |
|---|---|
| Default design system structure, empty | copy `assets/starter-structure.json` (drop its `match` keys), set project/subtitle, drop groups the intake didn't tick (`ds_sections`), add/rename items from the inventory, then `ds_skeleton.py` |
| Default design system structure + copy my components into it | `migrate_components.py plan` (maps every old component into the default structure) → show the person the list (what went where, what's NEW, what's still To do) → `ds_skeleton.py` → `migrate_components.py apply` → screenshot a few items against the old page |
| Structure built from my sources (prototype, Figma, code) | write a `structure.json` from the sources' inventory, then `ds_skeleton.py` |
| My existing page's sections, empty (components redone one by one) | `import_existing_ds.py` → review the structure with the person → `ds_skeleton.py` |
| Keep my existing page and layout, just add the tracker | copy the file, add `data-ds-item` marks + `DS_STATUS` (see ds-page.md, "In place") |

Inventory first: read the source of truth (prototype / screens / code) and list every token group,
component and pattern you find, with where it appears. That list feeds both `structure.json` and the tracker.

The tracker is built into the DS page: a Tracker section (every item with status, review page link,
Figma state and notes, with filters and search) and a small summary in the sidebar. There is no separate
tracker page. Its data is the `DS_STATUS` JSON in the page; update it with `scripts/ds_track.py`
(and `ds_insert.py`, which marks items Updated). So the inventory must be complete in `structure.json`:
anything found later goes in with `ds_track.py --add`. Keep it true as you go (see the steps below).

## Phase 2: Tokens

See `references/tokens.md`. Short version: draft the token list from the source of truth, publish a token
review page (`token_review.py`), let the person edit and comment, write decisions, apply them, then put the
token sections in the DS page and create the Figma variables, text styles and effect styles.

## Phase 3: Components, one at a time (the 5 steps)

Order: foundations-dependent atoms first (button, badge, input, avatar…), then composites that use them,
then patterns and full screens. Ask which one is next only if the person hasn't said; otherwise suggest.

1. **Review page.** Build the component from the source of truth in its own review page
   (`references/review-pages.md`): spec table, every state and variant, light and dark, real examples
   in context, flagged "new" where you added something the source didn't have. Publish, share the link.
   Nothing goes into the DS page or Figma yet, except the tracker:
   `ds_track.py PROJ/ds.html <item> --status review --review <artifact url>`.
2. **Comments → decisions.** When the person presses **Review** on the page (a "Review requested"
   comment arrives) or says in the chat that they reviewed it, read `notes`, then write one decision
   per comment or edit into `decisions` (status `done` once fixed, `open` when you need their choice).
   Ask about the open ones in the chat, briefly.
3. **Fix.** Apply the decisions, regenerate the page (same file path → same URL), flip decisions to `done`.
   Repeat 2-3 until they approve.
4. **Approved → DS page + Figma.** Only after an explicit approval ("approved", "looks good", "add it").
   - DS page: `check_clash.py`, then `ds_insert.py` (marks it Updated). Screenshot it with
     `browser_check.py` and look at it, light and dark.
   - **Placeholder sweep:** search the DS page (and Figma) for older stand-ins of this component inside
     other components, patterns and screens, and replace them with the approved one. Easy to miss, and
     the person will notice.
   - Figma: build it per `references/figma.md` on the page whose name matches, else a new page; prefix
     the page name with "✅ ". Update `figma-state.json`.
   - Tracker: `ds_insert.py` already set Updated; after Figma is built and checked run
     `ds_track.py PROJ/ds.html <item> --figma done` (`partial` if variants are still missing). Add a
     `--note` for anything left open (a token to add, a follow-up).
5. **Final check.** Tell the person what changed where (DS page section, Figma page). Wait for their OK
   before starting the next component.

Also follow `references/working-rules.md` at every step (options drawn, sources first, exact spacing,
save test, 2× check, read notes first, final check gate).

Self-audit before reporting any step as done: compare against the source of truth for coverage (all
states, sizes, variants), colours (tokens, both themes), type, sizes, padding and gaps. Re-check each
finding before you report it.

## Phase 4: The design harness

See `references/harness.md`: contracts per component, patterns, `rules.json`, the agent's skill, trial
runs with a fresh agent, and the daily feedback loop. Templates in `assets/harness/`.

## Optional steps

See `references/optional-steps.md`: a component map before building (Must / Later / Not needed), review by
group, style options A / B / C, adjusters, a kit page with a control panel, a component library page. Offer
them when they fit; ask at intake or when the designer's request points to one.

## Talking to the person

- Designers, not engineers: say "the review page", "the design system page", "Figma", not "db collection".
- Short status lines while working; one clear summary at the end of a step with links.
- When you change something that also affects other components or screens, say so and let them decide.
- Ask before committing or pushing anything to git; never push to main.
