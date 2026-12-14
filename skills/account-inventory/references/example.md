# Account & API inventory

> No passwords, keys, or tokens in this file.
> Last updated: 2026-11-15
> Exchange rate: 1 USD = 0.86 EUR (example rate, 2026-11-15)
>
> Example data for illustration. Projects, logins, IDs, dates and prices are made up.

**Recurring cost (known):** $24.01/month ≈ €20.64/month · usage-based: A-02 (~$5/month ≈ €4.30/month), A-05 · unknown: A-04

## Accounts

| ID | Service | Account (login) | Used in | Connections | Cost | Renews / expires | License / terms | Secret stored in | Status |
|---|---|---|---|---|---|---|---|---|---|
| A-01 | GitHub | octo-example | P-01 acme-shop, P-02 acme-blog | C-01, C-02, C-04, C-05, C-06 | free (Free plan) | – | [Terms](https://docs.github.com/en/site-policy/github-terms/github-terms-of-service) | Password manager: "GitHub" | active |
| A-02 | OpenAI | dev@example.com | P-01 acme-shop | – | usage-based (~$5/month ≈ €4.30/month) | – | unknown | Password manager: "OpenAI" | active |
| A-03 | Render | dev@example.com | P-01 acme-shop, P-02 acme-blog | C-01, C-02 | $7/month ≈ €6.02/month (Starter) | – | [Terms](https://render.com/terms) | Password manager: "Render" | active |
| A-04 | Resend | dev@example.com | P-02 acme-blog | – | unknown | – | unknown | Password manager: "Resend" | active |
| A-05 | Stripe | dev@example.com | P-01 acme-shop | C-03 | usage-based (amount unknown) | – | [Terms](https://stripe.com/legal/ssa) | Password manager: "Stripe" | active |
| A-06 | Cloudflare | dev@example.com | P-01 acme-shop, P-02 acme-blog | – | $20/year ≈ €17.20/year | 2027-03-01 | [Terms](https://www.cloudflare.com/terms/) | Password manager: "Cloudflare" | active |
| A-07 | Sentry | octo-example (signs in with GitHub) | P-01 acme-shop | C-04, C-05 | free (Developer plan: 5,000 errors/month) | – | [Terms](https://sentry.io/terms/) | no own password, see C-05 | active |
| A-08 | Mailgun | dev@example.com | P-02 acme-blog | – | $15/month ≈ €12.90/month (Basic) | – | unknown | Password manager: "Mailgun" | removed (2026-09-30) |
| A-09 | ElevenLabs | dev@example.com | P-02 acme-blog | – | $5/month ≈ €4.30/month (Starter) | – | [Terms](https://elevenlabs.io/terms-of-use) | Password manager: "ElevenLabs" | active |
| A-10 | Hetzner | dev@example.com | P-01 acme-shop, P-02 acme-blog | C-06 | €4.59/month ≈ $5.34/month (CX22) | – | [Terms](https://www.hetzner.com/legal/terms-and-conditions/) | Password manager: "Hetzner" | active |
| A-11 | Fastmail | dev@example.com | P-01 acme-shop | – | $5/month ≈ €4.30/month (Individual) | – | unknown | Password manager: "Fastmail" | active |

## Keys & tokens

| ID | Account | Name | Type | Scope | Used in | Env variable | Expires | Secret stored in | Created | Status |
|---|---|---|---|---|---|---|---|---|---|---|
| K-01 | A-01 GitHub | `acme-blog-publish` | Personal access token (fine-grained) | only repo `acme-blog`, contents: read + write | P-02 acme-blog | `GITHUB_TOKEN` | 2027-02-01 | Password manager: "GitHub token acme-blog-publish" | 2026-06-01 | active |
| K-02 | A-02 OpenAI | `acme-shop-prod` | API key | project `acme-shop` | P-01 acme-shop | `OPENAI_API_KEY` | – | Render environment, copy in password manager: "OpenAI key acme-shop-prod" | 2026-03-15 | active |
| K-03 | A-05 Stripe | `acme-shop server` | Restricted API key | Checkout Sessions: write, Customers: write | P-01 acme-shop | `STRIPE_SECRET_KEY` | – | Render environment, copy in password manager: "Stripe key acme-shop server" | 2026-04-10 | active |
| K-04 | A-09 ElevenLabs | `acme-blog` | API key | text to speech only | P-02 acme-blog | `ELEVENLABS_API_KEY` | – | Password manager: "ElevenLabs key acme-blog" | 2026-11-08 | active |
| K-05 | A-08 Mailgun | `acme-blog contact form` | API key (sending) | domain `mg.example.com` | P-02 acme-blog | `MAILGUN_API_KEY` | – | deleted | 2026-06-01 | removed (2026-09-30) |

## Connections

| ID | From | To | Type | Scope | Project | Revoke at | Since | Status |
|---|---|---|---|---|---|---|---|---|
| C-01 | A-03 Render | A-01 GitHub | GitHub App | only repos `acme-shop` and `acme-blog`, read + webhooks | P-01 acme-shop, P-02 acme-blog | GitHub → Settings → Applications → Installed GitHub Apps | 2026-03-02 | active |
| C-02 | A-01 GitHub | A-03 Render | Deploy hook | GitHub Actions triggers a deploy of service `acme-shop` after CI passes | P-01 acme-shop | Render → Service → Settings → Deploy Hook (regenerate) | 2026-03-02 | active |
| C-03 | A-05 Stripe | P-01 acme-shop | Webhook | events `checkout.session.completed`, `invoice.paid` sent to `/api/webhooks/stripe` | P-01 acme-shop | Stripe → Developers → Webhooks | 2026-04-10 | active |
| C-04 | A-07 Sentry | A-01 GitHub | GitHub App | all repositories, read code + write issues | P-01 acme-shop | GitHub → Settings → Applications → Installed GitHub Apps | 2026-05-20 | active |
| C-05 | A-07 Sentry | A-01 GitHub | SSO login | sign-in with GitHub (profile, email) | – | GitHub → Settings → Applications → Authorized OAuth Apps | 2026-05-20 | active |
| C-06 | S-01 hetzner-1 | A-01 GitHub | GitHub App | Coolify, only repo `acme-shop-api`, read + webhooks | P-01 acme-shop | GitHub → Settings → Applications → Installed GitHub Apps | 2026-08-03 | active |

## Projects

### P-01 acme-shop
Repo: `~/dev/acme-shop`, `~/dev/acme-shop-api` · Domain: `shop.example.com` · Hosting: A-03 Render (shop), S-01 hetzner-1 (API)

| Account | Purpose | Resources | Access / scopes | Env variable | Since | Status |
|---|---|---|---|---|---|---|
| A-01 GitHub | Source code and CI (GitHub Actions) | repo `octo-example/acme-shop` (private); repo `octo-example/acme-shop-api` (private) | owner | – | 2026-03-01 | active |
| A-02 OpenAI | Generate product descriptions | project `acme-shop` | Responses API | `OPENAI_API_KEY` | 2026-03-15 | active |
| A-03 Render | Hosting | web service `acme-shop` (region Frankfurt) | build and deploy from GitHub | `RENDER_DEPLOY_HOOK_URL` (GitHub Actions secret) | 2026-03-02 | active |
| A-05 Stripe | Checkout and subscriptions | product "Acme Pro" (`prod_EXAMPLE01`); price `price_EXAMPLEmonthly` | restricted key, see K-03 | `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET` | 2026-04-10 | active |
| A-06 Cloudflare | DNS | zone `example.com` | DNS edit | – | 2026-03-01 | active |
| A-07 Sentry | Error tracking | project `acme-shop` | send events | `SENTRY_DSN` | 2026-05-20 | active |
| A-10 Hetzner | API, database and monitoring | server S-01 hetzner-1 | – | `DATABASE_URL` (set in Coolify) | 2026-08-01 | active |
| A-11 Fastmail | Shop addresses for customers | M-02 `hello@example.com`; M-03 `orders@example.com` | – | – | 2026-04-10 | active |

### P-02 acme-blog
Repo: `~/dev/acme-blog` · Domain: `blog.example.com` · Hosting: A-03 Render

| Account | Purpose | Resources | Access / scopes | Env variable | Since | Status |
|---|---|---|---|---|---|---|
| A-01 GitHub | Source code, publishing posts through the API | repo `octo-example/acme-blog` (public) | token K-01 | `GITHUB_TOKEN` | 2026-06-01 | active |
| A-03 Render | Hosting | static site `acme-blog` (free) | build and deploy from GitHub | – | 2026-06-01 | active |
| A-04 Resend | Contact form email | sender domain `mail.example.com` | sending only | `RESEND_API_KEY` | 2026-10-01 | active |
| A-06 Cloudflare | DNS | zone `example.com` | DNS edit | – | 2026-06-01 | active |
| A-08 Mailgun | Contact form email, replaced by A-04 Resend | domain `mg.example.com` | sending only | `MAILGUN_API_KEY` | 2026-06-01 | removed (2026-09-30) |
| A-09 ElevenLabs | Audio versions of blog posts | voice "Aria" (`vo_EXAMPLE1234`); model `eleven_multilingual_v2` | text to speech | `ELEVENLABS_API_KEY` | 2026-11-08 | active |
| A-10 Hetzner | Analytics and monitoring | server S-01 hetzner-1 | – | – | 2026-09-12 | active |

## Servers

### S-01 hetzner-1
Account: A-10 Hetzner · Plan: CX22 (2 vCPU, 4 GB RAM), Falkenstein · Address: `203.0.113.10` · OS: Ubuntu 24.04 · Panel: Coolify 4 at `coolify.example.com` · SSH: key "laptop", password login off

| App | URL | Runs | Project | Since | Status |
|---|---|---|---|---|---|
| Coolify | `coolify.example.com` | Coolify dashboard, deploys the apps below | – | 2026-08-01 | active |
| acme-shop API | `api.example.com` | Node.js backend (Docker, built from repo `acme-shop-api`) | P-01 acme-shop | 2026-08-03 | active |
| Postgres | internal (port 5432) | PostgreSQL 16 for the API, daily backup | P-01 acme-shop | 2026-08-03 | active |
| Uptime Kuma | `status.example.com` | Monitoring of shop, API and blog | P-01 acme-shop, P-02 acme-blog | 2026-08-05 | active |
| Plausible | `stats.example.com` | Website analytics | P-02 acme-blog | 2026-09-12 | active |

## Mail

| ID | Address | Type | Hosted at | Forwards to | Filters | Used in | Since | Status |
|---|---|---|---|---|---|---|---|---|
| M-01 | `dev@example.com` | mailbox | A-11 Fastmail | – | from `stripe.com` → folder "Billing"; from `sentry.io` → folder "Alerts"; to `orders@example.com` → folder "Orders" | – | 2026-03-01 | active |
| M-02 | `hello@example.com` | alias | A-11 Fastmail | M-01 dev@example.com | – | P-01 acme-shop | 2026-04-10 | active |
| M-03 | `orders@example.com` | alias | A-11 Fastmail | M-01 dev@example.com, `octo@example.net` | – | P-01 acme-shop | 2026-04-10 | active |
| M-04 | `noreply@mail.example.com` | sending only | A-04 Resend | – | – | P-02 acme-blog | 2026-10-01 | active |
| M-05 | `contact@mg.example.com` | alias | A-08 Mailgun | M-01 dev@example.com | – | P-02 acme-blog | 2026-06-01 | removed (2026-09-30) |

## Waiting on

| ID | Account | Waiting for | Since | Follow up | Blocks | Status |
|---|---|---|---|---|---|---|
| W-01 | A-05 Stripe | identity verification for payouts: approved | 2026-04-10 | 2026-04-17 | P-01 acme-shop: live payments | resolved (2026-04-12) |
| W-02 | A-09 ElevenLabs | approval of the professional voice clone "Acme narrator" (request #48213) | 2026-11-10 | 2026-11-24 | P-02 acme-blog: posts use the stock voice "Aria" until then | waiting |

## Backlog

| ID | Project | Topic | Added | Status |
|---|---|---|---|---|
| B-01 | P-01 acme-shop | admin page for orders | 2026-10-20 | done (2026-11-10) |
| B-02 | P-02 acme-blog | RSS feed | 2026-11-03 | open |
| B-03 | P-01 acme-shop | nightly backup of the Postgres database | 2026-11-12 | open |
| B-04 | P-01 acme-shop | invoice PDFs in the customer account | 2026-11-14 | open |

## Open items

- [ ] A-02 OpenAI: add terms link and confirm the monthly spend
- [ ] A-04 Resend: clarify cost and terms link
- [ ] A-05 Stripe: find out the monthly fees
- [ ] A-11 Fastmail: add terms link
- [ ] C-04 Sentry → GitHub: has access to all repositories with write permission, check whether it can be limited to `acme-shop`
