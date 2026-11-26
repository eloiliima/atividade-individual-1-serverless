# Atividade Individual 1 — Serverless

## Identificação

- **Estudante:** [preencher com nome completo]
- **Disciplina:** Infraestrutura de Software — ADS, CESAR School, 2026.2
- **Caminho:** A — AWS SAM CLI local
- **Projeto:** [`rota-vital-guia-serverless/`](./rota-vital-guia-serverless/)

> Este README é um rascunho técnico. Revise as respostas com suas próprias palavras e complete sua identificação antes da entrega.

## O que foi implementado

A função Lambda recebe um evento API Gateway `POST /guias`, lê o JSON do `body` (inclusive quando codificado em Base64), exige a chave exata `requisicaoId` e retorna uma guia com status 201. O campo `invocacaoNesteAmbiente` demonstra o estado global do processo. O payload de teste com `demorar: true` espera cinco segundos.

O template foi iniciado com Timeout de 3 segundos para o experimento. Após registrar o timeout, foi alterado para 10 segundos e reconstruído. Portanto, o [`template.yaml`](./rota-vital-guia-serverless/template.yaml) entregue está atualmente com Timeout 10.

## Pré-requisitos

- Docker Desktop instalado e daemon ativo.
- AWS SAM CLI.
- Python 3.12.
- Git Bash ou WSL no Windows.

Versões verificadas neste ambiente: Docker 29.9.3, SAM CLI 1.174.1 e Python 3.12.10. O teste usa o emulador local do SAM e Docker; não faz deploy nem exige uma conta AWS.

## Reproduzir

Execute os comandos abaixo no Git Bash, a partir da pasta que contém este README. O `--dependency-manager pip` é necessário para o SAM CLI instalado nesta execução.

### Criar o projeto (já criado neste workspace)

```bash
sam init --runtime python3.12 \
  --name rota-vital-guia-serverless \
  --dependency-manager pip \
  --app-template hello-world \
  --package-type Zip \
  --no-interactive
cd rota-vital-guia-serverless
```

O `sam init` desta execução criou uma configuração `EAGER` para `local_start_api`. Para que o primeiro experimento seja realmente sem containers aquecidos, remova `warm_containers = "EAGER"` da seção `[default.local_start_api.parameters]` em `samconfig.toml`. Essa seção já foi removida neste projeto; não remova a configuração de outros comandos que não estejam sendo testados.

### Testes unitários e build

```bash
python -m pip install -r tests/requirements.txt
python -m pytest -q tests/unit
sam build
```

Resultado dos testes unitários locais: **3 passed**.

### Invocar com evento

Com o handler em [`hello_world/app.py`](./rota-vital-guia-serverless/hello_world/app.py), gere o evento API Gateway, compile e invoque duas vezes:

```bash
sam local generate-event apigateway aws-proxy \
  --method POST \
  --path guias \
  > events/pedido.json
python events/prepare_event.py

sam build
sam local invoke -e events/pedido.json
sam local invoke -e events/pedido.json
```

O evento usa `isBase64Encoded: true`; [`events/prepare_event.py`](./rota-vital-guia-serverless/events/prepare_event.py) coloca o payload JSON codificado no evento gerado pelo SAM, e o handler decodifica o corpo antes de interpretá-lo. As respostas esperadas são `statusCode: 201` e `guia: G-R-001`.

### HTTP sem reaproveitamento

Em um terminal:

```bash
sam local start-api --port 3000
```

Em outro terminal, faça três chamadas:

```bash
for i in 1 2 3; do
  echo "=== CHAMADA $i (SEM WARM) ==="
  curl -s -i -X POST http://127.0.0.1:3000/guias \
    -H "Content-Type: application/json" \
    -d '{"requisicaoId":"R-002","hospital":"H-Caruaru"}'
done
```

As respostas observadas foram `invocacaoNesteAmbiente: 1` nas três chamadas. Encerre o servidor com `Ctrl+C`.

### HTTP com `--warm-containers LAZY`

Inicie o servidor:

```bash
sam local start-api --port 3000 --warm-containers LAZY
```

Repita as três chamadas válidas acima. O mesmo container deve retornar os contadores `1`, `2` e `3`. O payload inválido pode ser testado com:

```bash
curl -s -i -X POST http://127.0.0.1:3000/guias \
  -H "Content-Type: application/json" \
  -d '{"hospital":"H-Caruaru"}'
```

Resultado observado: `400 BAD REQUEST` e `{"erro":"requisicaoId obrigatório"}`. Encerre o servidor antes do próximo teste.

### Timeout de 3 segundos e ajuste para 10

O template final está em 10 segundos. Para repetir o primeiro teste, altere temporariamente `Globals.Function.Timeout` para `3` em `template.yaml`, faça o build e inicie a API:

```bash
sam build
sam local start-api --port 3000 --warm-containers LAZY
```

Em outro terminal:

```bash
curl -s -i -X POST http://127.0.0.1:3000/guias \
  -H "Content-Type: application/json" \
  -d '{"requisicaoId":"R-003","demorar":true}'
```

Com Timeout 3, a resposta observada foi `502 BAD GATEWAY`; o log do runtime registrou duração de 3000 ms. Encerre o servidor, altere Timeout para `10` e reconstrua:

```bash
sam build
sam local start-api --port 3000 --warm-containers LAZY
```

Repita a chamada demorada. Resultado observado: `201 CREATED`, `guia: G-R-003`; o runtime levou cerca de 5,08 s e a requisição HTTP local cerca de 8,54 s, incluindo a inicialização/orquestração do SAM. Encerre o servidor com `Ctrl+C`.

## Resultados medidos

| Experimento | Resultado |
|---|---|
| `sam local invoke` — 1ª chamada | `201`, `G-R-001`; 8597 ms de tempo total do comando; Duration 267,20 ms; Billed Duration 268 ms |
| `sam local invoke` — 2ª chamada | `201`, `G-R-001`; 7400 ms de tempo total do comando; Duration 66,90 ms; Billed Duration 67 ms |
| HTTP sem warm | Contador `1`, `1`, `1` |
| HTTP com `LAZY` | Contador `1`, `2`, `3` |
| Payload sem `requisicaoId` | `400 BAD REQUEST` |
| Timeout 3 s | `502 BAD GATEWAY`; runtime encerrou em 3000 ms |
| Timeout 10 s | `201 CREATED`; runtime 5081,05 ms; HTTP local 8535 ms |

O tempo total de `sam local invoke` inclui a inicialização do SAM/Docker e não é o mesmo que a duração faturável da função. No primeiro invoke válido, a imagem Docker já estava baixada; os tempos acima são os registrados na evidência local, não uma previsão de cold start na AWS.

## Respostas às cinco perguntas

### 1. Por que a primeira invocação demorou mais? O que ocorre na fase Init?

A primeira execução precisa preparar o ambiente local: o SAM inicia o container Docker, monta o código e conecta o runtime Python. Dentro da fase **Init** da Lambda, o runtime carrega o módulo, importa `base64`, `json` e `time`, e inicializa a variável global `contador`. Nas execuções seguintes, a imagem local já está em cache. Neste experimento, os tempos totais medidos foram 8597 ms e 7400 ms, enquanto o runtime registrou Durations de 267,20 ms e 66,90 ms, respectivamente. Isso mostra que grande parte do tempo de parede vem da orquestração local; não se deve confundir esse tempo com o tempo faturável da função na AWS.

### 2. O que o campo `invocacaoNesteAmbiente` mostrou? É seguro guardar estado em variável global?

Sem warm containers, as três requisições retornaram `1`, porque cada requisição foi atendida em um ambiente novo. Com `--warm-containers LAZY`, as respostas foram `1`, `2` e `3`, pois o processo foi reaproveitado. Isso demonstra que estado em memória pode sobreviver a mais de uma invocação, mas não há garantia de que o ambiente será mantido: a plataforma pode reciclá-lo ou escalar para outros containers. Estado de negócio deve ficar em armazenamento persistente; variáveis globais servem, no máximo, para caches efêmeros e otimizações seguras.

### 3. O que aconteceu com `demorar: true`? Qual é o limite máximo do Lambda?

O handler espera cinco segundos. Com Timeout 3, o runtime encerrou a execução aos 3000 ms e a API local respondeu `502 BAD GATEWAY`. Com Timeout 10, concluiu em aproximadamente 5081 ms e retornou `201 CREATED`. O limite máximo de uma execução AWS Lambda é **15 minutos (900 segundos)**. Trabalhos maiores podem ser divididos e orquestrados com Step Functions ou filas SQS, ou executados em serviços apropriados para processamento longo, como ECS/Fargate ou AWS Batch.

### 4. Quanto custariam 1.000.000 de execuções a 128 MB e 100 ms em `us-east-1`?

Estimativa com os preços de referência do enunciado, sem Free Tier:

1. Memória: `128 MB / 1024 = 0,125 GB`.
2. Duração: `100 ms / 1000 = 0,1 s`.
3. Computação por invocação: `0,125 GB × 0,1 s = 0,0125 GB-s`.
4. Computação para um milhão: `1.000.000 × 0,0125 = 12.500 GB-s`.
5. Custo de computação: `12.500 × US$ 0,0000166667 = US$ 0,20833375` (aprox. **US$ 0,21**).
6. Custo de requisições: `1 × US$ 0,20 = US$ 0,20`.
7. **Total estimado: US$ 0,40833375, aproximadamente US$ 0,41.**

O cálculo exclui API Gateway, transferência de dados, logs, impostos e outros serviços. Se a conta estiver elegível ao Free Tier mensal citado no enunciado (1 milhão de requisições e 400.000 GB-s), esse volume ficaria dentro dessas franquias e o custo de Lambda seria **US$ 0,00**.

### 5. Onde uma função assim faz sentido no Rota Vital e onde não faz?

Faz sentido para tarefas pontuais e curtas acionadas por eventos, como gerar sob demanda a guia de transporte, enviar alertas ao hospital/equipe quando houver desvio de temperatura ou processar eventos assíncronos. Não é a melhor escolha para ingestão contínua e de alta frequência da telemetria MQTT, que exige fluxo persistente, nem para um serviço de tráfego constante com requisito rigoroso de baixa latência. Nesses casos, containers persistentes ou uma arquitetura de streaming podem oferecer maior previsibilidade.

## Índice de evidências

Os comandos e saídas capturados estão em [`rota-vital-guia-serverless/evidencias/`](./rota-vital-guia-serverless/evidencias/):

- `00-ambiente-e-init.txt` — pré-requisitos, instalação do SAM e `sam init`.
- `00-dependencias-pytest.txt` — instalação das dependências de teste.
- `00-build-inicial.txt`, `04-build-timeout-10s.txt` — builds.
- `00-generate-event.txt` — evento gerado e payload validado.
- `00-final-event-smoke.txt` — invocação de conferência do evento final.
- `00-testes-unitarios.txt` — 3 testes unitários aprovados.
- `00-pytest-completo-requer-stack.txt` — execução do conjunto completo; o teste de integração padrão exige `AWS_SAM_STACK_NAME` e uma stack implantada.
- `01-invocacao-evento.txt` — duas invocações válidas, tempos de parede e métricas do runtime.
- `01-invocacao-evento-tentativa-invalida.txt` — tentativa inicial descartada; o argumento JSON perdeu aspas no wrapper do Windows e foi corrigido antes da evidência válida.
- `02a-http-sem-warm.txt`, `02a-start-api-cold-server.log` — três requisições sem warm.
- `02b-http-com-warm.txt`, `02b-start-api-warm-server.log` — chamadas `LAZY`, contador e payload inválido.
- `03a-timeout-3s.txt`, `03a-timeout-3s-log.txt` — resposta 502 e log do timeout 3 s.
- `03b-timeout-10s.txt`, `03b-start-api-10s-server.log` — build e sucesso com Timeout 10 s.
- `05-validacao-template.txt` — validação final do template SAM.

## Uso de IA (PO-CESAR-021)

Foi utilizado GitHub Copilot no VS Code para inicializar e adaptar o projeto AWS SAM, implementar o handler e os testes, executar os experimentos locais e elaborar este rascunho técnico. Os comandos foram executados com Docker/SAM local; o build terminou com sucesso, os três testes unitários passaram e as respostas HTTP e os logs foram registrados na pasta de evidências. A execução integral dos testes gerados não foi considerada concluída porque o teste de integração padrão depende de uma stack AWS implantada.

**Revisão do estudante:** confira o código, os resultados e a estimativa de custos; reescreva as respostas no seu estilo e complete a identificação. Não declare validação humana que não tenha realizado. Registre no vídeo os experimentos e revise o material antes de publicar e entregar.

## Checklist manual de entrega

- [ ] Preencher o nome e revisar as cinco respostas com suas próprias palavras.
- [ ] Capturar prints reais do terminal e salvá-los em `rota-vital-guia-serverless/evidencias/`.
- [ ] Gravar o vídeo de até 3 minutos mostrando código, invokes, HTTP frio/aquecido e timeout.
- [ ] Fazer push para o repositório individual e enviar os links do repositório e do vídeo no Classroom.
