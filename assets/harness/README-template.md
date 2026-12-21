# <Product> design harness

The design system written so an agent can build with it, plus the rules that check what it builds.

## Layers
| Layer | Where | What it holds |
|---|---|---|
| Constrain | `tokens/`, component CSS | The variables and the component code. An agent uses only these. |
| Context | `harness/components/`, `harness/patterns/` | Why each part exists, when to use it, when not, how it sits in a page. |
| Verify | `harness/rules.json` | Every rule, with how it's checked and how to fix it. |
| Feedback | the daily summary | Problems, gaps and rule candidates. Nothing goes in until the designer approves. |

## Files
- `assets/icons/<name>.svg`: the icons the product uses.
- `components/<name>.md`: one contract per component (template `components/_TEMPLATE.md`).
- `patterns/<name>.md`: one per page pattern (template `patterns/_TEMPLATE.md`).
- `rules.json`: the rules.
- `skill/SKILL.md`: what an agent reads first, and in what order.

## Status
| Contract | Status | Rules |
|---|---|---|
| `components/button.md` | Draft | — |
