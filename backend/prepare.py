"""Download public model assets during build and exercise semantic ranking."""
import sys
from urllib.request import urlopen
from shutil import copyfileobj

from app.main import app
from app.documents import Document
from app.rag import MODELS, Index

MODELS.mkdir(exist_ok=True)
for name in ["tokenizer.json", "onnx/model_quantized.onnx"]:
    target = MODELS / name.split("/")[-1]
    if not target.exists():
        with urlopen("https://huggingface.co/Xenova/all-MiniLM-L6-v2/resolve/main/" + name,
                     timeout=120) as response, target.with_suffix(".part").open("wb") as out:
            copyfileobj(response, out)
        target.with_suffix(".part").replace(target)

index = Index(Document(sections=[{"text": "The cat is asleep on the sofa."},
                                 {"text": "The automobile needs repairs at the garage."},
                                 {"text": "Trees grow in forests. " * 400}]))
if index.search("Where can I fix my car?")[0]["id"] != 2:
    raise RuntimeError("Semantic ranking check failed")
print("Semantic ranking passed")
if sys.platform == "linux":
    import resource
    print("Build smoke test peak RSS MiB", resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024)
