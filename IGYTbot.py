import discord
from discord.ext import commands
import re
import asyncio
import os

# -------- CONFIG --------
TOKEN = "YOUR_BOT_TOKEN"
OUTPUT_FILE = "video_links.txt"

# Regex patterns
INSTAGRAM_REEL_REGEX = r"https?://(www\.)?instagram\.com/reel/[^\s]+"
YOUTUBE_SHORTS_REGEX = r"https?://(www\.)?youtube\.com/shorts/[^\s]+|https?://youtu\.be/[^\s]+"

# -------- BOT SETUP --------
intents = discord.Intents.default()
intents.message_content = True
intents.messages = True

bot = commands.Bot(command_prefix="!", intents=intents)


# -------- FUNCTION TO EXTRACT LINKS --------
def extract_links(text):
    ig_links = re.findall(INSTAGRAM_REEL_REGEX, text)
    yt_links = re.findall(YOUTUBE_SHORTS_REGEX, text)

    # re.findall with groups returns tuples sometimes → re-find full matches
    ig_links_full = re.findall(INSTAGRAM_REEL_REGEX.replace("(www\\.)?", "(?:www\\.)?"), text)
    yt_links_full = re.findall(YOUTUBE_SHORTS_REGEX.replace("(www\\.)?", "(?:www\\.)?"), text)

    # Better approach: use finditer for full match
    ig_links_full = [m.group(0) for m in re.finditer(INSTAGRAM_REEL_REGEX, text)]
    yt_links_full = [m.group(0) for m in re.finditer(YOUTUBE_SHORTS_REGEX, text)]

    return ig_links_full + yt_links_full


# -------- COMMAND --------
@bot.command(name="scanlinks")
async def scan_links(ctx):
    await ctx.send("🔍 Scanning channel history... this may take a while.")

    links = set()

    async for message in ctx.channel.history(limit=None):
        if message.content:
            found_links = extract_links(message.content)
            for link in found_links:
                links.add(link)

    # Write to file
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        for link in sorted(links):
            f.write(link + "\n")

    await ctx.send(
        f"✅ Done! Found {len(links)} links.\nSaved to `{OUTPUT_FILE}`"
    )


# -------- RUN --------
bot.run(TOKEN)