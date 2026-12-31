![sınav odası / test room](examples/7_room_southeast.jpg)

# ai-map-kit 0.2.0

Yapay zekâ (Claude Code) ile kullanılan, Unity'de oyun haritası yapma seti. /
A kit for building game maps in Unity, used with AI (Claude Code).

[Türkçe](#türkçe) · [English](#english)

![kırık / break](examples/2_ashlar_side.jpg)

## Türkçe

### Ne işe yarar
Anthropic veya Unity ile resmî bağı yoktur.

Claude ile oyun haritası yaparken aynı hataları baştan çözmemek için 6 skill: taş duvarda gerçek derzden kırık,
birleşme yerleri ve eskitme, kaya ve arazi, eşya ve ışık, denetimler. Kod ve kartlar Unity 6 + URP içindir;
Python betikleri motordan bağımsızdır. README dışında her şey İngilizcedir.

### GitHub'dan kurulum (Claude Code)
Claude Code içinde:
```
/plugin marketplace add hamza-atalan/ai-map-kit
/plugin install ai-map-kit@ai-map-kit
```
İndirilmiş klasörden: ilk satırda klasör yolunu verin. Kurmadan, yalnız o oturumda denemek için:
`claude --plugin-dir <klasör yolu>`

Ortak kurallar eklentiyle kendiliğinden yüklenmez. `templates/CLAUDE.md` ve `templates/RULES.md` dosyalarını
proje köküne, `STATE.md`, `DECISIONS.md`, `LESSONS.md` dosyalarını `Docs/memory/` içine kopyalayın.
Yazma koruması (izinli klasörler, silme ve push için onay): `templates/claude-guard/README.md`.
Araç betikleri için kurallar: `templates/rules/editor-scripts.md`.

### İsteğe bağlı: Unity-MCP
Claude'un Unity editörünü doğrudan kullanmasını isterseniz bir Unity-MCP sunucusu ekleyebilirsiniz. Set bunsuz çalışır
(betikler ve batch modu). Bu sürümde Unity-MCP ile hiçbir şey denenmedi; hangi sunucuyu kurduğunuzu kendiniz inceleyin.

### Gerekenler
| Ne | Ne için |
|---|---|
| Claude Code | eklenti |
| Python 3, `numpy`, `scipy`, `opencv-python` | kırık, harita, denetim betikleri |
| `numba` | kırık önizlemesi |
| `scikit-image`, `fast-simplification` | kaya ve arazi |
| `embreex` ve bir C derleyicisi | sahne tarayıcı (`scan.py`) |
| `ziglang` | yerel kütüphaneyi yeniden derlemek |
| Unity 6000.6, URP 17.6 | shader ve C# dosyaları (yalnız bu sürüm denendi) |

### İlk harita için örnek istek
> Unity projemde 8 x 8 m kapalı bir taş oda istiyorum. Duvar dokusu `<dosya>`, zemin dokusu `<dosya>`.
> Önce gri taslağı göster. Onaydan sonra bir duvarda derzden kırık aç, denetle ve bana yandan resim göster.

### 6 skill
| Skill | Ne yapar |
|---|---|
| `map-workflow` | aşamalar ve onay noktaları: taslak, gri, doku, örnek oda, harita |
| `breaks-and-ruins` | taş/tuğla duvarda derzden kırık, moloz, denetim, önizleme |
| `joins-and-weathering` | duvar dibi, köşe, yosun, leke, pas; hazır oda shader'ı |
| `rock-and-terrain` | kaya, uçurum, yamaç, taş yol üreten ve kendini ölçen Python betiği |
| `props-and-light` | eşya yerleştirme, lamba bütçesi, duvardan geçen ışık |
| `check-and-delivery` | yürüme, delik, ters yüz, görünmez engel, havada parça denetimi; yürüme araçları, sahne dışa aktarma, teslim |

### Denenenler
- Kırık betiği ve denetimi 4 dokuda çalıştı; 3'ü ayar için kullanıldı, yani bağımsız sınav değil.
- Temiz bir Claude oturumu yalnız bu setle 8 x 8 m bir oda kurdu; 5 skill açıldı.
- `StoneRoom.shader`, `JoinMaps`, `RoomShots`, `RoomCheck` Unity 6000.6'da o odanın kopyasında toplu modda çalıştı.
- `rubble.py`, `floating.py` çalıştı.
- İngilizceye çevirme ve ad değişikliğinden sonra aynı girdiyle kırık betikleri aynı sayıları ve aynı modeli verdi.
- Kırık denetiminin öz sınaması 4 dokunun 2'sinde geçti. Diğer 2'sinde bilerek konan hataların hepsi yakalandı, ama
  sınamanın "temiz" örnek kırığı da reddedildi, çünkü o kırıkta gerçekten hata bulundu (eski adlarla da aynı).
- Unity 6000.6 toplu modda, sınav odasının kopyasında: araçlar derlendi; yürüme yolu denetiminin ve üstten görünümün
  kendi sınamaları geçti; sahne dışa aktarıldı ve `scene_io.py` okudu.
- Yazma koruması betiği örnek yollarla elle çağrıldı (izinli yazıldı, diğerleri engellendi).
- Sahne tarayıcının (`test_scan.py`) ve `capsule.py`'nin sınaması yeni adlarla Linux'ta geçti (1 Ocak 2027).

### Denenmeyenler
- Başka bir bilgisayarda kurulum; başka Unity ya da URP sürümü; başka oda ölçüleri.
- Play modunda elle gezinti (önizleme oyuncusu yalnız derlendi), kare hızı (FPS laboratuvarı yalnız derlendi).
- Arazili bir sahnede dışa aktarma; dışa aktarılan sahnede tam tarama.
- `settings.json` izin kuralları bir Claude oturumunda denenmedi. GitHub'dan kurulum denenmedi.
- `rock-and-terrain` sınav odasında kullanılmadı; taşındıktan sonra `demo.py` yeniden koşulmadı.
- Çoğu kartın yöntemi yalnız kaynak projede denendi; her kartın altında "Status" satırı bunu söyler.
- `props-and-light` içindeki genel kod Unity'de derlenmedi.

### Bilinen eksikler
- Kırığın arkasındaki ikinci taş sırası temiz ve parlak durur, karşıdan düz duvar gibi okunabilir.
- Kopan taş yüzleri köşeli görünebilir; ışığa dönük yüzler açık kalır.
- Dar kırık, yandan ışık ve moloz olmadan sığ görünür. Zemin kırığı yoktur.
- Leke ve yosun maskelerini üreten betik yoktur.
- Dışa aktarıcı çimeni, parçacıkları ve iskeletli modelleri yazmaz. Çukur taraması yoktur.

### Hazır derlenmiş dosyalar
`skills/rock-and-terrain/scripts/native/forms.dll` (Windows x86-64) ve `libforms.so` (Linux x86-64), yanlarındaki
`forms.c` dosyasının derlenmiş hâlidir. Güvenmiyorsanız yeniden derleyin: `pip install ziglang`, sonra
`python skills/rock-and-terrain/scripts/build_native.py`. macOS için hazır dosya yoktur.
`skills/rock-and-terrain/assets/slabs.npz` program değil, kırık yol levhalarının şekil verisidir.

### Lisans
MIT (`LICENSE`). Örnek resimlerdeki dokuların kendi lisansı vardır: `examples/README.md`.

## English

### What it is
Not affiliated with or endorsed by Anthropic or Unity.

Six skills so that Claude does not have to solve the same map-building faults again: wall breaks along the real
joints, joins and weathering, rock and terrain, props and light, and checks. Shaders and C# are for Unity 6 + URP;
the Python scripts do not depend on an engine. Everything but this README is in English.

### Install from GitHub (Claude Code)
Inside Claude Code:
```
/plugin marketplace add hamza-atalan/ai-map-kit
/plugin install ai-map-kit@ai-map-kit
```
From a downloaded folder: give the folder path in the first line. To try it for one session without installing:
`claude --plugin-dir <folder path>`

The shared rules do not load with the plugin. Copy `templates/CLAUDE.md` and `templates/RULES.md` to your project
root, and `STATE.md`, `DECISIONS.md`, `LESSONS.md` to `Docs/memory/`.
Write guard (writable folders, delete and push ask first): `templates/claude-guard/README.md`. Rules for tool scripts:
`templates/rules/editor-scripts.md`.

### Optional: Unity-MCP
If you want Claude to drive the Unity editor directly you can add a Unity-MCP server. The set works without it (scripts
and batch mode). Nothing in this version was tried with Unity-MCP; check for yourself which server you install.

### Needs
Claude Code; Python 3 with `numpy`, `scipy`, `opencv-python`; `numba` (break preview); `scikit-image`,
`fast-simplification` (rock); `embreex` and a C compiler (scene scanner); `ziglang` (rebuild the native library);
Unity 6000.6 with URP 17.6 for the shader and C# files (only this version was tried).

### Example first request
> I want an enclosed 8 x 8 m stone room in my Unity project. Wall texture `<file>`, floor texture `<file>`.
> Show the grey blockout first. After my yes, break one wall along the joints, run the check and show me a side view.

### The six skills
| Skill | What it does |
|---|---|
| `map-workflow` | stages and approval points: sketch, grey, textures, sample room, map |
| `breaks-and-ruins` | breaks in stone or brick along the joints, rubble, check, preview |
| `joins-and-weathering` | wall foot, corners, moss, stains, rust; a ready room shader |
| `rock-and-terrain` | rocks, cliffs, slopes, stone paths, built by Python that measures itself |
| `props-and-light` | placing props, lamp budget, light through walls |
| `check-and-delivery` | walking, holes, turned faces, invisible walls, floating parts; walk tools, scene export, handover |

### Tried
- The break script and its check ran on 4 textures; 3 were used for tuning, so this is not an independent test.
- A clean Claude session built an 8 x 8 m room with this set alone; it opened 5 of the skills.
- `StoneRoom.shader`, `JoinMaps`, `RoomShots`, `RoomCheck` ran in Unity 6000.6 batch mode on a copy of that room.
- `rubble.py` and `floating.py` ran.
- After the translation and renaming, the break scripts gave the same numbers and the same models from the same input.
- The break check's self test passed on 2 of 4 textures. On the other 2 every planted fault was caught, but the
  "clean" sample break was rejected too, because a fault was found in it (the same under the old names).
- Unity 6000.6 batch mode, on a copy of the test room: the tools compiled; the self tests of the walk path check and the
  layout overlay passed; the scene was exported and `scene_io.py` read it.
- The write guard script was called by hand with sample paths (allowed paths passed, others were blocked).
- The self tests of the scene scanner (`test_scan.py`) and of `capsule.py` passed on Linux under the new names (1 January 2027).

### Not tried
- Installing on another computer; other Unity or URP versions; other room sizes.
- Walking by hand in Play mode (the preview player was only compiled), frame rate (the FPS lab was only compiled).
- Export of a scene with terrain; a full scan of an exported scene.
- The `settings.json` permission rules in a Claude session. Installing from GitHub.
- `rock-and-terrain` was not used in the test room, and `demo.py` was not re-run after the scripts were moved.
- Most card methods were tried only in the source project; the "Status" line of each card says so.
- The generic code in `props-and-light` was never compiled in Unity.

### Known gaps
- The second stone course behind a break stays clean and bright and can read as a flat wall from the front.
- Broken-off stone faces can look angular; faces turned to the light stay pale.
- A narrow break looks shallow without side light and rubble. The floor cannot be broken.
- No script makes the stain and moss masks. The exporter does not write grass, particles or skinned meshes. No pit search.

### Prebuilt files
`forms.dll` (Windows x86-64) and `libforms.so` (Linux x86-64) in `skills/rock-and-terrain/scripts/native/` are built
from `forms.c` next to them. To rebuild: `pip install ziglang`, then
`python skills/rock-and-terrain/scripts/build_native.py`. There is no macOS build.
`skills/rock-and-terrain/assets/slabs.npz` is not a program: it holds the shapes of broken path slabs.

### License
MIT (`LICENSE`). The textures in the example pictures have their own license: `examples/README.md`.
