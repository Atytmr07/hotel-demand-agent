# Süeda için görev promptu: literatür, varsayım aralıkları, dergi seçimi, yazar bilgileri

Bu dosyanın "PROMPT" bölümünü olduğu gibi bir yapay zekâ asistanına (Claude, ChatGPT, Gemini) yapıştırabilirsin. Çıktıları `paper/` klasörüne koy ve GitHub'a pushla (repo: https://github.com/Atytmr07/hotel-demand-agent). Önce yalnızca Görev 1'i yaptırıp çıktıyı kontrol et, sonra diğerlerine geç.

---

## PROMPT (kopyala)

Bir araştırma makalesinin literatür ve yayın hazırlığı kısmında yardım istiyorum. Bağlam:

**Çalışma.** "When Does Optimization Beat a Simple Rule? Forecasting and Overbooking on Real Hotel Booking Data, with a Tool-Calling Agent Interface". Veri: Hotel Booking Demand (Antonio, De Almeida, Nunes 2019, Data in Brief 22:41-49), iki otel, 119,390 rezervasyon. Yöntem: 28 günlük doluluk tahmini (ARIMA, SARIMA, random forest, XGBoost) ve günlük overbooking limiti için karma tamsayılı programlama (MILP, senaryo tabanlı). Karşılaştırma: "show-rate rule" (limit = kapasite / geçmiş ortalama gelme oranı), sabit %10 kuralı ve overbooking yok. Bulgular: (1) MILP, varsayılan walk maliyetinde (1.5 × oda fiyatı) basit kuralın %1.7 (City) ve %3.7 (Resort) gerisinde; (2) başabaş walk maliyeti oda fiyatının yaklaşık 0.87 (Resort) ve 0.98 (City) katı; (3) MILP'ye tahmin yerine bilgisiz sabit ya da gerçek talep verilmesi geliri anlamlı değiştirmiyor. Kapasite (veride yok) ve walk maliyeti varsayım. Makale İngilizce yazılacak, Elsevier tarzı tek sütun, numaralı referanslar [1], [2].

**Çok önemli kurallar.**
1. Hiçbir kaynak uydurma. Her kaynak için başlık, yazarlar, dergi/konferans, yıl, cilt, sayfa ve DOI ver. Emin olmadığın bir alanı boş bırak ve "DOĞRULANMADI" yaz. Var olmayan bir makaleyi asla ekleme.
2. Her kaynağın var olduğunu ben Crossref (https://search.crossref.org) veya Google Scholar'dan DOI ile kontrol edeceğim. Bu yüzden DOI'yi mutlaka ver.
3. Bir makalenin içeriğini yalnızca gerçekten bildiğin kadarıyla özetle. Bilmiyorsan "özeti okumadım" yaz.
4. Çıktı dili İngilizce (makalede kullanılacak metin), açıklamalar Türkçe olabilir.

**Görev 1: Literatür taraması.** Şu başlıklarda ilgili çalışmaları bul: (a) havayolu ve otel overbooking (Rothstein 1985, Subramanian vd. 1999, Talluri & van Ryzin 2004 gibi klasikler ve son 10 yıl), (b) otel rezervasyon iptal tahmini (Antonio vd. 2017 dahil), (c) kısa vadeli otel talep/doluluk tahmini, (d) optimizasyon ile basit kuralın karşılaştırıldığı gelir yönetimi çalışmaları, (e) overbooking'de walk (misafir yerleştirme) maliyetinin büyüklüğünü raporlayan çalışmalar. Çıktı: `paper/references_verified.csv` için tablo, kolonlar: no, authors, year, title, venue, volume, pages, doi, kategori(a-e), "en yakın çalışma mı (evet/hayır)", tek cümle katkı, tek cümle "bizim çalışmanın bıraktığı boşluk", doğrulama durumu. En az 30 kaynak hedefle, ama doğrulanamayanı sayma.

**Görev 2: Related work tablosu.** En yakın 8-10 çalışma için, şu biçimde tablo: Work | Contribution | What it leaves open. Üçüncü kolon, o çalışmanın bizim sorularımızı (MILP vs basit kural, walk maliyetine duyarlılık, tahminin değeri) neden yanıtlamadığını dürüstçe söylesin. Abartma: bir çalışma bunu yapıyorsa açıkça yaz.

**Görev 3: Parametre aralıkları.** Literatürden ve endüstri raporlarından: (a) otellerde overbooking oranı ve no-show/iptal oranı için tipik aralıklar, (b) walk maliyeti için tipik aralıklar (alternatif oda + tazminat + itibar kaybı), bunu oda fiyatının katı olarak ifade et ve kaynağını ver. Kaynağı yoksa "kaynak bulunamadı" yaz; tahmin üretme. Çıktı: `paper/parameter_ranges.md`.

**Görev 4: Introduction metni.** Görev 1-2'ye dayanarak Introduction bölümünün 1.1 (overbooking), 1.2 (tahmin ve karar), 1.3 (ajanlar, kısaca) altbölümlerini yaz. Her cümlede iddia varsa kaynak numarası ver. Mevcut taslağın uzunluğunun yaklaşık iki katı olsun.

Başla: önce yalnızca Görev 1'i yap ve tabloyu ver.

---

## Süeda'nın kendi yapacakları (yapay zekâdan bağımsız)

| # | İş | Nasıl |
|---|----|-------|
| 1 | Doğrulama | `paper/references_verified.csv` içindeki her satır için DOI'yi Crossref'te ara; başlık ve yazarlar uyuşuyorsa "doğrulandı" yaz, uyuşmuyorsa satırı sil. |
| 2 | Okuma | En yakın 5-8 çalışmanın özetini ve sonuç bölümünü kendin oku; Related work tablosunu buna göre düzelt. |
| 3 | Dergi seçimi | `paper/journal_shortlist.md`: 4-5 aday dergi (ör. gelir yönetimi, hospitality, uygulamalı OR, uygulamalı makine öğrenmesi), her biri için kapsam, makale uzunluğu, referans stili, açık erişim ücreti, ortalama karar süresi, şablon bağlantısı. Prompt: "Bu çalışma için uygun 5 dergi öner; her birinin scope ve author guidelines sayfalarının bağlantısını ver, ücretleri ve süreleri resmi sayfadan doğrula." |
| 4 | Yazar bilgileri | `paper/author_info.md`: e-posta, bölüm, ORCID, CRediT katkıları (Conceptualization, Methodology, Software, Writing vb.; kimin ne yaptığı dürüst olmalı). |
| 5 | İç hakemlik | Makalenin tamamını bir sonraki sürümde okuyup "bir hakem ne sorardı" listesi çıkar (`paper/reviewer_questions.md`). |

## Tamamlanma ölçütleri

- `paper/references_verified.csv`: ≥ 30 satır, hepsinin DOI'si Crossref'te doğrulanmış.
- `paper/related_work_table.md`: 8-10 satır, "ne bırakıyor" kolonu dürüst.
- `paper/parameter_ranges.md`: her aralığın kaynağı var; kaynaksız olan açıkça işaretli.
- `paper/journal_shortlist.md` ve `paper/author_info.md` dolu.

## Teslim

Emre'ye `paper/` klasörünü pushla. Emre bunları `build_manuscript.py` içine işleyecek. Süre önerisi: Görev 1-2 ilk hafta, Görev 3-4 ikinci hafta, dergi ve yazar bilgileri üçüncü hafta.
