---
name: account-inventory
description: Maintains a central inventory file (ACCOUNTS.md) of every external account, API and service across the user's projects - purpose, cost, keys and tokens, resources chosen inside a service (voices, models, price IDs), apps and subdomains on servers, email addresses with their forwarding and filters, provider requests and connections between services - plus a dated backlog of what the user put off, never storing secrets. Use it proactively during any coding work whenever an external service, API, SDK, key or token, credential env variable, hosting, domain, database, OAuth app, webhook, mail address, alias, forwarding or mail filter, or service connection is added, changed or removed; when the user signs up for, connects or cancels a service or waits on a provider; and when the user postpones a task ("backups later"), even if they never mention the inventory. Also use it to answer what is paid for, what has access to what or what is still open, and to show the inventory as a diagram.
---

# Account inventory

Keep one Markdown file that answers, at any time: **which accounts exist, which projects use them, which keys and tokens were issued, what was configured inside each service, what they cost, which email addresses exist and where their mail goes, what is still pending with a provider, which services are connected to each other, and what the user put off for later.**

People lose track of this quickly. Six months after a project ships, nobody remembers which email address the hosting account was registered with, which voice ID the text-to-speech calls use, what that token named "test" is for, or which third-party app still has write access to every repository. The inventory is only trustworthy if it is updated at the moment something changes, which is why this skill runs alongside normal coding work instead of waiting to be asked.

## Where the inventory lives

1. If the environment variable `ACCOUNT_INVENTORY_PATH` is set, use that path.
2. Otherwise use `~/ACCOUNTS.md`.

The file is deliberately outside any project repository: it covers all projects, and it contains account logins that do not belong in version control. If the file does not exist yet, create it from `assets/template.md` (in this skill's directory). `references/example.md` shows a filled-in inventory; read it when unsure how a cell should look.

## Never write secrets

The inventory is a map, not a vault. It gets opened, shared on screen, synced and backed up like any other document, so a secret written here is a leaked secret.

Do not write passwords, API keys, tokens, client secrets, private keys, deploy keys, webhook signing secrets or connection strings that contain a password. Not even partially or shortened (`sk-...abc` is still a hint).

What belongs in the file instead:

- the service name and the account identifier (login email, username, org or team name)
- purpose and access scope (scopes, permissions, which APIs, endpoints or repositories)
- the **name** of a key or token as it is labelled at the provider, and the **name** of the environment variable that holds it (`STRIPE_SECRET_KEY`), never the value
- where the secret is stored (`Password manager: "Stripe (acme-shop)"`, `Secrets manager: acme-shop/prod`)
- identifiers of things chosen or created inside a service: a voice ID, model name, price ID, bucket name, project ref, region
- cost, terms link, renewal or expiry dates, the date the entry was added

The line between the last two groups: an identifier only names a thing and grants nothing by itself, a credential grants access. If it is unclear which one a value is (anything called key, secret, token or DSN, or a URL with credentials in it), treat it as a secret and record only its name.

If a secret shows up in the conversation or in code, record only the variable name. When looking at `.env` files, extract the names without reading the values into the conversation:

```bash
grep -hoE '^[[:space:]]*(export[[:space:]]+)?[A-Za-z_][A-Za-z0-9_]*=' .env* | sort -u
```

`.env.example` and similar templates are safe to read normally.

## When to update

Update the inventory without asking for permission as soon as any of the following is **added, changed or removed** in the code or the conversation:

- an external service, API or SDK (Stripe, OpenAI, ElevenLabs, Supabase, Resend, Sentry, a maps or analytics provider, ...)
- an API key, personal access token, deploy key or other credential that was created, rotated or revoked
- an environment variable that holds credentials (`.env`, `.env.example`, `process.env.X`, `os.environ[...]`, `import.meta.env.X`)
- a resource chosen or created inside a service: a voice, a model, a price or product, a bucket, a database, a region, a sender domain
- hosting, domain or DNS, database, storage, CDN, CI/CD
- a server or VPS, an app deployed on it (Coolify, Dokploy, CapRover, Docker Compose) or a subdomain pointing to it
- OAuth apps, webhooks, service accounts, bot tokens
- an email address, alias, catch-all or sending address, a forwarding, or a filter or rule in a mailbox (see "Mail")
- a connection between services (see "Connections")
- the user says they signed up for, upgraded, downgraded, connected or cancelled something
- the user is waiting for something from a provider: an approval, a verification, a quota increase, a reply from support
- the user puts a feature or task off for later ("backups later", "I'll do the admin page another time"), or something from the backlog gets done (see "Backlog")

Nothing is ever deleted. When a service, key or connection goes away, set its status to `removed (YYYY-MM-DD)` and keep the entry and its ID. The history of what once had access is part of the value.

When the user wants to remove a whole project or account and asks how, use the **teardown** skill (`/teardown <name>`) from the same package: it turns the inventory into an ordered removal guide and updates the file afterwards.

## IDs

Every entry gets a permanent ID so references are unambiguous:

| Prefix | For | Example |
|---|---|---|
| `P-` | Project | `P-01` |
| `A-` | Account at a service | `A-03` |
| `K-` | Key or token issued by an account | `K-02` |
| `C-` | Connection between two accounts, or between an account and a project | `C-01` |
| `S-` | Server or VPS, with the apps and URLs running on it | `S-01` |
| `W-` | Something being waited on from a provider | `W-01` |
| `M-` | An email address: mailbox, alias, catch-all or sending address | `M-01` |
| `B-` | A feature or task the user put off for later | `B-01` |

- Two accounts at the same service (say a personal and a company GitHub account) get two different `A-` IDs.
- A new ID is the highest existing number for that prefix plus one, two digits with a leading zero (three digits from 100).
- IDs are never reassigned, renumbered or reused, including after an entry is marked `removed`. Other notes, tickets and open items may refer to them.
- Wherever one entry refers to another, write the ID **and** the name: `A-03 Render`, `P-01 acme-shop`. The file should be readable without looking anything up.

## File format

The file has a fixed structure because a viewer parses it (see "Show the inventory as a diagram"). Keep the section headings, column names, ID prefixes and the keywords `active`, `pending`, `removed`, `waiting`, `resolved`, `open`, `done`, `dropped`, `mailbox`, `alias`, `catch-all`, `sending only`, `free`, `usage-based` and `unknown` exactly as written here, in English. Free-text cells (purpose, scope, notes) can be in the user's language, written with its own letters (ä, ö, ü, ß, é), never ASCII stand-ins such as ae, oe, ue or ss.

```markdown
# Account & API inventory

> No passwords, keys, or tokens in this file.
> Last updated: YYYY-MM-DD
> Exchange rate: 1 USD = 0.86 EUR (ECB, YYYY-MM-DD)

**Recurring cost (known):** $13.67/month ≈ €11.75/month · usage-based: A-02 · unknown: A-04

## Accounts

| ID | Service | Account (login) | Used in | Connections | Cost | Renews / expires | License / terms | Secret stored in | Status |
|---|---|---|---|---|---|---|---|---|---|
| A-01 | GitHub | octo-example | P-01 acme-shop, P-02 acme-blog | C-01, C-02 | free (Free plan) | – | [Terms](https://...) | Password manager: "GitHub" | active |

## Keys & tokens

| ID | Account | Name | Type | Scope | Used in | Env variable | Expires | Secret stored in | Created | Status |
|---|---|---|---|---|---|---|---|---|---|---|
| K-01 | A-01 GitHub | `acme-blog-publish` | Personal access token (fine-grained) | only repo `acme-blog`, contents: read + write | P-02 acme-blog | `GITHUB_TOKEN` | YYYY-MM-DD | Password manager: "GitHub token acme-blog-publish" | YYYY-MM-DD | active |

## Connections

| ID | From | To | Type | Scope | Project | Revoke at | Since | Status |
|---|---|---|---|---|---|---|---|---|
| C-01 | A-03 Render | A-01 GitHub | GitHub App | only repos `acme-shop` and `acme-blog`, read + webhooks | P-01 acme-shop, P-02 acme-blog | GitHub → Settings → Applications → Installed GitHub Apps | YYYY-MM-DD | active |

## Projects

### P-02 acme-blog
Repo: `~/dev/acme-blog` · Domain: `blog.example.com` · Hosting: unknown

| Account | Purpose | Resources | Access / scopes | Env variable | Since | Status |
|---|---|---|---|---|---|---|
| A-09 ElevenLabs | Audio versions of blog posts | voice "Aria" (`vo_EXAMPLE1234`); model `eleven_multilingual_v2` | text to speech | `ELEVENLABS_API_KEY` | YYYY-MM-DD | active |

## Servers

### S-01 hetzner-1
Account: A-10 Hetzner · Address: `203.0.113.10` · Panel: Coolify 4 at `coolify.example.com`

| App | URL | Runs | Project | Since | Status |
|---|---|---|---|---|---|
| acme-shop API | `api.example.com` | Node.js backend (Docker) | P-01 acme-shop | YYYY-MM-DD | active |

## Mail

| ID | Address | Type | Hosted at | Forwards to | Filters | Used in | Since | Status |
|---|---|---|---|---|---|---|---|---|
| M-01 | `dev@example.com` | mailbox | A-11 Fastmail | – | from `stripe.com` → folder "Billing" | – | YYYY-MM-DD | active |
| M-02 | `hello@example.com` | alias | A-11 Fastmail | M-01 dev@example.com | – | P-01 acme-shop | YYYY-MM-DD | active |

## Waiting on

| ID | Account | Waiting for | Since | Follow up | Blocks | Status |
|---|---|---|---|---|---|---|
| W-01 | A-09 ElevenLabs | approval of the professional voice clone "Acme narrator" | YYYY-MM-DD | YYYY-MM-DD | P-02 acme-blog: posts use the stock voice until then | waiting |

## Backlog

| ID | Project | Topic | Added | Status |
|---|---|---|---|---|
| B-01 | P-01 acme-shop | nightly backup of the Postgres database | YYYY-MM-DD | open |

## Open items

- [ ] A-04 Resend: clarify cost and terms link
```

Sort every table by ID, and the rows inside a project by `A-` ID. Use `–` for cells that do not apply and `unknown` for information that is missing but should exist. Every open item names the ID it is about.

Account status is `active`, `pending` (signed up but not usable yet, with a matching `W-` entry) or `removed (YYYY-MM-DD)`.

## Cost

The `Cost` cell uses exactly one of these forms, so totals can be computed:

| Case | Cell |
|---|---|
| Free | `free` |
| Free with a limit | `free (free tier: 3,000 emails/month)` |
| Fixed, billed in dollars | `$7/month ≈ €6.02/month (Starter)` |
| Fixed, billed in euros, yearly | `€60/year ≈ $69.77/year (Pro)` |
| Fixed, billed in another currency | `£5/month ≈ $6.33/month ≈ €5.45/month` |
| Usage-based | `usage-based (~$5/month ≈ €4.30/month)` or `usage-based (amount unknown)` |
| Not known | `unknown` |

Write the amount first exactly as the provider bills it: the currency on the invoice or pricing page, per month or per year as billed. It is followed by `≈` and the same amount in the other of US dollars and euros (or in both, for any other currency), so the inventory can be read in either; `scripts/update_costs.py` adds these. The plan name goes in parentheses at the end. For anything with a renewal or expiry date (annual plans, domains, certificates), put the date in `Renews / expires`.

### Where the numbers come from

Costs are filled in without asking. Questions about money interrupt the work for something the user usually has to look up themselves, so use what can be found, and leave the rest as `unknown` for the user to fill in whenever they like.

1. **From the work:** code, config (`plan: starter` in `render.yaml`), the conversation, an invoice or pricing screenshot the user shares.
2. **From provider CLIs that are already installed and logged in,** with read-only commands only, for example `gh api user --jq .plan.name`. Never install a CLI, log in, or run anything that changes state.
3. **From the official pricing page,** when the plan is known and you can access the web: take that plan's price and put `list price` and the date in the parentheses, for example `$7/month ≈ €6.02/month (Starter, list price 2026-11-20)`.
4. **Otherwise `unknown`,** plus an open item. Do not ask, and do not mention it in the closing line beyond counting it.

Do not guess prices or fill them in from memory. A number must come from one of the sources above; a wrong number that looks certain is worse than an honest `unknown`.

### Dollars and euros

The line `> Exchange rate: 1 USD = 0.91 EUR (ECB, YYYY-MM-DD)` at the top of the file records the rate used for conversions. Do not compute conversions by hand. After any change to a Cost cell, run:

```bash
python3 scripts/update_costs.py
```

It fetches the ECB euro reference rate when the line is missing or older than a week, adds the missing dollar or euro amount to every Cost cell, and recomputes the `Recurring cost (known)` line. Without network access it uses the rate already in the file, and when there is none, amounts stay in the billed currency until the next run. Converted amounts that already exist are left alone: the billed amount is the fact, the conversion a guide. If Python is not available, convert with the rate in the file and update the total yourself.

The `Recurring cost (known)` line above the tables sums all known fixed amounts per month (yearly amounts divided by 12) in dollars and in euros, followed by the IDs of accounts with usage-based and unknown cost. Accounts marked `removed` are not counted.

## License / terms

- SaaS: a link to the terms of service or the pricing page, for example `[Terms](https://...)`.
- Self-hosted or open-source software: license name and link, for example `[MIT](https://...)`.

Only use links from a reliable source: package metadata, a `LICENSE` file, the provider's official website, or the user. If you cannot find one, write `unknown` and add an open item; do not ask.

## Keys and tokens

Every credential that was created at a provider gets its own row: API keys, personal access tokens, deploy keys, OAuth client credentials, service-account keys. A year later this table is what tells the user which of the five tokens in their GitHub settings is safe to delete, and which one is about to expire and take a deployment down with it.

- **Name:** the label the credential has at the provider (`acme-blog-publish`). When the user has just created the credential and did not say its name, ask in the closing line, because only they know it and a token nobody can identify is the problem this table exists to prevent. In every other case write `unknown` and add an open item. Never the value, and no prefix or last characters of it.
- **Type:** Personal access token (fine-grained or classic), API key, Restricted API key, Deploy key, OAuth client, Service-account key, ...
- **Scope:** the permissions and resources it was granted.
- **Used in / Env variable:** the projects that use it and the variable name it is read from. For a token used outside a project, say where (`local git on laptop`, `C-02`).
- **Expires:** the expiry date, or `–` if it does not expire.
- **Secret stored in:** where the value can be found again.
- **Status:** `active` or `removed (YYYY-MM-DD)` once it was revoked or deleted. A rotated key keeps its row; note the rotation date in `Created`.

## Resources

The `Resources` column in each project table records what was chosen or created inside the service for this project, by name and ID: `voice "Aria" (vo_EXAMPLE1234)`, `model eleven_multilingual_v2`, `price price_EXAMPLEmonthly (Pro plan)`, `bucket acme-shop-uploads (eu-central-1)`. Separate several with `;`.

These values are usually hard-coded somewhere or sit in a dashboard, and they are exactly what is needed when something has to be rebuilt, debugged or moved to another account. Write the human-readable name next to the ID whenever both are known, because an ID alone means nothing later.

## Connections

A connection is any case where **one service can reach into another service or into a project**. These are the entries people forget, and the ones that matter most when an account is compromised or a tool is retired.

Typical cases:

- Render, Vercel, Netlify, Railway → GitHub (read a repository, deploy on push)
- GitHub Actions → a server (SSH deploy key), a container registry, a cloud provider
- Sentry, Codecov and similar tools → GitHub
- Stripe → a webhook endpoint in a project
- an account that is logged into through another one ("Sign in with GitHub/Google")

Where to spot them: `render.yaml`, `vercel.json`, `netlify.toml`, `.github/workflows/*` (look at which `secrets.X` are used), deploy hooks, webhook routes, or the user mentioning that they connected two services.

Columns:

- **From / To:** `From` is the side that is granted access or depends on the other; `To` is the side being accessed. Each is `A-xx Name`, `S-xx Name` for a server, or `P-xx Name` when the endpoint is a project (for example a webhook route).
- **Type:** GitHub App, OAuth app, Deploy key, Personal access token, Webhook, Deploy hook, API key, SSO login
- **Scope:** which repositories or resources, and which permissions (`only repo acme-shop, read + webhooks`, or `all repositories, read + write` if that is how it was set up). If the GitHub CLI is logged in, read it (`gh api user/installations`, read-only); otherwise `unknown` plus an open item.
- **Project:** the `P-xx Name` this connection exists for, or `–` if it is not tied to one. When one connection serves several projects (a GitHub App with access to two repositories), list all of them, comma-separated. This is what later tells the teardown skill whether removing one project means revoking the connection or only narrowing it.
- **Revoke at:** where the access can be withdrawn (`GitHub → Settings → Applications → Installed GitHub Apps`). This is what someone needs in an emergency.
- **Since / Status**

In the Accounts table, the `Connections` column lists every `C-` ID the account takes part in, on either side.

When a connection covers all repositories or resources, or includes write or admin permissions, also add an open item suggesting the scope be reviewed. Broad grants are usually a default nobody chose on purpose.

## Servers

A rented server or VPS (Hetzner, DigitalOcean, Netcup, a home server) often carries several things at once: a backend, a database, a monitoring page on its own subdomain, the panel that deploys them (Coolify, Dokploy, CapRover, Portainer). Each of them gets a row, so the diagram can show which project reaches which app and URL on which machine, and so a teardown knows what else lives on a server before anyone deletes it.

```markdown
## Servers

### S-01 hetzner-1
Account: A-10 Hetzner · Plan: CX22 (2 vCPU, 4 GB RAM), Falkenstein · Address: `203.0.113.10` · OS: Ubuntu 24.04 · Panel: Coolify 4 at `coolify.example.com` · SSH: key "laptop", password login off

| App | URL | Runs | Project | Since | Status |
|---|---|---|---|---|---|
| Coolify | `coolify.example.com` | Coolify dashboard, deploys the apps below | – | YYYY-MM-DD | active |
| acme-shop API | `api.example.com` | Node.js backend (Docker, built from repo `acme-shop-api`) | P-01 acme-shop | YYYY-MM-DD | active |
| Postgres | internal (port 5432) | PostgreSQL 16 for the API | P-01 acme-shop | YYYY-MM-DD | active |
| Uptime Kuma | `status.example.com` | Monitoring of shop, API and blog | P-01 acme-shop, P-02 acme-blog | YYYY-MM-DD | active |
```

- **The line under the heading:** `Account` (the `A-` account the server is rented from, or `–` for a machine of your own) and `Address` are what the viewer reads. Add whatever else helps: plan and location, OS, the deployment panel and its URL, how SSH login works (key name, never the key). A server that is gone gets `· Status: removed (YYYY-MM-DD)`.
- **One row per app, service or container** that runs on it, including the panel itself and internal services like databases. `URL` is the hostname it is reachable at (`api.example.com`), or `internal (port 5432)` when it is not public. `Project` lists every project that uses it, comma-separated, or `–` for infrastructure like the panel.
- The server's cost goes into its account's `Cost` cell (the account bills it). The account's `Used in` lists every project with an app on the server, and each of those projects gets a row for the account with `server S-01 hetzner-1` under `Resources`.
- Services that reach into the server, or that the server reaches (the panel's GitHub App, a deploy key, an SSH key in GitHub Actions), are connections with `S-01 hetzner-1` as `From` or `To`.
- Environment variables set in the panel are written like any other: the name, and `(set in Coolify)` as where it lives.

If a panel's CLI or API is installed and logged in, it can be read with read-only commands to list apps and domains. Otherwise the deployment files show most of it: `docker-compose.yml` (Traefik `Host(...)` labels, `SERVICE_FQDN_*` variables), a `Caddyfile`, nginx `server_name` lines. A server that cannot be identified from the work stays `unknown` in the project's Hosting, plus an open item.

## Mail

Email addresses hold more than they seem to. The login address of an account is where its password resets and security codes go, so a mailbox that disappears locks the user out of every account that signs in with it. Forwarding sends mail somewhere else, sometimes to an address nobody checks anymore or that belongs to someone else. Filters quietly sort or redirect invoices and alerts. Record all of it, so the user can see which mailbox the accounts depend on and where mail really ends up.

One row per address:

- **Address:** the full address in backticks.
- **Type:** `mailbox` (mail is stored there), `alias` (another address delivering into a mailbox), `catch-all` (`*@example.com`) or `sending only` (an address that only sends, such as `noreply@` through Resend or SES).
- **Hosted at:** the `A-` account that runs it (Fastmail, Google Workspace, Microsoft 365, Cloudflare Email Routing, ImprovMX, a self-hosted mail server on `S-xx`). The account gets its own row in Accounts, with its cost.
- **Forwards to:** where mail to this address goes on to, comma-separated: `M-01 dev@example.com` for an address in the inventory, or the plain address in backticks for one outside it. `–` if it stays in the mailbox.
- **Filters:** rules in this mailbox, separated by `;`, each as `condition → action`: `from stripe.com → folder "Billing"`, `subject "invoice" → forward to accounting@example.net`. Only the rule, never the content of any mail.
- **Used in:** the projects the address exists for (`P-01 acme-shop` for `orders@`), or `–` for a personal mailbox.
- **Since / Status:** as everywhere, `active` or `removed (YYYY-MM-DD)`.

The address the user signs up with deserves a row of its own, even a free Gmail or Outlook address (with a `free` account for the provider): the viewer matches it against the `Account (login)` column and shows every account that depends on that mailbox.

Where addresses, forwarding and filters show up:

- the conversation: the user sets up an alias, a forwarding or a filter, or asks you to
- the work: sender addresses in code (`from: "noreply@mail.example.com"`), `MAIL_FROM`, `SMTP_*` and `IMAP_*` variable names, Cloudflare Email Routing in Terraform or Wrangler config, Sieve scripts, alias files of a self-hosted mail server (`postfix-virtual.cf`, mailcow, Mailu, Stalwart)
- DNS: the MX records of a project's domain show which provider receives its mail (`dig +short MX example.com`, read-only)
- exports the user shares, such as a Gmail `mailFilters.xml`

Never log in to a mailbox, read mail or change a rule to find out. When an address forwards to one outside the inventory, add an open item asking whether that is still wanted.

When a mailbox would go away (a provider is closed, a domain expires), the teardown skill lists the accounts whose login has to change first.

## Waiting on a provider

Some things are out of the user's hands: an app review, an account verification, a quota increase, approval for API access, a reply from support, a domain transfer. Record them under `Waiting on`, so they are not forgotten and so it is clear later why something was left unfinished.

Add a row when the user says they applied for, requested or are waiting for something, and when the work itself runs into a wall only the provider can remove (for example an API answering that the account is pending approval).

- **Waiting for:** what was requested, with the ticket or case number if there is one.
- **Since:** the date it was requested.
- **Follow up:** when it makes sense to chase it. Use the turnaround the provider stated; if there is none, two weeks after `Since`.
- **Blocks:** what cannot proceed until then (`P-02 acme-blog: custom voice`), or `–`.
- **Status:** `waiting`, later `resolved (YYYY-MM-DD)`. Append the outcome to `Waiting for` (`approved`, `rejected, reapply with a business address`). Rows stay.

`Open items` is for things the user has to do or decide. `Waiting on` is for things someone else has to do. Keep them apart, since only one of the two lists is actionable today.

If the account cannot be used at all until the provider acts, set the account's status to `pending`, and back to `active` once it is resolved.

When work touches an account whose waiting entry is past its follow-up date, mention it once in the closing line.

## Backlog

While coding, the user often says that something will come later: "backups later", "I'll do the admin page another time", "skip tests for now". Record each of these under `Backlog`, so nothing that was put off gets lost.

- **Topic:** a few words in the user's language saying *what* is open, not how to build it (`nightly backup of the Postgres database`). One row per topic.
- **Project:** the `P-` project it belongs to, or `–`.
- **Added:** today's date.
- **Status:** `open`. When the topic gets built in a later session, set `done (YYYY-MM-DD)`; when the user decides against it, `dropped (YYYY-MM-DD)`. Rows stay.

Add a row only when the user postpones something, or agrees when you suggest leaving it for later. Do not turn your own ideas or ordinary next steps into backlog entries. Before adding, check whether the topic is already open for that project. When the user asks what is still open, answer from this list.

`Backlog` is the user's list of features and tasks. `Open items` is about gaps in the inventory itself (an unknown cost, a missing terms link). Keep them apart.

## Updating the inventory

1. Identify the project: `name` from `package.json`, `pyproject.toml` or `composer.json`, otherwise the repository folder name. If it is not in the inventory yet, give it a new `P-` ID and a section under Projects.
2. Read the inventory. If the account, key, connection or waiting entry already exists, update it under its existing ID instead of adding a duplicate. An account already listed for another project just gets the new project added.
3. Add or update the row in the project's table, including `Resources`.
4. Update the Accounts table: all projects in `Used in`, all `C-` IDs in `Connections`, plus cost, renewal and terms.
5. Add or update rows in Keys & tokens, Connections, Servers, Mail, Waiting on and Backlog.
6. Fill in what can be found (see "Where the numbers come from"); write `unknown` and add an open item for the rest. Tick off or remove open items that are now resolved.
7. Run `scripts/update_costs.py` if a Cost cell changed, and set `Last updated` to today's date.
8. End the response with one short line saying what changed, for example `Inventory: added K-04 ElevenLabs API key and voice "Aria" for P-02 acme-blog.` or `Inventory: B-03 nightly backup is on the backlog of P-01 acme-shop.` Ask nothing, except for the name of a key the user has just created.

## Scan existing repositories (on request)

When the user asks to scan a project, import existing repositories or build the inventory for the first time, use the **scan-repos** skill (`/scan-repos <repo or folder>`) from the same package. It runs a scanner over one or many repositories and writes everything it finds into the inventory in one go.

## Show the inventory as a diagram (on request)

When the user wants to see or visualize the inventory, build the viewer:

```bash
python3 scripts/build_viewer.py
```

Run it from this skill's directory, or call it by its full path. It reads the inventory (same path rules as above, or pass a path as the first argument), writes a self-contained `ACCOUNTS.html` next to it and opens it in the browser. The page shows projects, accounts, servers with their apps and URLs, and connections as a diagram. Figures at the top (fixed cost, projects, accounts, keys and secrets, servers, email, backlog) each open a list, the side panel shows each entry in sections that open on demand with a path above them, selecting an address lights up every account that signs in with it, and every project, account, server and address has a removal checklist. It works offline and sends nothing anywhere.

If Python is not available, open `assets/viewer.html` in a browser and tell the user to drop their inventory file onto the page.
