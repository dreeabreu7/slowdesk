#!/usr/bin/env python3
"""SlowDesk: atualiza dados, corre backtests, gera insights e escreve docs/index.html. Uso: python3 run.py"""
import json, os, time, datetime as dt
from data import load_prices, load_fng, load_yields
from backtest import evaluate, WARMUP, COST, SPLIT
import insights as I
from report import render

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = {"BTC": "BTCUSDT", "ETH": "ETHUSDT", "SOL": "SOLUSDT"}
STEP = 7   # amostragem semanal das curvas no HTML

def main():
    fng = load_fng()
    out = dict(generated=dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
               cfg=dict(cost=COST, split=SPLIT, warmup=WARMUP), assets={}, insights=[])
    for name, sym in ASSETS.items():
        print("a processar", name, flush=True)
        d = load_prices(sym)
        d["fng"] = [fng.get(x) for x in d["date"]]
        if len(d["close"]) < WARMUP + 400:
            continue
        ev = evaluate(d)
        dates = d["date"][WARMUP:]
        idx = list(range(0, len(dates), STEP)) + ([len(dates) - 1] if (len(dates) - 1) % STEP else [])
        for s in ev["strategies"].values():
            s["eq"] = [round(s["eq"][i], 4) for i in idx]
            s["pos"] = None
        ev["dates"] = [dates[i] for i in idx]
        out["assets"][name] = ev
        out["insights"].append(I.asset_insight(name, d, ev))
    out["sentiment"] = I.sentiment(fng, None)
    out["yields"] = load_yields()
    out["narrative"] = I.narrative(out["insights"], out["sentiment"], out["yields"])
    out["llm"] = I.llm_summary(dict(insights=out["insights"], sentiment=out["sentiment"], yields=out["yields"][:3]))
    os.makedirs(os.path.join(HERE, "docs"), exist_ok=True)
    json.dump(out, open(os.path.join(HERE, "docs", "results.json"), "w"), indent=1, ensure_ascii=False)
    open(os.path.join(HERE, "docs", "index.html"), "w", encoding="utf-8").write(render(out))
    print("ok -> docs/index.html")

if __name__ == "__main__":
    main()
