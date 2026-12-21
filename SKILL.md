---
name: design-system-builder
description: Build a product design system step by step with a designer — intake questionnaire page, token review, one review page per component or group (comments, edits, decisions), a master HTML design system page with Old / To do / Updated status, matching Figma variables and components (build new, reuse, or modify existing), and the design harness (component contracts, patterns, rules.json, an agent skill, trial runs). Optional steps: component map, A/B/C style comparison, adjusters, kit page, component library page. Use this skill whenever someone wants to create, rebuild, document or extend a design system, design tokens or a component library from an HTML prototype, Figma screens, code or an existing design system page; whenever they ask for a component review page or "add it to the design system"; whenever they ask for a design harness, component contracts or design rules for agents; or when they continue such a project ("let's move on to the next component", "approved, add it to the DS and Figma", "next contract"), even if they don't say "design system builder".
---

# Design system builder

A way of working with a designer on a design system where nothing lands in the system before they've
seen it and approved it. The HTML design system page is the master; Figma mirrors it.

```
0 Intake page ─► 1 DS page skeleton + tracker ─► 2 Tokens (review → DS page + Figma variables)
                                                   │
           ┌───────────────────────────────────────┘
           ▼   for each component (or group), one at a time
   1 Review page ─► 2 Comments → Decisions ─► 3 Fixes (repeat) ─► 4 Approved → DS page + Figma ─► 5 Final check
           │
           ▼   when components are approved
   Harness: contract template (one component) ─► other contracts + patterns ─► rules.json ─► agent skill ─► trial runs ─► daily feedback
```

Optional around the loop: component map, review by group, style options A / B / C, adjusters, kit page with a
control panel, component library page (`references/optional-steps.md`).

## Where things are

| Need | Read / run |
|---|---|
| The full process, phase by phase, and the rules of the 5 steps | `references/workflow.md` (read first on a new project) |
| Building and reading review pages | `references/review-pages.md`, `scripts/review_kit.py` |
| The DS page: skeleton, the basic starter structure, importing an existing HTML DS, inserting components | `references/ds-page.md`, `assets/starter-structure.json`, `scripts/ds_skeleton.py`, `scripts/import_existing_ds.py`, `scripts/migrate_components.py` (copy an existing DS's components into the default structure), `scripts/ds_insert.py`, `scripts/ds_search.py` (left-panel search) |
| Tokens and the token review page | `references/tokens.md`, `scripts/token_review.py`, `assets/tokens-example.json` |
| Figma: build new / reuse / modify, conventions, pitfalls | `references/figma.md` |
| Intake page | `scripts/intake_page.py` (`--prefill` for answers you already know; file uploads on `"files": true` questions), questions in `assets/intake-questions.json` |
| Tracker (built into the DS page: Tracker section + sidebar summary) | `scripts/ds_track.py` (data helper `scripts/ds_status.py`) |
| Checks | `scripts/check_clash.py` (class clashes), `scripts/browser_check.py` (screenshots, computed styles, behaviour) |
| Phase 4: the design harness (contracts, patterns, rules, agent skill, trials) | `references/harness.md`, templates in `assets/harness/` |
| Optional steps: component map, review by group, A / B / C styles, adjusters, kit page, component library | `references/optional-steps.md` |
| Rules from real projects (options drawn, sources first, save test, 2× check, final check gate…) | `references/working-rules.md` (read on every project) |

All scripts print their usage when run without arguments. Pages that collect input (intake,
token review, review pages) are published with the Artifact tool and `capabilities: {"db": {}, "user": {}}`
(the intake adds `"assets": {}` for its file uploads; review pages add `"comments": {}` for their
Review button, which messages Claude from the page);
read what people entered with the ArtifactData tool.

## Starting

- **New project:** generate and publish the intake page, ask the person to fill it in, then read the
  answers and follow `references/workflow.md`. Don't ask in chat what the intake asks.
- **Continuing:** find where the project is (project memory, `ds_track.py --list` on the DS page, the
  latest review page's notes/decisions) and resume at the right step. Don't redo approved work.
- **One-off request** ("make a review page for this card"): do just that step, using the same tools.

## Rules that matter most

1. **Order of work.** Review page first. The DS page and Figma change only after an explicit approval.
   Then do both, plus the placeholder sweep. Keep the built-in tracker true at every step
   (In review at step 1, Updated + Figma at step 4).
2. **Source of truth wins.** Build from what the intake named as the first source of truth; when sources
   disagree, show both and ask. Flag what you added ("new") and what you left out.
3. **Tokens everywhere.** Spec values name their token; Figma binds to variables; missing tokens are
   flagged and offered, not invented silently.
4. **Verify before saying done.** Screenshot the review page / DS page / Figma, light and dark; test
   behaviour and computed styles with `browser_check.py`; audit coverage (states, sizes, variants),
   colours, type, sizes, padding and gaps against the source; re-check each finding before reporting it.
5. **Keep it findable.** Project files in the project folder (generators in `PROJ/tools/`), Figma ids in
   `PROJ/figma-state.json`, a project memory with paths and artifact links.
6. **Keep projects separate.** Never carry one client's names, content or files into another's pages.
7. **Show, don't list.** Every option is drawn with real parts (today | A | B), and every question is also an
   open decision card. Measure the source before asking. Full list: `references/working-rules.md`.
8. **Speak designer.** Short updates, plain words, links to what they should look at. Flag changes that
   affect other components or screens and let them decide. Ask "Does this sound good to you?", never "OK?".
