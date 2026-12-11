"""Dados: precos diarios (Binance spot, endpoint publico), Fear&Greed, yields de stablecoins (DefiLlama)."""
import csv, json, os, time, urllib.request, urllib.error, datetime as dt

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "data")
os.makedirs(CACHE, exist_ok=True)
UA = {"User-Agent": "slowdesk/1.0"}
BINANCE = "https://data-api.binance.vision/api/v3/klines"   # endpoint publico de dados (sem chave)

def get_json(url, timeout=30, tries=3):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
                return json.loads(r.read().decode())
        except Exception:
            time.sleep(1.5 * (i + 1))
    return None

def ymd(ms):
    return dt.datetime.fromtimestamp(ms / 1000, dt.timezone.utc).strftime("%Y-%m-%d")

def load_prices(symbol, start="2017-08-17"):
    """Candles diarios fechados (cache incremental em CSV). Devolve dict de listas."""
    path = os.path.join(CACHE, symbol + ".csv")
    rows = []
    if os.path.exists(path):
        with open(path) as f:
            rows = [r for r in csv.reader(f)][1:]
    last = rows[-1][0] if rows else None
    t = int(dt.datetime.strptime(last or start, "%Y-%m-%d").replace(tzinfo=dt.timezone.utc).timestamp() * 1000)
    if last:
        t += 86400000
    now_ms = int(time.time() * 1000)
    new = []
    while t < now_ms:
        k = get_json("%s?symbol=%s&interval=1d&startTime=%d&limit=1000" % (BINANCE, symbol, t))
        if not k:
            break
        for c in k:
            if c[6] < now_ms:                      # so candles ja fechados
                new.append([ymd(c[0]), c[1], c[2], c[3], c[4], c[5]])
        t = k[-1][0] + 86400000
        if len(k) < 1000:
            break
    if new:
        seen = {r[0] for r in rows}
        rows += [r for r in new if r[0] not in seen]
        rows.sort()
        with open(path, "w", newline="") as f:
            w = csv.writer(f); w.writerow(["date", "open", "high", "low", "close", "volume"]); w.writerows(rows)
    if not rows:
        raise RuntimeError("sem dados para " + symbol)
    return dict(date=[r[0] for r in rows], close=[float(r[4]) for r in rows],
                high=[float(r[2]) for r in rows], low=[float(r[3]) for r in rows])

def load_fng():
    """Fear & Greed diario (alternative.me). dict date->valor."""
    path = os.path.join(CACHE, "fng.json")
    d = get_json("https://api.alternative.me/fng/?limit=0&format=json")
    if d and d.get("data"):
        out = {ymd(int(x["timestamp"]) * 1000): int(x["value"]) for x in d["data"]}
        json.dump(out, open(path, "w"))
        return out
    return json.load(open(path)) if os.path.exists(path) else {}

def load_yields():
    """Yields de stablecoins 'single exposure' em protocolos grandes (DefiLlama)."""
    d = get_json("https://yields.llama.fi/pools", timeout=60)
    if not d:
        return []
    res = []
    for p in d.get("data", []):
        if p.get("stablecoin") and p.get("exposure") == "single" and p.get("ilRisk") == "no" \
                and (p.get("tvlUsd") or 0) >= 300e6 and p.get("apyBase") is not None and 0 < p["apyBase"] < 25:
            res.append(dict(project=p["project"], chain=p["chain"], symbol=p["symbol"], tvl=p["tvlUsd"],
                            apy_base=p["apyBase"], apy_reward=p.get("apyReward") or 0))
    res.sort(key=lambda r: -r["apy_base"])
    return res[:10]
