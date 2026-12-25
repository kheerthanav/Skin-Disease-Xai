from pathlib import Path
import json
import numpy as np
from PIL import Image
import tensorflow as tf

BASE_DIR = Path(__file__).resolve().parents[1]
MODEL_PATH = BASE_DIR / 'model' / 'EfficientNetB2_ClassBalancedFocal_BEST.keras'
MAPPING_PATH = BASE_DIR / 'model' / 'class_mapping_final.json'
IMAGE_SIZE = (260, 260)

_model = None
_class_names = None

def _load_mapping():
    global _class_names
    if _class_names is not None:
        return _class_names
    if not MAPPING_PATH.exists():
        raise FileNotFoundError(f'Missing class mapping: {MAPPING_PATH}')
    raw = json.loads(MAPPING_PATH.read_text(encoding='utf-8'))
    if isinstance(raw, dict):
        # Supports either {index: label} or {label: index}.
        if all(str(k).isdigit() for k in raw.keys()):
            items = sorted(((int(k), str(v)) for k, v in raw.items()), key=lambda x: x[0])
            _class_names = [v for _, v in items]
        elif all(isinstance(v, int) for v in raw.values()):
            _class_names = [k for k, _ in sorted(raw.items(), key=lambda x: x[1])]
        else:
            raise ValueError('Unsupported class_mapping_final.json format')
    elif isinstance(raw, list):
        _class_names = [str(x) for x in raw]
    else:
        raise ValueError('Unsupported class_mapping_final.json format')
    return _class_names

def get_model():
    global _model
    if _model is None:
        if not MODEL_PATH.exists():
            raise FileNotFoundError(f'Missing trained model: {MODEL_PATH}')
        _model = tf.keras.models.load_model(MODEL_PATH, compile=False)
    return _model

def preprocess_image(path):
    image = Image.open(path).convert('RGB').resize(IMAGE_SIZE, Image.Resampling.LANCZOS)
    # IMPORTANT: no /255 here. Keras EfficientNet includes internal rescaling.
    arr = np.asarray(image, dtype=np.float32)
    return np.expand_dims(arr, axis=0), image

def predict(path):
    model = get_model()
    names = _load_mapping()
    batch, pil = preprocess_image(path)
    raw = model.predict(batch, verbose=0)
    probs = np.asarray(raw).squeeze()
    probs = np.ravel(probs).astype(float)
    # If the saved model returns logits, softmax is a safe fallback; otherwise use as probabilities.
    if not np.all(np.isfinite(probs)):
        raise ValueError('Model returned non-finite predictions')
    if np.any(probs < 0) or not np.isclose(float(probs.sum()), 1.0, atol=1e-2):
        probs = tf.nn.softmax(probs).numpy()
    if len(probs) != len(names):
        raise ValueError(f'Model output has {len(probs)} values but class mapping has {len(names)} classes')
    idx = int(np.argmax(probs))
    return {
        'predicted_class': names[idx],
        'confidence': float(probs[idx]),
        'probabilities': {names[i]: float(probs[i]) for i in range(len(names))},
        'class_index': idx,
        'input_size': list(IMAGE_SIZE),
    }, batch, pil
