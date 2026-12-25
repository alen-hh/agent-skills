# AGENTS.md

A catalog of reusable agent skills. Each skill is a root-level folder with a `SKILL.md` that tells coding agents how to do one job well. There is no application runtime here — work means creating, revising, validating, and cataloging skill packages.

`README.md` is the human-facing skill index; keep it in sync with the repository.

## Setup commands

There is no install, build, or dev-server step. Clone the repo and edit skill directories.

- Validate a skill: `python3 ~/.claude/skills/skill-creator/scripts/quick_validate.py <skill-directory>`
- Package a skill (run from the `skill-creator` directory): `python3 -m scripts.package_skill <skill-directory>`
- Find an existing skill before adding one: `npx skills find <query>`
- Install dependencies a bundled script needs (for example `pip install yfinance` for `yahoo-finance`)

## Project layout

```
agent-skills/
├── AGENTS.md              # this file
├── README.md              # skills table, install commands, layout tree
├── skills-lock.json       # pinned authoring toolchain (skill-creator, clawhub, smithery-ai-cli)
├── arxiv/                 # arXiv paper lookup: SKILL.md, scripts/query.py, references/
├── plasmo/                # Plasmo browser extensions: SKILL.md, references/
└── yahoo-finance/         # Yahoo Finance via yfinance: SKILL.md, scripts/yahoo_finance.py, references/
```

A skill directory is named in kebab-case and contains at least `SKILL.md`. Optional extras: `references/` for long docs loaded on demand, and `scripts/` for deterministic helpers.

## Authoring rules

- Invoke `skill-creator` before creating or editing a skill, and `find-skills` before adding a new one.
- Place every new skill at the **repository root** (`/<skill-name>/SKILL.md`). Never nest under `skills/`, `.cursor/skills/`, or other subdirectories.
- `name` is kebab-case, ≤64 characters, and equals the directory name.
- `description` is third person, states what the skill does and when to trigger it, no `<`/`>`, ≤1024 characters.
- Allowed frontmatter keys: `name`, `description`, `license`, `allowed-tools`, `metadata`, `compatibility`.
- Keep `SKILL.md` instruction-shaped and under ~500 lines; move long material into `references/` one level deep.
- Write repo artifacts in English; reply to the developer in Chinese in chat.

## Testing instructions

- No repo-wide test runner. Run `quick_validate.py <skill-directory>` on any touched skill; it must pass.
- Do not commit `evals/`, eval workspaces, `.skill` archives, `.DS_Store`, or `__pycache__/`.

## PR & commit conventions

- Branch from `main`; do not push to it directly.
- Conventional commits: `feat: add <skill-name> skill`, `fix: …`, `docs: …`, `chore: …`.
- After adding or removing a skill, update `README.md`: the skills table, the install command list, and the layout tree. Each entry uses `npx skills add alen-hh/agent-skills@<skill-name>`.

## Security

- Never commit secrets, credentials, or exploit code in skill files.
