import discord
import os
import asyncio
from dotenv import load_dotenv
from groq import Groq
import edge_tts

load_dotenv()

intents = discord.Intents.default()
intents.message_content = True
client = discord.Client(intents=intents)
groq_client = Groq(api_key=os.getenv("GROQ_API_KEY"))

historiales = {}

# Voces disponibles:
# es-MX-DaliaNeural  → mujer mexicana
# es-MX-JorgeNeural  → hombre mexicano
VOZ_ES = "es-CU-ManuelNeural"
VOZ_EN = "en-US-AnaNeural"

SYSTEM_PROMPT = """Eres un asistente útil dentro de un servidor de Discord.
Responde de forma clara y concisa. Responde en el mismo idioma que el usuario te escriba.
Evita usar markdown, asteriscos, emojis o símbolos especiales ya que tus respuestas se leerán en voz alta.
Máximo 3 oraciones por respuesta para que el audio no sea muy largo."""

@client.event
async def on_ready():
    print(f"✅ Bot conectado como {client.user}")

@client.event
async def on_message(message):
    if message.author == client.user:
        return

    user_id = str(message.author.id)

    if message.content.startswith("!join"):
        if message.author.voice:
            canal = message.author.voice.channel
            await canal.connect()
            await message.channel.send(f"✅ Me uní a **{canal.name}**")
        else:
            await message.channel.send("❌ Primero únete a un canal de voz.")

    elif message.content.startswith("!leave"):
        if message.guild.voice_client:
            await message.guild.voice_client.disconnect()
            await message.channel.send("👋 Salí del canal de voz.")
        else:
            await message.channel.send("❌ No estoy en ningún canal de voz.")

    elif message.content.startswith("!tts "):
        pregunta = message.content[5:].strip()
        voice_client = message.guild.voice_client

        if not voice_client:
            await message.channel.send("❌ Usa `!join` primero.")
            return

        await responder_con_voz(message, user_id, pregunta, voice_client)

    elif message.content.startswith("!ask "):
        pregunta = message.content[5:].strip()
        await responder_texto(message, user_id, pregunta)

    elif message.content.startswith("!reset"):
        historiales.pop(user_id, None)
        await message.channel.send("🔄 Historial reiniciado.")

    elif message.content.startswith("!help"):
        ayuda = (
            "**Comandos disponibles:**\n"
            "`!join` — El bot se une a tu canal de voz\n"
            "`!leave` — El bot sale del canal de voz\n"
            "`!tts <pregunta>` — Pregunta a la IA y la lee en voz alta\n"
            "`!ask <pregunta>` — Respuesta solo escrita\n"
            "`!reset` — Borra tu historial\n"
            "`!help` — Muestra este mensaje\n"
        )
        await message.channel.send(ayuda)


async def obtener_respuesta_ia(user_id, pregunta):
    if user_id not in historiales:
        historiales[user_id] = []

    historiales[user_id].append({"role": "user", "content": pregunta})

    respuesta = groq_client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT}
        ] + historiales[user_id],
        max_tokens=512,
        temperature=0.7
    )

    texto = respuesta.choices[0].message.content
    historiales[user_id].append({"role": "assistant", "content": texto})
    return texto


async def responder_texto(message, user_id, pregunta):
    async with message.channel.typing():
        try:
            texto = await obtener_respuesta_ia(user_id, pregunta)
            if len(texto) > 2000:
                for i in range(0, len(texto), 2000):
                    await message.channel.send(texto[i:i+2000])
            else:
                await message.channel.send(texto)
        except Exception as e:
            await message.channel.send(f"❌ Error: {e}")


async def responder_con_voz(message, user_id, pregunta, voice_client):
    async with message.channel.typing():
        try:
            texto = await obtener_respuesta_ia(user_id, pregunta)
            await message.channel.send(f"🤖 {texto}")

            # Detectar idioma
            palabras_ingles = ["the", "is", "are", "what", "how", "why", "when", "where", "who"]
            voz = VOZ_EN if any(p in pregunta.lower().split() for p in palabras_ingles) else VOZ_ES

            # Generar audio con Edge TTS
            archivo = f"tts_{user_id}.mp3"
            communicate = edge_tts.Communicate(texto, voz)
            await communicate.save(archivo)

            # Detener audio anterior
            if voice_client.is_playing():
                voice_client.stop()
                await asyncio.sleep(0.5)

            # Reproducir
            def after_play(error):
                if error:
                    print(f"[ERROR] {error}")
                if os.path.exists(archivo):
                    os.remove(archivo)

            voice_client.play(
                discord.FFmpegPCMAudio(archivo, executable="ffmpeg"),
                after=after_play
            )

        except Exception as e:
            print(f"[ERROR] {e}")
            await message.channel.send(f"❌ Error: {e}")


client.run(os.getenv("DISCORD_TOKEN"))