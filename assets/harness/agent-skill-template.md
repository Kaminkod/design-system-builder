---
name: <product>-design-system
description: Build or change <product> UI with its design system and harness. Use whenever creating or editing a <product> screen, page or component, before writing any markup or CSS.
---

# Building <product> UI

The design system is the first source of truth for anything UI. You combine what exists; you never invent a
colour, restyle a component or add a new pattern. When something you need is missing, use the closest
existing part and list the gap (see "When you're done").

## 1. Read before you build
1. `harness/patterns/<the page you're building>.md`: the frame.
2. `harness/components/<each component you use>.md`: what it's for, when not to use it, what it must never become.
3. `harness/rules.json`: what your work is checked against (`error` must pass; `warning` needs a reason).
4. Code: only the token variables and the component classes. Values in the contracts name their token.

## 2. Pick the part by the job
| You need to… | Use | Contract |
|---|---|---|
| Run an action | Button (…) | `button.md` |
| … | … | … |

## 3. Never
- A colour, size or font that isn't a token (`color.no-raw-hex`).
- Your own version of a design system component.
- … (each with its rule id)

## 4. Check before you show it
- Run the checks the rules name and look at a screenshot at <the product's sizes>.
- Measure what you changed (computed size, colour, spacing) rather than eyeballing it.

## 5. When you're done
Report in plain words, what changed on screen first:
- what you built and where;
- which rules you checked, and any `warning` you left with its reason;
- anything the design system was missing (component, variant, token, state) and what you used instead.
  Nothing is added to the harness without the designer's approval.
