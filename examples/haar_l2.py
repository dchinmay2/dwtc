import pywt

LEVEL = 2


def features(x):
    cA2, cD2, cD1 = pywt.wavedec(x, "haar", level=LEVEL)
    return cA2, cD2, cD1
