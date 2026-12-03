# Núcleo de IA: preprocesado de imagen, OCR y extracción estructurada de recibos.
from importlib import import_module
from os import name
__all__ = ["ExtractionResult", "InvalidImageError", "process_receipt"]
_LAZY = {
"ExtractionResult": "app.ai.pipeline",
"process_receipt": "app.ai.pipeline",
"InvalidImageError": "app.ai.preprocess",
}
def __getattr__(name):
    if  name in _LAZY:
        return getattr(import_module(_LAZY[name]), name)
    raise AttributeError(f"module 'app.ai' has no attribute {name!r}")