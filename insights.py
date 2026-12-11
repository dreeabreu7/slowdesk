"""Insights atuais: regime de mercado, sinais, volatilidade, sentimento, yields. Texto por regras (+ LLM opcional)."""
import json, os, math, urllib.request
from strategies import sma, STRATS

def pct(a, b):
    return a / b - 1 if b else 0

def asset_insight(name, d, ev):
    c, n = d["close"], len(d["close"])
    ma50, ma200 = sma(c, 50)[-1], sma(c, 200)[-1]
    rets = [c[i] / c[i - 1] - 1 for i in range(1, n)]
    vol = lambda i: math.sqrt(sum(x * x for x in rets[i - 30:i]) / 30) * math.sqrt(365)
    vols = [vol(i) for i in range(60, len(rets) + 1, 5)]
    v_now = vol(len(rets))
    v_pct = sum(1 for v in vols if v <= v_now) / len(vols)
    ath = max(c)
    sig = {k: ev["strategies"][k]["signal_now"] for k in ev["strategies"] if k != "Buy & Hold"}
    appr = {k: v["ok"] for k, v in ev["verdicts"].items()}
    appr_sig = [k for k in sig if appr.get(k) and sig[k]]
    appr_all = [k for k in sig if appr.get(k)]
    return dict(asset=name, price=c[-1], date=d["date"][-1],
                r7=pct(c[-1], c[-8]), r30=pct(c[-1], c[-31]), r90=pct(c[-1], c[-91]), r365=pct(c[-1], c[-366]) if n > 366 else None,
                dd_ath=c[-1] / ath - 1, vs_sma200=c[-1] / ma200 - 1 if ma200 else None, sma50_above=bool(ma50 and ma200 and ma50 > ma200),
                vol30=v_now, vol_pct=v_pct, signals=sig, approved=appr_all, approved_long=appr_sig)

def sentiment(fng, today):
    ks = sorted(fng)
    if not ks:
        return None
    v = [fng[k] for k in ks]
    return dict(now=v[-1], avg7=sum(v[-7:]) / 7, avg30=sum(v[-30:]) / 30, pct=sum(1 for x in v if x <= v[-1]) / len(v), date=ks[-1])

def narrative(ins, sent, yields):
    L = []
    for a in ins:
        regime = "acima" if (a["vs_sma200"] or 0) > 0 else "abaixo"
        L.append("%s: preço %s da média de 200 dias (%+.0f%%), %+.0f%% do máximo histórico, volatilidade 30d no percentil %d%% do histórico." %
                 (a["asset"], regime, 100 * (a["vs_sma200"] or 0), 100 * a["dd_ath"], 100 * a["vol_pct"]))
        if a["approved"]:
            on = a["approved_long"]
            L.append("   Estratégias aprovadas no backtest: %s. Sinal atual: %s." % (", ".join(a["approved"]),
                     ("LONG em " + ", ".join(on)) if on else "CASH (nenhuma pede exposição)"))
        else:
            L.append("   Nenhuma estratégia passou o crivo do backtest neste ativo: sem vantagem estatística demonstrada.")
    if sent:
        mood = "medo extremo" if sent["now"] <= 25 else "medo" if sent["now"] <= 45 else "neutro" if sent["now"] <= 55 else "ganância"
        L.append("Sentimento (Fear & Greed): %d (%s), média 30d %.0f. Sentimento extremo é contexto, não sinal de entrada isolado (a estratégia contrária é testada acima)." %
                 (sent["now"], mood, sent["avg30"]))
    if yields:
        L.append("Alternativa de baixo risco: stablecoins em protocolos grandes rendem até ~%.1f%%/ano (base), com risco de contraparte/depeg." % yields[0]["apy_base"])
    return L

def llm_summary(payload):
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        return None
    prompt = ("És um analista prudente. Com base APENAS nestes dados (JSON), escreve em português de Portugal um resumo de 120-160 palavras: "
              "regime de mercado, o que as estratégias aprovadas dizem hoje, 2 cenários com o que os invalidaria, e riscos. "
              "Nunca prometas resultados nem uses linguagem de certeza.\n\n" + json.dumps(payload, ensure_ascii=False)[:12000])
    try:
        req = urllib.request.Request("https://api.anthropic.com/v1/messages", method="POST",
              headers={"x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"},
              data=json.dumps({"model": os.environ.get("SLOWDESK_MODEL", "claude-sonnet-5-5"), "max_tokens": 700,
                               "messages": [{"role": "user", "content": prompt}]}).encode())
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read().decode())["content"][0]["text"]
    except Exception:
        return None
