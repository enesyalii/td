import discord
from discord.ext import commands, tasks
import sqlite3
from datetime import datetime

database = "dates.db"
conn = sqlite3.connect(database)
cur = conn.cursor()

intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)

@bot.event
async def on_ready():
    print(f'''
 _______ ___ ___ _______ _______ _______         ______ _______ _______ 
|    ___|   |   |    ___|    |  |_     _|.---.-.|   __ \       |_     _|
|    ___|   |    ___|       | |   |  |  _  ||   __ <   -   | |   |  
|_______|\_____/|_______|__|____| |___|  |___._||______/_______| |___|  

* Bot Is Ready
''')
    print("* Reaching Database " + database)
    checkdate.start()

@tasks.loop(seconds=3.0)
async def checkdate():
    title = "s"
    cur.execute(
        "SELECT date, title, description FROM dates WHERE title = ? LIMIT 1",
        (title,)
    )
    result = cur.fetchone()

    if result:
        date_value, title_value, description = result
        print(f"Found event: {date_value} | {title_value} | {description}")
    else:
        print("No matching row found.")

bot.run('YOUR_BOT_TOKEN_HERE')
