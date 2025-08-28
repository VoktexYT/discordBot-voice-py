import discord
from discord.ext import commands
import os

# Bot configuration
intents = discord.Intents.default()
intents.message_content = True  # Required for reading message content
bot = commands.Bot(command_prefix='!', intents=intents)

@bot.event
async def on_ready():
    """Event triggered when the bot is ready and connected"""
    print(f'{bot.user} has connected to Discord!')
    print(f'Bot is in {len(bot.guilds)} servers')

@bot.event
async def on_message(message):
    """Event triggered for every message sent"""
    # Ignore messages from the bot itself
    if message.author == bot.user:
        return
    
    # Simple response to "hello"
    if message.content.lower() == 'hello':
        await message.channel.send(f'Hello {message.author.mention}!')
    
    # Process commands
    await bot.process_commands(message)

@bot.command(name='voicepy')
async def voice(ctx, *, message):
    await ctx.send(message);

@bot.command(name='ping')
async def ping(ctx):
    """Simple ping command"""
    await ctx.send('Pong!')

@bot.command(name='info')
async def info(ctx):
    """Display bot information"""
    embed = discord.Embed(
        title="Bot Information",
        description="A simple Discord bot",
        color=0x00ff00
    )
    embed.add_field(name="Servers", value=len(bot.guilds), inline=True)
    embed.add_field(name="Users", value=len(set(bot.get_all_members())), inline=True)
    await ctx.send(embed=embed)

@bot.command(name='say')
async def say(ctx, *, message):
    """Make the bot repeat a message"""
    await ctx.send(message)

@bot.command(name='roll')
async def roll_dice(ctx, sides: int = 6):
    """Roll a dice with specified number of sides (default 6)"""
    import random
    result = random.randint(1, sides)
    await ctx.send(f'🎲 You rolled a {result}!')

@bot.command(name='clear')
@commands.has_permissions(manage_messages=True)
async def clear(ctx, amount: int = 5):
    """Clear specified number of messages (requires manage_messages permission)"""
    await ctx.channel.purge(limit=amount + 1)
    await ctx.send(f'Cleared {amount} messages!', delete_after=5)

@bot.event
async def on_member_join(member):
    """Welcome new members"""
    channel = discord.utils.get(member.guild.channels, name='general')
    if channel:
        await channel.send(f'Welcome to the server, {member.mention}! 👋')

@bot.event
async def on_command_error(ctx, error):
    """Handle command errors"""
    if isinstance(error, commands.MissingRequiredArgument):
        await ctx.send('Missing required argument!')
    elif isinstance(error, commands.MissingPermissions):
        await ctx.send('You don\'t have permission to use this command!')
    elif isinstance(error, commands.CommandNotFound):
        await ctx.send('Command not found!')
    else:
        await ctx.send(f'An error occurred: {error}')

# Run the bot
if __name__ == '__main__':
    # Get token from environment variable for security
    TOKEN = "MTQxMDY0NDQ3MDc4OTA0NjM1NA.GFdtdZ.e_rK_2ViDRVX0EVapL2hJpUkEdHJsreCdkXjQI"    
    if not TOKEN:
        print("Please set the DISCORD_BOT_TOKEN environment variable")
        print("You can get a token from https://discord.com/developers/applications")
    else:
        bot.run(TOKEN)
