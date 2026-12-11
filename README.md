# SlowDesk
Backtester + relatório de insights para estratégias LENTAS (sinais diários). Sem dinheiro real, sem chaves obrigatórias.

    python3 run.py          # ~15 s -> abre docs/index.html no browser

Só precisa de Python 3.9+. Dados: Binance (preços diários), alternative.me (Fear&Greed), DefiLlama (yields).
Opcional: `export ANTHROPIC_API_KEY=...` para um resumo escrito por IA no topo do relatório.

## Sempre online (grátis, sem PC ligado)
1. Cria um repositório GitHub privado ou público e faz push desta pasta.
2. Settings > Pages > Source: **GitHub Actions**.
3. (opcional) Settings > Secrets > `ANTHROPIC_API_KEY`.
4. O workflow `.github/workflows/daily.yml` corre todos os dias e publica o relatório num URL.
(Páginas em repositório privado precisam de plano pago; em público ficam abertas a qualquer pessoa com o link.)

## Metodologia (resumo)
- Sinal no fecho de t, execução no fecho de t+1, custos 0,15%/lado, 300 dias de aquecimento ignorados.
- Corte in-sample/out-of-sample em 2022-01-01. "Aprovada" = Sharpe >= Buy&Hold nos dois períodos, drawdown OOS
  claramente menor, >=6 entradas e, para SMA, >=60% dos N vizinhos também batem o B&H fora da amostra.
- Várias estratégias testadas => risco de sorte. O próximo passo é paper trading em tempo real, nunca dinheiro direto.
