# ALFA-Skills (Türkçe özet)

Yapay zekâ ajanları için sekiz mühendislik ve araştırma skill'i. Her biri,
aynı görevin skill'li ve skill'siz yapıldığı kontrollü deneylerle ölçülür.

Skill'ler açık [Agent Skills](https://agentskills.io) standardındadır; aynı
klasörler Claude Code, OpenAI Codex ve uyumlu diğer ajanlarda çalışır.

| Skill | Ne yaptırır |
|-------|-------------|
| `alfa-architect` | Kısıtlardan başlayan mimari ve teknoloji seçimi, karar kaydı (ADR) |
| `alfa-scientist` | Hipotez, karıştırıcı değişken kontrolü, rastgele karıştırma testi, dürüst hüküm |
| `alfa-auditor` | Kanıtlı, bağımsız hata denetimi |
| `alfa-security` | Tehdit modeli, girdi-tehlikeli çağrı izleme, yetki kontrolü |
| `alfa-tester` | Şartnameden test tasarımı, mutasyon testiyle güç ölçümü |
| `alfa-optimizer` | Önce ölç, sonra hızlandır; çıktının değişmediğini doğrula |
| `alfa-memory` | Kararları depoda kayıt altına alma (öneri ≠ karar) |
| `alfa-director` | Çok ajanlı iş planı: bağımlılıklar, dosya başına tek yazar, bağımsız doğrulama |

**Ölçüm sonucu (v0.1.0): sekiz skill'in hepsi "deneysel".** Skill başına iki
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
