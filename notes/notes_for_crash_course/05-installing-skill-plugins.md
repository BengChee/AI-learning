# Installing skill plugins in Copilot CLI

Skills come from **plugins** installed at user level, not from the repo. They live in `~\.copilot\installed-plugins\<marketplace>\<plugin>\` and load in every project. Each skill is prefixed with its plugin name, e.g. `/mattpocock-skills:teach`, so same-named skills from different plugins don't collide.

A repo can be installed as a plugin only if it has a `marketplace.json` (e.g. `.claude-plugin/marketplace.json`) or a `plugin.json`.

## Install

```powershell
# 1. register the marketplace (a GitHub repo)
copilot plugin marketplace add <owner>/<repo>

# 2. see which plugins it offers
copilot plugin marketplace browse <marketplace-name>

# 3. install a plugin
copilot plugin install <plugin>@<marketplace-name>
```

Examples used so far:

```powershell
copilot plugin marketplace add mattpocock/skills        # marketplace: mattpocock
copilot plugin install mattpocock-skills@mattpocock

copilot plugin marketplace add addyosmani/agent-skills  # marketplace: addy-agent-skills
copilot plugin marketplace browse addy-agent-skills
copilot plugin install agent-skills@addy-agent-skills   # 25 skills
```

Restart the session (`/restart` or a new session) after installing.

## Manage

```powershell
copilot plugin list                      # installed plugins (+ [disabled] flag)
copilot plugin marketplace list          # registered marketplaces
copilot plugin update <plugin>
copilot plugin disable <plugin>          # turn off, keeps it installed
copilot plugin enable <plugin>
copilot plugin uninstall <plugin>
copilot plugin marketplace remove <marketplace-name>
```

Inside the CLI the same commands work as `/plugin ...`.

## Getting the latest commits (updating)

**Q:** The plugin's GitHub repo has new commits. How do I get them?

The installed folder (e.g. `~\.copilot\installed-plugins\mattpocock\mattpocock-skills`) is **not a git clone**: it has no `.git` folder, so `git pull` doesn't work there. Update through the plugin manager:

```powershell
copilot plugin list                      # get the exact plugin name
copilot plugin update mattpocock-skills  # download the latest version
```

If `update` doesn't work, uninstall and reinstall with the same `<plugin>@<marketplace-name>` as above.

- **Check it worked:** compare the top entry of the plugin's `CHANGELOG.md`, or `version` in its `package.json`, before and after.
- **Caveat:** updating replaces the folder, so edits you made to skill files inside it are lost. Keep your own changes somewhere else.
- **To follow every commit:** clone the repo yourself and `git pull` there. VS Code only uses the clone if you point it there (e.g. the `chat.agentSkillsLocations` setting).

## Where to check what's installed

| What | Where |
| --- | --- |
| Skills available now | `/skills` in the CLI, or `copilot skill list` |
| Everything loaded (skills, plugins, MCP, hooks) | `/env` |
| Installed plugins | `copilot plugin list` |
| Registered marketplaces | `copilot plugin marketplace list` |
| Plugin files on disk | `~\.copilot\installed-plugins\` |
| Plugin/marketplace settings | `~\.copilot\settings.json` (`extraKnownMarketplaces`, `enabledPlugins`) and `~\.copilot\config.json` (`installedPlugins`) |

## Not covered by plugins

- Skills repos without a manifest: copy the skill folders into `~\.copilot\skills\` (all projects) or `.github\skills\` (one repo).
- This repo's own skills live in `.claude\skills` and `.agents\skills`.
