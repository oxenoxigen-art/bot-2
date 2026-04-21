import time
import requests

# =============== CONFIG ===============

TOKEN = "8732279229:AAEMvy5CqsM2J5py4ZD5vdVs1owqKvE_Hcw"
CHAT_ID = "-1003801436411"

COINPAPRIKA_BASE = "https://api.coinpaprika.com/v1"

previous_prices = {}
previous_global_cap = None

# =============== DATA FETCH ===============

def get_top_10_market_cap():
    url = f"{COINPAPRIKA_BASE}/tickers"
    r = requests.get(url, timeout=20)
    r.raise_for_status()
    data = r.json()

    data = [c for c in data if isinstance(c.get("rank"), int)]
    data.sort(key=lambda x: x["rank"])

    return data[:10]


def get_trending_10():
    url = f"{COINPAPRIKA_BASE}/tickers"
    r = requests.get(url, timeout=20)
    r.raise_for_status()
    data = r.json()

    coins = [
        c for c in data
        if c.get("quotes", {}).get("USD", {}).get("percent_change_24h") is not None
    ]

    coins.sort(
        key=lambda x: x["quotes"]["USD"]["percent_change_24h"],
        reverse=True
    )

    top10 = coins[:10]

    result = []
    for coin in top10:
        symbol = coin["symbol"]
        price = coin["quotes"]["USD"]["price"]
        result.append({"symbol": symbol, "price": price})

    return result


def get_global_market_cap():
    url = f"{COINPAPRIKA_BASE}/global"
    r = requests.get(url, timeout=10)
    r.raise_for_status()
    return r.json().get("market_cap_usd")


# =============== SEASON INDEXES ===============

def get_bitcoin_altcoin_indexes():
    url = "https://www.blockchaincenter.net/api/altcoin-season-index"
    try:
        r = requests.get(url, timeout=10)
        r.raise_for_status()
        data = r.json()

        btc = data.get("bitcoinSeasonIndex")
        alt = data.get("altcoinSeasonIndex")

        return btc, alt
    except:
        return None, None


# =============== LOGIC ===============

def get_emoji(old, new):
    if old is None:
        return "🟢"
    return "🟢" if new > old else "🔴"


def format_price(v):
    return f"<b>{v:.2f}$</b>" if v >= 1 else f"<b>{v:.6f}$</b>"


def format_global_cap(v):
    if v >= 1_000_000_000_000:
        return f"<b>{v/1_000_000_000_000:.2f}T$</b>"
    if v >= 1_000_000_000:
        return f"<b>{v/1_000_000_000:.2f}B$</b>"
    return f"<b>{v:,.0f}$</b>"


def build_two_columns(left_list, right_list):
    max_len = max(len(left_list), len(right_list))
    left_list += [""] * (max_len - len(left_list))
    right_list += [""] * (max_len - len(right_list))

    col_width = 32

    lines = []
    for l, r in zip(left_list, right_list):
        lines.append(f"{l:<{col_width}} {r:<{col_width}}")
    return "\n".join(lines)


def build_message(top_market, trending, global_cap, btc_index, alt_index):
    global previous_prices, previous_global_cap

    # LEFT COLUMN = MARKET CAP
    market_lines = []
    for coin in top_market:
        symbol = coin["symbol"]
        price = coin["quotes"]["USD"]["price"]
        old = previous_prices.get(symbol)
        emoji = get_emoji(old, price)
        previous_prices[symbol] = price
        market_lines.append(f"{emoji} {symbol} {format_price(price)}")

    # RIGHT COLUMN = TRENDING
    trending_lines = []
    for coin in trending:
        symbol = coin["symbol"]
        price = coin["price"]
        old = previous_prices.get(symbol)
        emoji = get_emoji(old, price)
        previous_prices[symbol] = price
        trending_lines.append(f"{emoji} {symbol} {format_price(price)}")

    # BUILD TWO COLUMNS
    columns = build_two_columns(market_lines, trending_lines)

    # GLOBAL CAP
    old_cap = previous_global_cap
    emoji_cap = get_emoji(old_cap, global_cap)
    previous_global_cap = global_cap

    # FINAL MESSAGE (HTML)
    msg = ""
    msg += "<b>Top 10 by Market Cap:</b>              <b>Top 10 Trending:</b>\n"
    msg += f"<code>{columns}</code>\n\n"
    msg += f"{emoji_cap} Global Market Cap: {format_global_cap(global_cap)}\n"

    if btc_index is not None and alt_index is not None:
        msg += f"🟠 Bitcoin Season Index: <b>{btc_index}</b>\n"
        msg += f"🔵 Altcoin Season Index: <b>{alt_index}</b>\n"

    msg += "\n@cryptomarket_price"

    return msg


# =============== TELEGRAM ===============

def send_to_telegram(text):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    r = requests.post(url, data={
        "chat_id": CHAT_ID,
        "text": text,
        "parse_mode": "HTML"
    })
    print("Telegram response:", r.text)


# =============== MAIN LOOP ===============

def main():
    while True:
        try:
            top_market = get_top_10_market_cap()
            trending = get_trending_10()
            global_cap = get_global_market_cap()
            btc_index, alt_index = get_bitcoin_altcoin_indexes()

            msg = build_message(top_market, trending, global_cap, btc_index, alt_index)
            send_to_telegram(msg)

        except Exception as e:
            print("Error:", e)

        time.sleep(3000)


if __name__ == "__main__":
    main()












