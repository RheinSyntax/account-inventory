# <img src="docs/logo.svg" width="44" height="44" alt="" align="top"> account-inventory

[![Claude Code plugin](https://img.shields.io/badge/Claude_Code-plugin-2563eb)](#install)
[![Secrets stored: 0](https://img.shields.io/badge/secrets_stored-0-0b7f62)](#private-by-design)
[![License: MIT](https://img.shields.io/badge/license-MIT-5b6878)](LICENSE)
<a href="https://pushmyproject.com/projects/account-inventory"><picture><source media="(prefers-color-scheme: dark)" srcset="https://pushmyproject.com/badge/account-inventory.svg?style=sm&theme=dark&e=f773c11f8f0d"><img src="https://pushmyproject.com/badge/account-inventory.svg?style=sm&theme=light&e=f773c11f8f0d" referrerpolicy="no-referrer-when-downgrade" alt="account-inventory on pushmyproject.com" width="140" height="32"></picture></a>

**Stop managing your accounts. Claude does it while you code.**

Every account, API key, webhook, server, email address and connection behind your projects ends up in one Markdown file and one diagram, the moment it is set up. So does everything you put off for later. Nothing to fill in, nothing to remember, and not a single secret stored.

![Projects on the left; accounts and a Coolify server with its apps and URLs on the right; arrows for who can reach what](docs/screenshot.png)

Which Stripe account does the shop's webhook talk to? What can that GitHub token do, and when does it run out? What else runs on the Hetzner box besides the API? And why are you still paying for Mailgun?

Five projects in, nobody knows, least of all you. account-inventory knows, because it was taking notes the whole time.

## How it works

1. **You code as usual.** Add Stripe checkout, deploy to Coolify, create a token, wire up a webhook.
2. **Claude takes the notes.** Whenever a change touches an external service, it updates `~/ACCOUNTS.md` and tells you in one line at the end of its reply:
   ```
   Inventory: added A-05 Stripe and C-03 Stripe → P-01 acme-shop (webhook).
   ```
3. **You look when you need it.** Say "show my account inventory" and the diagram opens. Click a project and everything it touches lights up. Click a figure at the top, like keys & secrets, email or the backlog, and you get the list behind it.

Already have a pile of projects? `/account-inventory:scan-repos ~/dev` reads every repository in the folder in one go and writes the first inventory for you.

## Things you can stop doing

- **Keeping a spreadsheet of your accounts.** The file writes itself, including which project uses what and why.
- **Digging for the voice ID, the price ID or the bucket region.** They sit on the project, next to the name of the env variable.
- **Guessing what a token can do.** Scope, expiry and where the value is stored. Never the value itself.
- **Adding up subscriptions.** One monthly total in dollars or euros at the ECB rate. Plans that renew and tokens that expire in the next 30 days are flagged.
- **Forgetting what runs on your server.** Every app and subdomain on your Coolify box, wired to the project that uses it.
- **Overlooking an app that can write to all your repos.** Access broader than it needs is flagged in amber.
- **Wondering where your mail goes.** Mailboxes, aliases, forwarding and filters, per address. Click your mailbox and every account that signs in with it lights up; a forward to an outside address is flagged.
- **Losing what you put off.** Say "backups later" while you code, and it lands on a dated list for that project, until it's done.
- **Keeping support tickets in your head.** Approvals and replies you are waiting for stay on the list until they arrive.
- **Shipping a hard-coded key.** The scanner reports it by file and line, without printing it.
- **Leaving zombie accounts behind.** `/teardown` tells you what to revoke, delete and cancel, in the right order, and what has to stay.

## Quick start

```
/plugin marketplace add RheinSyntax/account-inventory
/plugin install account-inventory@account-inventory
/account-inventory:scan-repos ~/dev
```

That's it. Keep coding, the inventory keeps itself.

## Commands

| Command | What you get |
|---|---|
| `/scan-repos [repo or folder]` | Records every service, env variable, hosting setup, self-hosted app and subdomain, email address and mail provider, webhook, CI secret and GitHub App it finds, plus any hard-coded keys |
| `/teardown <project, account or server>` | An ordered removal checklist; once you are done, the entries are marked removed |
| "Show my account inventory" | Opens the diagram in your browser |

As a plugin, the commands carry the prefix `account-inventory:`. Plain sentences work too: "I created a GitHub token called acme-blog-publish", "We use the ElevenLabs voice Aria", "Still waiting for the voice clone approval", "Invoice PDFs later", "What's still open?", "We no longer use Mailgun".

### Clean exits

Shutting down one of two apps that deploy from GitHub? The checklist tells you to remove that repository from the app's access and to keep the app, because the other project still needs it. It does the same for keys, DNS zones, plans and servers that are shared: the blog's analytics on your Coolify box go, with their DNS record, while the server stays because the shop's API still runs there. Claude does not delete or cancel anything on its own.

<img src="docs/remove-project.png" alt="The 12 steps for removing acme-blog, grouped by service. GitHub, the Coolify server, Render and Cloudflare stay because acme-shop still uses them; ElevenLabs and Resend are closed.">

## Private by design

- **No secret ever touches the file.** Passwords, keys and tokens are never stored, not even shortened. Only their names and where they are kept.
- **It stays on your machine.** The file lives in your home folder (`~/ACCOUNTS.md`), not in a repository. The viewer is a single offline HTML page in English, German, French or Spanish.
- **Read-only when it looks outside.** The only network requests come from two scripts: one downloads the public ECB rate file, and the scanner reads the GitHub API through your own `gh` login and looks up the public MX records of your domains. It never logs in to a mailbox or reads mail.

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
| **Mail** | every address with its type (mailbox, alias, catch-all, sending only), the provider hosting it, where it forwards to, its filters, and the accounts that use it as their login |
| **Waiting on** | what a provider still has to do, since when, and what it blocks |
| **Backlog** | features and tasks you put off for later, per project, with the date they were added |
| **Open items** | what is still unknown, plus access that looks broader than necessary |

Every entry gets a permanent ID (`A-03`, `K-01`, `C-01`, `P-02`, `S-01`, `M-01`, `W-01`, `B-01`) so entries can refer to each other; the viewer shows only names. Nothing is deleted: entries that go away are marked `removed` with a date. See the [example inventory](skills/account-inventory/references/example.md).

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

<!-- pushmyproject-verify: psm-1c634a565c6771c674 -->
