from pathlib import Path
import numpy as np
import tensorflow as tf
from PIL import Image

BASE_DIR = Path(__file__).resolve().parents[1]
MODEL_PATH = BASE_DIR / 'model' / 'EfficientNetB2_ClassBalancedFocal_BEST.keras'


def _find_nested_efficientnet(model):
    try:
        return model.get_layer('efficientnetb2')
    except Exception:
        for layer in model.layers:
            if isinstance(layer, tf.keras.Model) and 'efficientnet' in layer.name.lower():
                return layer
    return None

def _build_connected_grad_model(model, target_name='top_conv'):
    nested = _find_nested_efficientnet(model)
    if nested is None:
        raise ValueError('Nested efficientnetb2 model was not found')
    target = nested.get_layer(target_name)
    # Reconstruct the nested forward path after top_conv, then the outer path after efficientnetb2.
    x = target.output
    passed_target = False
    for layer in nested.layers:
        if layer is target:
            passed_target = True
            continue
        if not passed_target or isinstance(layer, tf.keras.layers.InputLayer):
            continue
        x = layer(x)
    nested_out = x
    outer_x = nested_out
    found_nested = False
    for layer in model.layers:
        if layer is nested:
            found_nested = True
            continue
        if not found_nested or isinstance(layer, tf.keras.layers.InputLayer):
            continue
        outer_x = layer(outer_x)
    return tf.keras.Model(inputs=nested.input, outputs=[target.output, outer_x])

def _fallback_grad_model(model):
    # Useful if the model is not nested but exposes top_conv directly.
    target = model.get_layer('top_conv')
    return tf.keras.Model(model.inputs, [target.output, model.output])

def make_gradcam(model, batch, class_index):
    try:
        grad_model = _build_connected_grad_model(model, 'top_conv')
    except Exception:
        grad_model = _fallback_grad_model(model)
    image_tensor = tf.convert_to_tensor(batch, dtype=tf.float32)
    with tf.GradientTape() as tape:
        conv_outputs, predictions = grad_model(image_tensor, training=False)
        score = predictions[:, class_index]
    grads = tape.gradient(score, conv_outputs)
    if grads is None:
        raise RuntimeError('Grad-CAM gradient was not connected to top_conv')
    conv = conv_outputs[0]
    grad = grads[0]
    weights = tf.reduce_mean(grad, axis=(0, 1))
    cam = tf.reduce_sum(conv * weights, axis=-1)
    cam = tf.maximum(cam, 0)
    maxv = tf.reduce_max(cam)
    cam = cam / (maxv + tf.keras.backend.epsilon())
    return cam.numpy()

def save_gradcam(original_pil, cam, destination):
    original = original_pil.convert('RGB')
    w, h = original.size
    heat = Image.fromarray(np.uint8(np.clip(cam,0,1)*255)).resize((w,h), Image.Resampling.BILINEAR)
    heat_arr = np.asarray(heat, dtype=np.uint8)
    # Lightweight jet-like mapping without OpenCV dependency.
    x = heat_arr.astype(np.float32) / 255.0
    r = np.clip(1.5 - np.abs(4*x - 3), 0, 1)
    g = np.clip(1.5 - np.abs(4*x - 2), 0, 1)
    b = np.clip(1.5 - np.abs(4*x - 1), 0, 1)
    heat_rgb = np.stack([r,g,b], axis=-1) * 255
    heat_img = Image.fromarray(np.uint8(heat_rgb))
    overlay = Image.blend(original, heat_img, alpha=0.42)
    destination.parent.mkdir(parents=True, exist_ok=True)
    overlay.save(destination, quality=92)
