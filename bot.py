import os
import sqlite3
import discord
from discord.ext import commands

# ================== INTENTS ==================
intents = discord.Intents.default()
intents.members = True
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)

# ================== BANCO DE DADOS ==================
db = sqlite3.connect("jogadores.db")
cursor = db.cursor()
cursor.execute("""
CREATE TABLE IF NOT EXISTS jogadores (
    user_id INTEGER,
    guild_id INTEGER,
    posicao TEXT,
    camisa INTEGER,
    PRIMARY KEY (user_id, guild_id)
)
""")
db.commit()

# ================== POSIÇÕES ==================
POSICOES = {
    "Atacante": "ATA",
    "Pontas": "PON",
    "Meias": "MEI",
    "Volantes": "VOL",
    "Zagueiros": "ZAG",
    "Laterais": "LAT",
    "Goleiros": "GOL"
}

# ================== EVENTO ==================
@bot.event
async def on_ready():
    print(f"✅ Bot online: {bot.user}")

# ================== FUNÇÃO AUXILIAR ==================
async def limpar_posicoes(member):
    for role in member.roles:
        if role.name in POSICOES:
            await member.remove_roles(role)

# ================== COMANDOS ADMIN ==================

@bot.command()
@commands.has_permissions(administrator=True)
async def setjogador(ctx, member: discord.Member, camisa: int, *, posicao: str):
    posicao = posicao.capitalize()
    if posicao not in POSICOES:
        await ctx.send("❌ Posição inválida.")
        return

    cursor.execute(
        "SELECT user_id FROM jogadores WHERE guild_id=? AND camisa=?",
        (ctx.guild.id, camisa)
    )
    usado = cursor.fetchone()
    if usado and usado[0] != member.id:
        await ctx.send("❌ Camisa já está em uso.")
        return

    try:
        await limpar_posicoes(member)
        role = discord.utils.get(ctx.guild.roles, name=posicao)
        if role:
            await member.add_roles(role)

        tag = POSICOES[posicao]
        await member.edit(nick=f"[{tag} #{camisa}] {member.name}")
    except:
        pass  # dono do servidor não pode ter nick alterado

    cursor.execute(
        "INSERT OR REPLACE INTO jogadores VALUES (?, ?, ?, ?)",
        (member.id, ctx.guild.id, posicao, camisa)
    )
    db.commit()

    await ctx.send(f"✅ {member.mention} definido como **{posicao} #{camisa}**")

# --------------------------------------------------

@bot.command()
@commands.has_permissions(administrator=True)
async def editarcamisa(ctx, member: discord.Member, camisa: int):
    cursor.execute(
        "SELECT posicao FROM jogadores WHERE user_id=? AND guild_id=?",
        (member.id, ctx.guild.id)
    )
    row = cursor.fetchone()
    if not row:
        await ctx.send("❌ Usuário não registrado.")
        return

    cursor.execute(
        "SELECT user_id FROM jogadores WHERE guild_id=? AND camisa=?",
        (ctx.guild.id, camisa)
    )
    usado = cursor.fetchone()
    if usado and usado[0] != member.id:
        await ctx.send("❌ Camisa já em uso.")
        return

    posicao = row[0]
    tag = POSICOES[posicao]

    try:
        await member.edit(nick=f"[{tag} #{camisa}] {member.name}")
    except:
        pass

    cursor.execute(
        "UPDATE jogadores SET camisa=? WHERE user_id=? AND guild_id=?",
        (camisa, member.id, ctx.guild.id)
    )
    db.commit()

    await ctx.send(f"🧾 Camisa de {member.mention} alterada para #{camisa}")

# --------------------------------------------------

@bot.command()
@commands.has_permissions(administrator=True)
async def editarposicao(ctx, member: discord.Member, *, posicao: str):
    posicao = posicao.capitalize()
    if posicao not in POSICOES:
        await ctx.send("❌ Posição inválida.")
        return

    cursor.execute(
        "SELECT camisa FROM jogadores WHERE user_id=? AND guild_id=?",
        (member.id, ctx.guild.id)
    )
    row = cursor.fetchone()
    if not row:
        await ctx.send("❌ Usuário não registrado.")
        return

    camisa = row[0]
    tag = POSICOES[posicao]

    try:
        await limpar_posicoes(member)
        role = discord.utils.get(ctx.guild.roles, name=posicao)
        if role:
            await member.add_roles(role)
        await member.edit(nick=f"[{tag} #{camisa}] {member.name}")
    except:
        pass

    cursor.execute(
        "UPDATE jogadores SET posicao=? WHERE user_id=? AND guild_id=?",
        (posicao, member.id, ctx.guild.id)
    )
    db.commit()

    await ctx.send(f"🔄 {member.mention} agora é **{posicao}**")

# --------------------------------------------------

@bot.command()
@commands.has_permissions(administrator=True)
async def resetposicao(ctx, member: discord.Member):
    try:
        await limpar_posicoes(member)
        await member.edit(nick=member.name)
    except:
        pass

    cursor.execute(
        "DELETE FROM jogadores WHERE user_id=? AND guild_id=?",
        (member.id, ctx.guild.id)
    )
    db.commit()

    await ctx.send(f"♻️ {member.mention} foi resetado")

# ================== COMANDO TIME ==================

@bot.command()
async def time(ctx):
    cursor.execute(
        "SELECT user_id, posicao, camisa FROM jogadores WHERE guild_id=?",
        (ctx.guild.id,)
    )
    rows = cursor.fetchall()

    if not rows:
        await ctx.send("📋 Nenhum jogador registrado ainda.")
        return

    organizados = {}
    for uid, pos, camisa in rows:
        member = ctx.guild.get_member(uid)
        nome = member.display_name if member else f"ID {uid}"
        organizados.setdefault(pos, []).append(f"{nome}")

    msg = "**📋 TIME COMPLETO**\n\n"
    for pos in POSICOES:
        jogadores = " / ".join(organizados.get(pos, ["—"]))
        msg += f"**{pos}:** {jogadores}\n"

    await ctx.send(msg)

# ================== RUN (SEM TOKEN NO CÓDIGO) ==================
TOKEN = os.getenv("TOKEN")
if not TOKEN:
    raise RuntimeError("❌ TOKEN não encontrado no ambiente.")

bot.run(TOKEN)
