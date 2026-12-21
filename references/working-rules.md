# Working rules

Rules that came out of real projects. Each one fixes a mistake that cost a round with the designer.
They apply to every phase: review pages, the DS page, Figma and the harness.

## Showing options

1. **Every option is drawn.** A question with options shows each one rendered with the real (or approved)
   parts, side by side: *today | A | B*. Never text-only options or plain fix lists. Fixes without a decision
   are drawn too, as *today | after*.
2. **Every question also goes into Decisions.** A question on a review page gets an open decision card
   (`q1`, `q2`…) with the options and your recommendation. Questions that live only in a page section get missed.
3. **Recommend.** Put your pick first and say why in one line. Don't hand over a survey.
4. **Ask "Does this sound good to you?"**, never a bare "OK?", in chat and on decision cards.

## Sources first

5. **What exists comes first.** Review what the sources actually have before adding anything. Give every
   reviewed part a "Used in" line (which screens or prototypes use it). Invented or missing pieces are parked
   in a list for later, not slipped into the review.
6. **Answer from the source before asking.** For a question about a size, colour or spacing, measure the
   newest source (prototype, code, Figma) first. Ask the designer only what the source can't settle.
7. **Check that a Figma layer is visible** (node and paint visibility, stroke on/off) before treating it as
   part of the design. A hidden divider is not a divider.
8. **Verify each finding twice** before reporting a difference between built work and Figma.

## Changing things

9. **Name the exact space.** For a spacing comment, say which gap you'll change and the numbers, old → new px,
   before changing it. "Padding" can mean edge → icon or icon → text: ask if it's unclear.
10. **Flag what else it touches.** When a change also applies to other components or screens, say so and let
    the designer decide. Don't apply it everywhere on your own.
11. **Don't change global scale to fix one element.** Judge sizes as the source renders them.

## Before saying it's done

12. **Test a real save before sharing an input page** (intake, review, adjuster). Run the page against a mock
    db, save, reload, check the value is there. Never republish over a page someone has unsaved work on: a
    reload can wipe their answers.
13. **Check small visual fixes at 2×.** Measure the computed style and look at a 2× (Retina) crop before
    saying a 1–2px fix is done.
14. **Read the notes before saying something waits on the designer.** Read the page's notes, decisions and
    comment threads first: they may already have answered, and a notification can be missed.
15. **Self-audit every component** against the live source: coverage (states, sizes, variants), colours,
    type, sizes, padding, gaps. Only then report it.
16. **Final check gate.** After a component lands on the DS page and in Figma, give the designer a short
    checklist of what changed where, and wait for their OK before the next component.

## Shipping

17. **Ask before any commit or push.** Never push to or merge into `main`. Work on a branch or worktree.
18. **One PR at the end** when the designer asks for it (e.g. the whole harness ships as one PR), not one
    per step. Don't ask about a PR until they bring it up.
19. **Daily re-sync (optional).** On request ("end of the day"), compare every built component with the live
    Figma file, list the differences, fix only the ones the designer approves, then update the shared pages.
