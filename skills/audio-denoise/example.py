"""Turn down the hiss under a voice-like test signal, then show a refusal on a steady tone."""

import numpy as np

from audio_denoise import levels, reduce_noise

RATE = 48_000
rng = np.random.default_rng(0)
t = np.arange(RATE * 6, dtype=np.float32) / RATE
talking = (np.sin(2 * np.pi * 0.7 * t) > 0.1).astype(np.float32)          # speech in bursts
voice = 0.25 * talking * (np.sin(2 * np.pi * 190 * t) + 0.5 * np.sin(2 * np.pi * 380 * t))
noisy = np.stack([voice + 0.03 * rng.standard_normal(len(t))] * 2).astype(np.float32)

floor, loud = levels(noisy, RATE)
print(f"before: pauses {floor:.1f} dB, voice {loud:.1f} dB")
got = reduce_noise(noisy, RATE)
m = got["measured"]
print(f"after : pauses {m['floor_after_db']} dB (-{m['reduced_db']} dB), voice changed {m['voice_change_db']} dB")

tone = np.stack([0.2 * np.sin(2 * np.pi * 440 * t)] * 2).astype(np.float32)
refused = reduce_noise(tone, RATE)
print(f"steady tone: ok={refused['ok']} reason={refused['reason']}")
print("  " + refused["message_en"])
