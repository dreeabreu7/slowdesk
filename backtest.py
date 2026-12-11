"""Motor de backtest: sem look-ahead (sinal no fecho de t, execucao no fecho de t+1), com custos."""
import math
from strategies import STRATS, trend_sma, buy_hold

COST = 0.0015          # 0.10% taxa + 0.05% slippage por lado
LAG = 1                # dias entre sinal e execucao
WARMUP = 300           # dias ignorados no inicio (todas as estrategias comparadas no mesmo periodo)
SPLIT = "2022-01-01"   # in-sample < SPLIT <= out-of-sample

def net_returns(sig, close):
    n = len(close)
    pos = [sig[i - 1 - LAG] if i - 1 - LAG >= 0 else 0 for i in range(n)]
    r = [0.0] * n
    for i in range(1, n):
        r[i] = pos[i] * (close[i] / close[i - 1] - 1) - abs(pos[i] - pos[i - 1]) * COST
    return r, pos

def curve(r, a, b):
    eq, v = [], 1.0
    for i in range(a, b):
        v *= 1 + r[i]
        eq.append(v)
    return eq

def metrics(r, pos, a, b):
    if b - a < 30:
        return None
    eq = curve(r, a, b)
    days = b - a
    cagr = eq[-1] ** (365.0 / days) - 1 if eq[-1] > 0 else -1
    rs = r[a:b]
    mu = sum(rs) / len(rs)
    sd = math.sqrt(sum((x - mu) ** 2 for x in rs) / len(rs)) or 1e-12
    peak, mdd = 1.0, 0.0
    for v in eq:
        peak = max(peak, v)
        mdd = min(mdd, v / peak - 1)
    entries = sum(1 for i in range(max(a, 1), b) if pos[i] == 1 and pos[i - 1] == 0)
    return dict(cagr=cagr, vol=sd * math.sqrt(365), sharpe=mu / sd * math.sqrt(365), maxdd=mdd,
                calmar=cagr / abs(mdd) if mdd else 0, exposure=sum(pos[a:b]) / days, trades=entries, mult=eq[-1])

def dca(close, dates, a, b, monthly=100.0):
    units = invested = 0.0
    last = None
    for i in range(a, b):
        m = dates[i][:7]
        if m != last:
            units += monthly / close[i]; invested += monthly; last = m
    val = units * close[b - 1]
    return dict(invested=invested, value=val, mult=val / invested if invested else 0)

def split_index(dates):
    return next((i for i, d in enumerate(dates) if d >= SPLIT), len(dates))

def evaluate(d):
    """Corre todas as estrategias num ativo. d tem date, close, fng."""
    n = len(d["close"]); a = WARMUP; s = split_index(d["date"])
    out = {"strategies": {}, "periods": {"all": [d["date"][a], d["date"][-1]],
           "is": [d["date"][a], d["date"][s - 1]], "oos": [d["date"][s], d["date"][-1]]}}
    for name, (fn, desc) in STRATS.items():
        sig = fn(d)
        r, pos = net_returns(sig, d["close"])
        out["strategies"][name] = dict(desc=desc, signal_now=sig[-1],
            all=metrics(r, pos, a, n), is_=metrics(r, pos, a, s), oos=metrics(r, pos, s, n),
            eq=curve(r, a, n), pos=pos[a:n])
    # sensibilidade (SMA N) + walk-forward
    sens = []
    for N in (50, 75, 100, 125, 150, 200, 250, 300):
        r, pos = net_returns(trend_sma(N)(d), d["close"])
        sens.append(dict(n=N, all=metrics(r, pos, a, n), is_=metrics(r, pos, a, s), oos=metrics(r, pos, s, n)))
    out["sens"] = sens
    best = max(sens, key=lambda x: x["is_"]["sharpe"])
    out["walkforward"] = dict(best_n=best["n"], is_=best["is_"], oos=best["oos"])
    out["dca"] = dca(d["close"], d["date"], a, n)
    out["verdicts"] = verdicts(out)
    return out

def verdicts(o):
    """Regra explicita e conservadora. APROVADA so se bate o Buy&Hold em risco-retorno nos DOIS periodos,
    reduz o drawdown no out-of-sample e se a familia de parametros vizinhos tambem funciona."""
    bh = o["strategies"]["Buy & Hold"]
    sens_ok = sum(1 for x in o["sens"] if x["oos"]["sharpe"] >= bh["oos"]["sharpe"]) / len(o["sens"])
    res = {}
    for name, s in o["strategies"].items():
        if name == "Buy & Hold":
            continue
        why = []
        if s["is_"]["sharpe"] < bh["is_"]["sharpe"]: why.append("Sharpe in-sample abaixo do B&H")
        if s["oos"]["sharpe"] < bh["oos"]["sharpe"]: why.append("Sharpe out-of-sample abaixo do B&H")
        if s["oos"]["maxdd"] < bh["oos"]["maxdd"] * 0.7 or s["oos"]["maxdd"] < -0.5:
            why.append("drawdown OOS não reduz o suficiente")
        if s["all"]["trades"] < 6: why.append("poucas operações (amostra pequena)")
        if name.startswith("Tendência SMA") and sens_ok < 0.6: why.append("só funciona com certos parâmetros")
        res[name] = dict(ok=not why, why=why)
    return res
