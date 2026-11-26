import base64
import json
from pathlib import Path


event_path = Path(__file__).with_name("pedido.json")
event = json.loads(event_path.read_text(encoding="utf-8-sig"))
pedido = {
    "requisicaoId": "R-001",
    "hospital": "H-Recife",
    "bolsas": ["O-NEG-0142"],
}
body = json.dumps(pedido, separators=(",", ":")).encode("utf-8")
event["body"] = base64.b64encode(body).decode("ascii")
event["isBase64Encoded"] = True
event_path.write_text(json.dumps(event, indent=2) + "\n", encoding="utf-8")
