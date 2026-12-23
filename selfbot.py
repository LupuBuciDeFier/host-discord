import asyncio
import os
import random
import discord
from discord.ext import commands

active_tasks = {}
# Stări izolate per bot/cont: {bot_user_id: {"enabled": bool, "channel_id": int | None}}
auto_respond_state = {}

toxic_lines = [
    "ia gura cu var, căpușă, că vorbești din pluș, {mention}",
    "te-ai trezit și tu să vorbești, dar ai uitat creierul în pat, {mention}",
    "cumperi bilet sau pleci singur din fața mea, frustratule? {mention}",
    "când vorbești tu, scade IQ-ul pe tot serverul, {mention}",
    "you speak with so much confidence for someone who's completely useless, {mention}",
    "bro is literally a NPC acting like main character energy, get real, {mention}",
]

funny_gifs = [
    "https://media.giphy.com/media/3o85xoi6mBIqUQIQwM/giphy.gif",
    "https://media.giphy.com/media/26u4lOMA8JKSnL9Uk/giphy.gif",
    "https://media.giphy.com/media/13CoXDiaCcCoyY/giphy.gif",
    "https://media.giphy.com/media/9Em6a72jO4xXy/giphy.gif",
    "https://media.giphy.com/media/5wWf7GMbT1ZUGTDdTqM/giphy.gif",
]

def load_tokens():
    env_tokens = os.getenv("DISCORD_TOKENS", "").strip()
    if env_tokens:
        raw = env_tokens.replace(",", "\n").splitlines()
        tokens = [t.strip() for t in raw if t.strip()]
        if tokens:
            return tokens

    if not os.path.exists("tokens.txt"):
        print("[-] Nici DISCORD_TOKENS, nici tokens.txt nu au fost găsite.")
        return []
    with open("tokens.txt", "r", encoding="utf-8") as f:
        return [line.strip() for line in f if line.strip()]

def load_custom_texts(filename: str):
    if not os.path.exists(filename):
        return []
    with open(filename, "r", encoding="utf-8") as f:
        return [line.strip() for line in f if line.strip()]

def parse_args(args):
    delay = 3.0
    flags = []
    for arg in args:
        cleaned = arg.lower().replace("ms", "").replace("s", "")
        try:
            delay = float(cleaned)
        except ValueError:
            flags.append(arg.lower())
    return max(delay, 1.0), flags

def create_bot():
    bot = commands.Bot(command_prefix="!", self_bot=True, help_command=None)

    @bot.event
    async def on_ready():
        auto_respond_state.setdefault(bot.user.id, {"enabled": False, "channel_id": None})
        print(f"[+] Logged in as: {bot.user}")

    @bot.event
    async def on_message(message):
        if message.author == bot.user:
            await bot.process_commands(message)
            return

        state = auto_respond_state.get(bot.user.id)
        if state and state["enabled"] and message.channel.id == state["channel_id"]:
            chosen_insult = random.choice(toxic_lines).format(mention=message.author.mention)
            try:
                await message.channel.send(chosen_insult)
            except Exception:
                pass

        await bot.process_commands(message)

    @bot.command()
    async def menuchat(ctx):
        try:
            await ctx.message.delete()
        except Exception:
            pass
        menu_content = (
            "```ansi\n"
            "\u001b[1;35m╔══════════════════════════════╗\n"
            "║       \u001b[1;36mLUPU'S SELF-BOT\u001b[0m       \u001b[1;35m║\n"
            "╚══════════════════════════════╝\u001b[0m\n"
            " \u001b[1;33m[!menuchat]\u001b[0m      - Meniu\n"
            " \u001b[1;33m[!spam]\u001b[0m         - Spam <msg> <delay> [@tags]\n"
            " \u001b[1;33m[!text1 / !text2]\u001b[0m - [delay] [big] [gif] [@tags]\n"
            " \u001b[1;33m[!autorespond]\u001b[0m  - on / off\n"
            " \u001b[1;31m[!stop]\u001b[0m          - Oprește bucla\n"
            "```"
        )
        await ctx.send(menu_content)

    @bot.command()
    async def stop(ctx):
        try:
            await ctx.message.delete()
        except Exception:
            pass
        task = active_tasks.get(bot.user.id)
        if task and not task.done():
            task.cancel()
        msg = await ctx.send("> **[!] Script oprit.**")
        await asyncio.sleep(2)
        try:
            await msg.delete()
        except Exception:
            pass

    @bot.command()
    async def autorespond(ctx, action: str):
        try:
            await ctx.message.delete()
        except Exception:
            pass
        state = auto_respond_state.setdefault(bot.user.id, {"enabled": False, "channel_id": None})
        action = action.lower()
        if action == "on":
            state["enabled"] = True
            state["channel_id"] = ctx.channel.id
        elif action == "off":
            state["enabled"] = False
            state["channel_id"] = None

    @bot.command()
    async def spam(ctx, message: str, delay: float, *targets: discord.Member):
        try:
            await ctx.message.delete()
        except Exception:
            pass
        delay = max(delay, 1.0)
        tag_string = " ".join(t.mention for t in targets)
        full_message = f"{message} {tag_string}".strip()

        async def run_spam():
            while True:
                try:
                    await ctx.send(full_message)
                except Exception:
                    pass
                await asyncio.sleep(delay)

        old = active_tasks.get(bot.user.id)
        if old and not old.done():
            old.cancel()
        active_tasks[bot.user.id] = asyncio.create_task(run_spam())

    async def handle_text_file(ctx, filename, delay, flags):
        lines = load_custom_texts(filename)
        if not lines:
            await ctx.send(f"[-] {filename} lipsește sau este gol.", delete_after=3)
            return

        targets = ctx.message.mentions
        tag_string = " ".join(t.mention for t in targets)
        use_big = "big" in flags
        use_gif = "gif" in flags

        async def run_loop():
            while True:
                for line in lines:
                    formatted = f"# {line}" if use_big else line
                    if use_gif:
                        formatted = f"{formatted}\n{random.choice(funny_gifs)}"
                    msg_to_send = f"{formatted} {tag_string}".strip()
                    try:
                        await ctx.send(msg_to_send)
                    except Exception:
                        pass
                    await asyncio.sleep(delay)

        old = active_tasks.get(bot.user.id)
        if old and not old.done():
            old.cancel()
        active_tasks[bot.user.id] = asyncio.create_task(run_loop())

    @bot.command()
    async def text1(ctx, *args):
        try:
            await ctx.message.delete()
        except Exception:
            pass
        delay, flags = parse_args(args)
        await handle_text_file(ctx, "texts.txt", delay, flags)

    @bot.command()
    async def text2(ctx, *args):
        try:
            await ctx.message.delete()
        except Exception:
            pass
        delay, flags = parse_args(args)
        await handle_text_file(ctx, "texts1.txt", delay, flags)

    return bot

async def run_bot(token: str, index: int):
    await asyncio.sleep(index * 2.5)  # pornire eșalonată pentru multi-token
    bot = create_bot()
    try:
        await bot.start(token)
    except Exception as e:
        print(f"[-] Startup error (account #{index + 1}): {e}")

async def main():
    tokens = load_tokens()
    if not tokens:
        return
    print(f"[*] Running {len(tokens)} account(s)...")
    await asyncio.gather(*(run_bot(token, i) for i, token in enumerate(tokens)))

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, asyncio.CancelledError):
        print("\n[!] Bot stopped safely.")
