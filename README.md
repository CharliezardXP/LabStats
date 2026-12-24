![Lab Stats](images/banner.png)

# Lab Stats

A Discord bot that keeps track of your server, plus a pink dashboard that shows it all in charts. Made by Team Vexa for the Vexa's Lab server.

![The Lab Stats dashboard](images/dashboard.png)

## What it does

- Counts who joins and who leaves
- Counts messages per channel and per hour
- Saves the member count every hour, for a "members over time" chart
- Catches up on missed messages when it starts again after being offline
- Shows on the dashboard whether the bot is online

## Privacy first

- Lab Stats **never saves what people write.** It only saves where and when a message was sent.
- The bot only needs two permissions: **View Channels** and **Read Message History.** It can't post, delete, kick or ban.
- All data stays in one local file, `stats.db`. Nothing goes to other servers or companies.
- Read the full [Privacy Policy](https://claude.ai/artifact/6pCrKsZM2wm8wpCFFWzhpQ) and [Terms of Service](https://claude.ai/artifact/DVJg1WS8P768gqwjCLrGPu).

## How it works

| File | What it does |
| --- | --- |
| `bot.py` | The bot. Listens to Discord and saves data to `stats.db` |
| `dashboard.py` | The dashboard. Reads `stats.db` and draws the charts |
| `db.py` | Shared database code |
| `fake_data.py` | Fills the database with 30 days of fake data, for testing |

Built with [discord.py](https://discordpy.readthedocs.io), SQLite and [Streamlit](https://streamlit.io). It runs 24/7 on a Raspberry Pi 4.

## Run it yourself

### 1. Install

```
pip install -r requirements.txt
```

### 2. Try the dashboard with fake data

```
python fake_data.py
python -m streamlit run dashboard.py
```

When you're done looking, **delete `stats.db`**. Otherwise the fake data mixes with the real data.

### 3. Make the bot

1. Go to the [Discord Developer Portal](https://discord.com/developers/applications) and click **New Application**.
2. Go to **Bot**:
   - Click **Reset Token**, then copy the token
   - Turn on **Server Members Intent**. Without it, the bot can't see joins and leaves.
3. Copy `.env.example` to a new file called `.env` and paste your token in it.
4. Go to **OAuth2 → URL Generator**:
   - Scopes: **bot**
   - Bot permissions: **View Channels** and **Read Message History**
5. Open the URL it gives you and add the bot to your server.

### 4. Run it

Two terminals:

```
python bot.py
```

```
python -m streamlit run dashboard.py
```

The dashboard opens at `http://localhost:8501`.

## Keep your secrets secret

- Your bot token goes in `.env` and nowhere else. `.env` is in `.gitignore`, so it won't end up on GitHub.
- `stats.db` is in `.gitignore` too. It holds your members' user IDs and usernames.
- Token leaked? Developer Portal → Bot → **Reset Token**. The old one stops working right away.

## Contact

Questions or found a bug? Email [teamvexa@proton.me](mailto:teamvexa@proton.me), or open an issue here.
