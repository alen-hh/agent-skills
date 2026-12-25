# Agent Skills

A catalog of reusable agent skills. Each skill is a root-level folder with a `SKILL.md` that tells coding agents how to do one job well.

Coding agents should read [`AGENTS.md`](AGENTS.md) before creating or editing skills.

## Skills

| Skill | What it is for | Install |
| ----- | -------------- | ------- |
| [arxiv](arxiv/SKILL.md) | Query arXiv papers by id, author, title, category, or date via the official API | `npx skills add alen-hh/agent-skills@arxiv` |
| [plasmo](plasmo/SKILL.md) | Build Chrome and browser extensions with the Plasmo framework: entry files, CSUI, messaging, storage, and manifest overrides | `npx skills add alen-hh/agent-skills@plasmo` |
| [yahoo-finance](yahoo-finance/SKILL.md) | Query Yahoo Finance with yfinance: quotes, historical prices, company profiles, financials, analyst data, and news | `npx skills add alen-hh/agent-skills@yahoo-finance` |

## Install

Use the [Skills CLI](https://skills.sh/) to install a skill into your coding agents:

```bash
npx skills add alen-hh/agent-skills@arxiv
npx skills add alen-hh/agent-skills@plasmo
npx skills add alen-hh/agent-skills@yahoo-finance
```

Install every skill in this repo:

```bash
npx skills add alen-hh/agent-skills --skill '*'
```

Add `-g` to install globally (user-level) instead of into the current project. Add `-y` to skip prompts.

## Layout

Every published skill lives at the **repository root**, next to this README:

```
agent-skills/
├── AGENTS.md
├── README.md
├── arxiv/
├── plasmo/
└── yahoo-finance/
```

A skill directory is named in kebab-case and contains at least `SKILL.md`. Optional extras: `references/` for long docs and `scripts/` for helpers. Do not commit `evals/` in this catalog.

Do not nest new skills under `skills/`, `.cursor/skills/`, or any other subdirectory.

To install from a local checkout instead of GitHub:

```bash
npx skills add ./arxiv
```
