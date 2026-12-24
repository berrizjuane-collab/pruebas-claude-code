"""mira.py — enseña un EXR de personas ya pasado a la luz del cuadro: python3 mira.py ruta.exr salida.jpg [expo]"""
import os, sys
import cv2, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'personas'))
import revela
C, I, Z = revela.lee(sys.argv[1])
a = C[..., 3:4]
T = revela.tono(C[..., :3] / np.maximum(a, .02), float(sys.argv[3]) if len(sys.argv) > 3 else 1.0)
im = T * a + np.array((64, 78, 110), np.float32) * (1 - a)
cv2.imwrite(sys.argv[2], np.clip(im, 0, 255)[..., ::-1].astype(np.uint8), [1, 92])
