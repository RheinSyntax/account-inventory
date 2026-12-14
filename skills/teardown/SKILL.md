---
name: teardown
description: Writes a step-by-step guide for removing a project, an account, a server or an app on it, an email address, a key or a connection, based on the account inventory (ACCOUNTS.md) - which access to revoke and where, which keys to delete, what to clean up in accounts that other projects still need, which plans to cancel - and marks everything as removed once the user is done. Use it when the user asks how to remove, delete, shut down, retire, cancel, decommission or "tear down" a project, app, website or service, asks what has to be cleaned up when something goes away, or asks what would break if an account were cancelled.
argument-hint: "[project, account, server, address or connection]"
---

# Teardown

The user wants to remove: **$ARGUMENTS**

If nothing is named there or in the conversation, ask what should be removed and stop there.

Removing something is mostly about the parts people forget: the GitHub App that still has access after the hosting is gone, the API key that keeps working, the annual plan that renews next month. The inventory knows these links, so the guide is built from it, not from memory.

## 1. Read the inventory

Use the same file as the account-inventory skill: `ACCOUNT_INVENTORY_PATH` if set, otherwise `~/ACCOUNTS.md`. If it does not exist, say so, offer to scan the project first (account-inventory skill, "Scan a project"), and stop.

Find the entry the user means by name or ID: a project (`P-`), an account (`A-`), a server (`S-`), an app on a server (by its name or URL), an email address (`M-`), a key (`K-`) or a connection (`C-`). If several match, ask which one. Only entries that are not `removed` count.

## 2. Work out what is affected

For a **project**:

- **Connections** whose `Project` column names it, or whose `From` / `To` is the project. If the connection also names other projects, it must be **narrowed** (take this project's repository or resource out of its scope), not revoked.
- **Keys and tokens** whose `Used in` names it. A key also used by another project is kept and only checked for scope.
- **Accounts** from the project's table. An account that no other active project uses can be closed. In an account that stays, delete only what this project created there (the `Resources` cell), and leave resources that another project lists for the same account, such as a shared DNS zone.
- **Apps on servers** (the `Servers` section) whose `Project` names it. An app only this project uses is deleted in the panel (Coolify, Dokploy, ...) together with its volumes and the DNS record of its URL. An app other projects also use (a shared Uptime Kuma, say) stays; only this project's part is taken out (its monitors, its database, its site in the analytics tool).
- **Servers** that have nothing left to do afterwards: no other active app with a project. Infrastructure without a project (the panel itself) does not keep a server alive, but name it in the guide, since it goes with the server. A server that still runs apps for other projects is kept.
- **Email addresses** in the `Mail` section whose `Used in` names only this project (`orders@`, `support@`): delete them at their provider. If one is the login of an account that stays, the login has to change first. A mail provider is not closed while it still hosts addresses other projects or the user need.
- The project's **domain** (DNS records, and the domain itself if it was only for this project). Mail to addresses at that domain stops arriving once the MX records are gone; name any such address that is still a login somewhere.
- **Waiting on** entries that block the project: withdraw the request.
- Connections of the accounts being closed that are not tied to any project (an SSO login, for example).

For an **account**: the projects that use it (they break unless it is replaced first), the email addresses it hosts (each one moved or deleted, after changing the login of every account that signs in with it), every connection on either side, its keys, its servers, its waiting entries, then the plan and the account itself.

For an **email address**: first change the login of every account whose `Account (login)` is this address, because password resets and security codes go there. Then point the addresses that forward to it somewhere else, suggest exporting the filters and the mail worth keeping, and delete the address at its provider.

For a **server**: every app on it and the projects that use them (they have to move or shut down first), connections from or to the server (the panel's GitHub App, deploy keys, SSH keys in CI), backups of its databases and volumes, deleting the server at its account, the DNS records of all its URLs, and the account itself if nothing else is left in it. Snapshots and backups at the provider are often billed separately; mention them.

For a **key** or a **connection**: the single revoke step, plus every project and environment variable that depends on it.

## 3. Write the guide

Answer in the user's language, with its own letters (ä, ö, ü, ß, not ae, oe, ue, ss). Keep it short, ordered, and concrete:

```markdown
## Remove acme-blog

Saves $5/month. acme-shop is not affected.

**Before you start**
- Export what you want to keep: posts from the repo, audio files from ElevenLabs.

**1. Cut access**
- [ ] GitHub → Settings → Applications → Installed GitHub Apps → Render → Configure:
      take `acme-blog` out of the repository list. Keep the app, acme-shop still deploys through it.

**2. Delete keys**
- [ ] GitHub → Settings → Developer settings → Fine-grained tokens: delete `acme-blog-publish`.
      Remove `GITHUB_TOKEN` from the hosting environment and the local `.env`.

**3. Clean up accounts that stay**
- [ ] Render: delete the static site `acme-blog`.
- [ ] Cloudflare: delete the DNS records for `blog.example.com`. Keep the zone `example.com`, acme-shop uses it.

**4. Cancel and close**
- [ ] ElevenLabs: withdraw the voice clone request #48213, cancel Starter ($5/month), close the account.

**5. Code** (only if the repository is kept)
- [ ] Remove the `elevenlabs` dependency and the references to `ELEVENLABS_API_KEY`.
```

Rules for the content:

- **Order matters.** Data export first, then access, then keys, then resources, then plans and accounts. Replacing a service in a project that keeps running comes before anything that would break it.
- **Say where.** Use the `Revoke at` cell for connections. For other steps, give the menu path from what you know about the provider and add "the menu may be named differently" when you are not sure; a wrong path stated as fact wastes the user's time.
- **Say what stays and why.** "Keep the zone, acme-shop uses it" prevents the costly mistake of deleting something shared.
- **Money.** Name the plan and amount from the `Cost` cell, the renewal date, and whether there may be usage charges still to be billed. Do not guess prices or refund rules.
- **Data.** Before deleting anything that holds data (repositories, databases, buckets, volumes on a server, voice clones, mailing lists), suggest exporting it.
- Mention the environment variables to remove, by name. Never print or ask for secret values.
- **Logins before mailboxes.** Changing an account's login address while the old mailbox still works is easy; after it is gone, the account may be lost for good. Put those steps first and say why.

Do not carry out deletions, revocations or cancellations yourself, through APIs, CLIs or the browser, unless the user explicitly asks for that specific step. This skill writes the guide; the user does the removal. Changes to the code of the current repository (removing a dependency or an env reference) are fine when the user asks for them.

## 4. Update the inventory afterwards

When the user says they are done (with all or some steps), update the inventory following the account-inventory skill:

- set the status of everything that was removed to `removed (YYYY-MM-DD)` (for a whole server, add `· Status: removed (YYYY-MM-DD)` to the line under its heading), and narrow the `Scope` and `Project` cells of connections that were only narrowed
- keep all IDs and rows; nothing is deleted from the file
- when a whole project goes away, set its `open` backlog topics to `dropped (YYYY-MM-DD)`
- add an open item for every step that was skipped or postponed
- recompute `Recurring cost (known)` and set `Last updated`

End with one line, for example `Inventory: marked P-02 acme-blog, A-09 ElevenLabs and K-01 as removed; narrowed C-01 to acme-shop.`

If the user only asked what would break, answer that and do not write a full guide unless they want one.
