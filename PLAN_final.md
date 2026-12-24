# 4. rapor / final için plan

Not: 4. raporun brief'ini henüz görmedim. Bu plan makalenin ve yazılımın bilinen eksiklerine dayanıyor; brief gelince hizalanacak.

## A. Makale (hedef: dergiye gönderilebilir taslak)

| # | İş | Neden | Çıktı |
|---|----|-------|-------|
| A1 | Literatür taraması: hotel overbooking, revenue management, iptal tahmini, MILP vs kural karşılaştırmaları | Şu an yalnızca 12 referans var, ilgili çalışma tablosu yok; hakem ilk bunu ister | Introduction 1.1–1.3 genişler, "closest related work" tablosu |
| A2 | Referansları tek tek doğrula (sayfa, yıl, doi) | Çoğu hafızadan yazıldı, internetten doğrulanmadı | Doğrulanmış referans listesi |
| A3 | Walk maliyeti ve kapasite için literatürden makul aralıklar | Sonuç bu iki varsayıma bağlı; tek nokta yerine bölge raporlanmalı | Sonuçlar "parametre uzayı bölgeleri" olarak sunulur |
| A4 | Ek baseline'lar: newsvendor tipi limit, EMSR tipi sezgisel | MILP yalnızca tek bir kurala karşı denendi | Yeni tablo ve şekil |
| A5 | Bilinen show-up yasalı simülasyon | MILP'nin neden kaybettiği (senaryo hatası mı, kuralın şansı mı) şu an test edilmedi | Simülasyon bölümü |
| A6 | İptal tahmini (doluluk yerine) ve H2'nin yeniden testi | Tahminin değeri belki yanlış hedefte ölçüldü | Yeni deney |
| A7 | İkinci halka açık veri seti ve daha fazla backtest penceresi | Tek veri seti, 112 gün; sezon farklarını kapsamıyor | Genelleme bölümü |
| A8 | Hedef dergi seç, şablona ve uzunluğa uyarla | Şu an `[Target journal]` yer tutucu | Derginin formatında docx/LaTeX |
| A9 | Yazar bilgileri: Süeda'nın e-postası, CRediT, kurum | Eksik alanlar | Tamamlanmış başlık sayfası |
| A10 | Hakem gözüyle iç kontrol (ör. /code-review değil, makale için ayrı tur) | Gönderim öncesi zayıf noktalar | Düzeltme listesi |

Sıra önerisi: A1+A2 → A3 → A5 → A4 → A6 → A7 → A8–A10. A5 en yüksek bilimsel değeri taşıyor, çünkü ana negatif bulguyu açıklıyor.

## B. Yazılım

| # | İş | Neden |
|---|----|-------|
| B1 | Gemini (LLM) backend'ini gerçek bir anahtarla test et; ücretsiz kotada | Şu an test edilmedi; RQ4'ün yarısı kanıtsız |
| B2 | Router için daha büyük, başkası tarafından yazılmış soru seti (≥ 100) | Held-out yalnızca 12 soru, yazarlar tarafından yazıldı |
| B3 | Prompt injection ve kapsam dışı test seti | Guardrails'in gerçek sınırı ölçülmedi |
| B4 | Araç çağrısı süresini kısalt: önceden hesaplanmış önbellek (model seçimi, fold tahminleri) | İlk çağrı 12–61 sn |
| B5 | Basit arayüz (CLI dışında web/Streamlit), ücretsiz barındırma | Kullanıcı çalışması için gerekli |
| B6 | Kullanıcı çalışması: 3–5 kişi, görev tamamlama ve güven ölçümü | "Gerçek dünya" iddiasını destekler |
| B7 | README ve yeniden üretilebilirlik komutları, `requirements.txt` kilitleme | Makaledeki Data availability ifadesini destekler |
| B8 | CI: testlerin GitHub Actions'ta çalışması | Kalite güvencesi |

## C. Takvim (öneri)

- Hafta 1: A1, A2, B1, B7 (literatür + LLM testi + README)
- Hafta 2: A3, A5 (simülasyon), B2, B3
- Hafta 3: A4, A6, B4
- Hafta 4: A7, B5, B6 (arayüz + kullanıcı çalışması)
- Final haftası: A8–A10, rapor yazımı, hata düzeltme

Takvim brief'in tarihine göre sıkıştırılır. Süeda için önerilen ayrım: A1–A3 (literatür) ve A8–A9 (şablon, yazar bilgileri); Emre: A4–A7 ve B1–B6.

## D. Riskler

- Walk maliyeti tek bir kaynakla desteklenemezse sonuç yalnızca "koşullu" kalır.
- LLM backend'i beklenenden kötü çıkarsa RQ4 bulgusu "kural tabanlı yönlendirici yeterli" olur; bu da geçerli bir sonuç.
- Tek veri seti için hakem yayın değerini sorgulayabilir; A7 bu yüzden öncelikli.

## Ayrıntılı görev promptları

- Süeda: [prompts/sueda_literature.md](prompts/sueda_literature.md)
- Emre: [prompts/emre_experiments.md](prompts/emre_experiments.md)

## Durum (2026-12-18)
Yapıldı: A4 (binom baseline), A5 (simülasyon), A6 (iptal bilgisi), A7 rolling-origin (ikinci veri seti bulunamadı), B2 (117 soru, yapay zekâ yazımı), B3 (36 istem), B4 (disk önbelleği), B5 (Streamlit), B7, B8, referans doğrulama (Crossref, `paper/references_verified.csv`), makale ve final raporu (`reports/manuscript_journal_format.docx`, `reports/fourth_report.docx`).
Yapılmadı: B1 (Gemini anahtarı yok; yalnızca sahte istemciyle test), B6 (kullanıcı çalışması; protokol hazır), sistematik literatür taraması, hedef dergi, Süeda'nın e-postası, CRediT onayı.

## Durum (2026-12-24, iç hakemlik)
İki kod hatası bulundu ve düzeltildi: eşit limitler arasında en küçüğün seçilmesi; 1'den küçük gelme oranlarında hata/MAPE paydasının 1'e sabitlenmesi. Eski çıktılar `reports/archive_smallest_tie/`.
Geri çekilen iddialar: "eşit bilgide MILP kuralın önünde" ve "gelme oranı tahmini geliri %8-17 artırır". Yeni: `information.py` (eşit bilgi, eşleşmiş senaryolar, kapasite kontrolü), talep bağımsızlığı önermesi, 30 referans, LaTeX sürümü.
Kalan: hedef dergi, Süeda'nın e-postası, CRediT onayı, sistematik literatür taraması, ikinci veri seti, Gemini değerlendirmesi, kullanıcı çalışması, 4. rapor brief'i.
