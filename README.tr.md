# ALFA-Skills (Türkçe özet)

Yapay zekâ ajanları için on beş mühendislik ve araştırma skill'i. Her biri,
aynı görevin skill'li ve skill'siz yapıldığı kontrollü deneylerle ölçülür.

Skill'ler açık [Agent Skills](https://agentskills.io) standardındadır; aynı
klasörler Claude Code, OpenAI Codex ve uyumlu diğer ajanlarda çalışır.

| Skill | Ne yaptırır |
|-------|-------------|
| `alfa-architect` | Kısıtlardan başlayan mimari ve teknoloji seçimi, karar kaydı (ADR) |
| `alfa-scientist` (isteğe bağlı) | Hipotez, karıştırıcı değişken kontrolü, rastgele karıştırma testi, dürüst hüküm |
| `alfa-auditor` (isteğe bağlı) | Kanıtlı, bağımsız hata denetimi |
| `alfa-security` (isteğe bağlı) | Tehdit modeli, girdi-tehlikeli çağrı izleme, yetki kontrolü |
| `alfa-tester` (isteğe bağlı) | Şartnameden test tasarımı, mutasyon testiyle güç ölçümü |
| `alfa-optimizer` (isteğe bağlı) | Önce ölç, sonra hızlandır; çıktının değişmediğini doğrula |
| `alfa-memory` (isteğe bağlı) | Kararları depoda kayıt altına alma (öneri ≠ karar) |
| `alfa-director` (isteğe bağlı) | Çok ajanlı iş planı: bağımlılıklar, dosya başına tek yazar, bağımsız doğrulama |

**İlk sekiz skill — ölçüm sonucu (2. tur, kısa istekler):** Kullanıcı ayrıntılı tarif yerine kısa bir istek yazdığında skill'ler Claude Sonnet 5.5'te puanı yükseltti (birleşik +0.037, p = 0.0035, önceden kayıtlı) ve sonuçları daha istikrarlı yaptı. Kazancın çoğu `alfa-architect`'ten geliyor (+0.20, düzeltmeden sonra da anlamlı); bu skill artık "Sonnet'te kısa istekle destekleniyor" olarak işaretli. Haiku'da anlamlı etki yok; Haiku denemelerin yalnız yarısında skill'i yükledi. Diğer yedi skill deneysel kalıyor. Skill'ler yaklaşık %40 fazla token harcıyor.

**3. tur (teslim edilen işin kalitesi, puan tavanı yok):** Sonnet'te `alfa-optimizer` daha hızlı kod teslim etti (4 görevde geometrik ortalamayla yaklaşık 1,7 kat, p = 0.0005, önceden kayıtlı). Ancak kazancın neredeyse tamamı soruyu doğuran iki görevden geldi. İki yeni görevde kazanç küçük kaldı ve anlamlı çıkmadı; bu yüzden optimizer deneysel kalıyor. `alfa-tester` Sonnet'e yaklaşık üçte bir daha fazla test yazdırdı, ama daha fazla hata yakalatmadı: iki kolda da bütün hatalı sürümler yakalandı. Sonnet'te çalışma süresi 2,5–4 kat arttı.

**1. tur (v0.1.0, ayrıntılı istekler): sekiz skill'in hepsi "deneysel".** Skill başına iki
kör görevle (toplam 16) yapılan ölçümde hiçbir skill, sekiz skill'i birlikte
test etmenin düzeltmesinden sonra anlamlı bir iyileşme göstermedi. En umut
verici olan `alfa-architect`: Claude Sonnet, Claude Haiku ve Codex'te puanı
artırdı (Claude'da p = 0,020 / 0,013; düzeltme sonrası anlamlı değil). Artışın
çoğu da skill'in açıkça istediği iki maddeden geliyor: seçenekleri karşılaştırmak
ve geri dönüş yolunu yazmak. Diğer skill'ler ölçülebilir fayda göstermedi
(çoğunlukla ajan skill'siz de tam puan aldı). Skill'lerin neredeyse hepsi ek token
harcar. Ayrıntılar, ham veri ve kör puanlama düzeltmesi:
[docs/EVALUATION.md](docs/EVALUATION.md).

Kurulum: `python scripts/install.py install` (ayrıntılar İngilizce README'de).

Lisans: MIT.

## v0.2.0 eklemeleri

- `alfa-debugger`: hatayı yeniden üretme, kök neden ve düzeltme doğrulaması.
- `alfa-integrator`: bileşenler arası veri ve davranış uyumu.
- `alfa-migrator`: veri ve davranışı koruyan sürüm geçişleri.

**`alfa-map` (kaldırıldı; iki kez ölçüldü, tasarruf bulunmadı):** Projeyle ilgili kısa ve doğrulanmış notları depoda (`.alfa/map.md`) tutar; sonraki oturumlar projeyi baştan taramaz. Her not dayandığı dosyalara içerik özetiyle (hash) bağlıdır; dosya değişince not "bayat" olarak işaretlenir. Harita her seferinde not not güncellenir, baştan yazılmaz. Önceki bir çalışmada LLM'in ürettiği bağlam dosyaları ajanların başarısını artırmadı, maliyeti ise %20'den fazla yükseltti ([Gloaguen ve ark., 2026](https://arxiv.org/abs/2602.11988)); bu yüzden harita özet içermez. Önceden kayıtlı ölçümün sonucu ([docs/EVALUATION_MAP.md](docs/EVALUATION_MAP.md)): Sonnet'te 3 oturumluk dizilerde harita **token'ı ve maliyeti azaltmadı**. Token %7 arttı (anlamlı değil), kalite aynı kaldı. Ama ajanın davranışını değiştirdi: yaklaşık %30 daha az tur attı ve ilk düzenlemeden önce çok daha az arama yaptı (keşif amaçlı bulgu; daha az tur 2. turda doğrulanmadı). Haiku skill'i hiç açmadı; yine de skill'in kurulu olduğu kolda yaklaşık %25 fazla token harcandı (küçük ikincil ölçüm, nedeni belirsiz). Daha büyük projelerde 5 oturumluk dizilerle yapılan, önceden kayıtlı ikinci tur ([docs/EVALUATION_MAP2.md](docs/EVALUATION_MAP2.md)) yine **token tasarrufu bulmadı** (×1,07, anlamlı değil). Üstelik harita, aynı not tutma rehberini içeren düz bir `CLAUDE.md`'ye göre yaklaşık %21 fazla token harcadı (Holm p = 0,009). Kalite aynı kaldı. 30 dizinin 11'i kullanım limiti yüzünden kaybedildi, örneklem küçük.

**`alfa-notes` (kaldırıldı; bir kez ölçüldü, tasarruf bulunmadı):** alfa-map sonuçlarından çıkan hafif tasarım. Notlar `CLAUDE.md` içindeki işaretli bir blokta durur; Claude Code kancası dosya özetini ekler ve bir notu yalnız dayandığı dosya değiştiğinde bildirir; betik hiç model çağırmaz. Önceden kayıtlı ölçümde ([docs/EVALUATION_NOTES.md](docs/EVALUATION_NOTES.md), 150 oturum, Sonnet) not tutmayan kola göre **token tasarrufu sağlamadı** (×0,96, anlamlı değil) ve düz notlardan yaklaşık %15 fazla token harcadı (Holm p = 0,003). Kalite aynı.

**Asıl tasarruf sağlayan: düz notlar.** `CLAUDE.md`'de ajandan not tutmasını isteyen, neyin not edilmeye değer olduğunu anlatan kısa bir bölüm, sonraki oturumlarda not tutmayan kola göre yaklaşık %17 daha az token harcattı (önceden kayıtlı tekrar ölçüm, p = 0,0005; ilk kez 2. turda görülmüştü). 2. ve 3. turda bunun üstüne eklenen araçlar (alfa-map, alfa-notes) düz notlardan anlamlı ölçüde fazla token harcattı; nedeni ölçülmedi.

**Token tasarrufu için ayarlar (henüz ölçülmedi):**
- Her kurulu skill'in açıklaması her oturumda bağlama yüklenir. Bu yüzden açıklamalar
  yaklaşık yarıya indirildi (ölçülen `alfa-architect` hariç).
- On skill'e "okumayı ve raporu göreve göre ölçekle, temel kontrolleri atlama" kuralı eklendi.
- `install.py` artık varsayılan olarak beş skill kuruyor: architect, plain-notes ve
  üç yeni skill (portable, claims, second-look). Eski bir kurulumun üstüne yeniden `install` çalıştırılırsa, adıyla
  seçilmemiş isteğe bağlı skill'ler kaldırılır. Faydası ölçümde kalıcı görülmeyen ya da pahalı
  çıkan diğerleri yalnız `--all` ya da
  `--skills` ile kurulur.

**Üç yeni skill (henüz ölçülmedi):** Her biri bu depoda gözlenen gerçek bir zaafı hedefliyor
([docs/WEAKNESSES.md](docs/WEAKNESSES.md)). `alfa-portable` kodun Windows, macOS ve Linux'ta
çalışmasını, `alfa-claims` raporların kanıttan fazlasını iddia etmemesini hedefler. `alfa-second-look` ise iş bitince bağımsız
bir ajana inceletir. Ölçüm planı: [docs/REDESIGN.md](docs/REDESIGN.md).

**`alfa-redact` (kaldırıldı):** Kişisel bilginin çıktılara sızmasını önlemeyi hedefliyordu. Tek görevle
yapılan ölçümde fayda görülmedi: skill'li 5 denemenin 1'i kişisel bilgi sızdırdı, skill'siz 5 denemenin
hiçbiri sızdırmadı ([docs/IMPLICIT_MAIN_RESULTS.md](docs/IMPLICIT_MAIN_RESULTS.md)).

**`alfa-ultimate` (kaldırıldı):** Uçtan uca çalışma disiplini skill'iydi. Gemini'de ölçüldü, fayda gösterilemedi
([docs/ULTIMATE_RESULTS.md](docs/ULTIMATE_RESULTS.md)) ve depodan kaldırıldı.
- Yalnız kullandığınız skill'leri kurun (`--skills`) ve projede bir kez `alfa-plain-notes`
  çalıştırın. Kurulumdan sonra bu skill'i kaldırabilirsiniz; notlar çalışmaya devam eder.

**`alfa-plain-notes` (öneriliyor; durum sonradan verildi):** tam olarak bu düz bölümü kurar (`plain_notes.py install`); kurulumdan sonra kanca ya da betik çalışmaz. Ölçülen şey metindi, skill'in kendisi ölçülmedi. Tasarruf yalnız Sonnet'te görüldü; 1. tur (daha kısa diziler) açık bir tasarruf göstermedi. Ölçülen dosyada yalnız bu bölüm vardı; başka içeriği olan bir `CLAUDE.md`'deki etkisi ölçülmedi.

Üçü de deneysel. Yeni altı görevle yapılan ölçüm: [onarım pilotu](docs/EVALUATION_REPAIR.md).
24 denemede Sonnet ve Haiku hem skill yokken hem ilgili skill mevcutken altı
görevin tamamını çözdü. Sonnet skill'leri yükledi ve ortalama %10,4 fazla token
kullandı; Haiku hiç yüklemedi. Ek başarı artışı gösterilmedi. Codex, yerel dosya
araçlarının ön kontrolde çalışmaması nedeniyle puanlanmadı.

## Yazar

ALFA-Skills, Yusuf Can ALTINKAYNAK'ın projesidir: fikir, tasarım, araştırma soruları ve
bütün kararlar ona aittir. Kod, ölçümler ve belgeler, onun talimatlarıyla çalışan ve onun
denetiminden geçen bir yapay zekâ kod asistanıyla (Claude Code) uygulanmıştır.
