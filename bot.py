import os
import sqlite3
from datetime import datetime
from threading import Thread
from flask import Flask
import telebot
from telebot import types

TOKEN = os.environ.get("BOT_TOKEN", "9278531340:AAFBJmvzihLdV6t81IRkhI4cbN1ZB2c1ydc")
bot = telebot.TeleBot(TOKEN)

DB_FILE = "somsa_hisob.db"

# Flask server (Render Web Service uchun)
app = Flask(__name__)


@app.route("/")
def home():
    return "Somsa Hisobchi bot ishlayapti!"


def run_flask():
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)


def init_db():
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS kunlik_hisob (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            chat_id INTEGER NOT NULL,
            sana TEXT NOT NULL,
            gosht_xar REAL NOT NULL,
            tovuq_xar REAL NOT NULL,
            ismaloq_xar REAL NOT NULL,
            xamir_yog_xar REAL NOT NULL,
            gaz_boshqa_xar REAL NOT NULL,
            jami_xarajat REAL NOT NULL,
            yopilgan INTEGER NOT NULL,
            sot_gosht INTEGER NOT NULL,
            sot_tovuq INTEGER NOT NULL,
            sot_ismaloq INTEGER NOT NULL,
            narx_gosht REAL NOT NULL,
            narx_tovuq REAL NOT NULL,
            narx_ismaloq REAL NOT NULL,
            sotilgan INTEGER NOT NULL,
            sotilmagan INTEGER NOT NULL,
            tannarx REAL NOT NULL,
            tushum REAL NOT NULL,
            foyda REAL NOT NULL
        )
        """
    )
    conn.commit()
    conn.close()


def save_record(chat_id, d, jami_xarajat, sotilgan, sotilmagan, tannarx, tushum, foyda):
    sana = datetime.now().strftime("%Y-%m-%d %H:%M")
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO kunlik_hisob (
            chat_id, sana, gosht_xar, tovuq_xar, ismaloq_xar, xamir_yog_xar, gaz_boshqa_xar,
            jami_xarajat, yopilgan, sot_gosht, sot_tovuq, sot_ismaloq,
            narx_gosht, narx_tovuq, narx_ismaloq,
            sotilgan, sotilmagan, tannarx, tushum, foyda
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            chat_id,
            sana,
            d["gosht_xar"],
            d["tovuq_xar"],
            d["ismaloq_xar"],
            d["xamir_yog_xar"],
            d["gaz_boshqa_xar"],
            jami_xarajat,
            int(d["yopilgan"]),
            int(d["sot_gosht"]),
            int(d["sot_tovuq"]),
            int(d["sot_ismaloq"]),
            d["narx_gosht"],
            d["narx_tovuq"],
            d["narx_ismaloq"],
            int(sotilgan),
            int(sotilmagan),
            tannarx,
            tushum,
            foyda,
        ),
    )
    conn.commit()
    conn.close()


def get_history(chat_id, limit=7):
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT sana, jami_xarajat, yopilgan, sotilgan, sotilmagan, tannarx, tushum, foyda
        FROM kunlik_hisob
        WHERE chat_id = ?
        ORDER BY id DESC
        LIMIT ?
        """,
        (chat_id, limit),
    )
    rows = cur.fetchall()
    conn.close()
    return rows


user_data = {}


def main_menu():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add("📊 Kunlik hisob-kitob", "🧮 1 dona somsa tannarxi")
    markup.add("📜 Tarix", "❌ Jarayonni bekor qilish")
    return markup


def xarajat_yigindisi(d):
    return (
        d["gosht_xar"]
        + d["tovuq_xar"]
        + d["ismaloq_xar"]
        + d["xamir_yog_xar"]
        + d["gaz_boshqa_xar"]
    )


def xarajat_matni(d):
    return (
        f"• Go‘sht va piyoz: `{d['gosht_xar']:,.0f}` so‘m\n"
        f"• Tovuq go‘shti: `{d['tovuq_xar']:,.0f}` so‘m\n"
        f"• Ismaloq: `{d['ismaloq_xar']:,.0f}` so‘m\n"
        f"• Un, yog‘ va ziravor: `{d['xamir_yog_xar']:,.0f}` so‘m\n"
        f"• Gaz, o‘tin, qog‘oz va boshqa: `{d['gaz_boshqa_xar']:,.0f}` so‘m"
    )


@bot.message_handler(commands=["start"])
def start_cmd(message):
    user_data.pop(message.chat.id, None)
    bot.send_message(
        message.chat.id,
        "Assalomu alaykum! **Somsa Hisobchi** botiga xush kelibsiz.\n\n"
        "Go‘sht, tovuq go‘shti, ismaloq va boshqa xarajatlarni alohida kiriting, "
        "har bir somsa turining sotuv narxi bo‘yicha **tushum**, **tannarx** va "
        "**sof foyda/zarar**ni hisoblang.",
        parse_mode="Markdown",
        reply_markup=main_menu(),
    )


@bot.message_handler(func=lambda m: m.text == "❌ Jarayonni bekor qilish")
def cancel_cmd(message):
    user_data.pop(message.chat.id, None)
    bot.send_message(
        message.chat.id,
        "Jarayon bekor qilindi. Menyudan bo‘lim tanlang:",
        reply_markup=main_menu(),
    )


@bot.message_handler(func=lambda m: m.text == "📜 Tarix")
def history_cmd(message):
    rows = get_history(message.chat.id, limit=7)
    if not rows:
        bot.send_message(
            message.chat.id,
            "Hali saqlangan kunlik hisob-kitoblar yo‘q. Avval **📊 Kunlik hisob-kitob** ni yakunlang.",
            parse_mode="Markdown",
            reply_markup=main_menu(),
        )
        return

    lines = ["📜 **Oxirgi 7 ta kunlik hisob-kitob:**\n"]
    for sana, jami_xar, yop, sot, qoldiq, tannarx, tushum, foyda in rows:
        holat = "✅ Foyda" if foyda >= 0 else "❌ Zarar"
        lines.append(
            f"🗓 `{sana}`\n"
            f"• Xarajat: `{jami_xar:,.0f}` | Tushum: `{tushum:,.0f}`\n"
            f"• Sotildi: `{sot}/{yop}` (Qoldiq: `{qoldiq}`) | Tannarx: `{tannarx:,.0f}`\n"
            f"• **{holat}:** `{foyda:,.0f}` so‘m\n"
        )

    bot.send_message(
        message.chat.id,
        "\n".join(lines),
        parse_mode="Markdown",
        reply_markup=main_menu(),
    )


@bot.message_handler(func=lambda m: m.text == "🧮 1 dona somsa tannarxi")
def tannarx_start(message):
    chat_id = message.chat.id
    user_data[chat_id] = {"mode": "tannarx", "step": "gosht_xar"}
    bot.send_message(
        chat_id,
        "1/6. **Go‘sht va piyoz** xarajatini (so‘mda) kiriting (`0` bo‘lsa `0`):",
        parse_mode="Markdown",
        reply_markup=main_menu(),
    )


@bot.message_handler(func=lambda m: m.text == "📊 Kunlik hisob-kitob")
def kunlik_start(message):
    chat_id = message.chat.id
    user_data[chat_id] = {"mode": "kunlik", "step": "gosht_xar"}
    bot.send_message(
        chat_id,
        "1/12. **Go‘sht va piyoz** xarajatini (so‘mda) kiriting (`0` bo‘lsa `0`):",
        parse_mode="Markdown",
        reply_markup=main_menu(),
    )


@bot.message_handler(func=lambda m: m.chat.id in user_data)
def process_steps(message):
    chat_id = message.chat.id
    data = user_data[chat_id]
    cleaned = message.text.strip().replace(" ", "").replace(",", "")

    try:
        val = float(cleaned)
        if val < 0:
            raise ValueError()
    except ValueError:
        bot.send_message(
            chat_id,
            "Faqat `0` yoki undan katta son kiriting. Masalan: `8000` yoki `0`",
            parse_mode="Markdown",
        )
        return

    if data["mode"] == "tannarx":
        if data["step"] == "gosht_xar":
            data["gosht_xar"] = val
            data["step"] = "tovuq_xar"
            bot.send_message(chat_id, "2/6. **Tovuq go‘shti** xarajatini kiriting (`0` bo‘lsa `0`):", parse_mode="Markdown")
        elif data["step"] == "tovuq_xar":
            data["tovuq_xar"] = val
            data["step"] = "ismaloq_xar"
            bot.send_message(chat_id, "3/6. **Ismaloq** xarajatini kiriting (`0` bo‘lsa `0`):", parse_mode="Markdown")
        elif data["step"] == "ismaloq_xar":
            data["ismaloq_xar"] = val
            data["step"] = "xamir_yog_xar"
            bot.send_message(chat_id, "4/6. **Un, yog‘ va ziravorlar** xarajatini kiriting (`0` bo‘lsa `0`):", parse_mode="Markdown")
        elif data["step"] == "xamir_yog_xar":
            data["xamir_yog_xar"] = val
            data["step"] = "gaz_boshqa_xar"
            bot.send_message(chat_id, "5/6. **Gaz, o‘tin, qog‘oz/paket, ijara, ishchi** kabi boshqa xarajatlarni kiriting (`0` bo‘lsa `0`):", parse_mode="Markdown")
        elif data["step"] == "gaz_boshqa_xar":
            data["gaz_boshqa_xar"] = val
            jami_xarajat = xarajat_yigindisi(data)
            if jami_xarajat <= 0:
                bot.send_message(chat_id, "Jami xarajat 0 dan katta bo‘lishi kerak. Go‘sht/piyoz xarajatidan qayta boshlang:", parse_mode="Markdown")
                data["step"] = "gosht_xar"
                return
            data["jami_xarajat"] = jami_xarajat
            data["step"] = "yopilgan"
            bot.send_message(chat_id, "6/6. Jami **nechta somsa yopildi** (dona)?", parse_mode="Markdown")
        elif data["step"] == "yopilgan":
            if val <= 0:
                bot.send_message(chat_id, "Yopilgan somsa soni `0` dan katta bo‘lishi kerak:", parse_mode="Markdown")
                return
            tannarx = data["jami_xarajat"] / val
            bot.send_message(
                chat_id,
                f"🧮 **1 dona somsa o‘rtacha tannarxi:**\n"
                f"{xarajat_matni(data)}\n"
                f"• **Jami xarajat:** `{data['jami_xarajat']:,.0f}` so‘m\n"
                f"• Yopilgan somsa: `{int(val)}` dona\n"
                f"• **1 dona tannarxi:** `{tannarx:,.0f}` so‘m",
                parse_mode="Markdown",
                reply_markup=main_menu(),
            )
            del user_data[chat_id]

    elif data["mode"] == "kunlik":
        if data["step"] == "gosht_xar":
            data["gosht_xar"] = val
            data["step"] = "tovuq_xar"
            bot.send_message(chat_id, "2/12. **Tovuq go‘shti** xarajatini kiriting (`0` bo‘lsa `0`):", parse_mode="Markdown")
        elif data["step"] == "tovuq_xar":
            data["tovuq_xar"] = val
            data["step"] = "ismaloq_xar"
            bot.send_message(chat_id, "3/12. **Ismaloq** xarajatini kiriting (`0` bo‘lsa `0`):", parse_mode="Markdown")
        elif data["step"] == "ismaloq_xar":
            data["ismaloq_xar"] = val
            data["step"] = "xamir_yog_xar"
            bot.send_message(chat_id, "4/12. **Un, yog‘ va ziravorlar** xarajatini kiriting (`0` bo‘lsa `0`):", parse_mode="Markdown")
        elif data["step"] == "xamir_yog_xar":
            data["xamir_yog_xar"] = val
            data["step"] = "gaz_boshqa_xar"
            bot.send_message(chat_id, "5/12. **Gaz, o‘tin, qog‘oz/paket, ijara, ishchi** kabi boshqa xarajatlarni kiriting (`0` bo‘lsa `0`):", parse_mode="Markdown")
        elif data["step"] == "gaz_boshqa_xar":
            data["gaz_boshqa_xar"] = val
            jami_xarajat = xarajat_yigindisi(data)
            if jami_xarajat <= 0:
                bot.send_message(chat_id, "Jami xarajat 0 dan katta bo‘lishi kerak. Go‘sht/piyoz xarajatidan qayta boshlang:", parse_mode="Markdown")
                data["step"] = "gosht_xar"
                return
            data["jami_xarajat"] = jami_xarajat
            data["step"] = "yopilgan"
            bot.send_message(chat_id, "6/12. Bugun jami **nechta somsa yopildi** (dona)?", parse_mode="Markdown")
        elif data["step"] == "yopilgan":
            if val <= 0:
                bot.send_message(chat_id, "Yopilgan somsa soni `0` dan katta bo‘lishi kerak:", parse_mode="Markdown")
                return
            data["yopilgan"] = val
            data["step"] = "sot_gosht"
            bot.send_message(chat_id, "7/12. Bugun **nechta go‘shtli somsa sotildi** (dona)? (`0` bo‘lsa `0`)", parse_mode="Markdown")
        elif data["step"] == "sot_gosht":
            data["sot_gosht"] = val
            data["step"] = "sot_tovuq"
            bot.send_message(chat_id, "8/12. Bugun **nechta tovuq go‘shtli somsa sotildi** (dona)? (`0` bo‘lsa `0`)", parse_mode="Markdown")
        elif data["step"] == "sot_tovuq":
            data["sot_tovuq"] = val
            data["step"] = "sot_ismaloq"
            bot.send_message(chat_id, "9/12. Bugun **nechta ismaloqli somsa sotildi** (dona)? (`0` bo‘lsa `0`)", parse_mode="Markdown")
        elif data["step"] == "sot_ismaloq":
            data["sot_ismaloq"] = val
            jami_sotilgan = data["sot_gosht"] + data["sot_tovuq"] + data["sot_ismaloq"]
            if jami_sotilgan > data["yopilgan"]:
                bot.send_message(
                    chat_id,
                    f"Sotilgan somsalarning jami (`{int(jami_sotilgan)}` dona) yopilgan somsadan (`{int(data['yopilgan'])}` dona) ko‘p bo‘la olmaydi.\n"
                    f"Go‘shtli somsa sotuv sonidan qayta kiriting:",
                    parse_mode="Markdown",
                )
                data["step"] = "sot_gosht"
                return
            data["step"] = "narx_gosht"
            bot.send_message(
                chat_id,
                "10/12. **1 dona go‘shtli somsa sotuv narxi** necha so‘m? (sotilmagan bo‘lsa `0`)",
                parse_mode="Markdown",
            )
        elif data["step"] == "narx_gosht":
            data["narx_gosht"] = val
            data["step"] = "narx_tovuq"
            bot.send_message(
                chat_id,
                "11/12. **1 dona tovuq go‘shtli somsa sotuv narxi** necha so‘m? (sotilmagan bo‘lsa `0`)",
                parse_mode="Markdown",
            )
        elif data["step"] == "narx_tovuq":
            data["narx_tovuq"] = val
            data["step"] = "narx_ismaloq"
            bot.send_message(
                chat_id,
                "12/12. **1 dona ismaloqli somsa sotuv narxi** necha so‘m? (sotilmagan bo‘lsa `0`)",
                parse_mode="Markdown",
            )
        elif data["step"] == "narx_ismaloq":
            data["narx_ismaloq"] = val

            tushum_gosht = data["sot_gosht"] * data["narx_gosht"]
            tushum_tovuq = data["sot_tovuq"] * data["narx_tovuq"]
            tushum_ismaloq = data["sot_ismaloq"] * data["narx_ismaloq"]
            jami_tushum = tushum_gosht + tushum_tovuq + tushum_ismaloq

            jami_xarajat = data["jami_xarajat"]
            jami_sotilgan = data["sot_gosht"] + data["sot_tovuq"] + data["sot_ismaloq"]
            sotilmagan = int(data["yopilgan"] - jami_sotilgan)
            tannarx = jami_xarajat / data["yopilgan"]
            sotilmagan_tannarx = sotilmagan * tannarx
            foyda = jami_tushum - jami_xarajat
            holat = "✅ SOF FOYDA" if foyda >= 0 else "❌ ZARAR"

            save_record(
                chat_id,
                data,
                jami_xarajat,
                jami_sotilgan,
                sotilmagan,
                tannarx,
                jami_tushum,
                foyda,
            )

            bot.send_message(
                chat_id,
                f"📊 **Kunlik hisob-kitob saqlandi:**\n"
                f"{xarajat_matni(data)}\n"
                f"• **Jami xarajat:** `{jami_xarajat:,.0f}` so‘m\n"
                f"• 1 dona o‘rtacha tannarxi: `{tannarx:,.0f}` so‘m\n\n"
                f"💵 **Sotuv va narxlar bo‘yicha tushum:**\n"
                f"• Go‘shtli: `{int(data['sot_gosht'])}` dona × `{data['narx_gosht']:,.0f}` = `{tushum_gosht:,.0f}` so‘m\n"
                f"• Tovuq go‘shtli: `{int(data['sot_tovuq'])}` dona × `{data['narx_tovuq']:,.0f}` = `{tushum_tovuq:,.0f}` so‘m\n"
                f"• Ismaloqli: `{int(data['sot_ismaloq'])}` dona × `{data['narx_ismaloq']:,.0f}` = `{tushum_ismaloq:,.0f}` so‘m\n\n"
                f"• Sotildi: `{int(jami_sotilgan)}` / `{int(data['yopilgan'])}` dona\n"
                f"• Sotilmay qoldi: `{sotilmagan}` dona (`{sotilmagan_tannarx:,.0f}` so‘m tannarx)\n"
                f"• **Jami tushum:** `{jami_tushum:,.0f}` so‘m\n"
                f"• **{holat}:** `{foyda:,.0f}` so‘m",
                parse_mode="Markdown",
                reply_markup=main_menu(),
            )
            del user_data[chat_id]


if __name__ == "__main__":
    init_db()
    Thread(target=run_flask, daemon=True).start()
    bot.infinity_polling(none_stop=True)
