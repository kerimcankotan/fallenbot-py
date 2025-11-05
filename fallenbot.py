import os 
import discord
from discord.ext import commands
from discord import app_commands
from dotenv import load_dotenv
import sqlite3
import yt_dlp
import asyncio
from collections import deque

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

#waterygraves(ingame)

SONG_QUEUE = {}

#bannedniggas

profanity = []

def create_user_table():
    connection = sqlite3.connect(f"{BASE_DIR}\\user_warnings.db")
    cursor = connection.cursor()
    
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS user_per_guild (
            "user_id" INTEGER,
            "warning_count" INTEGER,
            "guild_id" INTEGER,
            PRIMARY KEY ("user_id", "guild_id")
        )
    ''')

    connection.commit()
    connection.close()

create_user_table()

#babarooowwwlll

def increase_and_get_warnings(user_id: int, guild_id: int):
    connection = sqlite3.connect(f"{BASE_DIR}\\user_warnings.db")
    cursor = connection.cursor()

    cursor.execute("""
        SELECT warning_count 
        FROM user_per_guild
        WHERE (user_id = ?) AND (guild_id = ?);
    """, (user_id, guild_id))

    result = cursor.fetchone()

    if result == None:
        cursor.execute("""
            INSERT INTO user_per_guild (user_id, warning_count, guild_id)
            VALUES (?, 1, ?);
        """, (user_id, guild_id))

        connection.commit()
        connection.close()  
        return 1
    cursor.execute("""
        UPDATE user_per_guild
        SET warning_count = ?
        WHERE (user_id = ?) AND (guild_id = ?);
    """, (result[0] + 1, user_id, guild_id))
    connection.commit()
    connection.close()
    return result[0] + 1
   

async def search_ytdlp_async(query, ydL_opts):
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(None, lambda: _extract(query, ydL_opts))

def _extract(query, ydl_opts):
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        return ydl.extract_info(query, download=False)


#webiwabo

load_dotenv()
TOKEN = os.getenv('TOKEN')

intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix='!', intents=intents)

@bot.event
async def on_ready():
    await bot.tree.sync()

    print(f'Logged in as {bot.user.name}')

#adminkeepthisfuckingniggerawayfromthisserver

@bot.event
async def on_message(msg):
    if msg.author.id != bot.user.id:
        for term in profanity:
            if term in msg.content.lower():
                num_warnings = increase_and_get_warnings(msg.author.id, msg.guild.id)

                if num_warnings >= 3:
                    await msg.guild.ban(msg.author, reason="Exceeded warning limit for profanity.")
                    await msg.channel.send(f"{msg.author.mention} has been banned for repeated use of profanity.")
                else:
                    await msg.channel.send(
                        f"Warning {num_warnings}/3: {msg.author.mention}, If you reach 3 warnings, you will be banned"
                    )

                    await msg.delete()
                    
                break

    await bot.process_commands(msg)

#hellonigga

@bot.tree.command(name="greet", description="Sends a greeting to the user.")
async def greet(interaction: discord.Interaction):
    username = interaction.user.name
    await interaction.response.send_message(f"Hello there, {username}")

#ihateniggers

@bot.tree.command(name="play", description="Play a song or add it to the queue.")
@app_commands.describe(song_query="Search Query")
async def play(interaction: discord.Interaction, song_query: str):
    await interaction.response.defer()

    voice_channel = interaction.user.voice.channel

    if voice_channel is None:
        await interaction.followup.send("You need to be in a voice channel to play music.")
        return
    
    voice_client = interaction.guild.voice_client

    if voice_client is None:
        voice_client = await voice_channel.connect()
    elif voice_channel != voice_client.channel:
        await voice_client.move_to(voice_channel)

    ydl_options = {
        "format": "bestaudio[abr<=96]/bestaudio",
        "noplaylist": True,
        "youtube_include_dash_manifest": False,
        "youtube_include_hls_manifest": False,
    }

    query = "ytsearch1: " + song_query
    results = await search_ytdlp_async(query, ydl_options)
    track = results.get("entries", [])

    if track is None:
        await interaction.followup.send("No results found for your query.")
        return
    
    first_track = track[0]
    audio_url = first_track['url']
    title = first_track.get('title', 'Untitled')

    guild_id = str(interaction.guild.id)
    if SONG_QUEUE.get(guild_id) is None:
        SONG_QUEUE[guild_id] = deque()
        
    SONG_QUEUE[guild_id].append((audio_url, title))

    if voice_client.is_playing():
        await interaction.followup.send(f"Added to queue: **{title}**")
    else:
        await interaction.followup.send(f"Now playing: **{title}**")
        await play_next_song(voice_client, guild_id, interaction.channel)

@bot.tree.command(name="skip", description="Skip the current song.")
async def skip(interaction: discord.Interaction):
    if interaction.guild.voice_client and (interaction.guild.voice_client.is_playing() or interaction.guild.voice_client.is_paused()):
        interaction.guild.voice_client.stop()
        await interaction.response.send_message("Skipped the current song.")
    else:
        await interaction.response.send_message("No song is currently playing.")


@bot.tree.command(name="pause", description="Pause the currently playing song.")
async def pause(interaction: discord.Interaction):
    voice_client = interaction.guild.voice_client

    # Check if the bot is in a voice channel
    if voice_client is None:
        return await interaction.response.send_message("I'm not in a voice channel.")

    # Check if something is actually playing
    if not voice_client.is_playing():
        return await interaction.response.send_message("Nothing is currently playing.")
    
    # Pause the track
    voice_client.pause()
    await interaction.response.send_message("Playback paused!")


@bot.tree.command(name="resume", description="Resume the currently paused song.")
async def resume(interaction: discord.Interaction):
    voice_client = interaction.guild.voice_client

    # Check if the bot is in a voice channel
    if voice_client is None:
        return await interaction.response.send_message("I'm not in a voice channel.")

    # Check if it's actually paused
    if not voice_client.is_paused():
        return await interaction.response.send_message("I'm not paused right now.")
    
    # Resume playback
    voice_client.resume()
    await interaction.response.send_message("Playback resumed!")


@bot.tree.command(name="stop", description="Stop playback and clear the queue.")
async def stop(interaction: discord.Interaction):
    await interaction.response.defer()
    voice_client = interaction.guild.voice_client

    # Check if the bot is in a voice channel
    if not voice_client or not voice_client.is_connected():
        await interaction.followup.send("I'm not in a voice channel.")
        return

    # Clear the guild's queue
    guild_id_str = str(interaction.guild_id)
    if guild_id_str in SONG_QUEUE:
        SONG_QUEUE[guild_id_str].clear()

    # If something is playing or paused, stop it
    if voice_client.is_playing() or voice_client.is_paused():
        voice_client.stop()




async def play_next_song(voice_client, guild_id, channel):
    if SONG_QUEUE[guild_id]:
        audio_url, title = SONG_QUEUE[guild_id].popleft()
        
        ffmpeg_options = {
            'before_options': '-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5',
            'options': '-vn'
        }

        source = discord.FFmpegPCMAudio(audio_url, **ffmpeg_options, executable="bin\\ffmpeg\\ffmpeg.exe")

        def after_playing(error):
            if error:
                print(f"Error playing {title}: {error}")
            # Automatically continue playing the next song after the song ends
            fut = asyncio.run_coroutine_threadsafe(play_next_song(voice_client, guild_id, channel), bot.loop)
            try:
                fut.result()
            except Exception as e:
                print(f"Error in after_playing: {e}")

        voice_client.play(source, after=after_playing)
        await channel.send(f"Now playing: {title}")
    else:
        
        await voice_client.disconnect()


#youngflyonthetrackniggersniggersniggers


bot.run('TOKEN')
#buh bye