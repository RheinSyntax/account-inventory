#!/usr/bin/env python3
"""Find the external services, credentials and connections in existing repositories.

Usage: scan_repos.py [PATH ...] [--json] [--no-github] [--no-dns] [--depth N]

Each PATH is a repository or a folder that contains repositories (searched N levels deep, default 3).
Without a PATH, the current folder is scanned.

What it reports, per repository:
  - project name, git remote, domain
  - services, with the evidence (dependency, environment variable, config file, CI step)
  - environment variable names, never their values
  - hosting and deploy configuration (render.yaml, vercel.json, fly.toml, ...)
  - self-hosting: hostnames from Docker Compose (Traefik labels, Coolify SERVICE_FQDN_*, VIRTUAL_HOST),
    Caddyfile and nginx server_name, compose services, and hints at the panel (Coolify, Dokploy, CapRover)
  - secrets used in GitHub Actions, webhook routes, resource identifiers (price IDs, models, voices, buckets)
  - mail: addresses written in the code, mail routing config (Cloudflare Email Routing, Sieve filters,
    aliases of a self-hosted mail server), mail server images, and which provider receives mail for each
    domain (a read-only MX lookup with dig, skipped with --no-dns)
  - places that look like a hard-coded secret (file and line only, never the value)
  - with the GitHub CLI logged in: Actions secret names, deploy keys, webhook hosts, Pages domain,
    and installed GitHub Apps with the repositories they can reach (read-only API calls)

Values of .env files are never read into the output. Standard library only.
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from urllib.parse import urlparse

SKIP_DIRS = {
    ".git", "node_modules", "vendor", "dist", "build", ".next", ".nuxt", ".svelte-kit", ".output", "out",
    "coverage", "__pycache__", ".venv", "venv", "env", ".tox", ".mypy_cache", ".pytest_cache", "target",
    ".gradle", "Pods", ".turbo", ".vercel", ".netlify", ".cache", "tmp", ".idea", ".vscode",
}
CODE_EXT = {
    ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".vue", ".svelte", ".astro", ".py", ".rb", ".php", ".go",
    ".rs", ".java", ".kt", ".swift", ".cs", ".ex", ".exs", ".dart", ".sh", ".yml", ".yaml", ".toml", ".json",
}
MAX_FILE = 400_000
MAX_FILES = 6000

# Dependency name (exact, or prefix ending in "/" or "-") -> service.
PACKAGES = {
    "stripe": "Stripe", "@stripe/": "Stripe",
    "openai": "OpenAI", "@openai/": "OpenAI",
    "anthropic": "Anthropic", "@anthropic-ai/": "Anthropic",
    "elevenlabs": "ElevenLabs", "@elevenlabs/": "ElevenLabs", "elevenlabs-node": "ElevenLabs",
    "@supabase/": "Supabase", "supabase": "Supabase",
    "firebase": "Firebase", "firebase-admin": "Firebase", "@firebase/": "Firebase",
    "@sentry/": "Sentry", "sentry-sdk": "Sentry", "sentry/sentry-laravel": "Sentry",
    "resend": "Resend", "@sendgrid/": "SendGrid", "sendgrid": "SendGrid",
    "mailgun.js": "Mailgun", "mailgun": "Mailgun", "postmark": "Postmark", "nodemailer-postmark-transport": "Postmark",
    "twilio": "Twilio", "@vonage/": "Vonage",
    "@aws-sdk/": "AWS", "aws-sdk": "AWS", "boto3": "AWS", "aws/aws-sdk-php": "AWS",
    "@google-cloud/": "Google Cloud", "google-cloud-": "Google Cloud", "googleapis": "Google APIs",
    "@google/generative-ai": "Google Gemini", "@google/genai": "Google Gemini", "google-generativeai": "Google Gemini", "google-genai": "Google Gemini",
    "@azure/": "Microsoft Azure", "azure-": "Microsoft Azure",
    "@vercel/": "Vercel", "@netlify/": "Netlify",
    "@clerk/": "Clerk", "@auth0/": "Auth0", "auth0": "Auth0", "@kinde-oss/": "Kinde", "@workos-inc/": "WorkOS",
    "@planetscale/database": "PlanetScale", "@neondatabase/": "Neon", "@upstash/": "Upstash",
    "@prisma/client": "Database (Prisma)", "mongodb": "MongoDB", "mongoose": "MongoDB", "pymongo": "MongoDB",
    "@libsql/client": "Turso", "@turso/": "Turso", "convex": "Convex", "@electric-sql/": "ElectricSQL",
    "posthog-js": "PostHog", "posthog-node": "PostHog", "posthog": "PostHog",
    "mixpanel": "Mixpanel", "mixpanel-browser": "Mixpanel", "@amplitude/": "Amplitude", "@segment/": "Segment",
    "@vercel/analytics": "Vercel", "plausible-tracker": "Plausible",
    "algoliasearch": "Algolia", "meilisearch": "Meilisearch", "typesense": "Typesense",
    "@pinecone-database/": "Pinecone", "pinecone-client": "Pinecone", "pinecone": "Pinecone", "weaviate-client": "Weaviate",
    "replicate": "Replicate", "groq-sdk": "Groq", "groq": "Groq", "mistralai": "Mistral", "@mistralai/": "Mistral",
    "cohere-ai": "Cohere", "cohere": "Cohere", "@huggingface/": "Hugging Face", "huggingface_hub": "Hugging Face",
    "@fal-ai/": "fal.ai", "together-ai": "Together AI", "@deepgram/": "Deepgram", "deepgram-sdk": "Deepgram",
    "assemblyai": "AssemblyAI", "livekit-server-sdk": "LiveKit", "@livekit/": "LiveKit",
    "mapbox-gl": "Mapbox", "@mapbox/": "Mapbox", "@googlemaps/": "Google Maps", "@vis.gl/react-google-maps": "Google Maps",
    "cloudinary": "Cloudinary", "uploadthing": "UploadThing", "@uploadthing/": "UploadThing",
    "@paddle/": "Paddle", "@lemonsqueezy/": "Lemon Squeezy", "@paypal/": "PayPal", "paypalrestsdk": "PayPal", "@mollie/": "Mollie", "mollie-api-python": "Mollie",
    "@slack/": "Slack", "slack_sdk": "Slack", "slack-bolt": "Slack", "discord.js": "Discord", "discord.py": "Discord",
    "telegraf": "Telegram", "node-telegram-bot-api": "Telegram", "python-telegram-bot": "Telegram", "grammy": "Telegram",
    "@octokit/": "GitHub API", "octokit": "GitHub API", "pygithub": "GitHub API",
    "@notionhq/client": "Notion", "notion-client": "Notion", "airtable": "Airtable", "contentful": "Contentful",
    "@sanity/client": "Sanity", "next-sanity": "Sanity", "@storyblok/": "Storyblok", "@prismicio/": "Prismic",
    "pusher": "Pusher", "pusher-js": "Pusher", "ably": "Ably", "@linear/sdk": "Linear", "@hubspot/": "HubSpot",
    "@mailchimp/": "Mailchimp", "@datadog/": "Datadog", "dd-trace": "Datadog", "@logtail/": "Better Stack",
    "@axiomhq/": "Axiom", "@highlight-run/": "Highlight", "logrocket": "LogRocket",
    "wrangler": "Cloudflare", "@cloudflare/": "Cloudflare", "cloudflare": "Cloudflare",
    "@trigger.dev/": "Trigger.dev", "inngest": "Inngest", "@vercel/blob": "Vercel", "@vercel/kv": "Vercel",
    "expo": "Expo", "@expo/": "Expo", "@revenuecat/": "RevenueCat", "react-native-purchases": "RevenueCat",
    "@onesignal/": "OneSignal", "onesignal-node": "OneSignal", "@novu/": "Novu", "@knocklabs/": "Knock",
    "@getbrevo/": "Brevo", "sib-api-v3-sdk": "Brevo", "@react-email/": None,
}

# Environment variable prefix -> service (after removing NEXT_PUBLIC_, VITE_, ...).
ENV_PREFIXES = [
    ("STRIPE", "Stripe"), ("OPENAI", "OpenAI"), ("ANTHROPIC", "Anthropic"), ("CLAUDE", "Anthropic"),
    ("ELEVENLABS", "ElevenLabs"), ("ELEVEN_LABS", "ElevenLabs"), ("SUPABASE", "Supabase"), ("FIREBASE", "Firebase"),
    ("SENTRY", "Sentry"), ("RESEND", "Resend"), ("SENDGRID", "SendGrid"), ("MAILGUN", "Mailgun"),
    ("POSTMARK", "Postmark"), ("TWILIO", "Twilio"), ("VONAGE", "Vonage"), ("AWS", "AWS"), ("S3_", "AWS (S3)"),
    ("GOOGLE", "Google"), ("GCP", "Google Cloud"), ("GCLOUD", "Google Cloud"), ("GEMINI", "Google Gemini"),
    ("AZURE", "Microsoft Azure"), ("VERCEL", "Vercel"), ("NETLIFY", "Netlify"), ("RENDER", "Render"),
    ("FLY", "Fly.io"), ("RAILWAY", "Railway"), ("HEROKU", "Heroku"), ("CLERK", "Clerk"), ("AUTH0", "Auth0"),
    ("GITHUB", "GitHub"), ("GH_", "GitHub"), ("CLOUDFLARE", "Cloudflare"), ("CF_", "Cloudflare"), ("R2_", "Cloudflare (R2)"),
    ("POSTHOG", "PostHog"), ("MIXPANEL", "Mixpanel"), ("AMPLITUDE", "Amplitude"), ("SEGMENT", "Segment"),
    ("ALGOLIA", "Algolia"), ("MEILI", "Meilisearch"), ("PINECONE", "Pinecone"), ("REPLICATE", "Replicate"),
    ("GROQ", "Groq"), ("MISTRAL", "Mistral"), ("COHERE", "Cohere"), ("HF_", "Hugging Face"), ("HUGGINGFACE", "Hugging Face"),
    ("FAL_", "fal.ai"), ("TOGETHER", "Together AI"), ("DEEPGRAM", "Deepgram"), ("ASSEMBLYAI", "AssemblyAI"),
    ("LIVEKIT", "LiveKit"), ("MAPBOX", "Mapbox"), ("CLOUDINARY", "Cloudinary"), ("UPLOADTHING", "UploadThing"),
    ("PADDLE", "Paddle"), ("LEMONSQUEEZY", "Lemon Squeezy"), ("LEMON_SQUEEZY", "Lemon Squeezy"), ("PAYPAL", "PayPal"),
    ("MOLLIE", "Mollie"), ("SLACK", "Slack"), ("DISCORD", "Discord"), ("TELEGRAM", "Telegram"), ("NOTION", "Notion"),
    ("AIRTABLE", "Airtable"), ("CONTENTFUL", "Contentful"), ("SANITY", "Sanity"), ("STORYBLOK", "Storyblok"),
    ("PUSHER", "Pusher"), ("ABLY", "Ably"), ("LINEAR", "Linear"), ("HUBSPOT", "HubSpot"), ("MAILCHIMP", "Mailchimp"),
    ("DATADOG", "Datadog"), ("DD_", "Datadog"), ("LOGTAIL", "Better Stack"), ("BETTERSTACK", "Better Stack"),
    ("AXIOM", "Axiom"), ("UPSTASH", "Upstash"), ("NEON", "Neon"), ("PLANETSCALE", "PlanetScale"), ("TURSO", "Turso"),
    ("MONGODB", "MongoDB"), ("MONGO_", "MongoDB"), ("REDIS", "Redis"), ("KV_", "Key-value store"),
    ("DATABASE_URL", "Database"), ("POSTGRES", "Database (Postgres)"), ("MYSQL", "Database (MySQL)"),
    ("TRIGGER", "Trigger.dev"), ("INNGEST", "Inngest"), ("EXPO", "Expo"), ("REVENUECAT", "RevenueCat"),
    ("ONESIGNAL", "OneSignal"), ("NOVU", "Novu"), ("KNOCK", "Knock"), ("BREVO", "Brevo"), ("SMTP", "Email (SMTP)"),
    ("NEXTAUTH", "Auth.js"), ("AUTH_", "Auth.js"), ("APPLE", "Apple"), ("FACEBOOK", "Meta"), ("META_", "Meta"),
    ("TWITTER", "X (Twitter)"), ("X_API", "X (Twitter)"), ("YOUTUBE", "Google (YouTube)"), ("SPOTIFY", "Spotify"),
    ("SHOPIFY", "Shopify"), ("WOOCOMMERCE", "WooCommerce"), ("DOCKER", "Docker Hub"), ("NPM_TOKEN", "npm"),
    ("CODECOV", "Codecov"), ("SONAR", "SonarCloud"), ("SNYK", "Snyk"),
]
ENV_STRIP = re.compile(r"^(NEXT_PUBLIC_|VITE_|PUBLIC_|REACT_APP_|EXPO_PUBLIC_|NUXT_PUBLIC_|NUXT_|GATSBY_)")
CREDENTIAL_WORDS = re.compile(r"(KEY|SECRET|TOKEN|PASSWORD|PASS|DSN|PRIVATE|CREDENTIAL|AUTH|_URL|URI|WEBHOOK)")

ENV_REFS = [
    re.compile(r"process\.env\.([A-Z][A-Z0-9_]+)"),
    re.compile(r"process\.env\[\s*['\"]([A-Z][A-Z0-9_]+)['\"]\s*\]"),
    re.compile(r"import\.meta\.env\.([A-Z][A-Z0-9_]+)"),
    re.compile(r"os\.environ(?:\.get)?\(\s*['\"]([A-Z][A-Z0-9_]+)['\"]"),
    re.compile(r"os\.environ\[\s*['\"]([A-Z][A-Z0-9_]+)['\"]\s*\]"),
    re.compile(r"os\.getenv\(\s*['\"]([A-Z][A-Z0-9_]+)['\"]"),
    re.compile(r"Deno\.env\.get\(\s*['\"]([A-Z][A-Z0-9_]+)['\"]"),
    re.compile(r"\benv\(\s*['\"]([A-Z][A-Z0-9_]+)['\"]"),
    re.compile(r"ENV\[\s*['\"]([A-Z][A-Z0-9_]+)['\"]\s*\]"),
    re.compile(r"\$env:([A-Z][A-Z0-9_]+)"),
    re.compile(r"getenv\(\s*['\"]([A-Z][A-Z0-9_]+)['\"]"),
    re.compile(r"\$\{\{\s*(?:secrets|vars)\.([A-Za-z_][A-Za-z0-9_]*)\s*\}\}"),
]
WORKFLOW_SECRET = re.compile(r"\$\{\{\s*secrets\.([A-Za-z_][A-Za-z0-9_]*)\s*\}\}")
WORKFLOW_ACTIONS = {
    "aws-actions/": "AWS", "google-github-actions/": "Google Cloud", "azure/": "Microsoft Azure",
    "cloudflare/wrangler-action": "Cloudflare", "cloudflare/pages-action": "Cloudflare",
    "amondnet/vercel-action": "Vercel", "netlify/actions": "Netlify", "nwtgck/actions-netlify": "Netlify",
    "superfly/flyctl-actions": "Fly.io", "akhileshns/heroku-deploy": "Heroku", "johnbeynon/render-deploy-action": "Render",
    "appleboy/ssh-action": "SSH server", "appleboy/scp-action": "SSH server", "easingthemes/ssh-deploy": "SSH server",
    "docker/login-action": "Container registry", "codecov/codecov-action": "Codecov", "getsentry/action-release": "Sentry",
    "supabase/setup-cli": "Supabase", "expo/expo-github-action": "Expo", "peaceiris/actions-gh-pages": "GitHub Pages",
    "actions/deploy-pages": "GitHub Pages", "JamesIves/github-pages-deploy-action": "GitHub Pages",
    "SamKirkland/FTP-Deploy-Action": "FTP server", "railwayapp/": "Railway", "snyk/actions": "Snyk",
}
CONFIG_FILES = {
    "render.yaml": "Render", "render.yml": "Render", "vercel.json": "Vercel", "netlify.toml": "Netlify",
    "fly.toml": "Fly.io", "wrangler.toml": "Cloudflare", "wrangler.json": "Cloudflare", "wrangler.jsonc": "Cloudflare",
    "railway.json": "Railway", "railway.toml": "Railway", "Procfile": "Heroku (or similar)", "app.json": "Heroku (or similar)",
    "firebase.json": "Firebase", ".firebaserc": "Firebase", "supabase/config.toml": "Supabase", "amplify.yml": "AWS Amplify",
    "serverless.yml": "AWS (Serverless)", "app.yaml": "Google App Engine", "cloudbuild.yaml": "Google Cloud Build",
    "vercel.ts": "Vercel", "sst.config.ts": "AWS (SST)", "eas.json": "Expo", "CNAME": "GitHub Pages (custom domain)",
    "docker-compose.yml": None, "docker-compose.yaml": None, "compose.yml": None, "compose.yaml": None,
    "Dockerfile": None, ".github/dependabot.yml": "GitHub (Dependabot)",
    "captain-definition": "CapRover", "nixpacks.toml": None, "Caddyfile": None,
}

# Self-hosting: where the hostnames of apps on a server are usually written down.
HOSTNAME = r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]*[a-z0-9])?)*\.[a-z]{2,}"
HOST_PATTERNS = [
    ("Traefik label", re.compile(r"Host(?:SNI)?\(\s*[`'\"](" + HOSTNAME + r")[`'\"]", re.I)),
    ("VIRTUAL_HOST", re.compile(r"VIRTUAL_HOST\s*[=:]\s*['\"]?(" + HOSTNAME + r")", re.I)),
    ("caddy label", re.compile(r"^\s*-?\s*['\"]?caddy['\"]?\s*[:=]\s*['\"]?(?:https?://)?(" + HOSTNAME + r")", re.I | re.M)),
    ("Coolify FQDN", re.compile(r"SERVICE_FQDN_[A-Z0-9_]+\s*[=:]\s*['\"]?(?:https?://)?(" + HOSTNAME + r")", re.I)),
]
CADDY_SITE = re.compile(r"^(?:https?://)?(" + HOSTNAME + r")(?::\d+)?\s*(?:,|\{)", re.I | re.M)
NGINX_SERVER_NAME = re.compile(r"^\s*server_name\s+([^;]+);", re.M)
PANEL_HINTS = [
    ("Coolify", re.compile(r"SERVICE_FQDN_|SERVICE_URL_|coolify", re.I)),
    ("Dokploy", re.compile(r"dokploy", re.I)),
    ("CapRover", re.compile(r"captain-definition|caprover", re.I)),
    ("Portainer", re.compile(r"portainer", re.I)),
]
IGNORED_HOSTS = re.compile(r"(^|\.)(example\.(com|org|net)|localhost|local|test|invalid|internal)$", re.I)
# Hard-coded credentials. Only the kind and the location are reported.
SECRET_PATTERNS = [
    ("Stripe secret key", re.compile(r"\b(?:sk|rk)_live_[A-Za-z0-9]{10,}")),
    ("Stripe test key", re.compile(r"\b(?:sk|rk)_test_[A-Za-z0-9]{10,}")),
    ("Stripe webhook secret", re.compile(r"\bwhsec_[A-Za-z0-9]{10,}")),
    ("Anthropic API key", re.compile(r"\bsk-ant-[A-Za-z0-9_-]{20,}")),
    ("OpenAI API key", re.compile(r"\bsk-(?:proj-|svcacct-)?[A-Za-z0-9_-]{32,}")),
    ("GitHub token", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{30,}|\bgithub_pat_[A-Za-z0-9_]{40,}")),
    ("Slack token", re.compile(r"\bxox[abpors]-[A-Za-z0-9-]{10,}")),
    ("AWS access key", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("Google API key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("Private key", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA |PGP )?PRIVATE KEY")),
    ("Connection string with password", re.compile(r"\b(?:postgres(?:ql)?|mysql|mongodb(?:\+srv)?|redis|amqp)://[^\s:/@'\"]+:[^\s@'\"]{3,}@")),
    ("SendGrid API key", re.compile(r"\bSG\.[A-Za-z0-9_-]{16,}\.[A-Za-z0-9_-]{16,}")),
    ("Resend API key", re.compile(r"\bre_[A-Za-z0-9]{8,}_[A-Za-z0-9]{16,}")),
]
PLACEHOLDER = re.compile(r"(x{6,}|\.\.\.|<[^>]+>|your[_-]|example|dummy|placeholder|changeme|test123)", re.I)
# Identifiers that name a resource without granting access.
RESOURCE_PATTERNS = [
    ("Stripe price", re.compile(r"['\"`](price_[A-Za-z0-9]{8,})['\"`]")),
    ("Stripe product", re.compile(r"['\"`](prod_[A-Za-z0-9]{8,})['\"`]")),
    ("AI model", re.compile(
        r"['\"`]((?:gpt-[0-9][\w.-]*|o[1-9](?:-mini|-pro)?|claude-[\w.-]+|gemini-[\w.-]+|eleven_[a-z0-9_]+|"
        r"text-embedding-[\w-]+|whisper-1|dall-e-[23]|tts-1(?:-hd)?|mistral-[\w.-]+|llama-?[\w.-]+|"
        r"sonar(?:-[\w-]+)?|grok-[\w.-]+))['\"`]")),
    ("Voice", re.compile(r"(?:voice_?id|voiceId|VOICE_ID)\s*[:=]\s*['\"`]([A-Za-z0-9]{12,32})['\"`]")),
    ("Voice", re.compile(r"(?:voice|voiceName)\s*[:=]\s*['\"`]([A-Za-z][\w -]{1,30})['\"`]")),
    ("Bucket", re.compile(r"(?:Bucket|bucket(?:Name)?|BUCKET)\s*[:=]\s*['\"`]([a-z0-9][a-z0-9.-]{2,62})['\"`]")),
    ("Region", re.compile(r"\bregion\s*[:=]\s*['\"`]([a-z]{2}-[a-z]+-\d|[a-z]{3,4}\d?|[a-z]{2}-[a-z]+)['\"`]")),
    ("Supabase project", re.compile(r"https://([a-z0-9]{20})\.supabase\.co")),
    ("Firebase project", re.compile(r"projectId\s*:\s*['\"`]([a-z0-9-]{4,})['\"`]")),
]
# Mail: addresses in quotes or angle brackets, never from .env files.
MAIL_ADDRESS = re.compile(r"['\"`<(]([A-Za-z0-9._%+-]+@" + HOSTNAME + r")['\"`>)]", re.I)
NOT_MAIL = re.compile(r"(^git@|noreply\.github\.com|users\.noreply|sentry\.io|\.(png|jpe?g|gif|svg|webp|css|js|ts|tsx|jsx|json|md)$)", re.I)
MAIL_SERVER_IMAGES = re.compile(r"(docker-mailserver|mailserver/|mailcow|mailu/|stalwart|poste\.io|maddy|mox|modoboa|iredmail)", re.I)
MAIL_ROUTING = re.compile(r"\b(cloudflare_email_routing_\w+|send_email|improvmx|forwardemail|email_routing)\b", re.I)
# MX host -> the provider that receives the mail.
MX_PROVIDERS = [
    ("google.com", "Google Workspace (or Gmail)"), ("googlemail.com", "Google Workspace (or Gmail)"),
    ("outlook.com", "Microsoft 365"), ("messagingengine.com", "Fastmail"), ("mx.cloudflare.net", "Cloudflare Email Routing"),
    ("improvmx.com", "ImprovMX"), ("forwardemail.net", "Forward Email"), ("migadu.com", "Migadu"), ("zoho.", "Zoho Mail"),
    ("protonmail.ch", "Proton Mail"), ("mailbox.org", "mailbox.org"), ("posteo.de", "Posteo"), ("ionos.", "IONOS"),
    ("kundenserver.de", "IONOS"), ("secureserver.net", "GoDaddy"), ("rzone.de", "Strato"), ("your-server.de", "Hetzner"),
    ("netcup.net", "netcup"), ("icloud.com", "iCloud Mail"), ("amazonaws.com", "Amazon SES / WorkMail"),
    ("mailgun.org", "Mailgun"), ("sendgrid.net", "SendGrid"), ("hostinger.", "Hostinger"), ("ovh.net", "OVHcloud"),
]
WEBHOOK_PATH = re.compile(r"['\"`](/[\w/\-.:\[\]]*webhooks?[\w/\-.:\[\]]*)['\"`]", re.I)


def run(cmd, cwd=None, timeout=15):
    try:
        result = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
        return result.stdout if result.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired):
        return None


def find_repos(path, depth):
    path = os.path.abspath(os.path.expanduser(path))
    if os.path.isdir(os.path.join(path, ".git")) or os.path.isfile(os.path.join(path, ".git")):
        return [path]
    repos = []
    if depth <= 0 or not os.path.isdir(path):
        return repos
    try:
        entries = sorted(os.listdir(path))
    except OSError:
        return repos
    for name in entries:
        sub = os.path.join(path, name)
        if name in SKIP_DIRS or name.startswith(".") or not os.path.isdir(sub) or os.path.islink(sub):
            continue
        repos.extend(find_repos(sub, depth - 1))
    return repos


def clean_remote(url):
    """Removes credentials from a git remote URL and returns (display_url, 'owner/repo' on GitHub or '')."""
    if not url:
        return "", ""
    url = url.strip()
    m = re.match(r"git@([^:]+):(.+?)(?:\.git)?$", url)
    if m:
        host, repo_path = m.group(1), m.group(2)
    else:
        parsed = urlparse(url)
        host = parsed.hostname or ""
        repo_path = parsed.path.strip("/").removesuffix(".git")
    display = f"{host}/{repo_path}" if host else ""
    slug = repo_path if host == "github.com" and repo_path.count("/") == 1 else ""
    return display, slug


def service_for_package(name):
    lowered = name.lower()
    if lowered in PACKAGES:
        return PACKAGES[lowered]
    for key, service in PACKAGES.items():
        if key.endswith(("/", "-")) and lowered.startswith(key):
            return service
    return None


def service_for_env(name):
    bare = ENV_STRIP.sub("", name)
    for prefix, service in ENV_PREFIXES:
        if bare == prefix or bare.startswith(prefix if prefix.endswith("_") else prefix + "_"):
            return service
    return None


def read_text(path):
    try:
        if os.path.getsize(path) > MAX_FILE:
            return ""
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return ""


def env_names_from_file(path):
    """Variable names in an .env file. The values are skipped on purpose."""
    names = []
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            for line in f:
                m = re.match(r"\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=", line)
                if m:
                    names.append(m.group(1))
    except OSError:
        pass
    return names


def dependencies(repo):
    deps = []
    pkg = os.path.join(repo, "package.json")
    if os.path.exists(pkg):
        try:
            data = json.loads(read_text(pkg) or "{}")
            for field in ("dependencies", "devDependencies", "optionalDependencies"):
                deps.extend((data.get(field) or {}).keys())
        except ValueError:
            pass
    for name in ("requirements.txt", "requirements-dev.txt", "requirements/base.txt", "requirements/prod.txt"):
        for line in read_text(os.path.join(repo, name)).splitlines():
            m = re.match(r"\s*([A-Za-z0-9_.\-]+)", line)
            if m and not line.strip().startswith(("#", "-")):
                deps.append(m.group(1))
    pyproject = read_text(os.path.join(repo, "pyproject.toml"))
    for m in re.finditer(r"^\s*['\"]([A-Za-z0-9_.\-]+)\s*(?:[<>=!~\[;].*)?['\"],?\s*$", pyproject, re.M):
        deps.append(m.group(1))
    for m in re.finditer(r"^\s*([A-Za-z0-9_.\-]+)\s*=\s*['\"{]", pyproject, re.M):
        deps.append(m.group(1))
    composer = os.path.join(repo, "composer.json")
    if os.path.exists(composer):
        try:
            data = json.loads(read_text(composer) or "{}")
            deps.extend((data.get("require") or {}).keys())
        except ValueError:
            pass
    for m in re.finditer(r"^\s*gem\s+['\"]([^'\"]+)['\"]", read_text(os.path.join(repo, "Gemfile")), re.M):
        deps.append(m.group(1))
    for m in re.finditer(r"^\s*(?:require\s+)?([\w.\-]+/[\w.\-/]+)\s+v[\d.]+", read_text(os.path.join(repo, "go.mod")), re.M):
        deps.append(m.group(1))
    return sorted(set(deps))


def project_name(repo):
    try:
        data = json.loads(read_text(os.path.join(repo, "package.json")) or "{}")
        if data.get("name"):
            return data["name"], data.get("homepage") or ""
    except ValueError:
        pass
    m = re.search(r"^\[project\][^\[]*?^name\s*=\s*['\"]([^'\"]+)['\"]", read_text(os.path.join(repo, "pyproject.toml")), re.M | re.S)
    if m:
        return m.group(1), ""
    try:
        data = json.loads(read_text(os.path.join(repo, "composer.json")) or "{}")
        if data.get("name"):
            return data["name"], ""
    except ValueError:
        pass
    return os.path.basename(repo), ""


def base_domain(host):
    parts = host.lower().rstrip(".").split(".")
    if len(parts) > 2 and parts[-2] in ("co", "com", "org", "net", "ac", "gov"):
        return ".".join(parts[-3:])
    return ".".join(parts[-2:])


def mx_lookup(domain):
    """The MX hosts of a domain and the provider they belong to, via dig (read-only DNS)."""
    out = run(["dig", "+short", "+time=3", "+tries=1", "MX", domain], timeout=8)
    if out is None:
        return None
    hosts = sorted({m.group(1).rstrip(".").lower() for m in re.finditer(r"^\d+\s+(\S+)\s*$", out, re.M)})
    provider = next((name for key, name in MX_PROVIDERS if any(key in h for h in hosts)), "")
    return {"domain": domain, "mx": hosts, "provider": provider or ("unknown" if hosts else "no MX record")}


def walk_files(repo):
    count = 0
    for root, dirs, files in os.walk(repo):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not os.path.islink(os.path.join(root, d))]
        for name in files:
            count += 1
            if count > MAX_FILES:
                return
            yield os.path.join(root, name)


def config_details(name, text):
    """A few useful facts from deploy config files: service names, plans, regions."""
    facts = []
    if name.startswith("render.y"):
        for m in re.finditer(r"^\s*-?\s*(type|name|plan|region|domains?|runtime):\s*(.+)$", text, re.M):
            facts.append(f"{m.group(1)}: {m.group(2).strip()}")
    elif name == "fly.toml":
        for m in re.finditer(r"^\s*(app|primary_region)\s*=\s*['\"]?([^'\"\n]+)", text, re.M):
            facts.append(f"{m.group(1)}: {m.group(2).strip()}")
    elif name.startswith("wrangler"):
        for m in re.finditer(r"^\s*(name|route|pattern|zone_name|bucket_name|database_name|binding)\s*=\s*['\"]([^'\"]+)['\"]", text, re.M):
            facts.append(f"{m.group(1)}: {m.group(2)}")
        for m in re.finditer(r"['\"](name|pattern|zone_name|bucket_name|database_name)['\"]\s*:\s*['\"]([^'\"]+)['\"]", text):
            facts.append(f"{m.group(1)}: {m.group(2)}")
    elif name == "CNAME":
        domain = text.strip().splitlines()[0] if text.strip() else ""
        if domain:
            facts.append(f"domain: {domain}")
    elif name in ("netlify.toml", "vercel.json"):
        for m in re.finditer(r"(?:\"|^\s*)(framework|region|regions|functions|crons|plan)\b", text, re.M):
            facts.append(m.group(1))
    elif "compose" in name:
        for m in re.finditer(r"^\s*image:\s*['\"]?([^\s'\"]+)", text, re.M):
            facts.append(f"image: {m.group(1)}")
    elif name == ".firebaserc":
        for m in re.finditer(r"\"default\"\s*:\s*\"([^\"]+)\"", text):
            facts.append(f"project: {m.group(1)}")
    return sorted(set(facts))[:20]


def compose_services(text):
    """Top-level service names in a Docker Compose file, with their image if one is given."""
    services, inside, current = [], False, None
    for line in text.splitlines():
        if re.match(r"^services:\s*$", line):
            inside = True
            continue
        if inside and re.match(r"^\S", line):
            inside = False
        if not inside:
            continue
        m = re.match(r"^  ([\w.-]+):\s*$", line)
        if m:
            current = {"name": m.group(1), "image": ""}
            services.append(current)
            continue
        m = re.match(r"^\s{4}image:\s*['\"]?([^\s'\"]+)", line)
        if m and current:
            current["image"] = m.group(1)
    return services


def self_hosting(rel, base, text, found):
    """Collects hostnames, compose services and panel hints from one file into found."""
    hosts = found.setdefault("hosts", {})

    def add_host(host, how):
        host = host.lower().rstrip(".")
        if not IGNORED_HOSTS.search(host) and len(hosts) < 40:
            hosts.setdefault(host, f"{how} in {rel}")

    is_compose = "compose" in base and base.endswith((".yml", ".yaml"))
    if is_compose:
        for how, pattern in HOST_PATTERNS:
            for m in pattern.finditer(text):
                add_host(m.group(1), how)
        for svc in compose_services(text):
            found.setdefault("services", []).append(dict(svc, file=rel))
    elif base == "Caddyfile" or base.endswith(".caddy"):
        for m in CADDY_SITE.finditer(text):
            add_host(m.group(1), "Caddyfile")
    elif base.endswith(".conf") and "server_name" in text:
        for m in NGINX_SERVER_NAME.finditer(text):
            for host in m.group(1).split():
                if re.fullmatch(HOSTNAME, host, re.I):
                    add_host(host, "nginx server_name")
    elif base.startswith(".env") or base.endswith((".yml", ".yaml", ".toml", ".json")):
        for how, pattern in HOST_PATTERNS[3:]:
            for m in pattern.finditer(text):
                add_host(m.group(1), how)
    if is_compose or base in ("captain-definition", "nixpacks.toml") or base.endswith(".conf"):
        for panel, pattern in PANEL_HINTS:
            if pattern.search(text) or pattern.search(base):
                found.setdefault("panels", {}).setdefault(panel, rel)


def github_repo_info(slug):
    """Read-only GitHub facts for owner/repo via the gh CLI. Missing permissions are skipped silently."""
    info = {}
    out = run(["gh", "secret", "list", "--repo", slug, "--json", "name"])
    if out:
        try:
            info["actions_secrets"] = sorted(item["name"] for item in json.loads(out))
        except (ValueError, KeyError, TypeError):
            pass
    out = run(["gh", "api", f"repos/{slug}/keys"])
    if out:
        try:
            info["deploy_keys"] = [
                {"title": k.get("title"), "read_only": k.get("read_only"), "created": (k.get("created_at") or "")[:10]}
                for k in json.loads(out)
            ]
        except (ValueError, TypeError):
            pass
    out = run(["gh", "api", f"repos/{slug}/hooks"])
    if out:
        try:
            hooks = []
            for hook in json.loads(out):
                url = (hook.get("config") or {}).get("url") or ""
                hooks.append({"host": urlparse(url).hostname or "", "events": hook.get("events"), "active": hook.get("active")})
            info["webhooks"] = hooks
        except (ValueError, TypeError):
            pass
    out = run(["gh", "api", f"repos/{slug}/pages"])
    if out:
        try:
            pages = json.loads(out)
            info["pages"] = {"domain": pages.get("cname") or "", "url": pages.get("html_url") or ""}
        except (ValueError, TypeError):
            pass
    out = run(["gh", "api", f"repos/{slug}", "--jq", "{private: .private, archived: .archived, visibility: .visibility}"])
    if out:
        try:
            info["visibility"] = json.loads(out)
        except ValueError:
            pass
    return info


def github_account_info():
    """Installed GitHub Apps the logged-in user can see, with their repository access."""
    if not shutil.which("gh") or run(["gh", "auth", "status"], timeout=10) is None:
        return None
    account = {}
    out = run(["gh", "api", "user", "--jq", "{login: .login, plan: .plan.name}"])
    if out:
        try:
            account["user"] = json.loads(out)
        except ValueError:
            pass
    out = run(["gh", "api", "user/installations", "--paginate", "--jq", ".installations[]"
               " | {id, app: .app_slug, account: .account.login, repos: .repository_selection, since: .created_at[:10],"
               " permissions: .permissions, settings: .html_url}"])
    apps = []
    for line in (out or "").splitlines():
        try:
            app = json.loads(line)
        except ValueError:
            continue
        if app.get("repos") == "selected":
            listed = run(["gh", "api", f"user/installations/{app['id']}/repositories", "--paginate",
                          "--jq", ".repositories[].full_name"])
            app["repo_list"] = sorted((listed or "").split())
        apps.append(app)
    account["installed_apps"] = apps
    return account


def scan_repo(repo, use_github, use_dns=False):
    name, homepage = project_name(repo)
    remote_url = run(["git", "-C", repo, "remote", "get-url", "origin"], timeout=5)
    remote, slug = clean_remote(remote_url)
    services = {}

    def add(service, evidence):
        if service:
            services.setdefault(service, set()).add(evidence)

    deps = dependencies(repo)
    for dep in deps:
        add(service_for_package(dep), f"dependency {dep}")

    env = {}  # name -> set of places
    configs, workflows, resources, webhooks, secrets_found = {}, [], {}, set(), []
    hosting = {}
    mail = {"addresses": {}, "routing": [], "rule_files": [], "aliases": [], "servers": []}

    for path in walk_files(repo):
        rel = os.path.relpath(path, repo)
        base = os.path.basename(path)
        if base.startswith(".env"):
            for var in env_names_from_file(path):
                env.setdefault(var, set()).add(rel)
            # Only the example files are read for hostnames; real .env values stay unread.
            if re.search(r"example|sample|template|dist", base, re.I):
                self_hosting(rel, base, read_text(path), hosting)
            continue
        if ("compose" in base and base.endswith((".yml", ".yaml"))) or base in ("Caddyfile", "captain-definition", "nixpacks.toml") \
                or base.endswith((".caddy", ".conf")):
            self_hosting(rel, base, read_text(path), hosting)
        if rel in CONFIG_FILES or base in CONFIG_FILES:
            key = rel if rel in CONFIG_FILES else base
            configs[rel] = config_details(base, read_text(path))
            add(CONFIG_FILES[key], f"config {rel}")
        if "webhook" in rel.lower() and os.path.splitext(base)[1] in CODE_EXT:
            webhooks.add(rel)
        if base.endswith(".sieve") or base == ".forward":
            rules = len(re.findall(r"^\s*(?:if|elsif)\b", read_text(path), re.M))
            mail["rule_files"].append(f"{rel}" + (f" ({rules} rules)" if rules else ""))
        if base.endswith((".tf", ".toml", ".json", ".jsonc", ".yml", ".yaml")) and len(mail["routing"]) < 20:
            for m in set(MAIL_ROUTING.findall(read_text(path))):
                mail["routing"].append(f"{m} in {rel}")
        if base == "postfix-virtual.cf":
            # docker-mailserver aliases: "alias@example.com target@example.com"
            for line in read_text(path).splitlines():
                parts = line.split()
                if len(parts) >= 2 and "@" in parts[0] and not line.lstrip().startswith("#"):
                    mail["aliases"].append(f"{parts[0]} → {', '.join(parts[1:])}")
        ext = os.path.splitext(base)[1]
        if ext not in CODE_EXT and base not in ("Dockerfile", "Procfile", "CNAME"):
            continue
        text = read_text(path)
        if not text:
            continue
        is_workflow = rel.startswith(os.path.join(".github", "workflows"))
        for pattern in ENV_REFS:
            for m in pattern.finditer(text):
                env.setdefault(m.group(1), set()).add(rel)
        if is_workflow:
            uses = sorted(set(re.findall(r"uses:\s*['\"]?([\w.\-]+/[\w.\-/]+)", text)))
            used_secrets = sorted(set(WORKFLOW_SECRET.findall(text)))
            workflows.append({"file": rel, "actions": uses, "secrets": used_secrets})
            for action in uses:
                for prefix, service in WORKFLOW_ACTIONS.items():
                    if action.startswith(prefix):
                        add(service, f"workflow {rel} uses {action}")
            if re.search(r"\bssh\b|scp |rsync ", text):
                add("SSH server", f"workflow {rel} deploys over SSH")
        for m in WEBHOOK_PATH.finditer(text):
            webhooks.add(m.group(1))
        if not is_workflow and base not in ("package.json", "composer.json", "package-lock.json"):
            for m in MAIL_ADDRESS.finditer(text):
                address = m.group(1).lower()
                domain = address.split("@", 1)[1]
                if not IGNORED_HOSTS.search(domain) and not NOT_MAIL.search(address) and len(mail["addresses"]) < 25:
                    mail["addresses"].setdefault(address, rel)
        for label, pattern in RESOURCE_PATTERNS:
            for m in pattern.finditer(text):
                value = m.group(1)
                if len(resources.setdefault(label, {})) < 25:
                    resources[label].setdefault(value, rel)
        for number, line in enumerate(text.splitlines(), 1):
            if len(line) > 2000:
                continue
            for label, pattern in SECRET_PATTERNS:
                m = pattern.search(line)
                if m and not PLACEHOLDER.search(m.group(0)):
                    secrets_found.append({"kind": label, "where": f"{rel}:{number}"})
                    break

    env_list = []
    for var in sorted(env):
        service = service_for_env(var)
        add(service, f"env {var}")
        env_list.append({
            "name": var,
            "service": service or "",
            "credential": bool(CREDENTIAL_WORDS.search(var)),
            "seen_in": sorted(env[var])[:5],
        })

    for svc in hosting.get("services", []):
        if MAIL_SERVER_IMAGES.search(svc.get("image") or svc["name"]):
            mail["servers"].append(f"compose service {svc['name']}" + (f", image {svc['image']}" if svc.get("image") else "") + f" ({svc['file']})")
    domains = {base_domain(a.split("@", 1)[1]) for a in mail["addresses"]}
    for rel, facts in configs.items():
        for fact in facts:
            if fact.startswith("domain: "):
                domains.add(base_domain(fact[8:].strip()))
    if homepage and urlparse(homepage).hostname:
        domains.add(base_domain(urlparse(homepage).hostname))
    domains = sorted(d for d in domains if d and not IGNORED_HOSTS.search(d) and not d.endswith(("github.io", "vercel.app", "netlify.app", "onrender.com", "pages.dev")))
    mx = [x for x in (mx_lookup(d) for d in domains[:5]) if x] if use_dns and shutil.which("dig") else []

    result = {
        "path": repo,
        "project": name,
        "remote": remote,
        "homepage": homepage,
        "services": {s: sorted(e)[:8] for s, e in sorted(services.items())},
        "env": env_list,
        "configs": configs,
        "workflows": workflows,
        "webhook_routes": sorted(webhooks)[:30],
        "resources": {label: [{"value": v, "file": f} for v, f in found.items()] for label, found in resources.items()},
        "possible_hardcoded_secrets": secrets_found[:50],
        "mail": {
            "addresses": [{"address": a, "file": f} for a, f in sorted(mail["addresses"].items())],
            "routing_config": sorted(set(mail["routing"])),
            "filter_files": mail["rule_files"][:20],
            "aliases": mail["aliases"][:40],
            "mail_servers": mail["servers"][:10],
            "mx": mx,
        },
        "self_hosting": {
            "hosts": [{"host": h, "found": how} for h, how in sorted(hosting.get("hosts", {}).items())],
            "compose_services": hosting.get("services", [])[:40],
            "panel_hints": [{"panel": p, "file": f} for p, f in sorted(hosting.get("panels", {}).items())],
        },
    }
    if use_github and slug:
        result["github"] = dict(github_repo_info(slug), repo=slug)
    return result


def to_markdown(reports, account):
    out = []
    if account:
        user = account.get("user") or {}
        out.append(f"# GitHub account {user.get('login', '')}".rstrip())
        if user.get("plan"):
            out.append(f"Plan: {user['plan']}")
        apps = account.get("installed_apps") or []
        if apps:
            out.append("\nInstalled GitHub Apps (Revoke at: GitHub → Settings → Applications → Installed GitHub Apps):")
            for app in apps:
                listed = ", ".join(app.get("repo_list") or [])
                scope = "all repositories" if app.get("repos") == "all" else ("repos: " + listed if listed else "selected repositories")
                perms = ", ".join(f"{k}: {v}" for k, v in sorted((app.get("permissions") or {}).items()))
                out.append(f"- {app.get('app')} on {app.get('account')} since {app.get('since')}: {scope}. Permissions: {perms or 'unknown'}")
        out.append("")
    for r in reports:
        out.append(f"# {r['project']}  ({r['path']})")
        if r["remote"]:
            out.append(f"Remote: {r['remote']}")
        if r["homepage"]:
            out.append(f"Homepage: {r['homepage']}")
        out.append("\n## Services")
        for service, evidence in r["services"].items():
            out.append(f"- **{service}**: " + "; ".join(evidence))
        if not r["services"]:
            out.append("- none found")
        if r["env"]:
            out.append("\n## Environment variables (names only)")
            for e in r["env"]:
                flag = " [credential]" if e["credential"] else ""
                out.append(f"- `{e['name']}`{flag} {('→ ' + e['service']) if e['service'] else ''} (in {', '.join(e['seen_in'])})")
        if r["configs"]:
            out.append("\n## Deploy and config files")
            for path, facts in r["configs"].items():
                out.append(f"- {path}" + (": " + "; ".join(facts) if facts else ""))
        sh = r.get("self_hosting") or {}
        if sh.get("hosts") or sh.get("compose_services") or sh.get("panel_hints"):
            out.append("\n## Self-hosting (apps that may run on a server)")
            for item in sh.get("panel_hints", []):
                out.append(f"- panel hint: {item['panel']} ({item['file']})")
            for item in sh.get("hosts", []):
                out.append(f"- hostname {item['host']} ({item['found']})")
            for svc in sh.get("compose_services", []):
                out.append(f"- compose service {svc['name']}" + (f", image {svc['image']}" if svc["image"] else "") + f" ({svc['file']})")
        if r["workflows"]:
            out.append("\n## GitHub Actions")
            for w in r["workflows"]:
                out.append(f"- {w['file']}: actions {', '.join(w['actions']) or '–'}; secrets {', '.join(w['secrets']) or '–'}")
        if r["webhook_routes"]:
            out.append("\n## Webhook routes")
            out.extend(f"- {w}" for w in r["webhook_routes"])
        if r["resources"]:
            out.append("\n## Resource identifiers")
            for label, items in r["resources"].items():
                out.append(f"- {label}: " + ", ".join(f"`{i['value']}` ({i['file']})" for i in items))
        ml = r.get("mail") or {}
        if any(ml.get(k) for k in ("addresses", "routing_config", "filter_files", "aliases", "mail_servers", "mx")):
            out.append("\n## Mail")
            for x in ml.get("mx", []):
                out.append(f"- domain {x['domain']}: mail received by {x['provider']}" + (f" (MX {', '.join(x['mx'])})" if x["mx"] else ""))
            for a in ml.get("addresses", []):
                out.append(f"- address {a['address']} ({a['file']})")
            for item in ml.get("aliases", []):
                out.append(f"- alias {item}")
            for item in ml.get("routing_config", []):
                out.append(f"- mail routing: {item}")
            for item in ml.get("filter_files", []):
                out.append(f"- filter rules: {item}")
            for item in ml.get("mail_servers", []):
                out.append(f"- mail server: {item}")
        gh = r.get("github")
        if gh:
            out.append(f"\n## GitHub ({gh['repo']})")
            if gh.get("visibility"):
                out.append(f"- visibility: {gh['visibility'].get('visibility')}, archived: {gh['visibility'].get('archived')}")
            if gh.get("actions_secrets") is not None:
                out.append(f"- Actions secrets: {', '.join(gh['actions_secrets']) or 'none'}")
            for key in gh.get("deploy_keys") or []:
                out.append(f"- deploy key \"{key['title']}\" ({'read-only' if key['read_only'] else 'read + write'}, since {key['created']})")
            for hook in gh.get("webhooks") or []:
                out.append(f"- webhook to {hook['host']} on {', '.join(hook.get('events') or [])}{'' if hook.get('active') else ' (inactive)'}")
            if gh.get("pages"):
                out.append(f"- GitHub Pages: {gh['pages'].get('domain') or gh['pages'].get('url')}")
        if r["possible_hardcoded_secrets"]:
            out.append("\n## Possible hard-coded secrets (values not shown)")
            out.extend(f"- {s['kind']} at {s['where']}" for s in r["possible_hardcoded_secrets"])
        out.append("")
    return "\n".join(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("paths", nargs="*", default=["."])
    parser.add_argument("--json", action="store_true", help="print JSON instead of Markdown")
    parser.add_argument("--no-github", action="store_true", help="skip the read-only GitHub API calls")
    parser.add_argument("--depth", type=int, default=3, help="how deep to look for repositories in a folder")
    parser.add_argument("--no-dns", action="store_true", help="skip the read-only MX lookups of the project domains")
    args = parser.parse_args()

    repos = []
    for path in args.paths:
        found = find_repos(path, args.depth)
        if not found and os.path.isdir(path):
            found = [os.path.abspath(os.path.expanduser(path))]  # a folder without git is scanned as one project
        repos.extend(r for r in found if r not in repos)
    if not repos:
        sys.exit("No repositories found.")

    use_github = not args.no_github and bool(shutil.which("gh"))
    account = github_account_info() if use_github else None
    use_github = use_github and account is not None
    reports = [scan_repo(repo, use_github, not args.no_dns) for repo in repos]

    if args.json:
        print(json.dumps({"github_account": account, "repositories": reports}, indent=2, ensure_ascii=False))
    else:
        print(f"Scanned {len(reports)} repositor{'y' if len(reports) == 1 else 'ies'}" +
              (" (with read-only GitHub API calls)" if use_github else "") + ".\n")
        print(to_markdown(reports, account))


if __name__ == "__main__":
    main()
