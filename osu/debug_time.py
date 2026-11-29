from osu.beatmap import Beatmap, beatmapFile
from osu.objects.Notes import SliderNote

beatmap = Beatmap(beatmapFile)
print(f"raio={beatmap.circleRadius:.1f}px  velocidade de aproximação={beatmap.approachRateMs:.0f}ms  janela de acerto={beatmap.hitWindow}")

sliders = [note for note in beatmap.notes if isinstance(note, SliderNote)]
print(f"{len(sliders)} sliders")
for slider in sliders[:10]:
    mid = slider.position_at((slider.startTime + slider.endTime) / 2)
    print(f"início={slider.startTime}ms  fim={slider.endTime:.0f}ms  ida={slider.duration:.0f}ms  "
          f"repetições={slider.repeats}  meio=({mid.x:.0f}, {mid.y:.0f})")

for a, b in zip(beatmap.notes, beatmap.notes[1:]):
    if a.endTime > b.startTime:
        print(f"AVISO: objeto em {a.startTime}ms termina em {a.endTime:.0f}ms, "
              f"depois do próximo ({b.startTime}ms)")