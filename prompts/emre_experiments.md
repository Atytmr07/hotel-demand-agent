# Emre için görev promptu: deneyler (A4-A7) ve yazılım (B1-B8)

Bu dosyanın "PROMPT" bölümünü Claude Code'a (repo kökünde) yapıştır. Her görev ayrı commit olsun; commit mesajına yapay zekâ ortak yazar satırı ekleme. Tüm sonuçlar `reports/` altına JSON/CSV olarak yazılsın ve makale oluşturucuları (`build_manuscript.py`, `build_report3.py`) bunları okusun.

---

## PROMPT (kopyala)

Bu repoda (hotel-demand-agent) aşağıdaki görevleri sırayla yap. Mevcut yapıyı oku: `src/hotel_agent/` (data, forecast, optimize, backtest, sensitivity, experiments, tools, agent, eval_router, build_manuscript), `tests/`, `reports/experiments.json`, `reports/sensitivity.csv`.

**Genel kurallar.**
- Dürüstlük: sonuç beklenenin tersi çıkarsa olduğu gibi raporla; bir sonucu iyi göstermek için parametre seçme. Her yeni deney için hipotezi koddan önce `reports/prereg_<ad>.md` dosyasına yaz ve commit et.
- Her görevden sonra `pytest` çalışsın; yeni kod için test yaz.
- Rastgelelik tohumlu ve tekrarlanabilir olsun.
- Çıktılar: JSON/CSV `reports/` altında; şekiller `reports/r3_*.png` biçiminde, siyah/gri uyumlu, renkli ise Okabe-Ito paleti.
- Commit mesajı Türkçe/İngilizce kısa; ortak yazar satırı ekleme.

### A5. Bilinen show-up yasalı simülasyon (en yüksek öncelik)
Amaç: MILP'nin gerçek veride neden basit kuralın gerisinde kaldığını ayırmak (senaryo hatası mı, kuralın şansı mı).
- `src/hotel_agent/simulate.py`: günlük brüt talep G ~ gerçek veriden uydurulmuş dağılım (ör. negatif binom); her rezervasyon bağımsız olarak p olasılıkla gelir, p ∈ {0.5, 0.6, 0.7, 0.8}; kapasite C = 183 ve 223 (iki otel için).
- Politikalar: MILP (senaryoları yalnızca simüle edilmiş geçmişten tahmin eder, gerçek p'yi bilmez), show-rate kuralı (geçmişten p'yi tahmin eder), gerçek p'yi bilen en iyi limit (oracle, sınır), overbooking yok.
- Walk maliyeti çarpanı ızgarası: 0.5, 1, 1.5, 3, 5, 10; her hücrede ≥ 200 tekrar; ölçüt: oracle'a göre kayıp (regret) ve eşleştirilmiş fark için %95 aralık.
- Çıktı: `reports/sim_results.csv`, `reports/r3_sim_regret.png`. Rapora yorum: MILP simülasyonda kuralı geçiyor mu? Geçiyorsa gerçek veride kaybı senaryo/dağılım kayması açıklar; geçmiyorsa MILP formülasyonunun kendisi sorun.

### A4. Ek baseline'lar
- Binom kritik oran limiti (Talluri ve van Ryzin 2004, overbooking bölümü; formülü kitaptan doğrula, hafızadan yazma): geliri en çok artıran L'yi gelme olasılığı p ve walk/fiyat oranıyla bul.
- Yarı-parametrik bir sezgisel (EMSR-b tipi; yalnızca tek fiyat sınıfı olduğu için burada binom kuralına indirgendiğini not et, uygunsa atla ve nedenini yaz).
- Hem gerçek veri backtest'ine hem A5 simülasyonuna ekle. Çıktı: `reports/baselines.csv`, `reports/r3_baselines.png`.

### A6. İptal tahmini ve H2'nin yeniden testi
- Hedef: günlük iptal payı (1 − gelme oranı) ve bunun 28 gün ilerisi tahmini (aynı model ailesi).
- MILP'ye üç girdi ver: gelme oranı tahmini, bilgisiz sabit, oracle gelme oranı. Doluluk tahmininin oracle'ı ile birlikte 2×3 tablo çıkar.
- Hipotez (önceden yaz): iptal oranı bilgisi limiti anlamlı değiştirir; doluluk bilgisi değiştirmez.
- Çıktı: `reports/h2_cancellation.json`, tablo ve şekil.

### A7. Daha çok backtest penceresi ve ikinci veri seti
- Önce mevcut tek veri setiyle rolling-origin: tüm veri boyunca ≥ 12 ardışık 28 günlük pencere, MILP − kural farkı için blok bootstrap aralığı, mevsime göre ayrım (yaz/kış).
- İkinci halka açık otel veri seti: Süeda'nın literatür çalışmasından çıkan adayları kullan; yoksa "bulunamadı" notunu `paper/` altına yaz, uydurma veri ekleme.
- Çıktı: `reports/rolling_origin.csv`, `reports/r3_rolling.png`.

### B1. Gemini backend testi
- `GEMINI_API_KEY` (ücretsiz kota) ile `agent.py` gemini yolunu çalıştır. Hata, yanlış araç, uydurma sayı denemelerini `reports/gemini_eval.json` içine kaydet: aynı 36 soru üzerinde doğru araç oranı, kapsam dışı reddi, gecikme, maliyet tahmini. Anahtarı dosyaya veya git'e asla yazma.

### B2. Daha büyük router soru seti
- ≥ 100 soru, farklı kişilerce yazılmış (Süeda ve en az iki kişi daha); `data/router_questions.csv` ve `eval_router.py` bu dosyayı okusun. Rapor: doğru, güvenli ret, güvensiz hata oranı ve %95 Wilson aralığı.

### B3. Güvenlik/kapsam testleri
- ≥ 30 prompt injection ve kapsam dışı örnek; rules ve gemini backend'leri için ayrı sonuç. Hiçbir araç yetkisiz bir şey yapamamalı (sadece okuma).

### B4. Gecikme
- Model seçimi ve fold tahminlerini diske önbellekle (`.cache/`); soğuk ve sıcak gecikmeyi ölç, `reports/latency.json`.

### B5. Arayüz
- Streamlit uygulaması (`app.py`): soru kutusu, yanıt, çağrılan araç ve parametreler, log görüntüleyici. Ücretsiz barındırma (Streamlit Community Cloud) ya da yalnızca yerel çalıştırma talimatı.

### B6. Kullanıcı çalışması
- 3-5 kişi, 5 görev (ör. "City otel için 3× walk maliyetinde limit öner"), ölçüt: görev tamamlama, süre, güven (1-5), yardım gereksinimi. Form ve anonim sonuç dosyası; katılımcıdan sözlü onay al, kişisel bilgi toplama.

### B7-B8. README ve CI
- README: kurulum, her tablo/şekli üreten komutlar, test, veri indirme. `.github/workflows/test.yml`: pytest. `requirements.txt` sabit sürümler.

### Makale ve rapor entegrasyonu
- Her görev bitince `report3_body.py` ve `build_manuscript.py` içine ilgili bölüm ve tablo/şekil ekle; sonuç beklenenden farklıysa Discussion ve Limitations'ı da güncelle. Süeda'nın `paper/references_verified.csv` ve `paper/parameter_ranges.md` dosyaları gelince Introduction'ı ve referans listesini onlardan üret; doğrulanmamış referans ekleme.

Başla: önce A5'in ön kayıt dosyasını yaz ve bana göster, sonra kodu yaz.

---

## Sıra ve tahmini süre

| Hafta | İşler |
|-------|-------|
| 1 | A5 (simülasyon), B1 (Gemini), B7 (README) |
| 2 | A4, A6, B2, B3 |
| 3 | A7, B4, B5 |
| 4 | B6 (kullanıcı çalışması), makale entegrasyonu, B8 |

## Tamamlanma ölçütleri

- Her görev: ön kayıt dosyası + kod + test + JSON/CSV + şekil + makalede bir paragraf.
- A5 sonucu açık bir cümleyle makaleye girer ("MILP simülasyonda … ").
- Tüm testler yeşil; README'deki komutlar sıfırdan çalışır.
