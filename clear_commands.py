"""
One-time script to clear all Discord commands
Run this once, then go back to using khadesbugtracker.py
"""

import discord
from discord.ext import commands
import os
from dotenv import load_dotenv
import asyncio

load_dotenv()

intents = discord.Intents.default()
bot = commands.Bot(command_prefix="!", intents=intents)

@bot.event
async def on_ready():
    print(f"✅ {bot.user} is online!")

    try:
        guild_id = os.getenv("DISCORD_GUILD_ID")
        if guild_id:
            guild = discord.Object(id=int(guild_id))

            # Clear guild commands
            print("Clearing guild commands...")
            bot.tree.clear_commands(guild=guild)
            synced = await asyncio.wait_for(bot.tree.sync(guild=guild), timeout=10.0)
            print(f"✅ Cleared {len(synced)} guild command(s)")

            # Clear global commands
            print("Clearing global commands...")
            bot.tree.clear_commands(guild=None)
            synced = await asyncio.wait_for(bot.tree.sync(guild=None), timeout=10.0)
            print(f"✅ Cleared {len(synced)} global command(s)")

        print("\n✅ Done! Commands cleared. Now restart khadesbugtracker.py")
    except asyncio.TimeoutError:
        print("⚠️ Timeout - but commands may have been cleared. Try restarting khadesbugtracker.py")
    except Exception as e:
        print(f"❌ Error: {e}")

    await bot.close()

if __name__ == "__main__":
    token = os.getenv("DISCORD_TOKEN")
    bot.run(token)
