import asyncio
import io
import logging

import aiohttp
import discord
from discord.ext import commands

from config.settings import settings
from image_gen.fooocus_client import FooocusClient
from image_gen.prompt_enhancer import PromptEnhancer
from llm.client import LLMClient
from llm.prompt_builder import PromptBuilder
from llm.response_parser import ResponseParser
from memory.chroma_store import ChromaStore
from memory.episodic import EpisodicMemory
from memory.observer import Observer
from memory.profile_manager import ProfileManager

logger = logging.getLogger(__name__)

IMAGE_MIME_TYPES = {"image/png", "image/jpeg", "image/gif", "image/webp"}


class ChatCog(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self.llm = LLMClient()
        self.parser = ResponseParser()
        self.prompt_builder = PromptBuilder()
        self.chroma = ChromaStore()
        self.episodic = EpisodicMemory(self.chroma)
        self.profiles = ProfileManager()
        self.fooocus = FooocusClient()
        self.enhancer = PromptEnhancer()
        self.observer = Observer(self.llm, self.episodic, self.profiles)
        self._locks: dict[int, asyncio.Lock] = {}

    def _get_lock(self, user_id: int) -> asyncio.Lock:
        if user_id not in self._locks:
            self._locks[user_id] = asyncio.Lock()
        return self._locks[user_id]

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message) -> None:
        if message.author.bot:
            return
        if not message.guild:
            return

        # Respond when mentioned or in DMs
        if self.bot.user not in message.mentions and not isinstance(
            message.channel, discord.DMChannel
        ):
            return

        async with self._get_lock(message.author.id):
            await self._handle_message(message)

    async def _handle_message(self, message: discord.Message) -> None:
        user_id = message.author.id
        display_name = message.author.display_name

        try:
            # 1. Load profile and query episodic memory
            profile = self.profiles.load(user_id, display_name=display_name)
            content = message.content.replace(f"<@{self.bot.user.id}>", "").strip()
            if not content and not message.attachments:
                content = "Hey!"

            memories = self.episodic.query_relevant(user_id, content)

            # 2. Extract image attachments
            attachments = await self._extract_attachments(message)

            # 3. Build prompt
            messages = self.prompt_builder.build(
                profile=profile,
                episodic_memories=memories,
                user_message=content,
                attachments=attachments,
            )

            # 4. Call LLM with typing indicator
            async with message.channel.typing():
                raw_response = await self.llm.chat_completion(messages)

            # 5. Parse response
            parsed = self.parser.parse(raw_response)

            # 6. Store in episodic memory
            self.episodic.store(user_id, content, parsed.text, parsed.internal_mood)

            # 7. Update profile mood
            profile.current_mood = parsed.internal_mood
            self.profiles.save(profile)

            # 8. Handle memory update
            if parsed.memory_update:
                self.profiles.add_memory_note(user_id, parsed.memory_update)

            # 9. Dispatch response
            if parsed.type == "image_request":
                await self._handle_image_response(message, parsed)
            else:
                await self._send_text(message, parsed.text)

            # 10. Check observer interval
            turn_count = self.profiles.increment_turns(user_id)
            if turn_count % settings.observer_interval == 0:
                asyncio.create_task(self.observer.run_observation(user_id))

        except Exception:
            logger.exception("Error handling message from %s", user_id)
            await message.reply(
                "Sorry, I got a bit lost in my thoughts. Could you try again?",
                mention_author=False,
            )

    async def _handle_image_response(
        self, message: discord.Message, parsed
    ) -> None:
        profile = self.profiles.load(message.author.id)

        # Send text first
        if parsed.text:
            await self._send_text(message, parsed.text)

        # Generate image
        try:
            enhanced_prompt = self.enhancer.enhance(
                parsed.fooocus_prompt, profile.relationship_score
            )
            async with message.channel.typing():
                image_bytes = await self.fooocus.generate(enhanced_prompt)

            file = discord.File(io.BytesIO(image_bytes), filename="luna.png")
            await message.reply(file=file, mention_author=False)

        except Exception:
            logger.exception("Image generation failed")
            await message.reply(
                "*adjusts her dark lace choker* My camera seems to be acting up... "
                "maybe next time? 🖤",
                mention_author=False,
            )

    async def _send_text(self, message: discord.Message, text: str) -> None:
        # Discord has a 2000 char limit
        if len(text) <= 2000:
            await message.reply(text, mention_author=False)
        else:
            chunks = [text[i : i + 2000] for i in range(0, len(text), 2000)]
            for chunk in chunks:
                await message.reply(chunk, mention_author=False)

    async def _extract_attachments(
        self, message: discord.Message
    ) -> list[tuple[str, bytes]] | None:
        if not message.attachments:
            return None

        results = []
        for att in message.attachments:
            if att.content_type and att.content_type in IMAGE_MIME_TYPES:
                try:
                    data = await att.read()
                    results.append((att.content_type, data))
                except Exception:
                    logger.warning("Failed to read attachment %s", att.filename)

        return results or None


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(ChatCog(bot))
