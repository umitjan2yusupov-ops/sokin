"""Limon market — Telegram-бот магазина во дворе (aiogram 3)."""
import asyncio, html, logging, os, re, sqlite3, time

from aiogram import Bot, Dispatcher, F, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (CallbackQuery, InlineKeyboardButton as IB, InlineKeyboardMarkup as IM,
                           KeyboardButton as KB, Message, ReplyKeyboardMarkup as RM, ReplyKeyboardRemove)

TOKEN = os.getenv("BOT_TOKEN", "")
ADMIN = int(os.getenv("ADMIN_CHAT_ID", "0") or 0)
HOUSES = [10, 11, 12, 13, 14]
LANGS = {"ru": "Русский", "uz": "O‘zbekcha", "en": "English"}
LI = {"ru": 0, "uz": 1, "en": 2}

# ---------------------------------------------------------------- каталог (цены в сумах)
CT = [("Овощи и фрукты", "Sabzavot va mevalar", "Fruit & vegetables"), ("Молочное", "Sut mahsulotlari", "Dairy"),
      ("Хлеб и выпечка", "Non va pishiriq", "Bread & bakery"), ("Мясо и яйца", "Go‘sht va tuxum", "Meat & eggs"),
      ("Бакалея", "Baqqollik", "Pantry"), ("Напитки", "Ichimliklar", "Drinks"),
      ("Сладкое и снеки", "Shirinlik va snek", "Sweets & snacks")]
UN = {"g": ("г", "g", "g"), "kg": ("кг", "kg", "kg"), "l": ("л", "l", "L"), "ml": ("мл", "ml", "ml"),
      "pc": ("шт", "dona", "pcs"), "bag": ("пак.", "paket", "bags")}
RAW = [  # категория, (ru, uz, en), количество, единица, цена, эмодзи
    (0, ("Лимоны", "Limon", "Lemons"), "500", "g", 18000, "🍋"), (0, ("Огурцы", "Bodring", "Cucumbers"), "1", "kg", 14000, "🥒"),
    (0, ("Помидоры", "Pomidor", "Tomatoes"), "1", "kg", 18000, "🍅"), (0, ("Картофель", "Kartoshka", "Potatoes"), "2", "kg", 16000, "🥔"),
    (0, ("Яблоки", "Olma", "Apples"), "1", "kg", 20000, "🍎"), (0, ("Бананы", "Banan", "Bananas"), "1", "kg", 22000, "🍌"),
    (1, ("Молоко 3,2%", "Sut 3,2%", "Milk 3.2%"), "1", "l", 13000, "🥛"), (1, ("Кефир", "Kefir", "Kefir"), "900", "ml", 12000, "🥛"),
    (1, ("Творог", "Tvorog", "Cottage cheese"), "200", "g", 15000, "🧈"), (1, ("Сыр «Гауда»", "«Gauda» pishlog‘i", "Gouda cheese"), "200", "g", 38000, "🧀"),
    (1, ("Масло сливочное", "Saryog‘", "Butter"), "180", "g", 32000, "🧈"),
    (2, ("Лепёшка (нон)", "Non (lepyoshka)", "Flatbread (non)"), "1", "pc", 6000, "🫓"), (2, ("Хлеб нарезной", "Bo‘lingan non", "Sliced bread"), "400", "g", 7000, "🍞"),
    (2, ("Круассан", "Kruassan", "Croissant"), "1", "pc", 9000, "🥐"),
    (3, ("Яйца С1", "Tuxum C1", "Eggs"), "10", "pc", 20000, "🥚"), (3, ("Куриное филе", "Tovuq filesi", "Chicken fillet"), "1", "kg", 55000, "🍗"),
    (3, ("Сосиски молочные", "Sut sosiskalari", "Milk sausages"), "450", "g", 32000, "🌭"),
    (4, ("Макароны", "Makaron", "Pasta"), "450", "g", 12000, "🍝"), (4, ("Рис", "Guruch", "Rice"), "900", "g", 20000, "🍚"),
    (4, ("Гречка", "Grechka", "Buckwheat"), "800", "g", 22000, "🌾"), (4, ("Сахар", "Shakar", "Sugar"), "1", "kg", 14000, "🧂"),
    (4, ("Масло подсолнечное", "Kungaboqar yog‘i", "Sunflower oil"), "1", "l", 26000, "🫒"),
    (5, ("Вода питьевая", "Ichimlik suvi", "Drinking water"), "1.5", "l", 4000, "💧"), (5, ("Сок яблочный", "Olma sharbati", "Apple juice"), "1", "l", 16000, "🧃"),
    (5, ("Чай чёрный", "Qora choy", "Black tea"), "25", "bag", 14000, "🍵"), (5, ("Кофе молотый", "Maydalangan qahva", "Ground coffee"), "250", "g", 55000, "☕"),
    (6, ("Печенье овсяное", "Suli pechenesi", "Oat cookies"), "300", "g", 14000, "🍪"), (6, ("Шоколад молочный", "Sutli shokolad", "Milk chocolate"), "90", "g", 18000, "🍫"),
    (6, ("Чипсы", "Chips", "Chips"), "90", "g", 16000, "🥔"),
]
P = [dict(id=i, c=a[0], n=a[1], q=a[2], u=a[3], p=a[4], e=a[5]) for i, a in enumerate(RAW)]

# ---------------------------------------------------------------- тексты
T = {
 "ru": dict(welcome="Добро пожаловать в <b>Limon market</b> 🍋\nМагазин во дворе, дом 5/5. Доставляем только в дома 10, 11, 12, 13, 14.\n\nВыбирайте продукты в каталоге.",
  m_cat="📚 Каталог", m_cart="🧺 Корзина", m_ord="📦 Мои заказы", m_lang="🌐 Язык", m_info="ℹ️ О магазине",
  info="🍋 <b>Limon market</b>\nМагазин: дом 5/5\nДоставка: только в дома 10, 11, 12, 13, 14 — бесплатно\nОплата: наличными или переводом при получении\nЦены указаны в сумах.",
  pick_cat="Выберите категорию:", back="⬅️ Назад", to_cat="📚 Каталог", cart_empty="Корзина пуста. Откройте каталог и добавьте продукты.",
  cart_title="🧺 <b>Корзина</b>", prod="Продукты", delivery="Доставка", free="бесплатно", total="Итого", checkout="✅ Оформить заказ", clear="🗑 Очистить",
  cleared="Корзина очищена.", in_cart="В корзине", saved_ask="Доставить по сохранённому адресу?\n<b>{a}</b>\n{n}, {ph}", use_saved="✅ Да, по этому адресу", new_addr="✏️ Другой адрес",
  ask_house="В какой дом доставить? Доставляем только в дома 10–14.", ask_ent="Номер подъезда? (если нет — напишите «-»)", ask_fl="Этаж? (если нет — «-»)",
  ask_ap="Номер квартиры?", ask_name="Как вас зовут?", ask_phone="Ваш телефон: нажмите кнопку ниже или напишите номер (например, +998 90 123 45 67).",
  share="📱 Поделиться номером", ask_cm="Комментарий курьеру? (например, «позвоните в домофон»)", skip="Пропустить", ask_pay="Как будете платить?",
  payc="Наличными при получении", payt="Переводом при получении", bad_num="Введите число (до 4 цифр) или «-».", bad_name="Напишите имя (минимум 2 буквы).",
  bad_phone="Не получилось распознать номер. Пример: +998 90 123 45 67.", confirm_title="Проверьте заказ:", confirm="✅ Подтвердить заказ", cancel="❌ Отмена",
  cancelled="Оформление отменено. Корзина сохранена.", placed="✅ Заказ №{no} принят! Продавец скоро подтвердит доставку.", placed_noadm="✅ Заказ №{no} оформлен.",
  no_orders="Заказов пока нет.", orders_title="📦 <b>Мои заказы</b>", st_new="ожидает", st_acc="принят", st_del="доставлен", st_can="отменён",
  s_acc="👍 Заказ №{no} принят, готовим к доставке.", s_del="🚚 Заказ №{no} доставлен. Приятного аппетита!", s_can="❌ Заказ №{no} отменён. Если это ошибка — свяжитесь с магазином (дом 5/5).",
  lang_set="Язык: Русский", only="Доставляем только в дома 10–14.", ah="дом {n}", ae="подъезд {n}", af="этаж {n}", aa="кв. {n}", cur="сум",
  l_addr="Адрес", l_name="Имя", l_phone="Телефон", l_cm="Комментарий", l_pay="Оплата", l_total="Итого", l_deliv="Доставка", order="Заказ", empty_cart_co="Корзина пуста."),
 "uz": dict(welcome="<b>Limon market</b>ga xush kelibsiz 🍋\nHovlidagi do‘kon, 5/5-uy. Faqat 10, 11, 12, 13, 14-uylarga yetkazamiz.\n\nKatalogdan mahsulot tanlang.",
  m_cat="📚 Katalog", m_cart="🧺 Savat", m_ord="📦 Buyurtmalarim", m_lang="🌐 Til", m_info="ℹ️ Do‘kon haqida",
  info="🍋 <b>Limon market</b>\nDo‘kon: 5/5-uy\nYetkazish: faqat 10, 11, 12, 13, 14-uylarga — bepul\nTo‘lov: olganda naqd yoki o‘tkazma orqali\nNarxlar so‘mda.",
  pick_cat="Kategoriyani tanlang:", back="⬅️ Orqaga", to_cat="📚 Katalog", cart_empty="Savat bo‘sh. Katalogdan mahsulot qo‘shing.",
  cart_title="🧺 <b>Savat</b>", prod="Mahsulotlar", delivery="Yetkazish", free="bepul", total="Jami", checkout="✅ Buyurtma berish", clear="🗑 Tozalash",
  cleared="Savat tozalandi.", in_cart="Savatda", saved_ask="Saqlangan manzilga yetkazamizmi?\n<b>{a}</b>\n{n}, {ph}", use_saved="✅ Ha, shu manzilga", new_addr="✏️ Boshqa manzil",
  ask_house="Qaysi uyga yetkazamiz? Faqat 10–14-uylarga yetkazamiz.", ask_ent="Kirish (podyezd) raqami? (yo‘q bo‘lsa «-» yozing)", ask_fl="Qavat? (yo‘q bo‘lsa «-»)",
  ask_ap="Xonadon raqami?", ask_name="Ismingiz nima?", ask_phone="Telefon raqamingiz: pastdagi tugmani bosing yoki raqamni yozing (masalan, +998 90 123 45 67).",
  share="📱 Raqamni yuborish", ask_cm="Kuryerga izoh? (masalan, «domofonga qo‘ng‘iroq qiling»)", skip="O‘tkazib yuborish", ask_pay="Qanday to‘laysiz?",
  payc="Olganda naqd pul", payt="Olganda o‘tkazma orqali", bad_num="Raqam kiriting (4 tagacha) yoki «-».", bad_name="Ismni yozing (kamida 2 harf).",
  bad_phone="Raqamni aniqlab bo‘lmadi. Namuna: +998 90 123 45 67.", confirm_title="Buyurtmani tekshiring:", confirm="✅ Buyurtmani tasdiqlash", cancel="❌ Bekor qilish",
  cancelled="Buyurtma bekor qilindi. Savat saqlandi.", placed="✅ №{no} buyurtma qabul qilindi! Sotuvchi tez orada tasdiqlaydi.", placed_noadm="✅ №{no} buyurtma rasmiylashtirildi.",
  no_orders="Hozircha buyurtmalar yo‘q.", orders_title="📦 <b>Buyurtmalarim</b>", st_new="kutilmoqda", st_acc="qabul qilindi", st_del="yetkazildi", st_can="bekor qilindi",
  s_acc="👍 №{no} buyurtma qabul qilindi, yetkazishga tayyorlanmoqda.", s_del="🚚 №{no} buyurtma yetkazildi. Yoqimli ishtaha!", s_can="❌ №{no} buyurtma bekor qilindi. Xato bo‘lsa, do‘kon bilan bog‘laning (5/5-uy).",
  lang_set="Til: O‘zbekcha", only="Faqat 10–14-uylarga yetkazamiz.", ah="{n}-uy", ae="{n}-kirish", af="{n}-qavat", aa="{n}-xonadon", cur="so‘m",
  l_addr="Manzil", l_name="Ism", l_phone="Telefon", l_cm="Izoh", l_pay="To‘lov", l_total="Jami", l_deliv="Yetkazish", order="Buyurtma", empty_cart_co="Savat bo‘sh."),
 "en": dict(welcome="Welcome to <b>Limon market</b> 🍋\nThe shop in your courtyard, building 5/5. We deliver only to buildings 10, 11, 12, 13, 14.\n\nPick products from the catalogue.",
  m_cat="📚 Catalogue", m_cart="🧺 Basket", m_ord="📦 My orders", m_lang="🌐 Language", m_info="ℹ️ About the shop",
  info="🍋 <b>Limon market</b>\nShop: building 5/5\nDelivery: only to buildings 10, 11, 12, 13, 14 — free\nPayment: cash or transfer on delivery\nPrices are in UZS.",
  pick_cat="Choose a category:", back="⬅️ Back", to_cat="📚 Catalogue", cart_empty="Your basket is empty. Open the catalogue and add products.",
  cart_title="🧺 <b>Basket</b>", prod="Products", delivery="Delivery", free="free", total="Total", checkout="✅ Checkout", clear="🗑 Clear",
  cleared="Basket cleared.", in_cart="In basket", saved_ask="Deliver to your saved address?\n<b>{a}</b>\n{n}, {ph}", use_saved="✅ Yes, this address", new_addr="✏️ Another address",
  ask_house="Which building should we deliver to? Only buildings 10–14.", ask_ent="Entrance number? (if none, write “-”)", ask_fl="Floor? (if none, “-”)",
  ask_ap="Apartment number?", ask_name="What is your name?", ask_phone="Your phone: tap the button below or type the number (e.g. +998 90 123 45 67).",
  share="📱 Share my number", ask_cm="Note for the courier? (e.g. “call the intercom”)", skip="Skip", ask_pay="How will you pay?",
  payc="Cash on delivery", payt="Transfer on delivery", bad_num="Enter a number (up to 4 digits) or “-”.", bad_name="Write your name (at least 2 letters).",
  bad_phone="Could not read the number. Example: +998 90 123 45 67.", confirm_title="Check your order:", confirm="✅ Confirm order", cancel="❌ Cancel",
  cancelled="Checkout cancelled. Your basket is saved.", placed="✅ Order #{no} placed! The seller will confirm delivery shortly.", placed_noadm="✅ Order #{no} created.",
  no_orders="No orders yet.", orders_title="📦 <b>My orders</b>", st_new="pending", st_acc="accepted", st_del="delivered", st_can="cancelled",
  s_acc="👍 Order #{no} accepted, preparing for delivery.", s_del="🚚 Order #{no} delivered. Enjoy!", s_can="❌ Order #{no} was cancelled. If this is a mistake, contact the shop (building 5/5).",
  lang_set="Language: English", only="We deliver only to buildings 10–14.", ah="building {n}", ae="entrance {n}", af="floor {n}", aa="apt {n}", cur="UZS",
  l_addr="Address", l_name="Name", l_phone="Phone", l_cm="Comment", l_pay="Payment", l_total="Total", l_deliv="Delivery", order="Order", empty_cart_co="Basket is empty."),
}
def ALL(k): return {T[x][k] for x in T}
def tr(l, k, **kw): return T[l][k].format(**kw) if kw else T[l][k]

# ---------------------------------------------------------------- база данных
db = sqlite3.connect("limon.db", check_same_thread=False)
db.row_factory = sqlite3.Row
db.executescript("""
create table if not exists users(id integer primary key, lang text, name text, phone text, house int, ent text, fl text, ap text);
create table if not exists cart(uid integer, pid integer, qty integer, primary key(uid,pid));
create table if not exists orders(id integer primary key autoincrement, uid integer, ts integer, total integer, text text, status text default 'new');
""")
def user(uid):
    db.execute("insert or ignore into users(id) values(?)", (uid,)); db.commit()
    return db.execute("select * from users where id=?", (uid,)).fetchone()
def upd(uid, **kw):
    user(uid)
    for k, v in kw.items(): db.execute(f"update users set {k}=? where id=?", (v, uid))
    db.commit()
def lang(uid): return user(uid)["lang"] or "ru"
def cart_items(uid): return [(P[r["pid"]], r["qty"]) for r in db.execute("select pid,qty from cart where uid=? and qty>0 order by pid", (uid,))]
def cart_qty(uid, pid):
    r = db.execute("select qty from cart where uid=? and pid=?", (uid, pid)).fetchone(); return r["qty"] if r else 0
def cart_add(uid, pid, d):
    db.execute("insert into cart(uid,pid,qty) values(?,?,max(0,?)) on conflict(uid,pid) do update set qty=max(0,qty+?)", (uid, pid, d, d))
    db.execute("delete from cart where qty<=0"); db.commit()
def cart_clear(uid): db.execute("delete from cart where uid=?", (uid,)); db.commit()
def cart_total(items): return sum(p["p"] * q for p, q in items)

# ---------------------------------------------------------------- форматирование
def fmt(l, n): return f"{n:,}".replace(",", "\u00a0") + "\u00a0" + T[l]["cur"]
def pname(p, l): return p["n"][LI[l]]
def punit(p, l): return f"{p['q'] if l == 'en' else p['q'].replace('.', ',')} {UN[p['u']][LI[l]]}"
def addr(l, h, e, f, a):
    parts = [tr(l, "ah", n=h)] + [tr(l, k, n=v) for k, v in (("ae", e), ("af", f), ("aa", a)) if v and v != "-"]
    return ", ".join(parts)
def esc(s): return html.escape(str(s or ""))
def norm_phone(raw):
    d = re.sub(r"\D", "", raw or "")
    if len(d) == 9: d = "998" + d
    return "+" + d if len(d) >= 10 else None

def order_text(l, items, d, no=None, who=None):
    lines = [f"• {pname(p, l)} ({punit(p, l)}) × {q} = {fmt(l, p['p'] * q)}" for p, q in items]
    head = f"🍋 <b>Limon market · {tr(l, 'order')}{(' №' + str(no)) if no else ''}</b>"
    out = [head, *lines, "", f"{tr(l, 'l_deliv')}: {tr(l, 'free')}", f"<b>{tr(l, 'l_total')}: {fmt(l, cart_total(items))}</b>",
           f"{tr(l, 'l_pay')}: {tr(l, d['pay'])}", "", f"{tr(l, 'l_addr')}: {esc(addr(l, d['h'], d['ent'], d['fl'], d['ap']))}",
           f"{tr(l, 'l_name')}: {esc(d['name'])}", f"{tr(l, 'l_phone')}: {esc(d['phone'])}"]
    if d.get("cm"): out.append(f"{tr(l, 'l_cm')}: {esc(d['cm'])}")
    if who: out.append(who)
    return "\n".join(out)

# ---------------------------------------------------------------- клавиатуры и экраны
def menu_kb(l):
    t = T[l]
    return RM(keyboard=[[KB(text=t["m_cat"]), KB(text=t["m_cart"])], [KB(text=t["m_ord"]), KB(text=t["m_lang"])], [KB(text=t["m_info"])]], resize_keyboard=True)
def lang_kb(): return IM(inline_keyboard=[[IB(text=v, callback_data=f"l:{k}")] for k, v in LANGS.items()])
def cats_view(l):
    rows = [[IB(text=CT[i][LI[l]], callback_data=f"c:{i}")] for i in range(len(CT))]
    rows.append([IB(text=tr(l, "m_cart"), callback_data="cart")])
    return tr(l, "pick_cat"), IM(inline_keyboard=rows)
def cat_view(l, c):
    rows = [[IB(text=f"{p['e']} {pname(p, l)} · {punit(p, l)} · {fmt(l, p['p'])}", callback_data=f"p:{p['id']}")] for p in P if p["c"] == c]
    rows.append([IB(text=tr(l, "back"), callback_data="cats"), IB(text=tr(l, "m_cart"), callback_data="cart")])
    return f"<b>{CT[c][LI[l]]}</b>", IM(inline_keyboard=rows)
def prod_view(uid, l, pid):
    p, q = P[pid], cart_qty(uid, pid)
    txt = f"{p['e']} <b>{pname(p, l)}</b>\n{punit(p, l)}\n<b>{fmt(l, p['p'])}</b>" + (f"\n\n🧺 {tr(l, 'in_cart')}: {q}" if q else "")
    rows = [[IB(text="➖", callback_data=f"m:{pid}"), IB(text=str(q), callback_data="noop"), IB(text="➕", callback_data=f"a:{pid}")],
            [IB(text=tr(l, "back"), callback_data=f"c:{p['c']}"), IB(text=tr(l, "m_cart"), callback_data="cart")]]
    return txt, IM(inline_keyboard=rows)
def cart_view(uid, l):
    items = cart_items(uid)
    if not items: return tr(l, "cart_empty"), IM(inline_keyboard=[[IB(text=tr(l, "to_cat"), callback_data="cats")]])
    txt = tr(l, "cart_title") + "\n\n" + "\n".join(f"{p['e']} {pname(p, l)} ({punit(p, l)}) × {q} = {fmt(l, p['p'] * q)}" for p, q in items)
    txt += f"\n\n{tr(l, 'delivery')}: {tr(l, 'free')}\n<b>{tr(l, 'total')}: {fmt(l, cart_total(items))}</b>"
    rows = [[IB(text="➖", callback_data=f"cm:{p['id']}"), IB(text=f"{pname(p, l)} × {q}", callback_data="noop"), IB(text="➕", callback_data=f"ca:{p['id']}")] for p, q in items]
    rows += [[IB(text=tr(l, "checkout"), callback_data="go")], [IB(text=tr(l, "to_cat"), callback_data="cats"), IB(text=tr(l, "clear"), callback_data="clear")]]
    return txt, IM(inline_keyboard=rows)
async def show(cb, view):
    try: await cb.message.edit_text(view[0], reply_markup=view[1])
    except TelegramBadRequest: pass

# ---------------------------------------------------------------- обработчики
r = Router()
class Co(StatesGroup):
    house = State(); ent = State(); fl = State(); ap = State(); name = State(); phone = State(); cm = State(); pay = State(); ok = State()

@r.message(CommandStart())
async def start(m: Message, state: FSMContext):
    await state.clear(); u = user(m.from_user.id)
    if not u["lang"]: await m.answer("🍋 Limon market\nВыберите язык / Tilni tanlang / Choose language:", reply_markup=lang_kb())
    else: await m.answer(tr(u["lang"], "welcome"), reply_markup=menu_kb(u["lang"]))
@r.message(Command("id"))
async def chat_id(m: Message): await m.answer(f"ADMIN_CHAT_ID = <code>{m.chat.id}</code>")
@r.message(Command("cancel"))
async def cancel_cmd(m: Message, state: FSMContext):
    await state.clear(); l = lang(m.from_user.id); await m.answer(tr(l, "cancelled"), reply_markup=menu_kb(l))
@r.callback_query(F.data.startswith("l:"))
async def set_lang(cb: CallbackQuery):
    l = cb.data[2:]
    if l not in T: return await cb.answer()
    upd(cb.from_user.id, lang=l)
    await cb.message.edit_text(tr(l, "lang_set")); await cb.message.answer(tr(l, "welcome"), reply_markup=menu_kb(l)); await cb.answer()

# --- кнопки меню (работают и посреди оформления)
@r.message(F.text.in_(ALL("m_lang")))
async def m_lang(m: Message, state: FSMContext): await state.clear(); await m.answer("🌐", reply_markup=lang_kb())
@r.message(F.text.in_(ALL("m_cat")))
async def m_cat(m: Message, state: FSMContext):
    await state.clear(); t, k = cats_view(lang(m.from_user.id)); await m.answer(t, reply_markup=k)
@r.message(F.text.in_(ALL("m_cart")))
async def m_cart(m: Message, state: FSMContext):
    await state.clear(); t, k = cart_view(m.from_user.id, lang(m.from_user.id)); await m.answer(t, reply_markup=k)
@r.message(F.text.in_(ALL("m_info")))
async def m_info(m: Message, state: FSMContext): await state.clear(); await m.answer(tr(lang(m.from_user.id), "info"))
@r.message(F.text.in_(ALL("m_ord")))
async def m_ord(m: Message, state: FSMContext):
    await state.clear(); uid = m.from_user.id; l = lang(uid)
    rows = db.execute("select * from orders where uid=? order by id desc limit 5", (uid,)).fetchall()
    if not rows: return await m.answer(tr(l, "no_orders"))
    st = {"new": "st_new", "acc": "st_acc", "del": "st_del", "can": "st_can"}
    await m.answer(tr(l, "orders_title") + "\n\n" + "\n".join(
        f"№{o['id']} · {time.strftime('%d.%m %H:%M', time.localtime(o['ts']))} · {fmt(l, o['total'])} · {tr(l, st[o['status']])}" for o in rows))

# --- каталог и корзина
@r.callback_query(F.data == "noop")
async def noop(cb: CallbackQuery): await cb.answer()
@r.callback_query(F.data == "cats")
async def c_cats(cb: CallbackQuery): await show(cb, cats_view(lang(cb.from_user.id))); await cb.answer()
@r.callback_query(F.data.regexp(r"^c:\d+$"))
async def c_cat(cb: CallbackQuery):
    c = int(cb.data[2:])
    if c < len(CT): await show(cb, cat_view(lang(cb.from_user.id), c))
    await cb.answer()
@r.callback_query(F.data.regexp(r"^p:\d+$"))
async def c_prod(cb: CallbackQuery):
    pid = int(cb.data[2:])
    if pid < len(P): await show(cb, prod_view(cb.from_user.id, lang(cb.from_user.id), pid))
    await cb.answer()
@r.callback_query(F.data.regexp(r"^(a|m|ca|cm):\d+$"))
async def c_chg(cb: CallbackQuery):
    kind, pid = cb.data.split(":"); pid = int(pid); uid = cb.from_user.id; l = lang(uid)
    if pid >= len(P): return await cb.answer()
    cart_add(uid, pid, 1 if kind in ("a", "ca") else -1)
    await show(cb, prod_view(uid, l, pid) if kind in ("a", "m") else cart_view(uid, l)); await cb.answer()
@r.callback_query(F.data == "cart")
async def c_cart(cb: CallbackQuery): await show(cb, cart_view(cb.from_user.id, lang(cb.from_user.id))); await cb.answer()
@r.callback_query(F.data == "clear")
async def c_clear(cb: CallbackQuery):
    cart_clear(cb.from_user.id); await show(cb, cart_view(cb.from_user.id, lang(cb.from_user.id))); await cb.answer(tr(lang(cb.from_user.id), "cleared"))

# --- оформление заказа
def house_kb(l): return IM(inline_keyboard=[[IB(text=str(h), callback_data=f"h:{h}") for h in HOUSES], [IB(text=tr(l, "cancel"), callback_data="cancel")]])
@r.callback_query(F.data == "go")
async def go(cb: CallbackQuery, state: FSMContext):
    uid = cb.from_user.id; l = lang(uid); u = user(uid)
    if not cart_items(uid): return await cb.answer(tr(l, "empty_cart_co"), show_alert=True)
    await cb.answer()
    if u["house"] in HOUSES and u["name"] and u["phone"]:
        kb = IM(inline_keyboard=[[IB(text=tr(l, "use_saved"), callback_data="usesaved")], [IB(text=tr(l, "new_addr"), callback_data="newaddr")]])
        return await cb.message.answer(tr(l, "saved_ask", a=esc(addr(l, u["house"], u["ent"], u["fl"], u["ap"])), n=esc(u["name"]), ph=esc(u["phone"])), reply_markup=kb)
    await state.set_state(Co.house); await cb.message.answer(tr(l, "ask_house"), reply_markup=house_kb(l))
@r.callback_query(F.data == "newaddr")
async def newaddr(cb: CallbackQuery, state: FSMContext):
    l = lang(cb.from_user.id); await state.set_state(Co.house); await cb.message.answer(tr(l, "ask_house"), reply_markup=house_kb(l)); await cb.answer()
def skip_kb(l): return IM(inline_keyboard=[[IB(text=tr(l, "skip"), callback_data="skip")]])
@r.callback_query(F.data == "usesaved")
async def usesaved(cb: CallbackQuery, state: FSMContext):
    u = user(cb.from_user.id); l = lang(cb.from_user.id)
    await state.update_data(h=u["house"], ent=u["ent"], fl=u["fl"], ap=u["ap"], name=u["name"], phone=u["phone"])
    await state.set_state(Co.cm); await cb.message.answer(tr(l, "ask_cm"), reply_markup=skip_kb(l)); await cb.answer()
@r.callback_query(F.data == "cancel")
async def cancel_cb(cb: CallbackQuery, state: FSMContext):
    await state.clear(); l = lang(cb.from_user.id); await cb.message.answer(tr(l, "cancelled"), reply_markup=menu_kb(l)); await cb.answer()
@r.callback_query(Co.house, F.data.regexp(r"^h:\d+$"))
async def s_house(cb: CallbackQuery, state: FSMContext):
    h = int(cb.data[2:]); l = lang(cb.from_user.id)
    if h not in HOUSES: return await cb.answer(tr(l, "only"), show_alert=True)
    await state.update_data(h=h); await state.set_state(Co.ent); await cb.message.answer(tr(l, "ask_ent")); await cb.answer()
async def num_step(m: Message, state: FSMContext, key, nxt, ask):
    l = lang(m.from_user.id); v = (m.text or "").strip()
    if v != "-" and not re.fullmatch(r"\d{1,4}", v): return await m.answer(tr(l, "bad_num"))
    await state.update_data(**{key: v}); await state.set_state(nxt); await m.answer(tr(l, ask))
@r.message(Co.ent)
async def s_ent(m: Message, state: FSMContext): await num_step(m, state, "ent", Co.fl, "ask_fl")
@r.message(Co.fl)
async def s_fl(m: Message, state: FSMContext): await num_step(m, state, "fl", Co.ap, "ask_ap")
@r.message(Co.ap)
async def s_ap(m: Message, state: FSMContext): await num_step(m, state, "ap", Co.name, "ask_name")
@r.message(Co.name)
async def s_name(m: Message, state: FSMContext):
    l = lang(m.from_user.id); v = (m.text or "").strip()
    if len(v) < 2: return await m.answer(tr(l, "bad_name"))
    await state.update_data(name=v[:60]); await state.set_state(Co.phone)
    kb = RM(keyboard=[[KB(text=tr(l, "share"), request_contact=True)]], resize_keyboard=True, one_time_keyboard=True)
    await m.answer(tr(l, "ask_phone"), reply_markup=kb)
@r.message(Co.phone)
async def s_phone(m: Message, state: FSMContext):
    l = lang(m.from_user.id); ph = norm_phone(m.contact.phone_number if m.contact else m.text)
    if not ph: return await m.answer(tr(l, "bad_phone"))
    await state.update_data(phone=ph); await state.set_state(Co.cm)
    await m.answer("👌", reply_markup=ReplyKeyboardRemove()); await m.answer(tr(l, "ask_cm"), reply_markup=skip_kb(l))
async def ask_pay(msg: Message, state: FSMContext, l):
    await state.set_state(Co.pay)
    await msg.answer(tr(l, "ask_pay"), reply_markup=IM(inline_keyboard=[[IB(text=tr(l, "payc"), callback_data="pay:payc")], [IB(text=tr(l, "payt"), callback_data="pay:payt")]]))
@r.message(Co.cm)
async def s_cm(m: Message, state: FSMContext):
    await state.update_data(cm=(m.text or "").strip()[:200]); await ask_pay(m, state, lang(m.from_user.id))
@r.callback_query(Co.cm, F.data == "skip")
async def s_skip(cb: CallbackQuery, state: FSMContext):
    await state.update_data(cm=""); await ask_pay(cb.message, state, lang(cb.from_user.id)); await cb.answer()
@r.callback_query(Co.pay, F.data.regexp(r"^pay:(payc|payt)$"))
async def s_pay(cb: CallbackQuery, state: FSMContext):
    uid = cb.from_user.id; l = lang(uid); await state.update_data(pay=cb.data[4:]); d = await state.get_data(); await state.set_state(Co.ok)
    items = cart_items(uid)
    if not items: await state.clear(); return await cb.message.answer(tr(l, "cart_empty"))
    kb = IM(inline_keyboard=[[IB(text=tr(l, "confirm"), callback_data="confirm")], [IB(text=tr(l, "cancel"), callback_data="cancel")]])
    await cb.message.answer(tr(l, "confirm_title") + "\n\n" + order_text(l, items, d), reply_markup=kb); await cb.answer()
@r.callback_query(Co.ok, F.data == "confirm")
async def s_confirm(cb: CallbackQuery, state: FSMContext):
    uid = cb.from_user.id; l = lang(uid); d = await state.get_data(); items = cart_items(uid)
    if not items or d.get("h") not in HOUSES: await state.clear(); return await cb.answer(tr(l, "only"), show_alert=True)
    total = cart_total(items)
    cur = db.execute("insert into orders(uid,ts,total,text) values(?,?,?,?)", (uid, int(time.time()), total, ""))
    no = cur.lastrowid
    who = f'👤 <a href="tg://user?id={uid}">{esc(cb.from_user.full_name)}</a>' + (f" @{cb.from_user.username}" if cb.from_user.username else "")
    admin_text = order_text("ru", items, d, no, who)
    db.execute("update orders set text=? where id=?", (admin_text, no)); db.commit()
    upd(uid, name=d["name"], phone=d["phone"], house=d["h"], ent=d["ent"], fl=d["fl"], ap=d["ap"])
    cart_clear(uid); await state.clear()
    await cb.message.edit_text(order_text(l, items, d, no))
    sent = False
    if ADMIN:
        kb = IM(inline_keyboard=[[IB(text="✅ Принят", callback_data=f"o:{no}:acc"), IB(text="🚚 Доставлен", callback_data=f"o:{no}:del")], [IB(text="❌ Отменён", callback_data=f"o:{no}:can")]])
        try: await cb.bot.send_message(ADMIN, admin_text, reply_markup=kb); sent = True
        except Exception: logging.exception("Не удалось отправить заказ продавцу")
    await cb.message.answer(tr(l, "placed" if sent else "placed_noadm", no=no), reply_markup=menu_kb(l)); await cb.answer()

# --- продавец меняет статус
@r.callback_query(F.data.regexp(r"^o:\d+:(acc|del|can)$"))
async def order_status(cb: CallbackQuery):
    if not ADMIN or cb.message.chat.id != ADMIN: return await cb.answer()
    _, no, st = cb.data.split(":"); o = db.execute("select * from orders where id=?", (int(no),)).fetchone()
    if not o: return await cb.answer()
    db.execute("update orders set status=? where id=?", (st, o["id"])); db.commit()
    label = {"acc": "✅ Принят", "del": "🚚 Доставлен", "can": "❌ Отменён"}[st]
    kb = None if st in ("del", "can") else cb.message.reply_markup
    try: await cb.message.edit_text(o["text"] + f"\n\n<b>Статус: {label}</b>", reply_markup=kb)
    except TelegramBadRequest: pass
    try: await cb.bot.send_message(o["uid"], tr(lang(o["uid"]), {"acc": "s_acc", "del": "s_del", "can": "s_can"}[st], no=o["id"]))
    except Exception: logging.exception("Не удалось уведомить покупателя")
    await cb.answer(label)

async def main():
    if not TOKEN: raise SystemExit("Укажите BOT_TOKEN (токен от @BotFather).")
    logging.basicConfig(level=logging.INFO)
    if not ADMIN: logging.warning("ADMIN_CHAT_ID не задан: заказы не будут уходить продавцу. Отправьте /id в чате продавца.")
    bot = Bot(TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher(storage=MemoryStorage()); dp.include_router(r)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
