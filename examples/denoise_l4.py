"""Level-by-level Haar DWT with hard-threshold denoising and a band-energy feature."""
import numpy as np
import pywt

LEVEL = 4
THRESHOLD = 300
OFFSET = 100


def features(x):
    x = x - OFFSET
    a = x
    details = []
    for _ in range(LEVEL):
        a, d = pywt.dwt(a, "haar")
        details.append(np.where(abs(d) > THRESHOLD, d, 0))
    energy = np.clip((details[0] ** 2) >> 4, 0, 4095)
    return a, *details, energy
