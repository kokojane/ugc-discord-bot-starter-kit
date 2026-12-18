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
