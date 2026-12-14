---
name: scan-repos
description: Scans existing repositories - one repo, several, or a whole folder of them - and records everything they depend on in the account inventory (ACCOUNTS.md) - services, accounts, environment variable names, keys, resources such as price IDs, models and voices, hosting, self-hosted apps and their subdomains, domains, email addresses and their forwarding, webhooks, CI secrets and the GitHub Apps and deploy keys that reach into them - without reading or storing secret values. Use it when the user wants to scan, import, catalogue or inventory existing projects or repositories, build the inventory for the first time, or find out which services and keys their old projects use, even if they do not mention the inventory.
argument-hint: "[repo or folder ...]"
---

# Scan repositories

Scan: **$ARGUMENTS**

If nothing is named there or in the conversation, scan the current repository. A folder that contains repositories is scanned as a whole (every git repository up to three levels deep), so `~/dev` imports every project in it.

The point is a complete inventory without the user filling anything in. Work through it silently and report once at the end.

## 1. Collect the facts

Run the scanner that comes with this skill:

```bash
python3 scripts/scan_repos.py PATH [PATH ...]
```

Run it from this skill's directory, or by its full path. It prints one report per repository: services with the evidence for each, environment variable names, deploy configuration, GitHub Actions steps and secrets, webhook routes, resource identifiers, mail (addresses written in the code, Cloudflare Email Routing config, Sieve filter files, aliases and images of a self-hosted mail server, and the provider that receives mail for each domain, from a read-only MX lookup), self-hosting details (hostnames from Docker Compose labels, Coolify `SERVICE_FQDN_*` variables, a `Caddyfile` or nginx `server_name`, compose services, hints at Coolify, Dokploy or CapRover) and places that look like hard-coded secrets. If the GitHub CLI (`gh`) is installed and logged in, it also lists, read-only, the Actions secret names, deploy keys, webhook targets and Pages domain of each GitHub repository, and the GitHub Apps installed on the account with the repositories each can reach.

The scanner never prints the values of `.env` files or of hard-coded secrets. Do not open `.env` files yourself either; `.env.example` and similar templates are fine.

The scanner finds the common services by name. For anything it lists without a clear purpose, or for dependencies it does not know, read the relevant code briefly (where the client is created, which endpoints are called) to fill in the purpose and the resources. Do not read more than that; a scan of twenty repositories must stay quick.

If the user names a GitHub repository that is not on disk, clone it shallowly into a temporary folder (`gh repo clone OWNER/REPO <tmp> -- --depth 1`), scan it, and delete the folder afterwards.

## 2. Write the inventory

Follow the account-inventory skill for the file location, format, IDs and the never-write-secrets rule. Read its `SKILL.md` if it is not loaded already. Then, for each repository:

- **Project:** one `P-` entry per repository, with `Repo`, `Domain` (from `CNAME`, GitHub Pages, `homepage`, deploy config) and `Hosting` in the line under the heading. Projects that are already in the inventory are updated, not duplicated; match them by repository path or remote.
- **Accounts:** one `A-` entry per service. The same service found in several repositories is one account used in several projects, unless there is evidence of different accounts (different orgs, owners or projects in the config). Login: the GitHub owner for GitHub, otherwise `unknown` unless the repository shows it.
- **Project rows:** purpose, resources (`price price_…`, `model gpt-4o-mini`, `voice 21m00Tcm4TlvDq8ikWAM`, `bucket …`, `region frankfurt`), access and the env variable names.
- **Keys & tokens:** add a row only when the key itself is identified, for example a deploy key by its title or a token the user has named. A credential known only by its environment variable stays in the project row; add one open item per project: `P-03 demo-shop: name the keys behind STRIPE_SECRET_KEY, OPENAI_API_KEY`.
- **Servers:** when a repository deploys to a server of its own (self-hosting details, an SSH deploy in GitHub Actions), record each app with its hostname in the `Servers` section, with the compose services that are not public as `internal`. Repositories that point at the same server (the same deploy host or SSH target, the same domain, the same panel) share one `S-` entry. Which server and which provider it is usually cannot be read from a repository: name the server after what is known (`coolify (acme-shop.dev)`), set `Account` to `unknown`, and add one open item asking for the provider and address. If the panel's CLI is installed and logged in, list its servers and apps read-only instead.
- **Connections:** hosting reading the repository (from deploy config or an installed GitHub App), GitHub Actions deploying somewhere (SSH, deploy hooks, cloud actions, registries), webhooks into the project (routes like `/api/webhooks/stripe`, GitHub webhooks by host), deploy keys, and every installed GitHub App with its repository selection. An app with access to all repositories is one connection that lists every project it reaches, plus an open item to review the scope.
- **Mail:** one `M-` row per address the scan found, with the account that hosts it (from the MX provider, the routing config or the mail server), its aliases and forwarding targets, and the filter rules from Sieve files (`from stripe.com → folder "Billing"`). The MX provider becomes an account like any other, `Used in` the projects on that domain. Sending addresses (`noreply@`, the `from` of a transactional mail) get the type `sending only` and the sending service as `Hosted at`. What cannot be seen from a repository, such as filters inside a hosted mailbox, stays out; do not guess.
- **Possible hard-coded secrets:** one open item each, with file and line only: `P-03 demo-shop: possible Stripe secret key in src/audio.ts:4, move it to an environment variable and rotate it`. Never copy the value.
- **Cost:** fill it in automatically as the account-inventory skill describes (config such as `plan: starter` in `render.yaml`, read-only provider CLIs, the official pricing page for a known plan). What stays unknown becomes `unknown` and goes to the open items. Do not ask about costs.

Then run the cost update from the account-inventory skill, which fetches the exchange rate, adds the missing dollar or euro amounts and recomputes the total:

```bash
python3 ../account-inventory/scripts/update_costs.py
```

## 3. Report

End with a short summary instead of questions, in the user's language and with its own letters (ä, ö, ü, ß, not ae, oe, ue, ss), for example:

```
Inventory: scanned 6 repositories. Added P-03 to P-08, 11 accounts, 9 connections, 4 keys, 5 email addresses.
Worth a look: Sentry can write to all 6 repositories; a Stripe secret key is hard-coded in demo-shop (src/audio.ts:4).
Unknown so far: cost of 3 accounts and the names of 7 keys (listed under Open items).
```

Offer to open the diagram (`python3 ../account-inventory/scripts/build_viewer.py`) in one short sentence. The user can fill in the unknowns whenever they like; do not ask for them now.
