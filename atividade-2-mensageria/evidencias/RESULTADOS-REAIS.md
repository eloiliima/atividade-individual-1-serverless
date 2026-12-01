# Evidência de execução real — GitHub Actions

**Data:** 01/12/2026 · **Ambiente:** runner Ubuntu do GitHub Actions, Python 3.12, Docker Compose e ElasticMQ.

**Execução:** https://github.com/eloiliima/atividade-individual-1-serverless/actions/runs/46745942330

**Artefato com logs brutos dos consumidores:** https://github.com/eloiliima/atividade-individual-1-serverless/actions/runs/46745942330/artifacts/15541770048

## Resultados observados
- Fila SQS compatível criada, com `VisibilityTimeout=15`.
- Produtor publicou 21 mensagens por cenário (20 com `requisicaoId` e 1 sem).
- Cenário com **um consumidor**, PID **2606**: 20 guias geradas de R-001 a R-020.
- Reentrega da mensagem inválida no cenário com um consumidor: mesmo `MessageId=bc7a3d73-435d-4fb6-96ed-d889fccb3a42`, contagens **1, 2 e 3**, horários **21:10:56**, **21:11:11**, **21:11:26** UTC, separados por 15 segundos.
- Cenário com **dois consumidores**: PID **2656** gerou **10 guias** (R-001, R-003, ..., R-019); PID **2657** gerou **10 guias** (R-002, R-004, ..., R-020). O total foi 20.
- No cenário com dois consumidores, a mensagem inválida manteve o mesmo `MessageId=a81fc12a-ce1c-4af8-bb8d-6cca3e1bdac3` e passou pelas contagens **1, 2 e 3** em **21:11:32**, **21:11:47** e **21:12:02** UTC. As duas primeiras tentativas foram observadas pelo PID 2656 e a terceira pelo PID 2657.
- O teste automatizado registrou `Cenario 1 guia por consumidor [20]`, `Cenario 2 guia por consumidor [10, 10]`, `Cenarios validados`.
- A ordem de processamento global não é garantida pela fila Standard. Nesta execução os IDs foram divididos entre os PIDs ímpares e pares; os logs por consumidor não permitem reconstruir com precisão a ordem global de entrega.

**Limitações da evidência:** esta foi uma execução remota real em Docker no GitHub Actions, não uma gravação da tela do aluno. O enunciado pede também prints de tela e um vídeo de até 3 minutos mostrando os eventos. Os logs anexados são evidências técnicas, mas não substituem necessariamente esses arquivos visuais.

## Como obter os logs
Abra a execução acima, localize a seção *Artifacts* e baixe `logs-mensageria-elasticmq`. Há três logs de consumidores e o documento de instruções da pasta.
