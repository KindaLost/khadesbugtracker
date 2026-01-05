"""
Bug Checker Bot for Greg (Khade)
Scans a channel and finds messages that DON'T have a specific reaction.
Perfect for finding unresolved bug reports!
"""

import discord
from discord import app_commands
from discord.ext import commands
import os
from dotenv import load_dotenv

load_dotenv()

intents = discord.Intents.default()
intents.message_content = True
intents.reactions = True

bot = commands.Bot(command_prefix="!", intents=intents)


@bot.event
async def on_ready():
    print(f"✅ {bot.user} is online!")
    try:
        synced = await bot.tree.sync()
        print(f"🔄 Synced {len(synced)} command(s)")
    except Exception as e:
        print(f"❌ Failed to sync commands: {e}")


@bot.tree.command(name="unchecked", description="Find messages without a specific reaction")
@app_commands.describe(
    emoji="The emoji to check for (e.g. ✅ or custom emoji name)",
    limit="How many messages to scan (default: 100, max: 1000)",
    output="How to display results: 'links' (default) or 'summary'"
)
async def unchecked(
    interaction: discord.Interaction,
    emoji: str,
    limit: int = 100,
    output: str = "links"
):
    await interaction.response.defer(thinking=True)
    
    # Cap the limit
    limit = min(limit, 1000)
    
    channel = interaction.channel
    missing_reaction = []
    scanned = 0
    
    async for message in channel.history(limit=limit):
        scanned += 1
        
        # Check if the message has the specified reaction
        has_reaction = False
        for reaction in message.reactions:
            # Handle both unicode emoji and custom emoji
            reaction_str = str(reaction.emoji)
            emoji_name = getattr(reaction.emoji, 'name', str(reaction.emoji))
            
            if emoji in reaction_str or emoji == emoji_name or emoji.strip(':') == emoji_name:
                has_reaction = True
                break
        
        if not has_reaction:
            missing_reaction.append(message)
    
    # Build response
    if not missing_reaction:
        await interaction.followup.send(
            f"✨ All {scanned} messages have the {emoji} reaction!"
        )
        return
    
    if output == "summary":
        # Just show count and oldest/newest
        response = (
            f"## 📋 Unchecked Messages Report\n"
            f"**Scanned:** {scanned} messages\n"
            f"**Missing {emoji}:** {len(missing_reaction)} messages\n\n"
        )
        if len(missing_reaction) <= 10:
            response += "**Messages:**\n"
            for msg in missing_reaction:
                preview = msg.content[:50] + "..." if len(msg.content) > 50 else msg.content
                preview = preview.replace('\n', ' ') or "[no text content]"
                response += f"• {msg.jump_url} - {preview}\n"
        else:
            response += f"Use `/unchecked` with `output: links` to see all message links."
    else:
        # Show links (default)
        response = f"## 📋 Found {len(missing_reaction)} messages without {emoji}\n\n"
        
        # Discord has a 2000 char limit, so we may need to chunk
        links = [msg.jump_url for msg in missing_reaction]
        
        # Add links until we hit the limit
        for i, link in enumerate(links):
            potential_add = f"{i+1}. {link}\n"
            if len(response) + len(potential_add) > 1900:
                response += f"\n*...and {len(links) - i} more. Use a smaller limit or 'summary' output.*"
                break
            response += potential_add
    
    await interaction.followup.send(response)


@bot.tree.command(name="checkstats", description="Get reaction statistics for the channel")
@app_commands.describe(
    emoji="The emoji to get stats for",
    limit="How many messages to scan (default: 100, max: 1000)"
)
async def checkstats(
    interaction: discord.Interaction,
    emoji: str,
    limit: int = 100
):
    await interaction.response.defer(thinking=True)
    
    limit = min(limit, 1000)
    
    channel = interaction.channel
    with_reaction = 0
    without_reaction = 0
    
    async for message in channel.history(limit=limit):
        has_reaction = False
        for reaction in message.reactions:
            reaction_str = str(reaction.emoji)
            emoji_name = getattr(reaction.emoji, 'name', str(reaction.emoji))
            
            if emoji in reaction_str or emoji == emoji_name or emoji.strip(':') == emoji_name:
                has_reaction = True
                break
        
        if has_reaction:
            with_reaction += 1
        else:
            without_reaction += 1
    
    total = with_reaction + without_reaction
    pct_done = (with_reaction / total * 100) if total > 0 else 0
    
    # Visual progress bar
    bar_length = 20
    filled = int(bar_length * pct_done / 100)
    bar = "█" * filled + "░" * (bar_length - filled)
    
    response = (
        f"## 📊 {emoji} Reaction Stats\n\n"
        f"**Progress:** [{bar}] {pct_done:.1f}%\n\n"
        f"✅ **Checked:** {with_reaction}\n"
        f"⏳ **Unchecked:** {without_reaction}\n"
        f"📝 **Total scanned:** {total}\n"
    )
    
    await interaction.followup.send(response)


# Run the bot
if __name__ == "__main__":
    token = os.getenv("DISCORD_TOKEN")
    if not token:
        print("❌ Error: DISCORD_TOKEN not found in environment variables!")
        print("Create a .env file with: DISCORD_TOKEN=your_token_here")
    else:
        bot.run(token)