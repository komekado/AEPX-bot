import discord
from discord.ext import commands
import sqlite3
import asyncio

TOKEN = "你的 Bot Token"

intents = discord.Intents.default()
bot = commands.Bot(command_prefix="!", intents=intents)

lock = asyncio.Lock()

# ---------- SQLite ----------
conn = sqlite3.connect("apex_stats.db")
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS apex_stats (
    user_id INTEGER PRIMARY KEY,
    casual_win INTEGER DEFAULT 0,
    casual_kill INTEGER DEFAULT 0,
    rank_win INTEGER DEFAULT 0,
    rank_kill INTEGER DEFAULT 0,
    mix_win INTEGER DEFAULT 0,
    mix_kill INTEGER DEFAULT 0
)
""")
conn.commit()


# ---------- DB 操作 ----------
def get_user(user_id: int):
    cursor.execute("SELECT * FROM apex_stats WHERE user_id = ?", (user_id,))
    data = cursor.fetchone()
    if not data:
        cursor.execute("INSERT INTO apex_stats (user_id) VALUES (?)", (user_id,))
        conn.commit()
        return get_user(user_id)
    return data


def add(user_id: int, field: str, amount: int = 1):
    cursor.execute(
        f"UPDATE apex_stats SET {field} = {field} + ? WHERE user_id = ?",
        (amount, user_id)
    )
    conn.commit()


def reset_user(user_id: int):
    cursor.execute("""
        UPDATE apex_stats SET
        casual_win = 0, casual_kill = 0,
        rank_win = 0, rank_kill = 0,
        mix_win = 0, mix_kill = 0
        WHERE user_id = ?
    """, (user_id,))
    conn.commit()


def make_message(user: discord.User):
    d = get_user(user.id)
    return (
        f"🏆 **APEX 統計 — {user.display_name}**\n\n"
        f"【カジュアル】 勝場 {d[1]} ｜ 撃殺 {d[2]}\n"
        f"【ランク】 勝場 {d[3]} ｜ 撃殺 {d[4]}\n"
        f"【ミックステープ】 勝場 {d[5]} ｜ 撃殺 {d[6]}"
    )


# ---------- View ----------
class ApexView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    async def update(self, interaction, fields: list[str]):
        async with lock:
            for f in fields:
                add(interaction.user.id, f)

        await interaction.response.edit_message(
            content=make_message(interaction.user),
            view=self
        )

    # ===== カジュアル =====
    @discord.ui.button(label="カジュアル 勝利+1", style=discord.ButtonStyle.green)
    async def casual_win(self, interaction, _):
        await self.update(interaction, ["casual_win"])

    @discord.ui.button(label="カジュアル 撃殺+1", style=discord.ButtonStyle.blurple)
    async def casual_kill(self, interaction, _):
        await self.update(interaction, ["casual_kill"])

    @discord.ui.button(label="🔥 カジュアル 勝+殺", style=discord.ButtonStyle.success)
    async def casual_both(self, interaction, _):
        await self.update(interaction, ["casual_win", "casual_kill"])

    # ===== ランク =====
    @discord.ui.button(label="ランク 勝利+1", style=discord.ButtonStyle.green)
    async def rank_win(self, interaction, _):
        await self.update(interaction, ["rank_win"])

    @discord.ui.button(label="ランク 撃殺+1", style=discord.ButtonStyle.blurple)
    async def rank_kill(self, interaction, _):
        await self.update(interaction, ["rank_kill"])

    @discord.ui.button(label="🔥 ランク 勝+殺", style=discord.ButtonStyle.success)
    async def rank_both(self, interaction, _):
        await self.update(interaction, ["rank_win", "rank_kill"])

    # ===== ミックステープ =====
    @discord.ui.button(label="ミックス 勝利+1", style=discord.ButtonStyle.green)
    async def mix_win(self, interaction, _):
        await self.update(interaction, ["mix_win"])

    @discord.ui.button(label="ミックス 撃殺+1", style=discord.ButtonStyle.blurple)
    async def mix_kill(self, interaction, _):
        await self.update(interaction, ["mix_kill"])

    @discord.ui.button(label="🔥 ミックス 勝+殺", style=discord.ButtonStyle.success)
    async def mix_both(self, interaction, _):
        await self.update(interaction, ["mix_win", "mix_kill"])

    # ===== Reset =====
    @discord.ui.button(label="🔄 重置我的統計", style=discord.ButtonStyle.danger, row=4)
    async def reset(self, interaction, _):
        async with lock:
            reset_user(interaction.user.id)

        await interaction.response.edit_message(
            content=make_message(interaction.user),
            view=self
        )


# ---------- Slash Command ----------
@bot.tree.command(name="apex", description="顯示你的 APEX 戰績統計")
async def apex_slash(interaction: discord.Interaction):
    await interaction.response.send_message(
        make_message(interaction.user),
        view=ApexView(),
        ephemeral=False
    )


@bot.event
async def on_ready():
    print(f"已登入：{bot.user}")
    bot.add_view(ApexView())
    await bot.tree.sync()  # 同步 Slash Command
    print("Slash Command 同步完成")


bot.run(TOKEN)
