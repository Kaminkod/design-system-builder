# Phase 4: The design harness

The design system written so an agent can build with it, plus the rules that check what it builds.
Start it once the components are approved on the DS page (it can overlap with the last components).
Everything in it goes through the same loop as components: draft → review page → decisions → approval →
into the harness. Nothing enters the harness without the designer's approval.

## Layers

| Layer | Where (in the product's DS repo) | What it holds |
|---|---|---|
| Constrain | `tokens/`, component CSS | The variables and component code. An agent uses only these. |
| Context | `harness/components/*.md`, `harness/patterns/*.md` | Why each part exists, when to use it, when not, what it must never become, how it sits in a page. |
| Verify | `harness/rules.json` | Every rule, how it's checked and how to fix it. |
| Feedback | a daily summary to the designer | Problems, gaps and rule candidates from real use. Added only after approval. |

Plus `harness/skill/SKILL.md`: what a building agent reads first, and `harness/assets/` (the icon SVGs and
any drawn status icons, so agents never draw icons from memory). Templates for all of these are in
`assets/harness/`.

## Step 0: Decide the setup (ask once)

- Where the harness lives (usually `harness/` in the product's design system repo, on a branch or worktree).
- Where tickets / problems go (can be "decide later").
- Which agents run the loop (builder, checker, reviewer…) and who makes them. Can be "later".
- Is there a second audience (e.g. customers building plugins inside the product)? Then plan one rule
  source with two harnesses: what the team may do, and the smaller set customers may change.

## Step 1: One contract to agree the template

Pick the most used component (usually Button) and write its contract with
`assets/harness/contract-template.md`. Twelve sections: Purpose · Use it when · Don't use it when (and what
instead) · Must never become · Anatomy · Variants and states · Tokens · Accessibility · Copy · Appears in ·
Do / Don't · Rules.

Build a **contract review page** (`review_kit.py`) from ONE generator that writes both outputs: the review
page and the draft `harness-drafts/<component>.md` + `<component>.rules.json`. So the page and the file
can't disagree.

- Show each section as reviewable text, and the component's real CSS from the repo, drawn in its states.
- Every open question is drawn (today | A | B with the real component) and is also an open decision card.
  Typical questions: rules you inferred from the screens ("one main action per area?"), variants nobody uses
  (retire them?), exceptions you found (a toolbar button at another size), what to do about a missing state.
- Do / Don't pairs are drawn with the real component, not described.

When it's approved, the template is fixed: every other contract follows it.

## Step 2: The other contracts and patterns

- Group contracts by **the choice an agent has to make**, not by file: e.g. "Table vs card list vs board",
  "Tabs vs toggle group vs filter", "Select vs dropdown menu", "Sidebar", "Detail panel", "States and their
  colours", "Field". Each answers "which one do I use for this job?".
- Patterns (`assets/harness/pattern-template.md`): how components combine into pages: page layout, toolbar,
  side panel, list / board views, empty / loading / error, data updates, the home page. Numbers in px.
- Same review loop for each. Write rule ids as `<area>.<rule>` (`button.one-main-per-area`).
- Keep a Status table in `harness/README.md`: each contract, approved date, rule count.

## Rules (`rules.json`)

```json
{"version": 1, "note": "…", "rules": [
 {"id": "color.no-raw-hex", "title": "No raw colours", "severity": "error", "check": "lint",
  "applies_to": ["*"], "rule": "Colours come from the colour variables, never a hex value.",
  "fix": "Use the var(--…) from the tokens file; if none fits, list it for the designer.", "source": "<who, date>"}
]}
```

- `severity`: `error` (fails) or `warning` (needs a reason if it's left).
- `check`: `lint`, `script` (browser checks, Figma drift check), `ai-review` (screenshots) or `human`.
- `applies_to`: component / pattern names, or `*`.
- `source`: who decided it and when. Every rule traces back to a decision.

## Step 3: The agent's skill

`assets/harness/agent-skill-template.md` → `harness/skill/SKILL.md`. Sections:

1. Read before you build: the pattern for the page, the contract for each component, the rules, then the code.
2. **Pick the part by the job**: a table "You need to… → Use → Contract". This is the most used section.
3. Never: the hard "don'ts" with their rule ids.
4. Check before you show it: the checks the rules name, a screenshot at the product's sizes, measure don't eyeball.
5. When you're done: report what changed on screen, which rules were checked, which warnings were left and why,
   and every gap (missing component, variant, token, state) with what was used instead.

## Step 4: Trial runs

Prove the harness works: give a **fresh agent that only has the harness** (no chat history) a real page to
build. Then:

- Check its result against every rule; screenshot it.
- List the gaps: where it had to guess, where it broke a rule, where the contracts were silent.
- Make a **trial review page**: each gap drawn as today | A | B, with your recommendation, plus fixes that
  need no decision drawn as today | after.
- Apply the approved answers to the contracts, patterns, rules and code. Run the next trial on another page.

## Step 5: The feedback loop

Daily (or on request), a short summary to the designer: problems found, rules that failed, gaps agents
reported, and **rule candidates** (anything that went wrong twice). Nothing is added until approved.
Approved items go into the contracts / rules the same day.

## Shipping

The harness lives on a branch or worktree of the product's DS repo and ships as **one PR at the end**, when
the designer asks. Code fixes found on the way (component CSS) go into the same PR. Ask before any commit.
