# account-inventory

**Every account, key and connection behind your projects, written down while you code.**

Claude keeps one Markdown file up to date for you, and you get a diagram to go with it. You don't have to fill anything in, it doesn't interrupt your work, and it never stores a secret.

![Projects on the left; accounts and a Coolify server with its apps and URLs on the right; arrows for who can reach what](docs/screenshot.png)

## Features

- **Updates itself.** Each time Claude adds a service, key or webhook, the inventory follows.
- **One diagram for everything.** Projects, accounts, and who has access to what.
- **Your own servers, mapped.** A Coolify box with a backend, a database and a monitoring subdomain shows up as one server with every app and URL, wired to the projects that use them.
- **Costs without the arithmetic.** Monthly totals in dollars or euros, converted at the ECB rate.
- **Every token by name.** It records what the token may do, when it expires and where it lives. It never records the value.
- **The IDs you always look for.** Voice, model, price ID, bucket and region for each project.
- **Imports your existing repos.** `/scan-repos ~/dev` reads every repo in the folder in one go.
- **Finds leaked keys.** Hard-coded secrets are reported by file and line, never printed.
- **Shows risky access.** For example GitHub Apps that can write to all your repositories.
- **Tracks what you're waiting for.** Approvals and support replies stay on the list until they come through.
- **Clean exits.** `/teardown acme-blog` lists what to revoke, what to delete and what has to stay.
- **Private.** One local file, and the viewer works offline. It comes in English, German, French and Spanish.

## Quick start

```
/plugin marketplace add RheinSyntax/account-inventory
/plugin install account-inventory@account-inventory
/account-inventory:scan-repos ~/dev
```

Then keep coding. Responses that touch an external service end with one line:

```
Inventory: added A-05 Stripe and C-03 Stripe → P-01 acme-shop (webhook).
```

## Commands

| Command | What you get |
|---|---|
| `/scan-repos [repo or folder]` | Records every service, env variable, hosting setup, self-hosted app and subdomain, webhook, CI secret and GitHub App it finds, plus any hard-coded keys |
| `/teardown <project, account or server>` | An ordered removal checklist; once you are done, the entries are marked removed |
| "Show my account inventory" | Opens the diagram in your browser |

As a plugin, the commands carry the prefix `account-inventory:`. Plain sentences work too: "I created a GitHub token called acme-blog-publish", "We use the ElevenLabs voice Aria", "Still waiting for the voice clone approval", "We no longer use Mailgun".

### Clean exits

Shutting down one of two apps that deploy from GitHub? The checklist tells you to remove that repository from the app's access and to keep the app, because the other project still needs it. It does the same for keys, DNS zones, plans and servers that are shared: the blog's analytics on your Coolify box go, with their DNS record, while the server stays because the shop's API still runs there. Claude does not delete or cancel anything on its own.

<img src="docs/remove-project.png" alt="The 12 steps for removing acme-blog, grouped by service. GitHub, the Coolify server, Render and Cloudflare stay because acme-shop still uses them; ElevenLabs and Resend are closed.">

## Private by design

- The file lives in your home folder (`~/ACCOUNTS.md`), not in a repository.
- Passwords, keys and tokens are never stored, not even shortened. Only their names and where they are kept.
- The viewer is a single offline HTML page. The only network requests come from two scripts: one downloads the public ECB rate file, and the scanner reads the GitHub API through your own `gh` login, read-only.

## Install

**Claude Code plugin**

```
/plugin marketplace add RheinSyntax/account-inventory
/plugin install account-inventory@account-inventory
```

**Other agents** (Cursor, Codex, Gemini CLI and others) via [`skills`](https://github.com/vercel-labs/skills)

```bash
npx skills add RheinSyntax/account-inventory -g
```

**By hand**

```bash
git clone https://github.com/RheinSyntax/account-inventory.git
cp -r account-inventory/skills/* ~/.claude/skills/
```

**Recommended:** add one line to `~/.claude/CLAUDE.md` so the skill is never skipped, and allow edits to the file so Claude Code stops asking for permission each time:

```markdown
Whenever work adds, changes or removes an external service, API key variable,
hosting, domain, webhook or service-to-service integration, use the
account-inventory skill to update the inventory.
```

```json
{ "permissions": { "allow": ["Read(~/ACCOUNTS.md)", "Edit(~/ACCOUNTS.md)"] } }
```

## Details

<details>
<summary>What it records</summary>

| | |
|---|---|
| **Accounts** | service, login, projects using it, cost, renewal date, terms, where the password is stored |
| **Keys & tokens** | name at the provider, type, scope, where it is used, expiry, where the value is stored |
| **Connections** | which service can reach which other service or project, how, with what scope, and where to revoke it |
| **Servers** | each VPS or own server with its provider, address and panel (Coolify, Dokploy, ...), and every app on it with its URL and the projects using it |
| **Projects** | each account's purpose, the resources chosen in it (voice, model, price ID, bucket), env variable names |
| **Waiting on** | what a provider still has to do, since when, and what it blocks |
| **Open items** | what is still unknown, plus access that looks broader than necessary |

Every entry gets a permanent ID (`A-03`, `K-01`, `C-01`, `P-02`, `S-01`, `W-01`) so entries can refer to each other; the viewer shows only names. Nothing is deleted: entries that go away are marked `removed` with a date. See the [example inventory](skills/account-inventory/references/example.md).

</details>

<details>
<summary>Costs</summary>

Each cost is stored the way the provider bills it, with a conversion next to it: `$7/month ≈ €6.02/month (Starter)`. Plans come from your config, from provider CLIs (read-only) and from official pricing pages. Anything that can't be found stays `unknown`, and Claude does not ask about it. A bundled script fetches the ECB rate once a week, fills in the conversions and recomputes the total. The viewer shows dollars or euros: dollars by default in English, euros in the other languages, and you can switch.

</details>

<details>
<summary>The viewer</summary>

Run `python3 ~/.claude/skills/account-inventory/scripts/build_viewer.py`, or ask Claude to show the inventory. It writes a self-contained `ACCOUNTS.html` next to your file and opens it. Without Python, open [`viewer.html`](skills/account-inventory/assets/viewer.html) and drop your `ACCOUNTS.md` onto it. To add a language, copy the `en` block in `viewer.html` and translate it.

</details>

<details>
<summary>Configuration and format</summary>

To change where the file lives, set `ACCOUNT_INVENTORY_PATH` (for example under `"env"` in `~/.claude/settings.json`) and adjust the permission rule to match. The file is plain Markdown. Its section headings, column names and status words are fixed so the viewer can read the file, and descriptions can be in any language. The full format is in [`SKILL.md`](skills/account-inventory/SKILL.md).

</details>

<details>
<summary>Repository layout</summary>

```
skills/account-inventory/   the skill, viewer, template, example, cost script
skills/scan-repos/          /scan-repos and the repository scanner
skills/teardown/            /teardown removal guides
.claude-plugin/             plugin and marketplace manifests
```

</details>

## License

[MIT](LICENSE)
