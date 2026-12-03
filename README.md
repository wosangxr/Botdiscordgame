# Game Inventory Bot (เวอร์ชันทดลอง v0.1)

บอท Discord ส่วนตัวสำหรับจัดการข้อมูลตัวละครรอง (ตัวไก่) เชื่อมต่อฐานข้อมูล **Neon (PostgreSQL)**

## คำสั่งที่มีในเวอร์ชันนี้
1. **`/บัญชี`** — เลือก `ชื่อบัญชี` (Autocomplete) → `ไอดีไก่` (Autocomplete) → `หัวข้อ: เพิ่ม`
   - ตอบกลับแบบเห็นเฉพาะคุณ (`ephemeral`) พร้อมปุ่ม:
     - **`[📝 พิมพ์ข้อความ]`**: เปิด Modal พิมพ์ข้อความบันทึกลง Neon
     - **`[🖼️ เพิ่มรูป]`**: รอรับรูปภาพในแชตแบบไม่จำกัดเวลา (พร้อมปุ่ม `[❌ ยกเลิก]`)
2. **`/เพิ่มข้อมูล`** — พิมพ์ `ชื่อบัญชี` และ `ชื่อไอดี` เพื่อลงทะเบียนเข้า Neon

---

## วิธีตั้งค่าและรันใช้งาน

### 1. สร้างบอทใน Discord Developer Portal
1. ไปที่ [Discord Developer Portal](https://discord.com/developers/applications) → กด **New Application**
2. ไปที่แท็บ **Bot**:
   - กด **Reset Token** แล้วคัดลอก Token เก็บไว้ (`DISCORD_TOKEN`)
   - เลื่อนลงไปที่ **Privileged Gateway Intents** → เปิด **Message Content Intent** → กด Save Changes
3. ไปที่แท็บ **OAuth2 → URL Generator**:
   - **Scopes:** ติ๊ก `bot` และ `applications.commands`
   - **Bot Permissions:** ติ๊ก `Send Messages`, `Embed Links`, `Attach Files`, `Manage Messages` (สำหรับลบรูปต้นทางหลังย้ายเข้าห้องเก็บภาพ), `Read Message History`
   - นำ URL ที่ได้ไปเปิดในเบราว์เซอร์เพื่อเชิญบอทเข้าเซิร์ฟเวอร์ส่วนตัวของคุณ

### 2. ตั้งค่าฐานข้อมูล Neon (PostgreSQL)
1. สมัคร/เข้าสู่ระบบ [Neon](https://neon.tech/) แล้วสร้าง Project ใหม่
2. คัดลอก **Connection String** (รูปแบบ `postgresql://user:pass@ep-xxxx.aws.neon.tech/neondb?sslmode=require`) ไปใส่ใน `DATABASE_URL`

### 3. เตรียมไฟล์ `.env`
1. คัดลอก `.env.example` เป็น `.env`
2. กรอกข้อมูลให้ครบ:
   - `DISCORD_TOKEN`
   - `OWNER_ID` (เปิด Developer Mode ใน Discord → คลิกขวาชื่อตัวเอง → Copy User ID)
   - `GUILD_ID` (คลิกขวาไอคอนเซิร์ฟเวอร์ → Copy Server ID)
   - `DATABASE_URL` (จาก Neon)
   - `IMAGE_CHANNEL_ID` *(แนะนำ)*: สร้างห้องลับ 1 ห้องในเซิร์ฟเวอร์ แล้ว Copy Channel ID มาใส่ เพื่อให้บอทเก็บรูปไว้ถาวร

### 4. ติดตั้งไลบรารีและรันบอท
```powershell
cd C:\Users\WOSAN\.gemini\antigravity\scratch\game-inventory-bot
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python bot.py
```
