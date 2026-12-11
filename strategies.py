"""Estrategias diarias long/flat. Cada uma devolve sinais 0/1 decididos com dados ate ao fecho de t."""

def sma(xs, n):
    out, s = [None] * len(xs), 0.0
    for i, x in enumerate(xs):
        s += x
        if i >= n:
            s -= xs[i - n]
        if i >= n - 1:
            out[i] = s / n
    return out

def buy_hold(d):
    return [1] * len(d["close"])

def trend_sma(n):
    def f(d):
        c, m = d["close"], sma(d["close"], n)
        return [1 if m[i] is not None and c[i] > m[i] else 0 for i in range(len(c))]
    f.__name__ = "SMA%d" % n
    return f

def cross(a, b):
    def f(d):
        c = d["close"]; ma, mb = sma(c, a), sma(c, b)
        return [1 if ma[i] is not None and mb[i] is not None and ma[i] > mb[i] else 0 for i in range(len(c))]
    return f

def donchian(nin, nout):
    def f(d):
        c, pos, out = d["close"], 0, []
        for i in range(len(c)):
            if i >= max(nin, nout):
                if not pos and c[i] > max(c[i - nin:i]):
                    pos = 1
                elif pos and c[i] < min(c[i - nout:i]):
                    pos = 0
            out.append(pos)
        return out
    return f

def trend_mom(n=200, m=90):
    def f(d):
        c, ma = d["close"], sma(d["close"], n)
        return [1 if ma[i] is not None and i >= m and c[i] > ma[i] and c[i] / c[i - m] - 1 > 0 else 0
                for i in range(len(c))]
    return f

def fng_contrarian(buy_below=25, sell_above=55):
    def f(d):
        pos, out = 0, []
        for v in d["fng"]:
            if v is not None:
                if not pos and v <= buy_below:
                    pos = 1
                elif pos and v >= sell_above:
                    pos = 0
            out.append(pos)
        return out
    return f

# nome -> (funcao, descricao)
STRATS = {
    "Buy & Hold":        (buy_hold, "Referencia: comprar e manter"),
    "Tendência SMA200":  (trend_sma(200), "Long se preço > média 200d, senão cash"),
    "Tendência SMA100":  (trend_sma(100), "Long se preço > média 100d, senão cash"),
    "Cruzamento 50/200": (cross(50, 200), "Long se SMA50 > SMA200"),
    "Donchian 100/50":   (donchian(100, 50), "Entra em máx. 100d, sai em mín. 50d"),
    "Tendência+Momentum": (trend_mom(200, 90), "SMA200 e retorno 90d positivo"),
    "Medo&Ganância":     (fng_contrarian(), "Contrária: compra medo extremo (<=25), vende >=55"),
}
