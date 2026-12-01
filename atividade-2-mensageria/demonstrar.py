"""Executa cenários isolados e salva logs reais."""
import subprocess
import sys
import time
import pathlib
import re
from fila import cliente
from produtor import publicar

pasta = pathlib.Path("evidencias")
pasta.mkdir(exist_ok=True)
sqs = cliente()
for n in (1, 2):
    nome = f"guias-demo-{n}-{int(time.time())}"
    url = sqs.create_queue(QueueName=nome, Attributes={"VisibilityTimeout": "15"})["QueueUrl"]
    print("Fila:", url, sqs.get_queue_attributes(QueueUrl=url, AttributeNames=["VisibilityTimeout"]), flush=True)
    processos, arquivos = [], []
    try:
        for i in range(n):
            arq = open(pasta / f"cenario-{n}-consumidor-{i+1}.log", "w", encoding="utf-8")
            arquivos.append(arq)
            processos.append(subprocess.Popen([sys.executable, "-u", "-c", "from consumidor import consumir; from fila import cliente; import sys; consumir(cliente(), sys.argv[1])", url], stdout=arq, stderr=subprocess.STDOUT))
        time.sleep(2)
        publicar(sqs, url)
        time.sleep(34)
    finally:
        for p in processos:
            p.terminate()
        for p in processos:
            p.wait()
        for a in arquivos:
            a.close()
        sqs.delete_queue(QueueUrl=url)
    for i in range(n):
        texto = (pasta / f"cenario-{n}-consumidor-{i+1}.log").read_text(encoding="utf-8")
        print(f"Consumidor {i+1}: {len(re.findall('guia G-', texto))} guias")
        print(texto)
