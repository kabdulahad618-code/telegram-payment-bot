import json
import razorpay
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes

TOKEN = "8609437023:AAGw6DuUmGHBeS2t3lsElLtLLN6fabs3t9Q"
ADMIN = 1879527460

# -------- RAZORPAY --------

RAZOR_KEY = "rzp_test_SQf6lKpmXJ2WRF"
RAZOR_SECRET = "SLa8bLmzDqLVegBZ3jKoTu74"

razor = razorpay.Client(auth=(RAZOR_KEY, RAZOR_SECRET))


def create_payment(amount):

    order = razor.order.create({
        "amount": amount * 100,
        "currency": "INR",
        "payment_capture": 1
    })

    return order["id"]


# ---------- FILE FUNCTIONS ----------

def load(file):
    try:
        with open(file) as f:
            return json.load(f)
    except:
        return {}


def save(file,data):
    with open(file,"w") as f:
        json.dump(data,f,indent=4)


users = load("users.json")
keys = load("keys.json")
sold = load("sold.json")

# ---------- PRODUCTS ----------

products = {
"3dn":("3 Day Normal",180),
"3dq":("3 Day Queen",240),
"7dn":("7 Day Normal",310),
"7dq":("7 Day Queen",410),
"1mn":("1 Month Normal",900),
"1mq":("1 Month Queen",1150),
"3mn":("3 Month Normal",2200),
"3mq":("3 Month Queen",2600)
}


# ---------- START ----------

async def start(update:Update,context:ContextTypes.DEFAULT_TYPE):

    uid=str(update.effective_user.id)

    if uid not in users:

        users[uid]={"balance":0,"orders":[],"approved":False}
        save("users.json",users)

        kb=[[InlineKeyboardButton("✅ APPROVE",callback_data=f"approve_{uid}"),
             InlineKeyboardButton("❌ REJECT",callback_data=f"reject_{uid}")]]

        await context.bot.send_message(
            ADMIN,
            f"🔔 New User Request\nUser: {uid}",
            reply_markup=InlineKeyboardMarkup(kb)
        )

        await update.message.reply_text("⏳ Waiting for admin approval")
        return

    if not users[uid]["approved"]:
        await update.message.reply_text("⛔ Not approved yet")
        return

    keyboard=[
    [InlineKeyboardButton("🛒 AUTOPLAY SHOP",callback_data="shop")],
    [InlineKeyboardButton("💰 BALANCE",callback_data="bal")],
    [InlineKeyboardButton("💳 ADD BALANCE",callback_data="pay")],
    [InlineKeyboardButton("📦 MY ORDERS",callback_data="orders")]
    ]

    await update.message.reply_text(
    "🔥 AHAD AUTOPLAY SHOP",
    reply_markup=InlineKeyboardMarkup(keyboard)
    )


# ---------- BUTTONS ----------

async def buttons(update:Update,context):

    q=update.callback_query
    await q.answer()

    uid=str(q.from_user.id)

    if q.data.startswith("approve_"):

        user=q.data.split("_")[1]
        users[user]["approved"]=True
        save("users.json",users)

        await context.bot.send_message(user,"✅ You are approved")
        await q.edit_message_text("User Approved")
        return

    if q.data=="shop":

        kb=[]
        for k,v in products.items():
            kb.append([InlineKeyboardButton(f"{v[0]} - Rs{v[1]}",callback_data=k)])

        await q.message.reply_text(
        "Select Package",
        reply_markup=InlineKeyboardMarkup(kb)
        )

    elif q.data=="bal":

        await q.message.reply_text(
        f"💰 Balance: Rs {users[uid]['balance']}"
        )

    elif q.data=="pay":

        await q.message.reply_text("Send amount to add balance")

        context.user_data["addbal"]=True

    elif q.data in products:

        name,price=products[q.data]

        if users[uid]["balance"]<price:
            await q.message.reply_text("❌ Not enough balance")
            return

        if q.data not in keys or len(keys[q.data])==0:
            await q.message.reply_text("❌ Out of stock")
            return

        key=keys[q.data].pop()

        users[uid]["balance"]-=price
        users[uid]["orders"].append(name)

        sold[key]=uid

        save("users.json",users)
        save("keys.json",keys)
        save("sold.json",sold)

        await q.message.reply_text(
        f"✅ Purchase Success\n\n🔑 Key:\n{key}"
        )


# ---------- MESSAGE ----------

async def message(update:Update,context):

    uid=str(update.effective_user.id)

    if context.user_data.get("addbal") and update.message.text.isdigit():

        amt=int(update.message.text)

        order_id=create_payment(amt)

        paylink=f"https://rzp.io/l/{order_id}"

        await update.message.reply_text(
        f"💳 Pay Here\n{paylink}"
        )

        context.user_data["addbal"]=False


# ---------- BOT RUN ----------

app=ApplicationBuilder().token(TOKEN).build()

app.add_handler(CommandHandler("start",start))
app.add_handler(CallbackQueryHandler(buttons))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, message))

print("BOT RUNNING")

app.run_polling()
