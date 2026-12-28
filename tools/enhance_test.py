#!/usr/bin/env python3
"""Testa tratamentos de imagem de digital e gera PGMs p/ minutiae_test."""
import numpy as np


def load(path):
    raw = open(path, "rb").read().split(None, 4)
    w, h = int(raw[1]), int(raw[2])
    return np.frombuffer(raw[4][:w * h], dtype=np.uint8).reshape(h, w).astype(float)


def save(name, img):
    img = np.clip(img, 0, 255).astype(np.uint8)
    h, w = img.shape
    open(f"/tmp/{name}.pgm", "wb").write(
        f"P5 {w} {h} 255\n".encode() + img.tobytes())


def upscale2(img):
    return np.repeat(np.repeat(img, 2, axis=0), 2, axis=1)


def clahe(img, tiles=4, clip=2.0):
    h, w = img.shape
    th, tw = h // tiles, w // tiles
    out = np.zeros_like(img)
    for i in range(tiles):
        for j in range(tiles):
            tile = img[i * th:(i + 1) * th, j * tw:(j + 1) * tw]
            hist = np.bincount(tile.astype(np.uint8).ravel(), minlength=256).astype(float)
            limit = clip * tile.size / 256
            excess = np.sum(np.maximum(hist - limit, 0))
            hist = np.minimum(hist, limit) + excess / 256
            cdf = np.cumsum(hist)
            lut = cdf / cdf[-1] * 255
            out[i * th:(i + 1) * th, j * tw:(j + 1) * tw] = lut[tile.astype(np.uint8)]
    return out


def gabor_enhance(img, block=16):
    """Realce de cristas por banco de filtros de Gabor orientados."""
    h, w = img.shape
    # normaliza
    img = (img - img.mean()) / (img.std() + 1e-6)
    # orientacao local via gradientes
    gy, gx = np.gradient(img)
    gxx, gyy, gxy = gx * gx, gy * gy, gx * gy
    # suaviza tensores (media em bloco via convolucao simples)
    def smooth(a, k=9):
        pad = np.pad(a, k // 2, mode="edge")
        out = np.zeros_like(a)
        for dy in range(k):
            for dx in range(k):
                out += pad[dy:dy + h, dx:dx + w]
        return out / (k * k)
    gxx, gyy, gxy = smooth(gxx), smooth(gyy), smooth(gxy)
    orient = 0.5 * np.arctan2(2 * gxy, gxx - gyy) + np.pi / 2
    # banco de Gabor
    freq = 1 / 9.0  # periodo da crista ~9px em 112
    size = 17
    yy, xx = np.mgrid[-size // 2:size // 2 + 1, -size // 2:size // 2 + 1]
    out = np.zeros_like(img)
    padded = np.pad(img, size // 2, mode="edge")
    for theta_deg in range(0, 180, 15):
        theta = np.radians(theta_deg)
        x_t = xx * np.cos(theta) + yy * np.sin(theta)
        y_t = -xx * np.sin(theta) + yy * np.cos(theta)
        kernel = np.exp(-(x_t ** 2 / (2 * 4.0 ** 2) + y_t ** 2 / (2 * 4.0 ** 2))) \
            * np.cos(2 * np.pi * freq * x_t)
        # convolucao
        conv = np.zeros_like(img)
        for dy in range(size):
            for dx in range(size):
                conv += kernel[dy, dx] * padded[dy:dy + h, dx:dx + w]
        mask = np.abs((orient - theta + np.pi / 2) % np.pi - np.pi / 2) < np.radians(7.5)
        out[mask] = conv[mask]
    out = out - out.min()
    out = out / (out.max() + 1e-6) * 255
    return 255 - out  # cristas escuras


base = load("/tmp/base112.pgm")
save("v_base2x", upscale2(base))
save("v_clahe2x", upscale2(clahe(base)))
save("v_gabor", gabor_enhance(base))
save("v_gabor2x", upscale2(gabor_enhance(base)))
save("v_clahe_gabor2x", upscale2(gabor_enhance(clahe(base))))
print("ok")
