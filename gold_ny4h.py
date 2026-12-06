import json, os, urllib.request, urllib.parse
from datetime import datetime
from zoneinfo import ZoneInfo

SYM = "GC=F"
NY = ZoneInfo("America/New_York")
TOKEN = os.environ["TG_TOKEN"]
CHAT_ID = os.environ["TG_CHAT_ID"]
STATE_FILE = "last_signal.txt"

def send_tg(msg):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    data = urllib.parse.urlencode({"chat_id": CHAT_ID, "text": msg}).encode()
    urllib.request.urlopen(urllib.request.Request(url, data=data), timeout=10)

def fetch():
    u = f"https://query1.finance.yahoo.com/v8/finance/chart/{SYM}?interval=5m&range=5d"
    r = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
    j = json.loads(urllib.request.urlopen(r, timeout=10).read().decode())["chart"]["result"][0]
    ts = j["timestamp"]
    q = j["indicators"]["quote"][0]
    out = []
    for i, t in enumerate(ts):
        if None not in (q["open"][i], q["high"][i], q["low"][i], q["close"][i]):
            out.append((datetime.fromtimestamp(t, NY), q["open"][i], q["high"][i], q["low"][i], q["close"][i]))
    return out

def main():
    bars = fetch()
    if len(bars) < 10:
        return
    closed = bars[:-1]
    day = closed[-1][0].date()
    r4 = [b for b in closed if b[0].date() == day and 0 <= b[0].hour < 4]
    if len(r4) < 12:
        prev_days = sorted({b[0].date() for b in closed if b[0].date() < day})
        if prev_days:
            day = prev_days[-1]
            r4 = [b for b in closed if b[0].date() == day and 0 <= b[0].hour < 4]
    if not r4:
        return

    hi4 = max(b[2] for b in r4)
    lo4 = min(b[3] for b in r4)
    after = [b for b in closed if b[0].date() == day and b[0].hour >= 4]
    if len(after) < 2:
        return

    last = after[-1]
    swept_lo = [b for b in after[:-1] if b[4] < lo4]
    swept_hi = [b for b in after[:-1] if b[4] > hi4]

    sig = None
    if swept_lo and last[4] > last[1] and lo4 <= last[4] <= hi4:
        sl = round(min(b[3] for b in after[-6:]) - 0.5, 2)
        ent = round(last[4], 2)
        tp = round(ent + 2 * (ent - sl), 2)
        sig = f"BUY GOLD @ {ent}\nSL: {sl}\nTP (1:2): {tp}"
    elif swept_hi and last[4] < last[1] and lo4 <= last[4] <= hi4:
        sl = round(max(b[2] for b in after[-6:]) + 0.5, 2)
        ent = round(last[4], 2)
        tp = round(ent - 2 * (sl - ent), 2)
        sig = f"SELL GOLD @ {ent}\nSL: {sl}\nTP (1:2): {tp}"

    if sig:
        sig_id = f"{day}_{last[0].strftime('%H:%M')}_{sig.splitlines()[0]}"
        old_id = open(STATE_FILE).read().strip() if os.path.exists(STATE_FILE) else ""
        if sig_id != old_id:
            msg = f"GOLD (XAUUSD) - Falso Breakout NY 4H\nRange 4H ({day}): {lo4:.2f} - {hi4:.2f}\n\n{sig}"
            send_tg(msg)
            open(STATE_FILE, "w").write(sig_id)

if __name__ == "__main__":
    main()
