"""The bot: listens for joins, leaves and messages, and saves them to stats.db.
When it starts, it first catches up on everything it missed while it was offline."""
import os
from datetime import datetime, timedelta, timezone

import discord
from discord.ext import tasks
from dotenv import load_dotenv

import db

load_dotenv()
TOKEN = os.getenv("DISCORD_TOKEN")

# The very first time the bot runs, it looks this many days back for old messages.
FIRST_RUN_DAYS = 30

intents = discord.Intents.default()
intents.members = True  # needs "Server Members Intent" on in the Developer Portal

client = discord.Client(intents=intents)
conn = db.connect()
catching_up = False


# --- Saving things -----------------------------------------------------------

def save_message(message):
    # Only saves WHERE and WHEN someone posted. Never what they wrote.
    # INSERT OR IGNORE: if this message is already saved, it's skipped.
    cur = conn.execute(
        "INSERT OR IGNORE INTO messages (message_id, channel_id, channel, user_id, ts) "
        "VALUES (?, ?, ?, ?, ?)",
        (message.id, message.channel.id, message.channel.name,
         message.author.id, message.created_at.isoformat()),
    )
    return cur.rowcount


def save_member_event(member, event, when):
    conn.execute(
        "INSERT INTO member_events (user_id, username, event, ts) VALUES (?, ?, ?, ?)",
        (member.id if hasattr(member, "id") else member[0],
         member.name if hasattr(member, "name") else member[1],
         event, when),
    )


# --- Catching up after being offline -----------------------------------------

async def catch_up():
    global catching_up
    if catching_up:
        return
    catching_up = True
    try:
        for guild in client.guilds:
            new_messages = await catch_up_messages(guild)
            joined, left = catch_up_members(guild)
            conn.commit()
            print(f"Caught up on {guild.name}: {new_messages} missed messages, "
                  f"{joined} missed joins, {left} missed leaves.")
    finally:
        catching_up = False


async def catch_up_messages(guild):
    first_run_start = datetime.now(timezone.utc) - timedelta(days=FIRST_RUN_DAYS)
    channels = list(guild.text_channels) + list(guild.threads)
    total = 0

    for channel in channels:
        perms = channel.permissions_for(guild.me)
        if not (perms.view_channel and perms.read_message_history):
            continue

        # Start right after the newest message we already have from this channel.
        row = conn.execute(
            "SELECT MAX(ts) FROM messages WHERE channel_id = ? OR (channel_id IS NULL AND channel = ?)",
            (channel.id, channel.name),
        ).fetchone()
        after = datetime.fromisoformat(row[0]) if row[0] else first_run_start

        try:
            async for message in channel.history(after=after, limit=None, oldest_first=True):
                if not message.author.bot:
                    total += save_message(message)
        except discord.Forbidden:
            pass  # no access to this channel, skip it
    return total


def catch_up_members(guild):
    known = {row[0]: row[1] for row in conn.execute("SELECT user_id, username FROM known_members")}
    first_run = len(known) == 0
    current = {m.id: m for m in guild.members if not m.bot}
    joined = left = 0

    # Joined while offline: in the server now, but not known yet.
    for user_id, member in current.items():
        if user_id in known or member.joined_at is None:
            continue
        # On the first run, only count recent joins (not everyone who was already there).
        if first_run and member.joined_at < datetime.now(timezone.utc) - timedelta(days=FIRST_RUN_DAYS):
            continue
        already = conn.execute(
            "SELECT 1 FROM member_events WHERE user_id = ? AND event = 'join' AND ts >= ?",
            (user_id, (member.joined_at - timedelta(minutes=1)).isoformat()),
        ).fetchone()
        if not already:
            save_member_event(member, "join", member.joined_at.isoformat())
            joined += 1

    # Left while offline: known before, but not in the server anymore.
    # Discord doesn't tell us WHEN they left, so we use "now".
    for user_id, username in known.items():
        if user_id not in current:
            save_member_event((user_id, username), "leave", db.now())
            left += 1

    # Remember who's in the server right now, for next time.
    conn.execute("DELETE FROM known_members")
    conn.executemany("INSERT INTO known_members (user_id, username) VALUES (?, ?)",
                     [(m.id, m.name) for m in current.values()])
    return joined, left


# --- Live events ---------------------------------------------------------------

@client.event
async def on_ready():
    # on_ready also runs after the bot reconnects (for example after your laptop
    # wakes up from sleep), so it catches up then too.
    print(f"Logged in as {client.user}. Watching {len(client.guilds)} server(s).")
    set_status("online")
    await catch_up()
    if not save_member_count.is_running():
        save_member_count.start()
    if not heartbeat.is_running():
        heartbeat.start()


@client.event
async def on_member_join(member):
    if member.bot:
        return
    save_member_event(member, "join", db.now())
    conn.execute("INSERT OR REPLACE INTO known_members (user_id, username) VALUES (?, ?)",
                 (member.id, member.name))
    conn.commit()
    print(f"+ {member.name} joined")


@client.event
async def on_member_remove(member):
    if member.bot:
        return
    save_member_event(member, "leave", db.now())
    conn.execute("DELETE FROM known_members WHERE user_id = ?", (member.id,))
    conn.commit()
    print(f"- {member.name} left")


@client.event
async def on_message(message):
    if message.author.bot or message.guild is None:
        return
    save_message(message)
    conn.commit()


@tasks.loop(hours=1)
async def save_member_count():
    # Saves the total member count every hour, for the "members over time" chart.
    for guild in client.guilds:
        conn.execute(
            "INSERT INTO member_counts (count, ts) VALUES (?, ?)",
            (guild.member_count, db.now()),
        )
    conn.commit()


@tasks.loop(seconds=30)
async def heartbeat():
    # Lets the dashboard show whether the bot is online.
    # Only checks in while it's really connected to Discord.
    if client.is_ready() and not client.is_closed():
        set_status("online")


def set_status(status):
    db.set_state(conn, "status", status)
    db.set_state(conn, "last_seen", db.now())


@client.event
async def on_disconnect():
    # Lost the connection to Discord (no internet, laptop going to sleep...).
    set_status("offline")


@client.event
async def on_resumed():
    # Connection came back without a full restart.
    set_status("online")


if not TOKEN:
    raise SystemExit("No DISCORD_TOKEN found. Put it in a .env file (see .env.example).")

try:
    client.run(TOKEN)
finally:
    # Runs when you stop the bot with Ctrl + C.
    set_status("offline")
    print("Lab Stats is offline. Bye! 🎀")
