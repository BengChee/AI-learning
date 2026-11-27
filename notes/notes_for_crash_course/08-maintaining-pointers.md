# 08 — Keeping Pointers Accurate (example: Matt Pocock's `skills` repo)

Date: 2026-11-09

Example repo: `C:\Users\bengchee\skills` (clone of mattpocock/skills)

---

## The idea
> Agent documents (`CLAUDE.md`, `AGENTS.md`, `README.md`, skill descriptions) are full of **pointers**: paths and names that tell the AI where to find things. When files move, get renamed or get removed, those pointers must be updated, or the AI is sent to the wrong place.

A broken pointer is worse than none. The agent trusts it, looks in the wrong place (or nowhere), and wastes tokens or acts on stale information. Matt describes a router that points at a stale skill as **"a router that lies."**

---

## How Matt's repo is wired

```
skills/                       ← the repo
├── CLAUDE.md                 ← main rules file (the hub)
├── AGENTS.md                 ← contains just "CLAUDE.md" (points to the hub; no copy)
├── README.md                 ← lists every promoted skill
├── .claude-plugin/plugin.json← plugin manifest, lists promoted skills
├── .agents/                  ← detailed reference, loaded only when needed
│   ├── invocation.md         ← model- vs user-invoked rules
│   └── writing-docs.md       ← how to write a docs page
├── docs/<bucket>/<skill>.md  ← human docs page per promoted skill
├── scripts/link-skills.sh    ← symlinks skills into ~/.claude/skills, ~/.agents/skills
└── skills/
    ├── engineering/  productivity/   ← "promoted" (shipped)
    └── misc/  in-progress/  deprecated/
```

### Techniques worth copying
| Technique | What Matt does | Why |
|---|---|---|
| **One source of truth** | `AGENTS.md` only says `CLAUDE.md` | Claude Code reads `CLAUDE.md`, other agents read `AGENTS.md`; one file means no copies drifting apart |
| **Load details only when needed** | `CLAUDE.md` stays short and points to `.agents/invocation.md` and `.agents/writing-docs.md` | Detailed rules load only when relevant |
| **Maintenance rules tied to events** | "Every promoted skill **must** have a reference in `README.md` and an entry in `plugin.json`"; "whenever you **add, rename, remove** a skill… update `ask-matt`"; "re-run `link-skills.sh` after adding/removing/renaming" | The **agent** knows exactly *when* to update which pointer |
| **Router skill** | `ask-matt` lists every skill you can invoke | One entry point; it must be kept in sync |
| **Renames move everything** | A rename moves the docs page too, because the published URL follows the name | No orphaned or dead links |
| **Archive instead of delete** | A removed skill keeps its docs page, marked `> **Archived.**` | Published links keep working |
| **Symlinks, not copies** | `link-skills.sh` links installed skills back to the repo | `git pull` updates installed skills; no stale copies |
| **Automated checks** | `npm run check-plugin-version`, `sync-plugin-version.mjs`, CI workflows | A script catches drift that people forget |
| **Dependencies by name, not path** | "Call the Skill tool with `grilling`", not `../grilling/SKILL.md` | Names survive folder moves; relative paths break |

---

## My takeaway: who keeps pointers accurate?
**Yes, pointers must be maintained whenever things change.** Matt doesn't rely on memory alone, though. He uses three layers:

1. **Write the maintenance rule into the hub file.** "When X changes, update Y." Then the **agent** does the upkeep as part of the change, and you just review it.
2. **Automate what can be checked**: scripts and CI for versions, manifests and links.
3. **The human reviews**: check pointer updates in the diff, the same as code (see [06](06-phase-boundary-decision-tree.md), Human review).

Also make breakage less likely in the first place:
- Point by **name** (skill name, npm script) rather than by deep relative path.
- Keep **one** hub file; others point to it.
- Don't copy what the environment already says (e.g. listing every script from `package.json`). That's one less pointer to go stale (see [07](07-writing-for-agents-skill.md), Pruning).

---

## Applying it to this course repo
| Pointer | Where | Update when |
|---|---|---|
| Notes index | [00-session-handoff.md](00-session-handoff.md) | A note is added or renamed |
| Repo conventions | `.github/copilot-instructions.md` | Commands, folders or architecture change |
| Route registration | `app/routes.ts` | A route file is added (it must be registered there) |
| Cross-links between notes | `notes_for_crash_course/*.md` | A note is renamed |

**Pointer-change checklist (after any add / rename / move / delete):**
- [ ] Searched the repo for the old name or path (`grep`), and updated every hit
- [ ] Index or router files updated (README, `00-session-handoff.md`, router skill)
- [ ] Manifest or registry updated (`plugin.json`, `routes.ts`)
- [ ] Symlinks or installs refreshed if used
- [ ] Checks run (typecheck, tests, CI scripts)

## Key takeaway
> Pointers are code for the AI: **if they're wrong, the AI is wrong.** Write "when X changes, update Y" rules into the hub file so the agent maintains them, automate the checks, and review pointer changes in every diff.
