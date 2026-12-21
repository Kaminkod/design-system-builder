# Review pages (steps 1-3)

A review page is one component on one page, built so the person can react to it precisely:

- header with the 5-step bar (the current step highlighted),
- a sticky **Your changes** bar (counts of edits and comments),
- **Decisions** (empty until you write them),
- **Spec** table: every value has **Edit**; edited rows get an "Edited" mark,
- specimen sections: every state, variant and example has **Comment**; commented items get a "Comment" mark,
- a Light / Dark toggle for the specimens (independent of the page theme).

## Building one

Write a small generator per component in `PROJ/tools/gen_<component>_review.py`, so step 3 is a re-run:

```python
import sys; sys.path.insert(0, "<skill>/scripts")
from review_kit import Review, icon

r = Review(title="Button", project="Northwind", round=1, date="17 Nov 2026", step=1,
           subtitle="Built from the prototype (Settings, Billing and the empty states).",
           fonts="family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400",
           brand_font="Inter", brand_mono="JetBrains Mono")

# Specimen colours: one CSS variable per token, light and dark values.
r.scope_vars(light={"--surface-primary": "#FFFFFF", "--text-primary": "#1D1F23", "--accent": "#2B6BFF",
                    "--t-primary": "#1D1F23", "--t-tertiary": "#72767E", "--stage": "#F4F4F4", "--b-default": "#E5E5E5"},
             dark={"--surface-primary": "#1C1D21", "--text-primary": "#F2F2F3", "--accent": "#5B8CFF",
                   "--t-primary": "#F2F2F3", "--t-tertiary": "#9A9DA4", "--stage": "#111214", "--b-default": "#2C2E33"})
# --t-primary / --t-tertiary / --stage / --b-default style the specimen chrome (labels, stage); map them to your tokens.

r.css(""".btn{height:36px;padding:0 14px;border-radius:8px;font:500 14px/20px var(--font)}
.btn-primary{background:var(--accent);color:#fff}
.btn-primary.is-hover{filter:brightness(1.06)}""")       # force states with classes for the static grid

r.spec("spec:height", "Height", "36px", "Size/Control-MD")
r.spec("spec:radius", "Corner radius", "8px", "Radius/MD")

head = r.state_head(["Default", "Hover", "Focus", "Disabled"], new={"Focus"})
rows = r.row("row:primary", "Primary", "main action", [
    '<button class="btn btn-primary">Save</button>',
    '<button class="btn btn-primary is-hover">Save</button>', ...])
r.section("states", "States", "Every variant in every state. Focus is new: the prototype had none.",
          r.grid(head + rows, cols=4))

r.section("live", "Try it", "Real hover, focus and click.", '<div class="nb-stage">…live buttons…</div>')
r.section("context", "In context", "Where it appears in the product.",
          r.figure("fig:toolbar", "Toolbar", '<div>…</div>', "Settings toolbar, from the prototype"))
r.js("/* behaviour for the live examples */")
r.write("PROJ/northwind-button-review.html")
```

API summary (`scripts/review_kit.py`):

| Call | Use |
|---|---|
| `spec(tid, label, value, note)` | editable spec row; `tid` must start with `spec:` by convention |
| `state_head(states, new=set())` | grid header with a Comment per state |
| `row(tid, label, sub, cells, is_new=False)` | grid row with a Comment on the label |
| `grid(inner, cols, label_w=170, col_min=160)` | wraps head + rows in a stage with a fixed label column |
| `figure(tid, label, inner, caption, is_new=False)` | a commentable example with a caption |
| `target(tid, group, label)` + `comment(tid)` | make anything else commentable: put `class="targ" data-t="tid"` on the element and `comment(tid)` inside it |
| `section(sid, title, sub, body, in_scope=True)` | a section; `in_scope=False` puts it outside the specimen theme toggle |
| `css(text)` / `js(text)` | component CSS and behaviour (kept in tagged blocks so `ds_insert.py` can move them) |
| `new()` | the small "new" flag for things you added |

Publish with the Artifact tool: `capabilities: {"db": {}, "user": {}, "comments": {}}`, icon `component` (any short word).
`comments` powers the **Review** button in the "Your changes" bar: when the reviewer is done, it posts a
"Review requested" comment that is sent to Claude, which wakes the session watching the page (publishing
arms the watch; check with `ArtifactComments action=watch`). So the reviewer never has to come back to the
chat to say "I left comments".
Regenerating to the same file path and publishing again keeps the URL and all saved comments.

## What a good review page covers

- Everything the source of truth has: each variant, size, state (default, hover, focus, active/pressed,
  disabled, loading, selected, error where they apply), light and dark.
- Gaps you filled are flagged **new** with a one-line reason; things you left out are listed with why.
- A live section where hover/focus/click really work.
- At least one **in context** example so the component isn't judged in isolation (for chat bubbles,
  table rows, nav items… show them inside a realistic surrounding).
- Spec rows name the token next to every value.
- Composite components use the already approved atoms, not new look-alikes.

## When "Review requested" arrives

A comment from the Review button means: do step 2 now. Read `notes`, write `decisions`, fix (step 3),
regenerate and republish to the same path, then reply in that comment thread with one line ("Done: 2 fixes,
see Decisions") and resolve it (`ArtifactComments reply` + `resolve`). Ask open questions in the reply too.

## Decisions can be commented on

Every decision card has its own **Comment** button. The reviewer's answer shows on the card ("You: …") and
is saved in `notes` with target `dec:<decision doc id>` (group "Decisions"). Use it for open questions:
write them as `status: "open"` decisions and read the answers from `notes` next round.
**Do this at publish time too:** every question section on a new page (option A / B) also gets an open decision card
(ids `q1`, `q2`…, detail = the options + your recommendation + "Answer with Comment"). Reviewers answer from the
Decisions cards, so a question that only lives in a page section is easy to miss.
Decision cards are clickable: tapping one scrolls to its section and flashes it. Give each decision a `target`
(a section id like `q1`, or a figure / spec target like `fig:set`); without one, the card matches a section or spec row
whose heading matches its title (a leading "Question:" is ignored). Cards with no match are not clickable.

## General comments (questions about the whole page)

Every review page has a **General comments** section under Decisions, plus a **General comment** button in the
"Your changes" bar. The reviewer writes a question or note that isn't about one element; it saves to `notes` with
`target: "gen:<timestamp>"`, `group: "General comment"`, `kind: "comment"`. It counts towards the Review button,
and the "Review requested" message says how many general questions are still unanswered.

**Answering:** write the answer onto that same note doc as a `reply` field (`ArtifactData update` on `notes/<doc id>`,
pinned with `if_version`). The page shows it under the question as "Claude: …" and marks it Answered. If the
question leads to a change, also write a decision card for it. Editing a question keeps the existing reply.

## Reading feedback (step 2)

`ArtifactData list collection=notes` on the review page URL. Each doc:

```json
{"target": "row:primary", "label": "Primary · main action", "group": "Rows", "kind": "comment",
 "comment": "hover feels too strong", "updatedAt": "…"}
{"target": "spec:radius", "label": "Corner radius", "group": "Spec", "kind": "value",
 "value": "10px", "original": "8px", "comment": "", "updatedAt": "…"}
```

`kind: value` with `value` ≠ `original` is an edit; any `comment` is a comment. Also read the chat: people
often add context there.

## Writing decisions

One decision per comment/edit (merge duplicates), plain language, what changes and where.
`ArtifactData batch` of `set` writes to collection `decisions`, doc ids `d1`, `d2`, …:

```json
{"order": 1, "target": "examples", "title": "Softer hover on Secondary", "detail": "Hover now tints with Surface/Tertiary; the border stays as is.",
 "status": "done", "statusLabel": "Fixed"}
{"order": 2, "title": "Dot on the search icon while a search is applied?", "detail": "Suggestion: a 6px Accent dot top-right. Does this sound good to you?",
 "status": "open", "statusLabel": "Needs your call"}
```

Always give each decision a `target`: the id of the section (e.g. `"motion-compare"`) or the `data-t` of the figure/spec row it is about (e.g. `"fig:compare"`, `"spec:speeds"`). Clicking a decision card scrolls to its target; without one the page only guesses from the title, which usually fails and the card does nothing.

Write them as `open` first if you haven't fixed yet, then flip to `done` after step 3. Bump `round` and set
`step` on the `Review(...)` when you regenerate.

## Live demos ("Try them")

- Give each page's live area an id that includes the component name (`#toast-live`, not `#live`): blocks from
  different review pages end up on one DS page, and a repeated id makes the second demo hook onto the first.
- Don't put your own data in `data-t` (it's the review-target attribute); use `data-msg`, `data-value`, etc.
- Don't use the review page's own class names in specimens: `.mk`, `.acts`, `.targ`, `.changed`, `.dec`, `.spec`, `.opt`, `.cm-btn`, `.drawer`, `.changes`, `.sub`, `.steps` (they carry chrome styling).
- Wrap the demo script in `(()=>{ ... })()` so its variables can't clash with the review page's (`db`, `notes`).

## Step 4 hand-off

Clean blocks move to the DS page with `ds_insert.py --from-review … --sections states,live,context`:
comment buttons, marks, "new" flags and target attributes are stripped automatically.
