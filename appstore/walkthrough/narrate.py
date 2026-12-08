import json, soundfile as sf, numpy as np
from kokoro_onnx import Kokoro
LINES = [
 ("s1", "This is Heather: gentle brain games for every day. Here's a one-minute look at how it works."),
 ("s2", "Type your first name, choose a text size that's easy to read, and tap Open my garden."),
 ("s3", "The first time, a short tour shows you where everything is."),
 ("s4", "Every day, four games are picked just for you. Tap the big Play button to start one."),
 ("s5", "There's no rush and no timer. Each game you finish helps today's flower grow."),
 ("s6", "Memory Lane asks about days gone by. Your family can add their own memories for you to answer, too."),
 ("s7", "Along the bottom are Levels, your Garden, and Family, where you can invite your family."),
 ("s8", "In Settings, you can make the text bigger, or see the tour again any time."),
 ("s9", "That's it! Enjoy a few gentle minutes every day."),
]
k = Kokoro("/tmp/kokoro_dl/kokoro-v1.0.int8.onnx", "/tmp/kokoro_dl/voices-v1.0.bin")
out = {}
for key, text in LINES:
    samples, sr = k.create(text, voice="af_heart", speed=0.92, lang="en-us")
    sf.write(f"audio/{key}.wav", samples, sr); out[key] = round(len(samples) / sr, 2)
    print(key, out[key])
json.dump(out, open("audio/durations.json", "w"))
print("total speech", round(sum(out.values()), 1))
