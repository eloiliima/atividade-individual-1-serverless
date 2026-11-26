# Relatório de Análise e Plano de Execução para GitHub Copilot
**Atividade Individual 1 (U2) — Serverless | Infraestrutura de Software (ADS · CESAR School 2026.2)**

---

## 1. Análise Completa do Documento

### 1.1 Visão Geral e Regras
- **Tipo:** Atividade individual (vale **1,0 ponto** dos 10,0 da Unidade II).
- **Prazo de entrega:** 24/11 até 19h15 (link do repositório GitHub + link do vídeo no Classroom).
- **Objetivo pedagógico:** Construir e executar uma função *serverless* (geração de guia de transporte do sistema **Rota Vital**) para observar na prática:
  1. Ciclo de vida do ambiente de execução (*cold start* vs. reaproveitamento).
  2. Ausência de estado garantido em variáveis globais entre invocações.
  3. Limite de tempo de execução (*Timeout*) e como lidar com ele.
- **Caminho escolhido para execução via Copilot:** **Caminho A (AWS SAM CLI local)** — recomendado pelo enunciado por rodar 100% localmente via Docker, sem necessidade de conta AWS ou cartão de crédito, além de ser totalmente automatizável via terminal pelo Copilot Agent.

### 1.2 Critérios de Avaliação (Rubrica)
| Item Avaliado | Peso | Evidência Exigida |
| :--- | :---: | :--- |
| Ambiente e projeto | 0,15 | SAM CLI configurado + projeto inicializado |
| Função invocada com evento | 0,20 | Handler lendo `body`; 2 invocações com tempos registrados |
| Gatilho HTTP | 0,20 | `sam local start-api` e chamadas via `curl` |
| Experimentos | 0,15 | Estado com/sem `--warm-containers LAZY`; erro de timeout (3s) e ajuste (10s) |
| Respostas no README | 0,20 | 5 perguntas respondidas com palavras próprias + conta de custo |
| README e vídeo | 0,10 | Instruções reproduzíveis, pasta `evidencias/`, seção "Uso de IA" e vídeo (até 3 min) |
| **Total** | **1,00** | *Item sem evidência não pontua.* |

---

## 2. Instruções de Execução para o GitHub Copilot (Agent Mode)

> **Como usar:** Cole ou referencie este arquivo no **GitHub Copilot Chat (modo Agent)** dentro do repositório vazio da atividade. Peça ao Copilot para executar as fases sequencialmente, validando a saída de cada comando antes de avançar.

### Fase 0 — Verificação de Pré-requisitos do Ambiente
**Objetivo:** Confirmar que todas as ferramentas necessárias estão instaladas e operacionais (no Windows, executar via **Git Bash** ou **WSL**).

1. Executar no terminal:
   ```bash
   docker --version
   docker ps
   sam --version
   python3 --version || python --version
   curl --version
   ```
2. **Critério de validação:**
   - O daemon do Docker precisa estar ativo (`docker ps` não deve retornar erro).
   - `sam --version` deve responder com a versão do AWS SAM CLI.
   - Python 3.12 disponível (ou versão compatível suportada pelo runtime `python3.12` do SAM).
   - *Se alguma ferramenta faltar, interromper e informar o usuário com o comando/link de instalação.*

---

### Fase 1 — Inicialização e Configuração do Projeto SAM
**Objetivo:** Criar a estrutura do projeto e adaptar o template e o handler para o domínio do Rota Vital.

1. Criar o projeto base (modo não-interativo para facilitar a execução pelo Copilot):
   ```bash
   sam init --runtime python3.12 --name rota-vital-guia-serverless --app-template hello-world --package-type Zip --no-interactive
   ```
   *(Caso o repositório já seja a pasta raiz desejada, mover o conteúdo gerado para a raiz do repositório ou trabalhar dentro de `rota-vital-guia-serverless/` e documentar o caminho no README).*

2. Criar a pasta de evidências:
   ```bash
   mkdir -p evidencias
   ```

3. **Editar `template.yaml`:**
   - Garantir que `Globals.Function.Timeout` esteja configurado inicialmente como `3`.
   - Na seção `Events` da função (`HelloWorldFunction` ou renomeada para `GerarGuiaFunction`), alterar:
     - `Path: /guias` (antes era `/hello`)
     - `Method: post` (antes era `get`)

4. **Substituir o conteúdo de `hello_world/app.py` por:**
   > **Nota técnica:** No PDF original, a fonte faz `requisicaoId` parecer `requisicaold`. Padronize rigorosamente como `requisicaoId` (com `I` maiúsculo) tanto no código quanto em todos os JSONs de teste.

   ```python
   import json
   import time

   contador = 0  # variável global: só sobrevive se o ambiente for reaproveitado


   def lambda_handler(event, context):
       global contador
       contador += 1

       pedido = json.loads(event.get("body") or "{}")

       if "requisicaoId" not in pedido:
           return {
               "statusCode": 400,
               "body": json.dumps({"erro": "requisicaoId obrigatório"}),
           }

       if pedido.get("demorar"):
           time.sleep(5)  # passa do Timeout de 3 s do template

       guia = {
           "guia": "G-" + pedido["requisicaoId"],
           "hospital": pedido.get("hospital"),
           "bolsas": pedido.get("bolsas", []),
           "invocacaoNesteAmbiente": contador,
       }

       return {
           "statusCode": 201,
           "body": json.dumps(guia),
       }
   ```

5. Atualizar os testes unitários gerados por padrão em `tests/` (se houver) para refletir a nova rota `/guias`, método `POST` e payload com `requisicaoId`, garantindo que o projeto fique íntegro.

---

### Fase 2 — Experimento 1: Invocação com Evento Local (`sam local invoke`)
**Objetivo:** Gerar um evento no formato do API Gateway, fazer o build e invocar a função duas vezes registrando o tempo de execução.

1. Gerar o evento em `events/pedido.json`:
   ```bash
   mkdir -p events
   sam local generate-event apigateway aws-proxy \
     --method POST \
     --path guias \
     --body '{"requisicaoId":"R-001","hospital":"H-Recife","bolsas":["O-NEG-0142"]}' \
     > events/pedido.json
   ```

2. Compilar o projeto:
   ```bash
   sam build
   ```

3. Executar **duas invocações seguidas** medindo o tempo e salvando os logs em `evidencias/01-invocacao-evento.txt`:
   ```bash
   echo "=== INVOCACAO 1 ===" > evidencias/01-invocacao-evento.txt
   time sam local invoke -e events/pedido.json >> evidencias/01-invocacao-evento.txt 2>&1

   echo -e "\n=== INVOCACAO 2 ===" >> evidencias/01-invocacao-evento.txt
   time sam local invoke -e events/pedido.json >> evidencias/01-invocacao-evento.txt 2>&1
   ```

4. **Critério de validação:**
   - Ambas as invocações devem retornar `statusCode: 201` com `"guia": "G-R-001"`.
   - Registrar os tempos (`real` e `Duration` / `Billed Duration` exibidos pelo SAM) para incluir no `README.md`.

---

### Fase 3 — Experimento 2: Gatilho HTTP Sem e Com Reaproveitamento de Container
**Objetivo:** Observar o comportamento da variável global `contador` (`invocacaoNesteAmbiente`) no modo padrão (sem reaproveitamento) e no modo `--warm-containers LAZY`.

#### Parte 3A — Sem `--warm-containers` (cold start a cada requisição)
1. Subir a API em background (ou em um terminal dedicado):
   ```bash
   sam local start-api --port 3000 > evidencias/02a-start-api-cold-server.log 2>&1 &
   SERVER_PID=$!
   sleep 5
   ```
2. Executar **3 chamadas `curl` seguidas** e salvar em `evidencias/02a-http-sem-warm.txt`:
   ```bash
   for i in 1 2 3; do
     echo "=== CHAMADA $i (SEM WARM) ===" >> evidencias/02a-http-sem-warm.txt
     curl -s -i -X POST http://127.0.0.1:3000/guias \
       -H "Content-Type: application/json" \
       -d '{"requisicaoId":"R-002","hospital":"H-Caruaru"}' >> evidencias/02a-http-sem-warm.txt
     echo -e "\n" >> evidencias/02a-http-sem-warm.txt
   done
   ```
3. Parar o servidor:
   ```bash
   kill $SERVER_PID
   ```
4. **Validação esperada:** Em todas as 3 chamadas, `"invocacaoNesteAmbiente"` deve ser **`1`**.

#### Parte 3B — Com `--warm-containers LAZY` (reaproveitamento de ambiente)
1. Subir a API com reaproveitamento de container:
   ```bash
   sam local start-api --port 3000 --warm-containers LAZY > evidencias/02b-start-api-warm-server.log 2>&1 &
   SERVER_PID=$!
   sleep 5
   ```
2. Executar **3 chamadas `curl` seguidas** e salvar em `evidencias/02b-http-com-warm.txt`:
   ```bash
   for i in 1 2 3; do
     echo "=== CHAMADA $i (COM WARM LAZY) ===" >> evidencias/02b-http-com-warm.txt
     curl -s -i -X POST http://127.0.0.1:3000/guias \
       -H "Content-Type: application/json" \
       -d '{"requisicaoId":"R-002","hospital":"H-Caruaru"}' >> evidencias/02b-http-com-warm.txt
     echo -e "\n" >> evidencias/02b-http-com-warm.txt
   done
   ```
3. *(Bônus de validação)* Testar payload inválido (sem `requisicaoId`) para evidenciar o `400 Bad Request`:
   ```bash
   echo "=== CHAMADA INVALIDA (400) ===" >> evidencias/02b-http-com-warm.txt
   curl -s -i -X POST http://127.0.0.1:3000/guias \
     -H "Content-Type: application/json" \
     -d '{"hospital":"H-Caruaru"}' >> evidencias/02b-http-com-warm.txt
   ```
4. **Validação esperada:** Nas 3 chamadas válidas, `"invocacaoNesteAmbiente"` deve retornar **`1`**, **`2`** e **`3`**.
*(Manter o servidor rodando para a Parte 4A ou reiniciar antes da Fase 4).*

---

### Fase 4 — Experimento 3: Limite de Tempo (Timeout de 3s vs. 10s)
**Objetivo:** Provocar o erro de *timeout* com `demorar: true` (5 segundos de `time.sleep`), registrar o erro, alterar o `Timeout` para 10s, reconstruir e validar o sucesso.

#### Parte 4A — Estourando o Timeout de 3 segundos
1. Com `Timeout: 3` no `template.yaml` e a API rodando na porta 3000, enviar a requisição:
   ```bash
   echo "=== TESTE TIMEOUT 3s (ESPERADO: ERRO) ===" > evidencias/03a-timeout-3s.txt
   curl -s -i -X POST http://127.0.0.1:3000/guias \
     -H "Content-Type: application/json" \
     -d '{"requisicaoId":"R-003","demorar":true}' >> evidencias/03a-timeout-3s.txt
   ```
2. Parar o servidor (`kill $SERVER_PID`) e copiar também o trecho do log do servidor onde aparece `Task timed out after 3.00 seconds` para `evidencias/03a-timeout-3s-log.txt`.

#### Parte 4B — Ajustando o Timeout para 10 segundos
1. Alterar `Timeout: 3` para `Timeout: 10` em `Globals.Function.Timeout` no arquivo `template.yaml`.
2. Recompilar e subir a API novamente:
   ```bash
   sam build
   sam local start-api --port 3000 --warm-containers LAZY > evidencias/03b-start-api-10s-server.log 2>&1 &
   SERVER_PID=$!
   sleep 5
   ```
3. Repetir o envio com `demorar: true`:
   ```bash
   echo "=== TESTE TIMEOUT 10s (ESPERADO: 201 CREATED) ===" > evidencias/03b-timeout-10s.txt
   curl -s -i -X POST http://127.0.0.1:3000/guias \
     -H "Content-Type: application/json" \
     -d '{"requisicaoId":"R-003","demorar":true}' >> evidencias/03b-timeout-10s.txt
   ```
4. Parar o servidor:
   ```bash
   kill $SERVER_PID
   ```
5. **Validação esperada:** Resposta `201 Created` com `"guia": "G-R-003"` após ~5 segundos.

---

### Fase 5 — Geração do `README.md` Completo
**Objetivo:** Criar um `README.md` na raiz do repositório contendo:
1. Identificação do estudante, disciplina e caminho escolhido (**Caminho A — AWS SAM CLI local**).
2. Pré-requisitos e passo a passo reproduzível para rodar todos os experimentos.
3. Tabela com os tempos observados nas invocações reais da Fase 2 e resultados das Fases 3 e 4 (lidos dos arquivos em `evidencias/`).
4. Respostas completas e claras às **5 perguntas obrigatórias** (usando a base técnica da Seção 3 abaixo — o estudante revisará para deixar com suas próprias palavras).
5. Índice das evidências na pasta `evidencias/`.
6. Seção obrigatória **"Uso de IA" (PO-CESAR-021)** declarando ferramenta, finalidade e método de validação humana.

---

## 3. Base Técnica para as 5 Perguntas do `README.md`

O Copilot deve usar estes fundamentos ao rascunhar as respostas (incorporando os tempos reais capturados nos logs):

1. **Por que a primeira invocação demorou mais que a segunda? O que acontece na fase de Init?**
   - A primeira invocação sofre o *cold start* (início frio). Na fase de **Init**, a plataforma (ou o SAM/Docker localmente) precisa baixar/preparar a imagem do ambiente, inicializar o container de execução, carregar o runtime do Python 3.12, importar as bibliotecas (`json`, `time`) e executar o código fora do `lambda_handler` (como `contador = 0`). Nas invocações subsequentes, a imagem já está em cache no Docker (e, com *warm containers* ou na nuvem em ambiente reaproveitado, a fase de Init é pulada e só a fase de **Invoke** é executada).

2. **O que o campo `invocacaoNesteAmbiente` mostrou com e sem `--warm-containers`? O que isso diz sobre guardar estado numa variável global da função?**
   - **Sem `--warm-containers`:** retornou sempre `1` nas 3 chamadas, pois o SAM cria e destrói um novo container a cada requisição.
   - **Com `--warm-containers LAZY`:** retornou `1`, `2` e `3`, pois o mesmo ambiente foi reaproveitado entre as chamadas.
   - **Conclusão sobre estado:** Funções *serverless* devem ser *stateless* (sem estado em memória). Não se deve guardar estado de negócio em variáveis globais porque não há garantia de reaproveitamento (o container pode ser reciclado por inatividade ou escalar horizontalmente para múltiplos containers paralelos). Variáveis globais servem apenas para otimizações seguras como cache efêmero ou *pool* de conexões com banco.

3. **O que aconteceu com `demorar = true`? Qual é o tempo máximo de uma execução no Lambda, e o que fazer com um trabalho mais longo?**
   - Com `Timeout: 3`, a função tentou dormir 5 segundos (`time.sleep(5)`), foi interrompida abruptamente aos 3 segundos (`Task timed out after 3.00 seconds`) e a API retornou erro `502 Bad Gateway`. Ao aumentar para `Timeout: 10` e rodar `sam build`, a requisição concluiu com `201 Created`.
   - O tempo máximo de execução no AWS Lambda é de **15 minutos (900 segundos)**.
   - Para trabalhos mais longos, deve-se: (a) quebrar o fluxo em etapas menores orquestradas com **AWS Step Functions** ou filas **SQS**, ou (b) mover o processamento pesado/contínuo para containers gerenciados (**ECS/Fargate**) ou **AWS Batch**.

4. **Conta de custo em `us-east-1` para 1.000.000 de execuções com 128 MB e 100 ms:**
   - **Preços de referência (`us-east-1`):**
     - Requisições: $\text{US\$ } 0{,}20$ por milhão de requisições.
     - Duração (computação): $\text{US\$ } 0{,}0000166667$ por $\text{GB-s}$.
   - **Passo a passo do cálculo:**
     1. Conversão de memória para GB:
        $$\frac{128\text{ MB}}{1024} = 0{,}125\text{ GB}$$
     2. Conversão de duração para segundos:
        $$\frac{100\text{ ms}}{1000} = 0{,}1\text{ s}$$
     3. Consumo por execução em $\text{GB-s}$:
        $$0{,}125\text{ GB} \times 0{,}1\text{ s} = 0{,}0125\text{ GB-s}$$
     4. Consumo total para $1.000.000$ de execuções:
        $$1.000.000 \times 0{,}0125\text{ GB-s} = 12.500\text{ GB-s}$$
     5. Custo de computação:
        $$12.500 \times \text{US\$ } 0{,}0000166667 = \text{US\$ } 0{,}20833375 \approx \text{US\$ } 0{,}21$$
     6. Custo de requisições:
        $$1 \times \text{US\$ } 0{,}20 = \text{US\$ } 0{,}20$$
     7. **Custo total (sem considerar o Free Tier):**
        $$\text{US\$ } 0{,}20 + \text{US\$ } 0{,}2083 = \text{US\$ } 0{,}4083 \approx \text{US\$ } 0{,}41$$
   - *(Observação extra positiva: considerando a faixa sempre gratuita da AWS — 1 milhão de requisições e 400.000 GB-s por mês —, esse volume sairia por **US\$ 0,00**).*

5. **Em que parte do Rota Vital uma função assim faria sentido, e em qual não faria?**
   - **Onde faz sentido:** Tarefas pontuais, orientadas a eventos e de curta duração, como **geração sob demanda da guia de transporte em PDF**, **envio de notificações/alertas** (e-mail/SMS ao hospital ou equipe quando há desvio de temperatura) ou **processamento assíncrono de eventos pontuais**.
   - **Onde NÃO faz sentido:** **Ingestão contínua de alta frequência da telemetria das caixas térmicas via MQTT** (que exige conexões persistentes e fluxo contínuo) ou **serviços core com tráfego constante elevado e baixa tolerância a *cold start***, onde containers persistentes (ECS Fargate) oferecem melhor previsibilidade e custo-benefício.

---

## 4. Ações Manuais Obrigatórias do Estudante (Fora do Escopo do Copilot)

Mesmo com o Copilot executando todo o código, testes e rascunho do README, existem **4 etapas obrigatórias** que dependem de você para garantir a nota máxima:

1. **Capturar Prints de Tela (`evidencias/`):** Além dos arquivos `.txt` gerados pelo Copilot, tire prints reais do terminal mostrando os comandos e as saídas (invocação com evento, HTTP sem/com `--warm-containers`, erro de timeout 3s e sucesso com 10s) e salve em `evidencias/`.
2. **Gravar o Vídeo (máx. 3 minutos):** Grave a tela (ex.: OBS Studio, Loom ou gravador nativo) seguindo este roteiro rápido:
   - `0:00 – 0:45`: Mostrar `template.yaml` e `app.py` e rodar `sam local invoke -e events/pedido.json` 2 vezes.
   - `0:45 – 1:50`: Mostrar `sam local start-api` (3 `curl` → contador sempre `1`) e depois `--warm-containers LAZY` (3 `curl` → contador `1, 2, 3`).
   - `1:50 – 2:50`: Enviar `demorar: true` com timeout de 3s (mostrar erro), mudar para 10s, rodar `sam build` e repetir com sucesso (`201 Created`).
3. **Revisar o `README.md` com suas próprias palavras:** Leia as 5 respostas geradas, reescreva trechos no seu estilo natural e revise a seção **"Uso de IA" (PO-CESAR-021)** declarando exatamente o uso do GitHub Copilot/Gemini e como você validou cada execução (lembre-se de que o professor pode pedir para você explicar o código em sala).
4. **Publicar e Entregar:** Fazer `git push` para o repositório individual no GitHub e enviar o link do repositório + link do vídeo no Google Classroom.