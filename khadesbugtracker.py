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
from typing import Optional

load_dotenv()

intents = discord.Intents.default()
intents.message_content = True
intents.reactions = True

bot = commands.Bot(command_prefix="!", intents=intents)


@bot.event
async def on_ready():
    print(f"✅ {bot.user} is online!")

    try:
        # Get guild ID from environment variable for faster command syncing
        guild_id = os.getenv("DISCORD_GUILD_ID")
        if guild_id:
            guild = discord.Object(id=int(guild_id))
            # Copy global commands to guild, then sync
            bot.tree.copy_global_to(guild=guild)
            synced = await bot.tree.sync(guild=guild)
            print(f"🔄 Synced {len(synced)} command(s) to guild {guild_id}")
        else:
            synced = await bot.tree.sync()
            print(f"🔄 Synced {len(synced)} command(s) globally (may take up to 1 hour)")
    except Exception as e:
        print(f"❌ Failed to sync commands: {e}")


async def _process_unchecked(interaction, limit, output, emoji):
    """Shared logic for processing unchecked messages"""
    # Check if command is used in bug-sort channel
    if interaction.channel.name != "bug-sort":
        await interaction.response.send_message(
            "❌ This command can only be used in the #bug-sort channel!",
            ephemeral=True
        )
        return

    await interaction.response.defer(thinking=True)

    # Cap the limit
    limit = min(limit, 1000)

    # Find the bug-reports channel
    bug_reports_channel = discord.utils.get(interaction.guild.channels, name="bug-reports")
    if not bug_reports_channel:
        await interaction.followup.send("❌ Could not find #bug-reports channel!")
        return

    channel = bug_reports_channel
    missing_reaction = []
    scanned = 0

    # Default to checking for both checkmark emojis if no emoji specified
    if emoji is None:
        emojis_to_check = ["✅", "white_check_mark"]
    else:
        emojis_to_check = [emoji]

    async for message in channel.history(limit=limit):
        scanned += 1

        # Check if the message has any of the specified reactions
        has_reaction = False
        for reaction in message.reactions:
            # Handle both unicode emoji and custom emoji
            reaction_str = str(reaction.emoji)
            emoji_name = getattr(reaction.emoji, 'name', str(reaction.emoji))

            # Check against all emojis in the list
            for check_emoji in emojis_to_check:
                if check_emoji in reaction_str or check_emoji == emoji_name or check_emoji.strip(':') == emoji_name:
                    has_reaction = True
                    break

            if has_reaction:
                break

        if not has_reaction:
            missing_reaction.append(message)

    # Build response
    if not missing_reaction:
        emoji_display = "✅ or white_check_mark" if emoji is None else emoji
        await interaction.followup.send(
            f"✨ All {scanned} messages have the {emoji_display} reaction!"
        )
        return

    if output == "summary":
        # Just show count and oldest/newest
        emoji_display = "✅ or white_check_mark" if emoji is None else emoji
        response = (
            f"## 📋 Unchecked Messages Report\n"
            f"**Scanned:** {scanned} messages\n"
            f"**Missing {emoji_display}:** {len(missing_reaction)} messages\n\n"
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
        # Show links (default) with message previews
        emoji_display = "✅ or white_check_mark" if emoji is None else emoji
        response = f"## 📋 Found {len(missing_reaction)} messages without {emoji_display}\n\n"

        # Add each message with preview
        for i, msg in enumerate(missing_reaction):
            # Get message preview
            preview = msg.content[:100] + "..." if len(msg.content) > 100 else msg.content
            preview = preview.replace('\n', ' ') or "[no text content]"

            # Format: number. preview - [Jump to message](url)
            potential_add = f"**{i+1}.** {preview}\n[→ Jump to message]({msg.jump_url})\n\n"

            if len(response) + len(potential_add) > 1900:
                response += f"*...and {len(missing_reaction) - i} more. Use a smaller limit or 'summary' output.*"
                break
            response += potential_add

    await interaction.followup.send(response)


@bot.tree.command(name="unchecked", description="Find bug reports without checkmarks")
async def unchecked(interaction: discord.Interaction):
    await _process_unchecked(interaction, 100, "links", None)


@bot.tree.command(name="checkstats", description="Get checkmark reaction statistics for bug reports")
async def checkstats(interaction: discord.Interaction):
    # Check if command is used in bug-sort channel
    if interaction.channel.name != "bug-sort":
        await interaction.response.send_message(
            "❌ This command can only be used in the #bug-sort channel!",
            ephemeral=True
        )
        return

    await interaction.response.defer(thinking=True)

    limit = 100
    limit = min(limit, 1000)

    # Find the bug-reports channel
    bug_reports_channel = discord.utils.get(interaction.guild.channels, name="bug-reports")
    if not bug_reports_channel:
        await interaction.followup.send("❌ Could not find #bug-reports channel!")
        return

    channel = bug_reports_channel
    with_reaction = 0
    without_reaction = 0

    # Always check for both checkmark emojis
    emojis_to_check = ["✅", "white_check_mark"]

    debug_count = 0
    async for message in channel.history(limit=limit):
        has_reaction = False

        # Debug: Print first 10 messages to see what reactions they have
        if debug_count < 10:
            if message.reactions:
                print(f"\n--- Message {debug_count + 1} (has reactions) ---")
                for r in message.reactions:
                    print(f"  Reaction: '{str(r.emoji)}' | Name attr: '{getattr(r.emoji, 'name', str(r.emoji))}'")
            else:
                print(f"\n--- Message {debug_count + 1} (NO reactions) ---")
            debug_count += 1

        for reaction in message.reactions:
            reaction_str = str(reaction.emoji)
            emoji_name = getattr(reaction.emoji, 'name', str(reaction.emoji))

            # Check against all emojis in the list
            for check_emoji in emojis_to_check:
                if check_emoji in reaction_str or check_emoji == emoji_name or check_emoji.strip(':') == emoji_name:
                    has_reaction = True
                    if debug_count <= 10:
                        print(f"  ✓ MATCHED with check_emoji: '{check_emoji}'")
                    break

            if has_reaction:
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
        f"## 📊 Checkmark Reaction Stats\n\n"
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
