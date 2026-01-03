import discord
from discord.ext import commands
from discord import app_commands
import time
import os
from dotenv import load_dotenv
from keep_alive import keep_alive
from datetime import datetime

# ---------------- CONFIG ----------------
load_dotenv()
TOKEN = os.getenv("TOKEN_DISCORD")

LOG_ROLE_CHANNEL_NAME = "logs-roles"
WELCOME_CHANNEL_NAME = "🚅・arrivées"  # ✅ SALON D’ARRIVÉE

intents = discord.Intents.default()
intents.members = True
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)
start_time = time.time()
message_counts = {}

last_role_adder = {}
invites_cache = {}

# ---------------- UTILS ----------------
def date_francaise(dt):
    mois = {
        1: "janvier", 2: "février", 3: "mars", 4: "avril",
        5: "mai", 6: "juin", 7: "juillet", 8: "août",
        9: "septembre", 10: "octobre", 11: "novembre", 12: "décembre"
    }
    return f"{dt.day} {mois[dt.month]} {dt.year} à {dt.hour}h{dt.minute:02d}"

# ---------------- READY ----------------
@bot.event
async def on_ready():
    print(f"✅ Connecté en tant que {bot.user}")

    for guild in bot.guilds:
        invites = await guild.invites()
        invites_cache[guild.id] = {invite.code: invite.uses for invite in invites}

    try:
        await bot.tree.sync()
        print("🔁 Slash commands synchronisées")
    except Exception as e:
        print(e)

# ---------------- ARRIVÉE + INVITES ----------------
@bot.event
async def on_member_join(member):
    channel = discord.utils.get(member.guild.text_channels, name=WELCOME_CHANNEL_NAME)
    if not channel:
        return

    delta = datetime.utcnow() - member.created_at
    years = delta.days // 365
    months = (delta.days % 365) // 30
    age_compte = f"{years} an(s)" if years > 0 else f"{months} mois"

    inviter = "Inconnu"

    try:
        invites = await member.guild.invites()
        for invite in invites:
            if invite.code in invites_cache.get(member.guild.id, {}):
                if invite.uses > invites_cache[member.guild.id][invite.code]:
                    inviter = f"{invite.inviter.mention} (**{invite.uses} invitations**)"
                    break

        invites_cache[member.guild.id] = {invite.code: invite.uses for invite in invites}
    except:
        pass

    message = (
        f"**{member.mention}** vient de nous rejoindre pour la **1e fois**,\n"
        f"son compte a été créé il y a **{age_compte}**.\n"
        f"Il/Elle a été invité(e) par **{inviter}**.\n"
        f"Nous sommes désormais **{member.guild.member_count}** 🎉"
    )

    await channel.send(message)

# ---------------- ON MESSAGE ----------------
@bot.event
async def on_message(message):
    if message.author.bot:
        return

    message_counts[message.author.id] = message_counts.get(message.author.id, 0) + 1

    réponses = {
        "tg": "toi tg",
        "fdp": "calme sur les mamans",
        "salut": "bien le s ?",
        "bg": "bg en 2025 ? 😭",
        "botoff": "**Bot OFF ❌**",
        "boton": "**Bot ON ✅**",
    }

    contenu = message.content.lower()
    for mot, réponse in réponses.items():
        if mot in contenu:
            await message.channel.send(réponse)
            break

    await bot.process_commands(message)

# ---------------- SLASH COMMANDS ----------------
@bot.tree.command(name="status", description="Affiche le statut et uptime du bot")
async def status(interaction: discord.Interaction):
    uptime = int(time.time() - start_time)
    h, r = divmod(uptime, 3600)
    m, s = divmod(r, 60)

    embed = discord.Embed(title="🤖 Statut du bot", color=discord.Color.green())
    embed.add_field(name="Uptime", value=f"{h}h {m}m {s}s", inline=True)
    embed.add_field(name="Serveurs", value=len(bot.guilds), inline=True)
    embed.add_field(
        name="Utilisateurs",
        value=sum(g.member_count for g in bot.guilds),
        inline=True
    )

    await interaction.response.send_message(embed=embed)

# ---------------- !ADDROLE ----------------
ALLOWED_ROLE_NAME = "$"

@bot.command()
async def addrole(ctx, member: discord.Member, *, role_input):
    allowed_role = discord.utils.get(ctx.guild.roles, name=ALLOWED_ROLE_NAME)

    if allowed_role not in ctx.author.roles:
        await ctx.send("❌ Tu dois avoir le rôle **$**.")
        return

    role = ctx.message.role_mentions[0] if ctx.message.role_mentions else discord.utils.get(ctx.guild.roles, name=role_input)

    if not role:
        await ctx.send("❌ Rôle introuvable.")
        return

    if role.position >= allowed_role.position:
        await ctx.send("❌ Rôle trop haut.")
        return

    if role >= ctx.guild.me.top_role:
        await ctx.send("❌ Rôle au-dessus du bot.")
        return

    await member.add_roles(role)
    last_role_adder[member.id] = {"auteur": ctx.author, "role": role}

    await ctx.send(f"✅ {ctx.author.mention} a ajouté {role.mention} à {member.mention}")

# ---------------- LOG DES ROLES ----------------
@bot.event
async def on_member_update(before, after):
    added_roles = [r for r in after.roles if r not in before.roles]
    if not added_roles:
        return

    channel = discord.utils.get(after.guild.text_channels, name=LOG_ROLE_CHANNEL_NAME)
    if not channel:
        return

    for role in added_roles:
        data = last_role_adder.pop(after.id, None)
        auteur = data["auteur"].mention if data else "Inconnu"

        embed = discord.Embed(title="📌 Rôle ajouté", color=discord.Color.green())
        embed.add_field(name="Membre", value=after.mention)
        embed.add_field(name="Rôle", value=role.mention)
        embed.add_field(name="Ajouté par", value=auteur)

        await channel.send(embed=embed)

# ---------------- START ----------------
keep_alive()
bot.run(TOKEN)
