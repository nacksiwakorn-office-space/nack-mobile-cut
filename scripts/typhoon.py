"""Thai speech-to-text with Typhoon ASR Edge (CTC, int4 ONNX). 16 kHz mono in, [(text, time)] out."""
import json, numpy as np
SR, HOP, NF, WIN, NM = 16000, 160, 512, 400, 80

def _fb():
    h2m = lambda f: np.where(f < 1000, f / (200 / 3), 15 + np.log(np.maximum(f, 1) / 1000) / (np.log(6.4) / 27))
    m2h = lambda m: np.where(m < 15, m * (200 / 3), 1000 * np.exp(np.log(6.4) / 27 * (m - 15)))
    p = m2h(np.linspace(0, float(h2m(np.array(SR / 2.0))), NM + 2)); f = np.arange(NF // 2 + 1) * SR / NF
    return np.stack([np.maximum(0, np.minimum((f - p[m]) / (p[m + 1] - p[m]), (p[m + 2] - f) / (p[m + 2] - p[m + 1]))) * 2 / (p[m + 2] - p[m]) for m in range(NM)])

FB = _fb()
W = np.zeros(NF); W[(NF - WIN) // 2:(NF + WIN) // 2] = 0.5 - 0.5 * np.cos(2 * np.pi * np.arange(WIN) / (WIN - 1))

def mel(x):
    y = np.append(x[:1], x[1:] - 0.97 * x[:-1]).astype(np.float64); n = len(x); T = 1 + n // HOP; L = n // HOP
    y = np.pad(y, (NF // 2, NF)); idx = np.arange(T)[:, None] * HOP + np.arange(NF)
    lm = np.log((np.abs(np.fft.rfft(y[idx] * W)) ** 2) @ FB.T + 2.0 ** -24).T
    mu = lm[:, :L].mean(1, keepdims=True); sd = lm[:, :L].std(1, ddof=1, keepdims=True) + 1e-5
    o = (lm - mu) / sd; o[:, L:] = 0
    return o.astype(np.float32)[None], L

class Typhoon:
    def __init__(s, onnx, tokens):
        import onnxruntime as ort
        ort.set_default_logger_severity(3)
        s.s = ort.InferenceSession(onnx, providers=["CPUExecutionProvider"]); s.t = json.load(open(tokens, encoding="utf-8"))
    def __call__(s, x, off=0.0):
        if len(x) < 1600: return []
        m, L = mel(x); names = [o.name for o in s.s.get_outputs()]
        lp = s.s.run(["logprobs"] if "logprobs" in names else names[:1], {"audio_signal": m, "length": np.array([L], np.int64)})[0][0]
        ids = lp.argmax(1); blank = lp.shape[1] - 1; out = []; prev = -1
        for f, i in enumerate(ids):
            if i != prev and i != blank: out.append((s.t[i].replace("\u2581", " "), off + f * 0.08 + 0.07))
            prev = i
        return out
