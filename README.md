# The Lean UGC Creator Ops Bot — Starter Kit (Discord + Railway)

Cut the agency middle layer: your bot talks to creators directly.
Unblock creators across time zones, 24/7 — nobody waits 8 hours for you to wake up to get a link.
Save your own time for taste, coaching, and speed. Let the bot answer "where's my link?" for you.

This is the setup I described in my 2027 lean UGC playbook: one operator, coachable creators, and a Discord bot doing the busywork. Everything below uses placeholders — swap in your own brand, links, and keys. Nothing here is tied to any specific company.

---

## 1. Architecture at a Glance

```text
                         ┌───────────────────────────────────────────┐
                         │   Discord server (your creator hub)       │
  Creator joins  ───────▶│   #welcome-start-here  →  auto-welcome    │
                         │   /links   /hooks   /faq                  │
                         └───────────────────┬───────────────────────┘
                                             │ slash commands / join event
                                             ▼
                         ┌───────────────────────────────────────────┐
                         │   Bot hosted on Railway (runs 24/7)       │
                         │   bot.py  +  env vars (tokens, config)    │
                         └──────┬──────────────┬──────────────┬──────┘
                                │              │              │
                ┌───────────────▼──┐   ┌───────▼────────┐  ┌──▼──────────────────┐
                │ Workspace        │   │ Your links     │  │ Hook inspiration    │
                │ (Notion / Google │   │ • UTM link     │  │ tool (LLM API or    │
                │  Sheet / Drive)  │   │ • Demo record  │  │  your creative API) │
                │ creator config + │   │   link         │  │                     │
                │ guidelines/FAQ   │   │ • Drive folder │  │                     │
                └──────────────────┘   └────────────────┘  └─────────────────────┘
```

The minimal version in this kit stores creator config in one environment variable (`CREATOR_CONFIG_JSON`). Once you outgrow that, point the loader at a Google Sheet or Notion database — the Cursor prompt in section 6 does exactly that.

---

## 2. Recommended Discord Server Setup

### Channels

| Channel | Who can post | Purpose |
|---|---|---|
| `#welcome-start-here` | Bot + admins | Auto-welcome, first steps, where to run commands |
| `#my-links` | Bot + creators (commands) | Creators run `/links` here; replies are private (ephemeral) |
| `#hook-ideas` | Creators (commands) | Creators run `/hooks [topic]` to pull fresh hook ideas |
| `#guidelines-and-faq` | Admins (pinned doc) | Pinned guidelines; creators run `/faq [question]` |
| `#video-submissions` | Creators | Creators drop Drive links / drafts for review |
| `#payouts` | Admins | Payout schedule, thresholds, payment confirmations |

### Keep each creator's links private

Two patterns, pick one:

- **Private per-creator channels (recommended).** Create a category `CREATORS`. For each creator, make `creator-<name>` visible only to that creator, the bot, and admins (`@everyone` → deny *View Channel*; creator role/user → allow). The bot can post their welcome and links there, and feedback stays 1:1.
- **Role-based.** Give all creators one `Creator` role, hide link channels from `@everyone`, and make the bot answer `/links` **ephemerally** (only the person who ran it sees the reply). The starter bot below does this by default.

Never post personal UTM links or recording links in a shared channel.

---

## 3. 30-Minute Setup Checklist (Discord + Railway)

### A. Discord (about 10 min)

- [ ] Go to the **Discord Developer Portal** → **New Application** → name it `YOUR_BRAND Creator Bot`.
- [ ] **Bot** tab → **Reset Token** → copy it. This is `DISCORD_BOT_TOKEN`. Never paste it into code or chat.
- [ ] **Bot** tab → **Privileged Gateway Intents** → turn on **Server Members Intent** and **Message Content Intent**.
- [ ] **OAuth2 → URL Generator** → scopes: `bot` + `applications.commands`.
- [ ] Bot permissions: *View Channels*, *Send Messages*, *Embed Links*, *Read Message History*. (Add *Manage Channels* only if the bot should auto-create private creator channels.)
- [ ] Open the generated URL and invite the bot to your server.
- [ ] Turn on Developer Mode in Discord (User Settings → Advanced), right-click your server → **Copy Server ID**. This is `DISCORD_GUILD_ID` (makes slash commands show up instantly).

### B. Repo files (about 5 min)

Create a GitHub repo with these files:

```text
your-ugc-bot/
├── bot.py
├── requirements.txt
├── Procfile
├── railway.json
└── .gitignore        # must contain: .env
```

**`requirements.txt`**
```text
discord.py>=2.4,<3
aiohttp>=3.9
```

**`Procfile`**
```text
worker: python bot.py
```

**`railway.json`** (tells Railway how to start the bot)
```json
{
  "$schema": "https://railway.com/railway.schema.json",
  "deploy": {
    "startCommand": "python bot.py",
    "restartPolicyType": "ALWAYS"
  }
}
```

**`.gitignore`**
```text
.env
__pycache__/
```

### C. Railway (about 10 min)

- [ ] railway.com → **New Project** → **Deploy from GitHub repo** → pick your repo.
- [ ] Open the service → **Variables** → add:

| Variable | Required | What it is |
|---|---|---|
| `DISCORD_BOT_TOKEN` | Yes | Bot token from the Developer Portal |
| `DISCORD_GUILD_ID` | Recommended | Your server ID (instant slash-command sync) |
| `BRAND_NAME` | Yes | Your brand name shown in messages (`YOUR_BRAND`) |
| `WELCOME_CHANNEL` | No | Channel for auto-welcome, default `welcome-start-here` |
| `CREATOR_CONFIG_JSON` | Yes* | Creator links + guidelines + FAQ as JSON (see below) |
| `CREATOR_SHEET_URL` / `NOTION_DATABASE_URL` | Optional | Use instead of JSON once you wire up a Sheet/Notion source |
| `HOOK_TOOL_API_KEY` + `HOOK_TOOL_URL` | Optional | Your own creative/hook tool API |
| `OPENAI_API_KEY` | Optional | Fallback for `/hooks` and `/faq` |
| `ANTHROPIC_API_KEY` | Optional | Alternative fallback for `/hooks` and `/faq` |
| `LLM_MODEL` | No | Override the default model name |

\*Required unless you use a Sheet/Notion source.

- [ ] Deploy. In **Logs**, you should see `Logged in as ...` and `Synced N commands`.
- [ ] In Discord, run `/links`, `/hooks campus life`, and `/faq payouts` to test.

**Example `CREATOR_CONFIG_JSON`** (one line in Railway; pretty-printed here for reading):

```json
{
  "creators": {
    "DISCORD_USER_ID_OF_CREATOR_A": {
      "name": "CREATOR_A",
      "bio_link": "YOUR_UTM_BASE_URL/?utm_source=creator&utm_campaign=CREATOR_A",
      "recording_link": "YOUR_RECORDING_DEMO_URL",
      "recording_expires": "YYYY-MM-DD",
      "drive_folder": "YOUR_DRIVE_FOLDER_URL"
    }
  },
  "guidelines": "YOUR_GUIDELINES_TEXT: video length, posting cadence, what to show, what not to say, payout rules.",
  "faq": {
    "payouts": "Base $20–30 per video + $10 bonus once a video crosses 10K views. Paid on PAYOUT_DAY.",
    "video length": "Keep videos between MIN_SECONDS and MAX_SECONDS seconds.",
    "posting cadence": "Post POSTS_PER_WEEK videos per week on your own account.",
    "where is my link": "Run /links to get your bio link, recording link, and Drive folder."
  }
}
```

Tip: get a creator's Discord user ID by right-clicking their name → **Copy User ID**.

---

## 4. Working Minimal Starter Bot (`bot.py`, discord.py 2.x)

What it does:
- **Auto-onboarding:** greets each new member in `#welcome-start-here` and tells them what to run.
- **`/links`:** returns the creator's personal bio/UTM link, filming/demo recording link (with expiry reminder), and Drive upload folder — privately.
- **`/hooks [topic]`:** pulls fresh hook ideas from your plugged-in creative tool, or an LLM fallback.
- **`/faq [question]`:** answers from your FAQ map first, then from your guidelines doc via an LLM. If nothing matches, it tells the creator a human will follow up.

```python
"""Lean UGC Creator Ops Bot — minimal starter (discord.py 2.x)."""
import json
import os

import aiohttp
import discord
from discord import app_commands

BRAND = os.getenv("BRAND_NAME", "YOUR_BRAND")
WELCOME_CHANNEL = os.getenv("WELCOME_CHANNEL", "welcome-start-here")
GUILD_ID = os.getenv("DISCORD_GUILD_ID")


# ---------- Config ----------
def load_config() -> dict:
    """Load creator config from CREATOR_CONFIG_JSON (swap for Sheet/Notion later)."""
    raw = os.getenv("CREATOR_CONFIG_JSON", "{}")
    try:
        cfg = json.loads(raw)
    except json.JSONDecodeError:
        print("CREATOR_CONFIG_JSON is not valid JSON; using empty config.")
        cfg = {}
    cfg.setdefault("creators", {})
    cfg.setdefault("guidelines", "")
    cfg.setdefault("faq", {})
    return cfg


CONFIG = load_config()


# ---------- LLM helper (hook tool -> OpenAI -> Anthropic) ----------
async def ask_llm(system: str, user: str) -> str | None:
    timeout = aiohttp.ClientTimeout(total=30)
    async with aiohttp.ClientSession(timeout=timeout) as session:
        if os.getenv("HOOK_TOOL_API_KEY") and os.getenv("HOOK_TOOL_URL"):
            headers = {"Authorization": f"Bearer {os.environ['HOOK_TOOL_API_KEY']}"}
            async with session.post(os.environ["HOOK_TOOL_URL"], headers=headers,
                                    json={"system": system, "prompt": user}) as r:
                if r.status == 200:
                    data = await r.json()
                    return data.get("text") or data.get("output")

        if os.getenv("OPENAI_API_KEY"):
            headers = {"Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}"}
            body = {
                "model": os.getenv("LLM_MODEL", "gpt-4o-mini"),
                "messages": [{"role": "system", "content": system},
                             {"role": "user", "content": user}],
            }
            async with session.post("https://api.openai.com/v1/chat/completions",
                                    headers=headers, json=body) as r:
                if r.status == 200:
                    data = await r.json()
                    return data["choices"][0]["message"]["content"]

        if os.getenv("ANTHROPIC_API_KEY"):
            headers = {"x-api-key": os.environ["ANTHROPIC_API_KEY"],
                       "anthropic-version": "2023-06-01"}
            body = {
                "model": os.getenv("LLM_MODEL", "claude-haiku-5-5"),
                "max_tokens": 600,
                "system": system,
                "messages": [{"role": "user", "content": user}],
            }
            async with session.post("https://api.anthropic.com/v1/messages",
                                    headers=headers, json=body) as r:
                if r.status == 200:
                    data = await r.json()
                    return "".join(b.get("text", "") for b in data.get("content", []))
    return None


# ---------- Bot ----------
class CreatorBot(discord.Client):
    def __init__(self) -> None:
        intents = discord.Intents.default()
        intents.members = True          # needed for on_member_join
        intents.message_content = True  # only needed if you add text-message handlers
        super().__init__(intents=intents)
        self.tree = app_commands.CommandTree(self)

    async def setup_hook(self) -> None:
        if GUILD_ID:
            guild = discord.Object(id=int(GUILD_ID))
            self.tree.copy_global_to(guild=guild)
            synced = await self.tree.sync(guild=guild)
        else:
            synced = await self.tree.sync()
        print(f"Synced {len(synced)} commands")

    async def on_ready(self) -> None:
        print(f"Logged in as {self.user}")

    async def on_member_join(self, member: discord.Member) -> None:
        if member.bot:
            return
        channel = discord.utils.get(member.guild.text_channels, name=WELCOME_CHANNEL)
        if channel is None:
            return
        await channel.send(
            f"Welcome {member.mention} to **{BRAND}**! 🎬\n"
            f"1. Run **/links** in #my-links to get your bio link, recording link, and Drive folder.\n"
            f"2. Read the pinned guidelines in #guidelines-and-faq (or run **/faq**).\n"
            f"3. Need ideas? Run **/hooks** with a topic in #hook-ideas.\n"
            f"4. Upload drafts to your Drive folder and drop the link in #video-submissions."
        )


bot = CreatorBot()


@bot.tree.command(name="links", description="Get your personal creator links")
async def links(interaction: discord.Interaction) -> None:
    creator = CONFIG["creators"].get(str(interaction.user.id))
    if not creator:
        await interaction.response.send_message(
            "I don't have your links on file yet. A team member will set you up shortly.",
            ephemeral=True,
        )
        return

    lines = ["**Your links**"]
    if creator.get("bio_link"):
        lines.append(f"• **Bio link** (put it in your bio, don't change the URL): {creator['bio_link']}")
    if creator.get("recording_link"):
        expiry = creator.get("recording_expires")
        note = f" (valid until {expiry}; we'll send a new one before it expires)" if expiry else ""
        lines.append(f"• **Recording link for filming:** {creator['recording_link']}{note}")
    if creator.get("drive_folder"):
        lines.append(f"• **Drive upload folder:** {creator['drive_folder']}")

    await interaction.response.send_message("\n".join(lines), ephemeral=True)


@bot.tree.command(name="hooks", description="Get fresh hook ideas")
@app_commands.describe(topic="What the video is about, e.g. 'morning routine' or 'study tips'")
async def hooks(interaction: discord.Interaction, topic: str = "our product") -> None:
    await interaction.response.defer()
    system = (
        f"You write short-form UGC video hooks for {BRAND}. "
        "Return 8 hooks, one per line, each under 12 words, natural and creator-friendly, "
        "no clickbait lies, no emojis. Mix curiosity, POV, and problem-first styles."
    )
    try:
        result = await ask_llm(system, f"Topic: {topic}")
    except Exception as e:  # network/API failure
        print(f"/hooks error: {e}")
        result = None
    await interaction.followup.send(
        f"**Hook ideas for: {topic}**\n{result}" if result
        else "Hook ideas aren't available right now — a team member will drop some soon."
    )


@bot.tree.command(name="faq", description="Ask a question about guidelines or payouts")
@app_commands.describe(question="e.g. 'when do I get paid?' or 'where's my link?'")
async def faq(interaction: discord.Interaction, question: str) -> None:
    await interaction.response.defer(ephemeral=True)
    q = question.lower()

    # 1) Keyword match against your FAQ map (every main word of the key must appear)
    for key, answer in CONFIG["faq"].items():
        k = key.lower()
        words = [w for w in k.split() if len(w) > 3] or [k]
        if k in q or all(w in q for w in words):
            await interaction.followup.send(answer, ephemeral=True)
            return

    # 2) Fall back to guidelines + LLM
    guidelines = CONFIG.get("guidelines", "")
    answer = None
    if guidelines:
        system = (
            f"You are the creator support assistant for {BRAND}. Answer ONLY from the guidelines below, "
            "in 1–3 short sentences. If the answer isn't in the guidelines, say a team member will follow up.\n\n"
            f"GUIDELINES:\n{guidelines}"
        )
        try:
            answer = await ask_llm(system, question)
        except Exception as e:
            print(f"/faq error: {e}")

    await interaction.followup.send(
        answer or "Good question — a team member will follow up with you shortly.",
        ephemeral=True,
    )


if __name__ == "__main__":
    token = os.environ.get("DISCORD_BOT_TOKEN")
    if not token:
        raise SystemExit("DISCORD_BOT_TOKEN is not set.")
    bot.run(token)
```

### Run it locally first (optional)

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export DISCORD_BOT_TOKEN=...   # paste locally only; never commit it
export DISCORD_GUILD_ID=...
export BRAND_NAME="YOUR_BRAND"
python bot.py
```

---

## 5. Quick Test Script

- [ ] Join the server with a test account → welcome message appears in `#welcome-start-here`.
- [ ] Add the test account's user ID to `CREATOR_CONFIG_JSON` → redeploy → `/links` returns all three links, visible only to you.
- [ ] Run `/links` from an account not in the config → friendly "not set up yet" message.
- [ ] `/hooks study tips` → 8 hooks (or the fallback message if no API key).
- [ ] `/faq payouts` and `/faq where's my link?` → answers from your FAQ.
- [ ] Check Railway logs for errors after 24 hours.

---

## 6. Copy-Paste Prompt for Cursor / Claude Code

Paste this whole `.md` into Cursor or Claude Code, then paste the prompt:

```text
You are helping me build and deploy a Discord bot for my UGC creator program.
Use the attached "ugc-discord-bot-starter-kit.md" as the spec.

1. Create a repo with bot.py, requirements.txt, Procfile, railway.json, and .gitignore exactly as in the guide.
2. My creator data lives in: [Google Sheet URL / Notion database URL / keep JSON].
   - If it's a Sheet or Notion, replace load_config() with a loader that reads
     creator Discord user ID, bio link, recording link, recording expiry, and Drive folder,
     plus a guidelines/FAQ tab or page. Cache it for 10 minutes. Keep CREATOR_CONFIG_JSON as fallback.
3. Brand name: YOUR_BRAND. Welcome channel: welcome-start-here.
4. Keep /links replies ephemeral so creators never see each other's links.
5. Never hardcode tokens or keys. Read everything from environment variables.
6. Run a syntax check, then give me the exact Railway variables I need to set and
   step-by-step deploy instructions from GitHub to Railway.
7. If anything fails, explain the error in plain English and fix it.
```

---

## 7. Bonus: Lean Ops Playbook Cheat Sheet

**Payout structure**
- `$20–30 base per video + $10 bonus only at 10K+ views`
- No per-1K-views payout below 10K. Reward breakouts, not noise.

**Round-1 coachability test**
1. Replies reliably, without chasing.
2. Takes blunt creative feedback without getting defensive.
3. Applies your notes cleanly on video #2.

Not coachable after round one? Replace fast. Keeping the wrong creator costs more than finding a new one.

**Golden rule:** small brands won't beat big brands on budget. They'll beat them on speed — zero middle layers, coachable creators, fast market tests, and bots doing the busywork.
