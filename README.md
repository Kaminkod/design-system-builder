# Design system builder (Claude Code skill)

A way of building a product design system with Claude, step by step, where nothing lands in the system
before the designer has seen and approved it: intake page → tokens → a review page per component (or group)
→ the design system page with its tracker → Figma → the design harness (rules and contracts so AI agents
build with the system).

Start with `SKILL.md`; the full process is in `references/workflow.md`.

## Install

You need [Claude Code](https://claude.com/claude-code), signed in with a claude.ai account, plus Python 3
and Google Chrome (used for screenshots and checks).

```bash
git clone https://github.com/Kaminkod/design-system-builder.git ~/.claude/skills/design-system-builder
```

Restart Claude Code. The skill loads on its own when you ask for design system work.

## Update

```bash
git -C ~/.claude/skills/design-system-builder pull
```

## Try it

In Claude Code, say something like: "Let's build a design system for <product>." Claude publishes an
intake page on claude.ai; fill it in, press "I'm done", and tell Claude in the chat.

Every page the skill makes (intake, review pages, the design system page) is private to you. To let
someone follow along, share each page from its Share menu.

## Feedback

Note anything that was unclear, slow or broken, with the page link, and send it to whoever invited you
to this repo.

The page chrome uses General Sans (Fontshare, ITF Free Font License), embedded from `assets/fonts/`.
