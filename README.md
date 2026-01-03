# TrustLens – Discord Trust & Safety Assistant

TrustLens is a **universal trust & safety intelligence bot** for Discord that helps everyone – not just technical users – quickly judge whether shared content looks trustworthy.

It focuses on clear, explainable signals instead of black-box AI.

---

## Vision

Online conversations move fast, and it is easy to be tricked by urgent messages, suspicious links, or disguised files.

TrustLens acts as a calm **digital trust assistant** that highlights risk signals and explains them in simple language so users can make their own informed decisions.

---

## Features

- **Trust score (0–100)** for links, messages, and attachments
- **Risk levels:** Safe, Caution, Dangerous
- **Plain-English explanations** of why something looks risky
- **URL intelligence**
  - Domain age hints (new domains are treated as higher risk)
  - Basic typosquatting detection for high‑value brands
  - Short link expansion (HEAD redirects)
  - HTTPS and certificate checks
  - Simple scam wording detection (login, giveaway, crypto, etc.)
- **Message intent analysis**
  - Urgency and time pressure
  - Authority impersonation phrases
  - Emotional pressure
  - Fake rewards and unrealistic promises
  - Rule-based, lightweight NLP (no heavy models)
- **File safety checks**
  - Compare extension vs basic header
  - Flag executable and script-like extensions
  - Flag risky archives
  - Simple header randomness check to catch packed / encrypted files
- **Discord behavior**
  - Automatic monitoring for configured channels
  - Responds only when risk is **Caution** or **Dangerous**
  - Clean embedded warnings, no spam
  - Optional DM alerts on dangerous content
  - Admin command to review configuration

---

## Commands

- `/trust <text>`  
  Analyze a link or message text and get a trust score.

- `/trust_explanation`  
  Explain how TrustLens scoring works in simple terms.

- `/trust_config`  
  Show current bot settings (admins/owners only).

- `/trust_help`  
  Show usage help and privacy notes.

> Note: For attachments, TrustLens automatically monitors messages in configured channels rather than via slash command input.

---

## Setup

### 1. Requirements

- Python **3.10+**
- A Discord application and bot token
- `discord.py` (v2+ with app commands)
- `python-dotenv`
- `requests`

Install dependencies:

```
    pip install discord.py python-dotenv requests
```

### 2. Configure environment

Copy `.env.example` to `.env` and fill in:

```
cp .env.example .env
```

Set:

- `DISCORD_TOKEN`
- `DISCORD_APPLICATION_ID`
- Optionally `DISCORD_GUILD_IDS`, `DISCORD_MONITORED_CHANNEL_IDS`, and `DISCORD_OWNER_IDS`.

### 3. Run the bot

```
python main.py
```

Invite the bot to your server using your application’s OAuth2 URL with the correct scopes (`bot` and `applications.commands`).

---

## Security & Privacy

TrustLens is designed with a **privacy-first** mindset:

- Does **not** store message content or files permanently.
- Only inspects the minimum data needed in-memory:
  - Message text
  - URLs
  - Attachment names, size, and a small header slice
- Never executes attachments.
- Uses simple, explainable rule-based logic so server admins can understand why content is flagged.
- Respects rate limits to avoid abusive behavior.
- Configuration is controlled by environment variables and admin-only commands.

If you extend TrustLens with logging or analytics, keep logs minimal and avoid storing full message content unless users are clearly informed.

---

## Architecture Overview

Project layout:

```
core/ – Bot startup, configuration, logging, rate limiting
analyzers/ – URL, message intent, and file analyzers
scoring/ – Trust scoring engine and risk levels
services/ – Discord helpers and URL utilities
commands/ – Slash commands (/trust, /trust_config, etc.)
utils/ – Shared helpers (text and security utilities)
```

Key design properties:

- **Modular and testable:** each analyzer is independent and easy to extend.
- **Explainable:** every penalty is mapped to a human-readable reason.
- **Production-friendly:** environment-based config, structured logging, and basic rate limiting.

---

## Future roadmap

Ideas for future improvements:

- Per-server configuration persisted in a database (e.g., toggling rules per guild).
- Richer domain intelligence using curated blocklists / allowlists.
- Language-aware message heuristics beyond English.
- Safer integration with external reputation APIs (opt-in).
- Web dashboard for admins to see aggregate, privacy-preserving risk statistics.

Contributions and suggestions are welcome.
