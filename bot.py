import os
import random
import sqlite3
import asyncio
import unicodedata
from pathlib import Path

import discord
from discord.ext import commands
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

TOKEN = os.getenv("DISCORD_TOKEN", "").strip()
PREFIX = os.getenv("BOT_PREFIX", "!").strip() or "!"
TARGET_CHANNEL_NAME = os.getenv("TARGET_CHANNEL_NAME", "├□〔🎮〢pogodi-rec").strip()
WORDS_FILE = BASE_DIR / "reci.txt"
VOLUME_PATH = os.getenv("RAILWAY_VOLUME_MOUNT_PATH", "").strip()
DATA_DIR = Path(VOLUME_PATH) if VOLUME_PATH else BASE_DIR
DATA_DIR.mkdir(parents=True, exist_ok=True)
DB_FILE = DATA_DIR / "poeni.db"

intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix=PREFIX, intents=intents, help_command=None)

games = {}
db_lock = asyncio.Lock()
ready_guilds = set()


def get_target_channel(guild):
    """Pronalazi kanal namenjen igri."""
    if guild is None:
        return None
    for channel in guild.text_channels:
        if channel.name == TARGET_CHANNEL_NAME:
            return channel
    return None


def is_target_channel(channel) -> bool:
    return bool(channel and getattr(channel, "name", None) == TARGET_CHANNEL_NAME)



def normalize_text(text: str) -> str:
    text = text.strip().lower()
    text = unicodedata.normalize("NFC", text)
    return " ".join(text.split())


def load_words():
    if not WORDS_FILE.exists():
        return []
    words = []
    for line in WORDS_FILE.read_text(encoding="utf-8").splitlines():
        word = normalize_text(line)
        if len(word) >= 3 and word.replace(" ", "").isalpha():
            words.append(word)
    return list(dict.fromkeys(words))


def init_db():
    with sqlite3.connect(DB_FILE) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS scores (
                user_id INTEGER PRIMARY KEY,
                points INTEGER NOT NULL DEFAULT 0
            )
        """)
        conn.commit()


async def get_points(user_id: int) -> int:
    async with db_lock:
        with sqlite3.connect(DB_FILE) as conn:
            row = conn.execute(
                "SELECT points FROM scores WHERE user_id = ?",
                (user_id,)
            ).fetchone()
            return row[0] if row else 0


async def add_points(user_id: int, amount: int):
    async with db_lock:
        with sqlite3.connect(DB_FILE) as conn:
            conn.execute("""
                INSERT INTO scores(user_id, points)
                VALUES(?, ?)
                ON CONFLICT(user_id)
                DO UPDATE SET points = points + excluded.points
            """, (user_id, amount))
            conn.commit()


async def spend_points(user_id: int, amount: int) -> bool:
    async with db_lock:
        with sqlite3.connect(DB_FILE) as conn:
            row = conn.execute(
                "SELECT points FROM scores WHERE user_id = ?",
                (user_id,)
            ).fetchone()
            points = row[0] if row else 0
            if points < amount:
                return False

            conn.execute(
                "UPDATE scores SET points = points - ? WHERE user_id = ?",
                (amount, user_id)
            )
            conn.commit()
            return True


async def top_scores(limit=10):
    async with db_lock:
        with sqlite3.connect(DB_FILE) as conn:
            return conn.execute(
                "SELECT user_id, points FROM scores ORDER BY points DESC, user_id ASC LIMIT ?",
                (limit,)
            ).fetchall()


def mask_word(word: str, revealed: set[int]) -> str:
    parts = []
    for i, ch in enumerate(word):
        if ch == " ":
            parts.append("   ")
        elif i in revealed:
            parts.append(f"**{ch.upper()}**")
        else:
            parts.append("▢")
    return " ".join(parts)


def available_positions(word: str, revealed: set[int]):
    return [i for i, ch in enumerate(word) if ch != " " and i not in revealed]


def new_game(channel_id: int):
    words = load_words()
    if not words:
        return None

    old_word = games.get(channel_id, {}).get("word")
    candidates = [w for w in words if w != old_word] or words
    word = random.choice(candidates)

    positions = [i for i, ch in enumerate(word) if ch != " "]
    first = random.choice(positions)
    game = {
        "word": word,
        "revealed": {first},
        "round": games.get(channel_id, {}).get("round", 0) + 1
    }
    games[channel_id] = game
    return game


def game_embed(game, title="🎯 POGAĐANJE REČI"):
    masked = mask_word(game["word"], game["revealed"])
    embed = discord.Embed(
        title=title,
        description=f"# {masked}",
        color=discord.Color.gold()
    )
    embed.add_field(
        name="Kako se igra?",
        value=(
            "Napiši celu reč u chat.\n"
            "✅ Tačan odgovor = **+1 poen**\n"
            "🔓 `!slovo` = otkrij još jedno slovo za **10 poena**"
        ),
        inline=False
    )
    embed.set_footer(text=f"Runda #{game['round']} • Reč ima {len(game['word'].replace(' ', ''))} slova")
    return embed


async def send_new_game(channel):
    game = new_game(channel.id)
    if not game:
        await channel.send(
            "❌ Fajl `reci.txt` nema reči. Dodaj srpske reči, svaku u poseban red."
        )
        return
    await channel.send(embed=game_embed(game, "🎯 NOVA REČ"))


@bot.event
async def on_ready():
    print("=" * 60)
    print(f"Bot je online: {bot.user}")
    print(f"Kanal za igru: {TARGET_CHANNEL_NAME}")
    print("Automatsko pokretanje igre je uključeno.")
    print("=" * 60)

    try:
        await bot.change_presence(
            activity=discord.Game(name=f"Pogađanje reči • {TARGET_CHANNEL_NAME}")
        )
    except Exception:
        pass

    for guild in bot.guilds:
        target = get_target_channel(guild)
        if target is None:
            print(
                f"[UPOZORENJE] Na serveru '{guild.name}' nije pronađen kanal "
                f"'{TARGET_CHANNEL_NAME}'."
            )
            continue

        if guild.id not in ready_guilds:
            ready_guilds.add(guild.id)
            games.pop(target.id, None)
            await target.send(
                "🤖 **Pogađanje reči je online!**\n"
                "Igra se automatski pokreće u ovom kanalu."
            )
            await send_new_game(target)


@bot.event
async def on_message(message: discord.Message):
    if message.author.bot:
        return

    # Sve vezano za igru radi samo u određenom kanalu.
    if not is_target_channel(message.channel):
        return

    if message.content.startswith(PREFIX):
        await bot.process_commands(message)
        return

    game = games.get(message.channel.id)
    if not game:
        await send_new_game(message.channel)
        return

    guess = normalize_text(message.content)
    answer = normalize_text(game["word"])

    if guess == answer:
        await add_points(message.author.id, 1)
        total = await get_points(message.author.id)

        embed = discord.Embed(
            title="🏆 TAČAN ODGOVOR!",
            description=(
                f"{message.author.mention} je pogodio/la reč:\n"
                f"# **{game['word'].upper()}**"
            ),
            color=discord.Color.green()
        )
        embed.add_field(name="Nagrada", value="**+1 poen**", inline=True)
        embed.add_field(name="Ukupno poena", value=f"**{total}**", inline=True)
        await message.channel.send(embed=embed)

        await asyncio.sleep(2)
        await send_new_game(message.channel)


@bot.command(name="startigra")
@commands.has_permissions(manage_guild=True)
async def start_game(ctx):
    target = get_target_channel(ctx.guild)
    if target is None:
        await ctx.send(f"❌ Ne postoji kanal `{TARGET_CHANNEL_NAME}`.")
        return
    games.pop(target.id, None)
    await send_new_game(target)


@bot.command(name="stopigra")
@commands.has_permissions(manage_guild=True)
async def stop_game(ctx):
    target = get_target_channel(ctx.guild)
    if target is None:
        await ctx.send(f"❌ Ne postoji kanal `{TARGET_CHANNEL_NAME}`.")
        return
    if target.id in games:
        games.pop(target.id, None)
        await target.send("🛑 Igra je privremeno zaustavljena od strane admina.")
    else:
        await target.send("ℹ️ Igra trenutno nije aktivna.")


@bot.command(name="slovo")
async def reveal_letter(ctx):
    game = games.get(ctx.channel.id)
    if not game:
        await ctx.send("ℹ️ Igra trenutno nije aktivna. Bot je inače pokreće automatski.")
        return

    positions = available_positions(game["word"], game["revealed"])
    if not positions:
        await ctx.send("ℹ️ Sva slova su već otkrivena. Pokušaj da pogodiš reč.")
        return

    points = await get_points(ctx.author.id)
    if points < 10:
        await ctx.send(
            f"❌ {ctx.author.mention}, nemaš dovoljno poena. "
            f"Imaš **{points}**, a za jedno slovo treba **10**."
        )
        return

    success = await spend_points(ctx.author.id, 10)
    if not success:
        await ctx.send("❌ Nije moguće skinuti poene. Pokušaj ponovo.")
        return

    pos = random.choice(positions)
    game["revealed"].add(pos)
    remaining = await get_points(ctx.author.id)

    embed = game_embed(game, "🔓 OTKLJUČANO NOVO SLOVO")
    embed.add_field(
        name="Ko je kupio slovo?",
        value=f"{ctx.author.mention} • potrošeno **10 poena** • ostalo **{remaining}**",
        inline=False
    )
    await ctx.send(embed=embed)


@bot.command(name="bodovi")
async def points(ctx, member: discord.Member = None):
    member = member or ctx.author
    score = await get_points(member.id)
    await ctx.send(f"🏅 {member.mention} ima **{score} poena**.")


@bot.command(name="top")
async def leaderboard(ctx):
    rows = await top_scores(10)
    if not rows:
        await ctx.send("📊 Još niko nema osvojen poen.")
        return

    lines = []
    medals = ["🥇", "🥈", "🥉"]
    for index, (user_id, points_value) in enumerate(rows, start=1):
        member = ctx.guild.get_member(user_id) if ctx.guild else None
        name = member.display_name if member else f"Korisnik {user_id}"
        icon = medals[index - 1] if index <= 3 else f"`{index}.`"
        lines.append(f"{icon} **{name}** — {points_value} poena")

    embed = discord.Embed(
        title="🏆 TOP 10 — POGAĐANJE REČI",
        description="\n".join(lines),
        color=discord.Color.gold()
    )
    await ctx.send(embed=embed)


@bot.command(name="rec")
async def current_word(ctx):
    game = games.get(ctx.channel.id)
    if not game:
        await ctx.send("ℹ️ Nema aktivne igre u ovom kanalu.")
        return
    await ctx.send(embed=game_embed(game))


@bot.command(name="pomoc")
async def help_command(ctx):
    embed = discord.Embed(
        title="🎮 Pogađanje reči — Komande",
        description=(
            "Bot izabere srpsku reč i na početku pokaže samo **jedno slovo**. "
            "Ko prvi napiše tačnu celu reč dobija **1 poen**, a zatim automatski kreće nova runda."
        ),
        color=discord.Color.blurple()
    )
    embed.add_field(name=f"{PREFIX}slovo", value="Potroši 10 svojih poena i otključaj jedno dodatno slovo za sve.", inline=False)
    embed.add_field(name=f"{PREFIX}bodovi", value="Prikaži svoje poene.", inline=False)
    embed.add_field(name=f"{PREFIX}top", value="TOP 10 igrača.", inline=False)
    embed.add_field(name=f"{PREFIX}rec", value="Ponovo prikaži trenutno stanje skrivene reči.", inline=False)
    embed.add_field(name="🤖 Automatski rad", value=f"Igra se sama pokreće u kanalu **{TARGET_CHANNEL_NAME}** čim bot bude online.", inline=False)
    embed.add_field(name=f"{PREFIX}startigra", value="Admin može ručno da restartuje trenutnu rundu.", inline=False)
    embed.add_field(name=f"{PREFIX}stopigra", value="Admin može privremeno da zaustavi igru.", inline=False)
    await ctx.send(embed=embed)


@start_game.error
@stop_game.error
async def admin_command_error(ctx, error):
    if isinstance(error, commands.MissingPermissions):
        await ctx.send("⛔ Ovu komandu može koristiti samo admin/moderator sa `Manage Server` dozvolom.")
    else:
        await ctx.send(f"❌ Greška: `{error}`")


if __name__ == "__main__":
    init_db()

    if not TOKEN:
        print("GRESKA: DISCORD_TOKEN nije postavljen u .env fajlu.")
        print("Otvori .env i upisi token svog Discord bota.")
        raise SystemExit(1)

    bot.run(TOKEN)
