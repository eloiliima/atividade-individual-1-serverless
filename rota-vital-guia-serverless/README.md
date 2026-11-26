# Rota Vital — geração de guias

Este é o projeto SAM local da atividade. Consulte o [README principal](../README.md) para os passos reproduzíveis, resultados dos experimentos, respostas técnicas e checklist de entrega.

## Comandos rápidos

```bash
sam build
sam local invoke -e events/pedido.json
sam local start-api --port 3000
python -m pytest -q tests/unit
```

O endpoint local é `POST /guias`. O template está atualmente com Timeout de 10 segundos; o procedimento para reproduzir o teste inicial com 3 segundos está no README principal.
