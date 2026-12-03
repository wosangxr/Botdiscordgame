from dataclasses import dataclass
from io import BytesIO
import discord
from discord import app_commands
from discord.ext import commands


@dataclass
class PendingImageUpload:
    account_id: int
    account_name: str
    chick_id: str
    channel_id: int


class AddTextModal(discord.ui.Modal, title="📝 เพิ่มข้อความเข้าบัญชี"):
    note_input = discord.ui.TextInput(
        label="ข้อความ / รายละเอียดที่ต้องการบันทึก",
        style=discord.TextStyle.paragraph,
        placeholder="เช่น มีทอง 15,000 | ยาแดง 200 ขวด | เก็บไว้ช่อง 2",
        required=True,
        max_length=1500,
    )

    def __init__(self, cog: "AccountsCog", account_id: int, account_name: str, chick_id: str) -> None:
        super().__init__()
        self.cog = cog
        self.account_id = account_id
        self.account_name = account_name
        self.chick_id = chick_id

    async def on_submit(self, interaction: discord.Interaction) -> None:
        if interaction.user.id != self.cog.bot.config.owner_id:
            await interaction.response.send_message("⛔ คุณไม่มีสิทธิ์ใช้งานคำสั่งนี้", ephemeral=True)
            return

        record = await self.cog.bot.db.add_text_record(
            account_id=self.account_id,
            content=self.note_input.value,
        )

        embed = discord.Embed(
            title="✅ บันทึกข้อความเรียบร้อย",
            color=discord.Color.green(),
        )
        embed.add_field(name="📁 ชื่อบัญชี", value=self.account_name, inline=True)
        embed.add_field(name="🐣 ไอดีไก่", value=self.chick_id, inline=True)
        embed.add_field(name="📝 ข้อความที่บันทึก", value=record["content"], inline=False)
        embed.set_footer(text=f"รหัสบันทึก #{record['id']} • กด 'ปิดข้อความ' ด้านล่างได้เมื่อดูเสร็จ")

        await interaction.response.send_message(embed=embed, ephemeral=True)


class CancelImageUploadView(discord.ui.View):
    def __init__(self, cog: "AccountsCog", owner_id: int) -> None:
        super().__init__(timeout=None)
        self.cog = cog
        self.owner_id = owner_id

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.owner_id:
            await interaction.response.send_message("⛔ คุณไม่มีสิทธิ์กดปุ่มนี้", ephemeral=True)
            return False
        return True

    @discord.ui.button(label="ยกเลิกการรอรับรูป", style=discord.ButtonStyle.danger, emoji="❌")
    async def cancel_button(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        self.cog.pending_uploads.pop(interaction.user.id, None)
        embed = discord.Embed(
            title="❌ ยกเลิกการอัปโหลดรูปแล้ว",
            description="คุณสามารถกดปิดข้อความนี้ หรือเรียกใช้ `/บัญชี` ใหม่ได้ตลอดเวลา",
            color=discord.Color.red(),
        )
        await interaction.response.edit_message(embed=embed, view=None)


class AccountAddChoiceView(discord.ui.View):
    def __init__(self, cog: "AccountsCog", account_id: int, account_name: str, chick_id: str) -> None:
        super().__init__(timeout=300)
        self.cog = cog
        self.account_id = account_id
        self.account_name = account_name
        self.chick_id = chick_id

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.cog.bot.config.owner_id:
            await interaction.response.send_message("⛔ คุณไม่มีสิทธิ์กดปุ่มนี้", ephemeral=True)
            return False
        return True

    @discord.ui.button(label="พิมพ์ข้อความ", style=discord.ButtonStyle.success, emoji="📝")
    async def add_text_button(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        modal = AddTextModal(
            cog=self.cog,
            account_id=self.account_id,
            account_name=self.account_name,
            chick_id=self.chick_id,
        )
        await interaction.response.send_modal(modal)

    @discord.ui.button(label="เพิ่มรูป", style=discord.ButtonStyle.primary, emoji="🖼️")
    async def add_image_button(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        if interaction.channel_id is None:
            await interaction.response.send_message("⚠️ ไม่สามารถระบุห้องแชตได้", ephemeral=True)
            return

        self.cog.pending_uploads[interaction.user.id] = PendingImageUpload(
            account_id=self.account_id,
            account_name=self.account_name,
            chick_id=self.chick_id,
            channel_id=interaction.channel_id,
        )

        embed = discord.Embed(
            title="🖼️ รอรับรูปภาพ (ไม่จำกัดเวลา)",
            description=(
                f"ส่งรูปภาพลงในห้องแชตนี้ได้เลยเมื่อพร้อม ระบบจะบันทึกเข้า:\n"
                f"• **บัญชี:** `{self.account_name}`\n"
                f"• **ไอดีไก่:** `{self.chick_id}`\n\n"
                f"*(หากต้องการยกเลิก กดปุ่มด้านล่างได้ทันที)*"
            ),
            color=discord.Color.blurple(),
        )
        await interaction.response.edit_message(
            embed=embed,
            view=CancelImageUploadView(cog=self.cog, owner_id=self.cog.bot.config.owner_id),
        )


class AccountsCog(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self.pending_uploads: dict[int, PendingImageUpload] = {}

    def _is_owner(self, interaction: discord.Interaction) -> bool:
        return interaction.user.id == self.bot.config.owner_id

    async def account_name_autocomplete(
        self,
        interaction: discord.Interaction,
        current: str,
    ) -> list[app_commands.Choice[str]]:
        if not self._is_owner(interaction):
            return []
        names = await self.bot.db.autocomplete_account_names(current)
        return [app_commands.Choice(name=name, value=name) for name in names]

    async def chick_id_autocomplete(
        self,
        interaction: discord.Interaction,
        current: str,
    ) -> list[app_commands.Choice[str]]:
        if not self._is_owner(interaction):
            return []
        selected_account = getattr(interaction.namespace, "ชื่อบัญชี", "") or ""
        chick_ids = await self.bot.db.autocomplete_chick_ids(selected_account, current)
        return [app_commands.Choice(name=cid, value=cid) for cid in chick_ids]

    @app_commands.command(name="บัญชี", description="เลือกบัญชีและไอดีไก่เพื่อเพิ่มข้อความหรือรูปภาพ")
    @app_commands.describe(
        ชื่อบัญชี="เลือกชื่อบัญชีที่มีอยู่ในระบบ",
        ไอดีไก่="เลือกไอดีไก่ภายใต้บัญชีนั้น",
        หัวข้อ="เลือกการทำงานที่ต้องการ",
    )
    @app_commands.autocomplete(
        ชื่อบัญชี=account_name_autocomplete,
        ไอดีไก่=chick_id_autocomplete,
    )
    @app_commands.choices(
        หัวข้อ=[
            app_commands.Choice(name="เพิ่ม", value="add"),
        ]
    )
    async def account_command(
        self,
        interaction: discord.Interaction,
        ชื่อบัญชี: str,
        ไอดีไก่: str,
        หัวข้อ: app_commands.Choice[str],
    ) -> None:
        if not self._is_owner(interaction):
            await interaction.response.send_message("⛔ คำสั่งนี้ใช้ได้เฉพาะเจ้าของบอทเท่านั้น", ephemeral=True)
            return

        account = await self.bot.db.get_account(ชื่อบัญชี, ไอดีไก่)
        if account is None:
            embed = discord.Embed(
                title="❌ ไม่พบข้อมูลบัญชีนี้",
                description=(
                    f"ไม่พบบัญชี **{ชื่อบัญชี}** / ไอดีไก่ **{ไอดีไก่}** ในระบบ\n"
                    f"กรุณาใช้คำสั่ง `/เพิ่มข้อมูล` เพื่อลงทะเบียนก่อนครับ"
                ),
                color=discord.Color.red(),
            )
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        if หัวข้อ.value == "add":
            embed = discord.Embed(
                title="➕ เลือกรูปแบบข้อมูลที่จะเพิ่ม",
                description="กรุณากดปุ่มด้านล่างเพื่อเลือกว่าจะ **พิมพ์ข้อความ** หรือ **เพิ่มรูปภาพ**",
                color=discord.Color.green(),
            )
            embed.add_field(name="📁 ชื่อบัญชี", value=account["account_name"], inline=True)
            embed.add_field(name="🐣 ไอดีไก่", value=account["chick_id"], inline=True)
            embed.set_footer(text="ข้อความนี้เห็นเฉพาะคุณ • กด 'ปิดข้อความ' ได้เมื่อเสร็จ")

            view = AccountAddChoiceView(
                cog=self,
                account_id=account["id"],
                account_name=account["account_name"],
                chick_id=account["chick_id"],
            )
            await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

    @app_commands.command(name="เพิ่มข้อมูล", description="เพิ่มชื่อบัญชีและชื่อไอดีไก่ใหม่เข้าสู่ฐานข้อมูล")
    @app_commands.describe(
        ชื่อบัญชี="พิมพ์ชื่อบัญชีที่ต้องการสร้าง",
        ชื่อไอดี="พิมพ์ชื่อไอดีไก่ภายใต้บัญชีนี้",
    )
    async def add_account_command(
        self,
        interaction: discord.Interaction,
        ชื่อบัญชี: str,
        ชื่อไอดี: str,
    ) -> None:
        if not self._is_owner(interaction):
            await interaction.response.send_message("⛔ คำสั่งนี้ใช้ได้เฉพาะเจ้าของบอทเท่านั้น", ephemeral=True)
            return

        clean_account = ชื่อบัญชี.strip()
        clean_chick = ชื่อไอดี.strip()
        if not clean_account or not clean_chick:
            await interaction.response.send_message("⚠️ กรุณาระบุทั้งชื่อบัญชีและชื่อไอดีให้ครบถ้วน", ephemeral=True)
            return

        created, row = await self.bot.db.create_account(clean_account, clean_chick)

        if created:
            embed = discord.Embed(
                title="✅ เพิ่มข้อมูลบัญชีเรียบร้อย",
                color=discord.Color.green(),
            )
            embed.add_field(name="📁 ชื่อบัญชี", value=row["account_name"], inline=True)
            embed.add_field(name="🐣 ชื่อไอดี", value=row["chick_id"], inline=True)
            embed.set_footer(text="สามารถเรียกใช้ในคำสั่ง /บัญชี ได้ทันที")
        else:
            embed = discord.Embed(
                title="ℹ️ มีข้อมูลนี้อยู่ในระบบแล้ว",
                description="ไม่ต้องเพิ่มซ้ำ สามารถเลือกใช้งานผ่าน `/บัญชี` ได้เลยครับ",
                color=discord.Color.gold(),
            )
            embed.add_field(name="📁 ชื่อบัญชี", value=row["account_name"], inline=True)
            embed.add_field(name="🐣 ชื่อไอดี", value=row["chick_id"], inline=True)

        await interaction.response.send_message(embed=embed, ephemeral=True)

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message) -> None:
        if message.author.bot:
            return
        if message.author.id != self.bot.config.owner_id:
            return

        pending = self.pending_uploads.get(message.author.id)
        if pending is None or message.channel.id != pending.channel_id:
            return

        image_attachments = [
            att for att in message.attachments
            if (att.content_type and att.content_type.startswith("image/"))
            or att.filename.lower().endswith((".png", ".jpg", ".jpeg", ".gif", ".webp"))
        ]
        if not image_attachments:
            return

        # Clear pending state once we receive a valid image
        self.pending_uploads.pop(message.author.id, None)
        attachment = image_attachments[0]

        stored_url = attachment.url
        stored_message_id: int | None = message.id

        # If IMAGE_CHANNEL_ID is configured, archive the image there so the link persists cleanly
        image_channel_id = self.bot.config.image_channel_id
        if image_channel_id is not None:
            target_channel = self.bot.get_channel(image_channel_id)
            if target_channel is None:
                try:
                    target_channel = await self.bot.fetch_channel(image_channel_id)
                except discord.HTTPException:
                    target_channel = None

            if isinstance(target_channel, discord.abc.Messageable):
                data = await attachment.read()
                file = discord.File(BytesIO(data), filename=attachment.filename)
                archive_msg = await target_channel.send(
                    content=f"📁 `{pending.account_name}` | 🐣 `{pending.chick_id}`",
                    file=file,
                )
                if archive_msg.attachments:
                    stored_url = archive_msg.attachments[0].url
                    stored_message_id = archive_msg.id
                # Remove the temporary upload message from the chat if bot has permission
                if message.channel.id != image_channel_id:
                    try:
                        await message.delete()
                    except discord.HTTPException:
                        pass

        record = await self.bot.db.add_image_record(
            account_id=pending.account_id,
            image_url=stored_url,
            image_message_id=stored_message_id,
            caption=message.content or "",
        )

        embed = discord.Embed(
            title="✅ บันทึกรูปภาพเรียบร้อย",
            color=discord.Color.green(),
        )
        embed.add_field(name="📁 ชื่อบัญชี", value=pending.account_name, inline=True)
        embed.add_field(name="🐣 ไอดีไก่", value=pending.chick_id, inline=True)
        if record["content"]:
            embed.add_field(name="💬 หมายเหตุ", value=record["content"], inline=False)
        embed.set_image(url=stored_url)
        embed.set_footer(text=f"รหัสบันทึก #{record['id']}")

        await message.channel.send(embed=embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(AccountsCog(bot))
