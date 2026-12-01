import json
import os
from datetime import datetime
from fila import cliente

def log(*args):
    print(datetime.now().isoformat(timespec="seconds"), "PID", os.getpid(), *args, flush=True)

def processar(pedido):
    if "requisicaoId" not in pedido:
        raise ValueError("mensagem sem requisicaoId")
    log("guia G-" + pedido["requisicaoId"], pedido.get("hospital"))

def consumir(sqs, url):
    log("consumidor iniciado")
    while True:
        resp = sqs.receive_message(QueueUrl=url, MaxNumberOfMessages=1, WaitTimeSeconds=10, MessageSystemAttributeNames=["ApproximateReceiveCount"])
        for m in resp.get("Messages", []):
            try:
                processar(json.loads(m["Body"]))
                sqs.delete_message(QueueUrl=url, ReceiptHandle=m["ReceiptHandle"])
            except Exception as e:
                log("falhou; volta para a fila:", e, m.get("Attributes"), "MessageId", m["MessageId"])

if __name__ == "__main__":
    sqs = cliente()
    try:
        consumir(sqs, sqs.get_queue_url(QueueName="guias")["QueueUrl"])
    except KeyboardInterrupt:
        log("encerrado")
