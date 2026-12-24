"""Fills stats.db with 30 days of fake data, so you can test the dashboard.
Delete stats.db before you start the real bot!"""
import random
from datetime import datetime, timedelta, timezone

import db

conn = db.connect()
start = datetime.now(timezone.utc) - timedelta(days=30)
names = ["sharkfan", "pixelpanda", "nullbyte", "catdad", "bytewitch", "rootkit_rita",
         "lagmaster", "kiwi", "sudo_sam", "glitchy"]
channels = ["general", "memes", "help", "ideas", "devlog"]

members = 1
for day in range(30):
    for hour in range(24):
        t = start + timedelta(days=day, hours=hour)
        if random.random() < 0.06:
            members += 1
            conn.execute("INSERT INTO member_events (user_id, username, event, ts) VALUES (?, ?, 'join', ?)",
                         (random.randint(1, 10**9), random.choice(names), t.isoformat()))
        if members > 2 and random.random() < 0.015:
            members -= 1
            conn.execute("INSERT INTO member_events (user_id, username, event, ts) VALUES (?, ?, 'leave', ?)",
                         (random.randint(1, 10**9), random.choice(names), t.isoformat()))
        conn.execute("INSERT INTO member_counts (count, ts) VALUES (?, ?)", (members, t.isoformat()))
        # more messages in the evening
        busy = 6 if 17 <= t.hour <= 22 else 1  # 18:00-23:00 Dutch winter time
        for _ in range(random.randint(0, busy)):
            conn.execute("INSERT INTO messages (channel, user_id, ts) VALUES (?, ?, ?)",
                         (random.choices(channels, weights=[6, 3, 2, 1, 1])[0],
                          random.randint(1, 10**9), t.isoformat()))
conn.commit()
print(f"Done. Fake server now has {members} members. Run: streamlit run dashboard.py")
