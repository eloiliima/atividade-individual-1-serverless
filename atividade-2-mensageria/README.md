# Rota Vital — Atividade Individual 2: Mensageria

Infraestrutura de Software · ADS · CESAR School · 2026.2

## Caminho escolhido
Caminho A recomendado: ElasticMQ em Docker, Python 3.12 e boto3. A fila Standard `guias` usa visibility timeout de 15 segundos. O produtor envia 20 pedidos válidos e um inválido. O consumidor imprime a guia e apaga a mensagem somente após processamento bem-sucedido.

## Executar no Windows (PowerShell)
Instale Docker Desktop e Python 3.12. A AWS CLI é opcional porque `fila.py` cria a fila usando a API compatível com SQS.

```powershell
docker compose up -d
py -3.12 -m pip install -r requirements.txt
py -3.12 fila.py
```

No terminal 1, execute `py -3.12 consumidor.py`. No terminal 2, execute `py -3.12 produtor.py`. Observe as 20 guias e a reentrega da mensagem inválida após o timeout de 15 segundos. Para o segundo cenário, reinicie o contêiner com `docker compose down` e `docker compose up -d`, crie novamente a fila com `py -3.12 fila.py`, inicie dois consumidores em terminais diferentes e execute o produtor em um terceiro terminal.

Como alternativa automatizada para coleta de logs, execute `py -3.12 demonstrar.py`, que cria filas separadas e executa cenários com um e dois consumidores. O script salva os logs em `evidencias/`. Ainda são necessários os prints reais e o vídeo solicitados.

## Perguntas

### 1. Por que o consumidor só apaga a mensagem depois de processar?
Excluir a mensagem é a confirmação de que a tarefa terminou. Se o consumidor apagar antes e falhar durante a emissão da guia, a requisição pode ser perdida sem possibilidade de nova tentativa. Por isso, o processamento acontece primeiro e o delete somente após sucesso.

### 2. Com dois consumidores, como as mensagens se dividiram? A ordem foi mantida?
Os consumidores competem pelos pedidos disponíveis. Não existe exigência de distribuição igualitária: depende de qual consumidor recebe a mensagem e da velocidade do processamento. Na fila Standard do SQS, a ordem é de melhor esforço e não é garantida. **Observação experimental pendente:** após executar, registrar quantas guias cada PID processou e a sequência de IDs observada. Não foram inventados resultados de execução.

### 3. O que exige a entrega pelo menos uma vez? Como tornar o consumidor idempotente?
A mesma mensagem pode ser entregue mais de uma vez, então o consumidor precisa tolerar duplicatas sem emitir duas guias para a mesma requisição. Uma solução é armazenar `requisicaoId` em um banco persistente compartilhado e aplicar uma restrição de unicidade, em uma transação, antes da emissão. Ao receber novamente um ID já processado, o sistema deve reutilizar o resultado e confirmar a mensagem. O exemplo desta atividade apenas imprime guias e não implementa persistência idempotente.

### 4. Explique visibility timeout e DLQ.
Quando um consumidor recebe uma mensagem, ela fica invisível para outros por 15 segundos. Uma mensagem válida é apagada depois do processamento. A inválida não possui `requisicaoId`, provoca erro e não é apagada; após o timeout pode ser recebida novamente, com `ApproximateReceiveCount` aumentando. O intervalo entre logs pode ser maior devido ao polling. Uma Dead Letter Queue (DLQ) recebe mensagens que falharam diversas vezes, permitindo investigar erros sem prejudicar a fila principal. A DLQ é opcional e não foi configurada. **Observação prática pendente:** registrar horários e contagens reais.

### 5. Hospital síncrono versus fila assíncrona
Na emissão síncrona, o hospital aguarda o serviço concluir; falhas ou lentidão no serviço afetam imediatamente o atendimento. Com uma fila assíncrona, o hospital publica a solicitação e pode seguir seu fluxo enquanto consumidores processam em separado. Isso permite absorver picos, distribuir trabalho e repetir após falhas, mas introduz atraso até a guia ficar pronta, necessidade de monitoramento e tratamento de duplicatas. Aceitar uma mensagem na fila não equivale a ter emitido a guia.

## Evidências e vídeo
Conferir `evidencias/README.md` e `ROTEIRO-VIDEO.md`. A entrega exige prints reais e vídeo de tela de até 3 minutos mostrando a fila, dois consumidores e reentrega da mensagem inválida.

## Uso de IA
Ferramenta: ChatGPT (OpenAI). Finalidade: elaborar scripts, respostas teóricas, instruções e roteiro. Validação realizada: verificação de sintaxe Python no ambiente de elaboração; **testes integrados com Docker, prints e vídeo ainda pendentes**. O estudante deve executar, conferir e registrar os resultados reais antes da entrega conforme PO-CESAR-021.

## Referências
- https://github.com/softwaremill/elasticmq
- https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/standard-queues.html
- https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-visibility-timeout.html
- https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-dead-letter-queues.html
