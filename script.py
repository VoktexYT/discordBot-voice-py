"""
Discord Text-to-Speech Bot with Slash Commands
A modern Discord bot that converts text to speech using Google TTS
"""

import discord
from discord import app_commands
from discord.ext import commands
import asyncio
import logging
from typing import Optional, Literal
from tts_module import TextToSpeech, TTSError

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('TTSBot')

# Bot configuration
class TTSBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.message_content = True
        super().__init__(
            command_prefix='!',  # Still need this even if using slash commands
            intents=intents,
            help_command=None  # Disable default help command
        )
        self.tts = TextToSpeech()
        
    async def setup_hook(self):
        """This is called when the bot is starting up"""
        logger.info("Bot is starting up...")
        # Sync commands globally (you can also sync to specific guild for faster updates)
        logger.info("Syncing slash commands...")
        # await self.tree.sync()  # Uncomment for global sync
        
    async def on_ready(self):
        """Called when the bot is fully ready"""
        logger.info(f'Bot logged in as {self.user} (ID: {self.user.id})')
        logger.info(f'Connected to {len(self.guilds)} guilds')
        
        # Set bot presence
        await self.change_presence(
            activity=discord.Activity(
                type=discord.ActivityType.listening,
                name="/tts commands"
            )
        )

# Create bot instance
bot = TTSBot()

# Get common languages for autocomplete
COMMON_LANGUAGES = {
    "en": "English",
    "es": "Spanish", 
    "fr": "French",
    "de": "German",
    "it": "Italian",
    "pt": "Portuguese",
    "ru": "Russian",
    "ja": "Japanese",
    "ko": "Korean",
    "zh": "Chinese",
    "ar": "Arabic",
    "hi": "Hindi",
    "pl": "Polish",
    "nl": "Dutch",
    "sv": "Swedish",
    "no": "Norwegian",
    "da": "Danish",
    "fi": "Finnish",
    "tr": "Turkish",
    "el": "Greek"
}

# Language autocomplete
async def language_autocomplete(
    interaction: discord.Interaction,
    current: str,
) -> list[app_commands.Choice[str]]:
    """Autocomplete function for language selection"""
    all_langs = bot.tts.get_supported_languages()
    
    # If user hasn't typed anything, show common languages
    if not current:
        return [
            app_commands.Choice(name=f"{name} ({code})", value=code)
            for code, name in list(COMMON_LANGUAGES.items())[:25]
        ]
    
    # Filter based on what user typed
    current_lower = current.lower()
    matches = []
    
    for code, name in all_langs.items():
        if current_lower in code.lower() or current_lower in name.lower():
            matches.append(app_commands.Choice(
                name=f"{name} ({code})", 
                value=code
            ))
            if len(matches) >= 25:  # Discord limit
                break
    
    return matches

# ============= SLASH COMMANDS =============

@bot.tree.command(name="tts", description="Convert text to speech in English")
@app_commands.describe(
    text="The text to convert to speech",
    slow="Use slower speech for better clarity"
)
async def tts_command(
    interaction: discord.Interaction, 
    text: str,
    slow: bool = False
):
    """Basic TTS command - English only for simplicity"""
    await interaction.response.defer(thinking=True)
    
    try:
        # Generate audio
        audio = await bot.tts.generate_audio(text, "en", slow=slow)
        
        # Create Discord file
        file = discord.File(audio, filename="speech.mp3")
        
        # Create embed
        embed = discord.Embed(
            title="🔊 Text-to-Speech",
            description=f"**Text:** {text[:100]}{'...' if len(text) > 100 else ''}",
            color=discord.Color.green()
        )
        embed.add_field(name="Language", value="English", inline=True)
        embed.add_field(name="Speed", value="Slow" if slow else "Normal", inline=True)
        embed.set_footer(text=f"Requested by {interaction.user.name}")
        
        await interaction.followup.send(embed=embed, file=file)
        
    except Exception as e:
        error_embed = discord.Embed(
            title="❌ TTS Error",
            description=f"Failed to generate audio: {str(e)}",
            color=discord.Color.red()
        )
        await interaction.followup.send(embed=error_embed, ephemeral=True)

@bot.tree.command(name="tts_lang", description="Convert text to speech in any language")
@app_commands.describe(
    text="The text to convert to speech",
    language="Language code (e.g., es for Spanish, fr for French)",
    slow="Use slower speech for better clarity"
)
@app_commands.autocomplete(language=language_autocomplete)
async def tts_lang_command(
    interaction: discord.Interaction,
    text: str,
    language: str,
    slow: bool = False
):
    """TTS with language selection"""
    await interaction.response.defer(thinking=True)
    
    try:
        # Validate language
        if not bot.tts.is_language_supported(language):
            # Try to find close match
            supported = bot.tts.get_supported_languages()
            close_matches = [code for code in supported if language in code]
            
            if close_matches:
                language = close_matches[0]
                await interaction.followup.send(
                    f"📝 Using language code `{language}` instead.",
                    ephemeral=True
                )
            else:
                raise ValueError(f"Language '{language}' not supported")
        
        # Generate audio
        audio = await bot.tts.generate_audio(text, language, slow=slow)
        
        # Get language name
        lang_name = bot.tts.get_language_name(language) or language
        
        # Create Discord file
        file = discord.File(audio, filename=f"speech_{language}.mp3")
        
        # Create embed
        embed = discord.Embed(
            title=f"🔊 Text-to-Speech",
            description=f"**Text:** {text[:100]}{'...' if len(text) > 100 else ''}",
            color=discord.Color.blue()
        )
        embed.add_field(name="Language", value=f"{lang_name} ({language})", inline=True)
        embed.add_field(name="Speed", value="Slow" if slow else "Normal", inline=True)
        embed.set_footer(text=f"Requested by {interaction.user.name}")
        
        await interaction.followup.send(embed=embed, file=file)
        
    except Exception as e:
        error_embed = discord.Embed(
            title="❌ TTS Error",
            description=f"Failed to generate audio: {str(e)}",
            color=discord.Color.red()
        )
        await interaction.followup.send(embed=error_embed, ephemeral=True)

@bot.tree.command(name="tts_languages", description="Show all available TTS languages")
@app_commands.describe(
    search="Search for specific language"
)
async def languages_command(
    interaction: discord.Interaction,
    search: Optional[str] = None
):
    """List available languages"""
    await interaction.response.defer(thinking=True)
    
    all_langs = bot.tts.get_supported_languages()
    
    if search:
        # Filter languages
        search_lower = search.lower()
        filtered = {
            code: name for code, name in all_langs.items()
            if search_lower in code.lower() or search_lower in name.lower()
        }
        
        if not filtered:
            await interaction.followup.send(
                f"❌ No languages found matching '{search}'",
                ephemeral=True
            )
            return
        
        langs_to_show = filtered
        title = f"🌍 Languages matching '{search}'"
    else:
        langs_to_show = dict(list(all_langs.items())[:30])
        title = "🌍 Available TTS Languages"
    
    # Create embed with language list
    embed = discord.Embed(
        title=title,
        description="Use `/tts_lang` to speak in any of these languages:",
        color=discord.Color.blue()
    )
    
    # Format languages in columns
    lang_list = []
    for code, name in langs_to_show.items():
        lang_list.append(f"`{code:4}` - {name}")
    
    # Split into multiple fields if needed
    chunk_size = 20
    chunks = [lang_list[i:i + chunk_size] for i in range(0, len(lang_list), chunk_size)]
    
    for i, chunk in enumerate(chunks[:2]):  # Max 2 fields to avoid too long embed
        field_name = "Languages" if i == 0 else "More Languages"
        embed.add_field(
            name=field_name,
            value="\n".join(chunk),
            inline=False
        )
    
    total_text = f"Showing {len(langs_to_show)} of {len(all_langs)} languages"
    if search:
        total_text += f" (filtered)"
    else:
        total_text += "\nUse `/tts_languages search:term` to filter"
    
    embed.set_footer(text=total_text)
    
    await interaction.followup.send(embed=embed)

@bot.tree.command(name="tts_multi", description="Generate TTS in multiple languages")
@app_commands.describe(
    text="The text to convert to speech",
    languages="Comma-separated language codes (e.g., en,es,fr)"
)
async def tts_multi_command(
    interaction: discord.Interaction,
    text: str,
    languages: str = "en,es,fr"
):
    """Generate the same text in multiple languages"""
    await interaction.response.defer(thinking=True)
    
    # Parse language codes
    lang_codes = [code.strip() for code in languages.split(',')][:5]  # Limit to 5
    
    files = []
    successful = []
    failed = []
    
    for lang_code in lang_codes:
        try:
            # Generate audio for each language
            audio = await bot.tts.generate_audio(text, lang_code)
            lang_name = bot.tts.get_language_name(lang_code) or lang_code
            
            # Create file
            file = discord.File(audio, filename=f"speech_{lang_code}.mp3")
            files.append(file)
            successful.append(f"{lang_name} ({lang_code})")
            
        except Exception as e:
            failed.append(f"{lang_code}: {str(e)}")
            logger.error(f"Failed to generate TTS for {lang_code}: {e}")
    
    if not files:
        await interaction.followup.send(
            "❌ Failed to generate audio in any language.",
            ephemeral=True
        )
        return
    
    # Create embed
    embed = discord.Embed(
        title="🔊 Multi-Language TTS",
        description=f"**Text:** {text[:100]}{'...' if len(text) > 100 else ''}",
        color=discord.Color.purple()
    )
    
    if successful:
        embed.add_field(
            name="✅ Generated",
            value="\n".join(successful),
            inline=False
        )
    
    if failed:
        embed.add_field(
            name="❌ Failed",
            value="\n".join(failed),
            inline=False
        )
    
    embed.set_footer(text=f"Generated {len(successful)} audio files")
    
    await interaction.followup.send(embed=embed, files=files)

@bot.tree.command(name="tts_announce", description="Generate TTS with announcement style")
@app_commands.describe(
    text="The announcement text",
    mention_everyone="Mention @everyone (requires permission)"
)
@app_commands.default_permissions(manage_messages=True)
async def tts_announce_command(
    interaction: discord.Interaction,
    text: str,
    mention_everyone: bool = False
):
    """TTS announcement with special formatting"""
    await interaction.response.defer(thinking=True)
    
    try:
        # Add announcement prefix to text
        announcement_text = f"Attention! {text}"
        
        # Generate audio with slow speed for clarity
        audio = await bot.tts.generate_audio(announcement_text, "en", slow=True)
        
        # Create Discord file
        file = discord.File(audio, filename="announcement.mp3")
        
        # Create embed
        embed = discord.Embed(
            title="📢 Announcement",
            description=text,
            color=discord.Color.gold()
        )
        embed.set_footer(text=f"Announced by {interaction.user.name}")
        
        # Prepare content
        content = "@everyone " if mention_everyone else ""
        
        await interaction.followup.send(
            content=content,
            embed=embed,
            file=file
        )
        
    except Exception as e:
        await interaction.followup.send(
            f"❌ Failed to generate announcement: {str(e)}",
            ephemeral=True
        )

@bot.tree.command(name="tts_help", description="Show how to use the TTS bot")
async def help_command(interaction: discord.Interaction):
    """Help command"""
    embed = discord.Embed(
        title="🤖 TTS Bot Help",
        description="Convert text to speech in multiple languages!",
        color=discord.Color.blue()
    )
    
    commands_info = [
        ("**/tts**", "Convert text to speech in English", "`/tts Hello world!`"),
        ("**/tts_lang**", "Convert text to speech in any language", "`/tts_lang text:Hola language:es`"),
        ("**/tts_languages**", "Show all available languages", "`/tts_languages`"),
        ("**/tts_multi**", "Generate text in multiple languages", "`/tts_multi text:Hello languages:en,es,fr`"),
        ("**/tts_announce**", "Create an announcement (mods only)", "`/tts_announce Important message`"),
        ("**/tts_help**", "Show this help message", "`/tts_help`"),
    ]
    
    for name, desc, example in commands_info:
        embed.add_field(
            name=name,
            value=f"{desc}\nExample: {example}",
            inline=False
        )
    
    embed.add_field(
        name="💡 Tips",
        value=(
            "• Language codes: `en`=English, `es`=Spanish, `fr`=French, etc.\n"
            "• Use the `slow` option for clearer speech\n"
            "• Text limit is 5000 characters\n"
            "• The bot supports 69+ languages!"
        ),
        inline=False
    )
    
    embed.set_footer(text="Need help? Contact the bot developer!")
    
    await interaction.response.send_message(embed=embed, ephemeral=True)

# ============= ERROR HANDLER =============

@bot.tree.error
async def on_app_command_error(
    interaction: discord.Interaction,
    error: app_commands.AppCommandError
):
    """Global error handler for slash commands"""
    if isinstance(error, app_commands.CommandOnCooldown):
        await interaction.response.send_message(
            f"⏰ Command on cooldown. Try again in {error.retry_after:.1f} seconds.",
            ephemeral=True
        )
    elif isinstance(error, app_commands.MissingPermissions):
        await interaction.response.send_message(
            "❌ You don't have permission to use this command.",
            ephemeral=True
        )
    else:
        logger.error(f"Error in command {interaction.command}: {error}")
        
        if interaction.response.is_done():
            await interaction.followup.send(
                "❌ An unexpected error occurred. Please try again later.",
                ephemeral=True
            )
        else:
            await interaction.response.send_message(
                "❌ An unexpected error occurred. Please try again later.",
                ephemeral=True
            )

# ============= SYNC COMMAND (OWNER ONLY) =============

@bot.command()
@commands.is_owner()
async def sync(ctx: commands.Context, scope: Literal["global", "guild"] = "guild"):
    """Sync slash commands (bot owner only)
    Usage: !sync global  (sync everywhere, takes up to 1 hour)
           !sync guild   (sync to current guild only, instant)
    """
    if scope == "global":
        synced = await bot.tree.sync()
        await ctx.send(f"✅ Synced {len(synced)} commands globally.")
    else:
        bot.tree.copy_global_to(guild=ctx.guild)
        synced = await bot.tree.sync(guild=ctx.guild)
        await ctx.send(f"✅ Synced {len(synced)} commands to this guild.")

# ============= RUN THE BOT =============

def main():
    """Main function to run the bot"""
    import os
    from dotenv import load_dotenv
    
    # Load environment variables
    load_dotenv()
    
    # Get token from environment variable or ask for it
    token = "MTQxMDY0NDQ3MDc4OTA0NjM1NA.GFdtdZ.e_rK_2ViDRVX0EVapL2hJpUkEdHJsreCdkXjQI"    
    if not token:
        print("=" * 50)
        print("Discord TTS Bot Setup")
        print("=" * 50)
        print("\nNo token found in environment variables.")
        print("Please enter your bot token (it will not be displayed):")
        token = input("Token: ").strip()
        
        if not token:
            print("❌ No token provided. Exiting...")
            return
        
        # Optionally save to .env file
        save = input("\nSave token to .env file? (y/n): ").lower().strip()
        if save == 'y':
            with open('.env', 'w') as f:
                f.write(f"DISCORD_BOT_TOKEN={token}\n")
            print("✅ Token saved to .env file")
    
    print("\n🚀 Starting bot...")
    print("After bot starts, use !sync guild in a server to enable slash commands")
    print("Press Ctrl+C to stop the bot\n")
    
    try:
        bot.run(token)
    except discord.LoginFailure:
        print("❌ Invalid token! Please check your bot token.")
    except KeyboardInterrupt:
        print("\n👋 Bot stopped by user")
    except Exception as e:
        print(f"❌ An error occurred: {e}")

if __name__ == "__main__":
    main()
