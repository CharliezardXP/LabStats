# Vexa's Lab stats

A Discord bot that tracks joins, leaves and messages, plus a dashboard that shows it all in charts.

- `bot.py` runs in the background and saves everything to `stats.db`
- `dashboard.py` reads `stats.db` and shows the charts
- For messages, it only saves the channel and the time. Never what someone wrote.

## 1. Install

```
pip install -r requirements.txt
```

## 2. Try the dashboard with fake data

```
python fake_data.py
streamlit run dashboard.py
```

Your browser opens with 30 days of made-up stats. When you're done looking, **delete `stats.db`**. Otherwise the fake data mixes with the real data.

## 3. Make the bot

1. Go to https://discord.com/developers/applications and click **New Application**. Name it something like "Lab Stats".
2. Go to **Bot**:
   - Click **Reset Token**, then copy the token
   - Scroll down and turn on **Server Members Intent**. Without it, the bot can't see joins and leaves.
3. Copy `.env.example` to a new file called `.env` and paste your token in it.
4. Go to **OAuth2 → URL Generator**:
   - Scopes: **bot**
   - Bot permissions: **View Channels** and **Read Message History**. That's it. This bot only watches.
5. Open the URL it gives you and add the bot to your server.

## 4. Run it

Two terminals:

```
python bot.py
```

```
streamlit run dashboard.py
```

The bot only collects data while it runs. Close your laptop and it stops counting.

## Safety

- The token is a password for your bot. It only goes in `.env`, and `.env` is in `.gitignore`, so it won't end up on GitHub.
- If your token ever leaks: Developer Portal → Bot → **Reset Token**. The old one stops working right away.
- `stats.db` is also in `.gitignore`. It has user IDs and names of your members.
