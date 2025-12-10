import discord
from discord.ext import commands
import re
import os

# Regex pattern to match Instagram URLs
INSTAGRAM_URL_PATTERN = re.compile(r'(https?://(?:www\.)?instagram\.com/[^\s]+)')

# You don't need message_content intent in 1.7.3
intents = discord.Intents.default()
intents.messages = True

# Prefix for commands (e.g., !findinsta)
bot = commands.Bot(command_prefix='!', intents=intents)

@bot.event
async def on_ready():
    print(f'Logged in as {bot.user}')

@bot.command(name='findinsta')
async def find_instagram_links(ctx):
    found_links = []

    # Retrieve full message history from the channel where the command was used
    async for msg in ctx.channel.history(limit=None):
        matches = INSTAGRAM_URL_PATTERN.findall(msg.content)
        found_links.extend(matches)

    if found_links:
        # Write the results to a file called 'recipes.txt'
        with open("recipes.txt", "w", encoding="utf-8") as f:
            for link in found_links:
                f.write(link + "\n")

        await ctx.send("Instagram links saved to `recipes.txt`.")
    else:
        await ctx.send("No Instagram links found in this channel.")

# Replace with your actual token
token = ""
bot.run(token)