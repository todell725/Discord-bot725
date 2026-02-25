import asyncio
import io
import logging
from collections import OrderedDict

import discord
from discord.ext import commands

from config.settings import settings
from image_gen.prompt_enhancer import PromptEnhancer
from llm.prompt_builder import PromptBuilder
from llm.response_parser import ResponseParser
from memory.conversation_history import ConversationHistory

logger = logging.getLogger(__name__)

IMAGE_MIME_TYPES = {"image/png", "image/jpeg", "image/gif", "image/webp"}
MAX_LOCKS = 1000


class ChatCog(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        # Use shared services from bot instance (set up by client.py)
        self.llm = bot.shared_llm
        self.profiles = bot.shared_profiles
        self.chroma = bot.shared_chroma
        self.episodic = bot.shared_episodic
        self.fooocus = bot.shared_fooocus
        self.observer = bot.shared_observer

        self.parser = ResponseParser()
        self.prompt_builder = PromptBuilder()
        self.enhancer = PromptEnhancer()
        self.conversation_history = ConversationHistory()
        self._locks: OrderedDict[int, asyncio.Lock] = OrderedDict()
        self._observer_tasks: set[asyncio.Task] = set()

    def _get_lock(self, user_id: int) -> asyncio.Lock:
        if user_id in self._locks:
            self._locks.move_to_end(user_id)
            return self._locks[user_id]
        lock = asyncio.Lock()
        self._locks[user_id] = lock
        # Evict oldest locks when over capacity
        while len(self._locks) > MAX_LOCKS:
            self._locks.popitem(last=False)
        return lock

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message) -> None:
        if message.author.bot:
            return

        is_dm = isinstance(message.channel, discord.DMChannel)

        # In guilds, only respond when mentioned; in DMs, always respond
        if not is_dm:
            if self.bot.user not in message.mentions:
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

            # 3. Get recent conversation history
            history = self.conversation_history.get_messages(user_id)

            # 4. Build prompt (now with conversation history)
            messages = self.prompt_builder.build(
                profile=profile,
                episodic_memories=memories,
                user_message=content,
                conversation_history=history,
                attachments=attachments,
            )

            # 5. Call LLM with typing indicator
            async with message.channel.typing():
                raw_response = await self.llm.chat_completion(messages)

            # 6. Parse response
            parsed = self.parser.parse(raw_response)

            # 7. Store in episodic memory + conversation history
            self.episodic.store(user_id, content, parsed.text, parsed.internal_mood)
            self.conversation_history.add_exchange(user_id, content, parsed.text)

            # 8. Batch profile updates (mood + memory_update + turn count) into a single save
            profile.current_mood = parsed.internal_mood
            profile.turn_count += 1
            if parsed.memory_update:
                profile.memory_notes.append(parsed.memory_update)
                from memory.profile_manager import MAX_MEMORY_NOTES
                if len(profile.memory_notes) > MAX_MEMORY_NOTES:
                    profile.memory_notes = profile.memory_notes[-MAX_MEMORY_NOTES:]
            self.profiles.save(profile)

            # 9. Dispatch response
            if parsed.type == "image_request":
                await self._handle_image_response(message, parsed)
            else:
                await self._send_text(message, parsed.text)

            # 10. Check observer interval (track the task for clean shutdown)
            if profile.turn_count % settings.observer_interval == 0:
                task = asyncio.create_task(self.observer.run_observation(user_id))
                self._observer_tasks.add(task)
                task.add_done_callback(self._observer_tasks.discard)

        except Exception:
            logger.exception("Error handling message from %s", user_id)
            await message.reply(
                "Sorry, I got a bit lost in my thoughts. Could you try again?",
                mention_author=False,
            )

    async def cog_unload(self) -> None:
        """Cancel pending observer tasks on shutdown."""
        for task in self._observer_tasks:
            task.cancel()
        if self._observer_tasks:
            await asyncio.gather(*self._observer_tasks, return_exceptions=True)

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
