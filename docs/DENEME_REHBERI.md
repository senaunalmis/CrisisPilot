# Deneme rehberi

Bu rehber iki soruya cevap verir: Sistemi baştan sona kendimiz nasıl deneriz? Geliştirirken neyi, nasıl test ettik?

Her adımda ne yapacağın ve ne görmen gerektiği yazar. Gördüğün farklıysa adımın numarasını ve ekran görüntüsünü not et.

| Bölüm | Ne işe yarar | Süre |
| --- | --- | --- |
| [A. Deneme modunu başlat](#a-deneme-modunu-başlat) | Hazır örneklerle açılır, gerçek veriye dokunmaz | 5 dakika |
| [B. Ekranları dene](#b-ekranları-dene) | Her özelliği elle denersin | 30 dakika |
| [C. Yapay zekâ gerektiren adımlar](#c-yapay-zekâ-gerektiren-adımlar) | Gerçek analiz ve asistan | 15 dakika |
| [D. Otomatik testler](#d-otomatik-testler) | Kodun kendi kontrolleri | 1-2 dakika |
| [E. Makaledeki sayılar](#e-makaledeki-sayılar) | Ölçümleri yeniden üretir | değişir |

## A. Deneme modunu başlat

Deneme modu ayrı bir veritabanı kullanır (`crisispilot_demo`). Her başlatışta bu veritabanı silinip örneklerle yeniden dolar. Gerçek veritabanı açılmaz. Örnek olayların başlığı `DEMO:` ile başlar; analizlerini yapay zekâ değil biz yazdık.

1. Docker Desktop'ı aç ve veritabanını başlat:

   ```powershell
   docker start crisispilot-mongo
   ```

2. Normal backend açıksa kapat (Ctrl+C), çünkü ikisi aynı kapıyı (8000) kullanır. Sonra `backend` klasöründe:

   ```powershell
   .\.venv\Scripts\python.exe -m scripts.demo
   ```

   Görmen gereken: `DEMO with invented events, database crisispilot_demo. Real data is not touched.` Elasticsearch kapalıysa bunu da yazar; B bölümü için gerekmez.

   `The demo did not start` yazarsa normal backend hâlâ açıktır ve tarayıcı gerçek veriyi gösterir. Onu kapatıp komutu yeniden çalıştır.

3. İkinci bir terminalde, `frontend` klasöründe:

   ```powershell
   npm run dev
   ```

4. `http://localhost:3000` adresini aç. Kullanıcı adı `demo`, şifre `crisispilot-demo`. Bu hesap yalnızca deneme veritabanında vardır; gerçek hesaplar burada, bu hesap da gerçek sistemde çalışmaz. Denemen bitince iki terminalde de Ctrl+C'ye bas. Normal kullanıma dönmek için backend'i README'deki gibi başlat.

## B. Ekranları dene

### B0. Giriş

- [ ] Yanlış bir şifreyle girmeyi dene. **Beklenen:** "The username or the password is wrong." yazar; hangisinin yanlış olduğunu söylemez. Art arda beş yanlış denemeden sonra bir dakika beklemen istenir.
- [ ] Doğru şifreyle gir. **Beklenen:** sağ üstte `Demo user` ve **Sign out** görünür. Sayfayı yenilersen girişin kalır.
- [ ] **Sign out** düğmesine bas, sonra `http://localhost:3000/decisions` adresini aç. **Beklenen:** kayıtlar yerine giriş ekranı gelir.

### B1. Ana sayfa

- [ ] Ana sayfayı aç. **Beklenen:** 4 analiz edilmiş olay, 2 kritik olay, ortalama risk 74, karar bekleyen 4 olay. Listede başlıkların hepsi `DEMO:` ile başlar.

### B2. Analiz ve kaynak denetimi

Yapay zekânın uydurduğu kaynağın yakalandığını gösterir.

- [ ] Live Events sayfasında **Analyzed** sekmesine geç, `DEMO: Missile attack on a container ship` olayını seç. **Beklenen:** üç hareket tarzı ve "2 of 4 statements cite a source, 1 are assumptions, 1 cite a source the system did not give."
- [ ] Hareket tarzlarındaki cümlelere bak. **Beklenen:** 1. seçenekte `EVT-001` kaynağı, 2. seçenekte "Assumption: no source", 3. seçenekte "Do not rely on this: the AI named a source that it was not given (EVT-999)". `EVT-999` diye bir kayıt yoktur; yapay zekânın kaynak uydurması durumunu göstermek için örneğe bilerek konmuştur.

### B3. İnsan kararı ve kayıt

- [ ] Aynı olayda **Decide** düğmesine bas. **Beklenen:** seçenek ve gerekçe girilmeden **Record decision** düğmesi çalışmaz. Ad sorulmaz, altta "Recorded as Demo user" yazar.
- [ ] 1. seçeneği gerekçeyle kaydet, ardından 2. seçeneği kaydet. Decision Log sayfasını aç. **Beklenen:** iki kayıt da durur; üstteki "Not followed", alttaki "Followed" yazar. Kayıtları değiştirecek ya da silecek bir düğme yoktur.

### B4. Rota planlama

- [ ] Aynı olaydan **Find alternative routes** düğmesine bas. **Beklenen:** Bab el-Mandeb işaretli gelir ve yanında geçitlerin günlük gemi sayıları görünür.
- [ ] Singapore (SGSIN) → Rotterdam (NLRTM) yazıp **Calculate routes** düğmesine bas. **Beklenen:** alışılmış rota kapalı (8.386 nm, 25 gün) ve altında kırmızı "Warning: passes about 23 km from the event" yazısı. En kısa alternatif Ümit Burnu'ndan geçer: 11.874 nm, 35,3 gün (+10,4 gün); bu kırmızı yazı onda yoktur, çünkü olaydan uzaktan geçer.
- [ ] Bab el-Mandeb işaretini kaldırıp yeniden hesapla. **Beklenen:** alışılmış rota açık olur, ama altındaki kırmızı "Warning: passes about 23 km from the event" yazısı kalır. Geçidi açık saymak tehlikeyi ortadan kaldırmaz.
- [ ] `DEMO: Attack on a tanker` olayından Singapore → Ain Sokhna (EGSOK) planla. **Beklenen:** Suez Canal işaretli olduğu hâlde rota açıktır, çünkü bu liman kanaldan önce gelir. Yine de olayın yakınından geçtiği yazar.
- [ ] Shanghai (CNSHA) → New York (USNYC) planla, hiçbir geçit işaretli olmasın. **Beklenen:** rota Panama Kanalı'ndan geçer (10.674 nm, 31,8 gün). Sonra **The ship is too large for the Panama Canal** kutusunu işaretleyip yeniden hesapla. **Beklenen:** alışılmış rota Süveyş'ten geçer (12.386 nm, 36,9 gün) ve hiçbir seçenekte Panama Kanalı yoktur. Kutu her açılışta boş gelir.

### B5. Gönderi takibi, alarm ve etki hesabı

- [ ] B4'ün üçüncü adımındaki gibi Bab el-Mandeb işaretsizken Singapore → Rotterdam hesapla ve alışılmış rotayı seç. Alttaki formda bir ad yaz, kalkışı olduğu gibi bırak, **Needed by** için 28 gün sonrasını, **Stock lasts until** için 26 gün sonrasını seç (yıl değişiyorsa yılına dikkat et; kalkıştan önceki bir **Needed by** günü kabul edilmez). **Track shipment** düğmesine bas, sonra Shipments sayfasını aç. **Beklenen:** iki alarm (Bab el-Mandeb ve Gulf of Suez). `DEMO: Old attack` rotanın üstünde olsa da alarm vermez, çünkü 30 günden eskidir.
- [ ] "Effect on the destination" bölümüne bak. **Beklenen:** şu anki rotada zamanında varır. "If closed" altında yaklaşık 10 gün gecikir, geç kalır ve stok birkaç gün biter.
- [ ] Bir alarmda **Reviewed, keep the route** ile gerekçe gir. **Beklenen:** alarm sayısı 1'e iner, gerekçen altında görünür.
- [ ] **Change the route** düğmesine basıp seçenekleri hesapla. Panel açıkken yukarıdan **Needed by** tarihini 60 gün sonrasına al. **Beklenen:** seçeneğin "too late" yazısı kendiliğinden "In time" olur.
- [ ] Ümit Burnu rotasını seç, **Reason** kutusuna bir gerekçe yaz ve **Change to the selected route** düğmesine bas. Gerekçe yazılmadan düğme açılmaz. **Beklenen:** rota haritada değişir, alarm kalmaz, değişiklik "Route changes" altında gerekçesiyle durur.
- [ ] **Stop tracking** düğmesine bas ve sorulunca onayla. **Beklenen:** gönderi listeden kalkar.

### B6. Olay raporu taslağı

- [ ] Live Events, **Analyzed** sekmesinde `DEMO: Missile attack on a container ship` olayını seç ve **Draft incident report** düğmesine bas. **Beklenen:** NATO Shipping Centre formunun 19 alanı. Yalnızca olay açıklaması dolu gelir ve kaynağı yazar; risk puanı gibi yapay zekâ değerlendirmeleri yer almaz.
- [ ] Enlem alanının altına bak. **Beklenen:** olayın yaklaşık konumu yalnızca ipucu olarak yazar, alan boştur, çünkü form geminin konumunu ister.
- [ ] Bir iki alanı uydurma bilgiyle doldur. Tarih ve saatte yalnızca rakamları yaz. **Beklenen:** ayraçlar kendiliğinden gelir (`2026-12-30`, `14:30`). Sonra **Save as PDF** düğmesine bas ve açılan pencerede yazıcı olarak PDF'i seç. **Beklenen:** doldurmadığın zorunlu alanlarda `[TO BE COMPLETED]` yazar. **Copy as text** aynı raporu düz metin olarak kopyalar.

Bu adımda resmî forma gitmeyin: uydurma bir olay gerçek bir kuruma gönderilmemeli. Sistem kendisi hiçbir şey göndermez.

### B7. Etki analizi

- [ ] Live Events'te `DEMO: Missile attack on a container ship` olayından **Assess the impact** düğmesine bas. **Beklenen:** Bab el-Mandeb işaretli gelir. Birkaç saniye sonra: 1225 liman çiftinin 319'u (%26) alışılmış rotasını kaybeder, rotasız kalan yoktur, tipik uzama 10,3 gündür. Ümit Burnu 33'ten 260'a çıkar.
- [ ] Bab el-Mandeb işaretini kaldırıp Strait of Hormuz'u işaretle. **Beklenen:** 96 çift etkilenir ve 96'sı da rotasız kalır. En çok etkilenen limanlar Birleşik Arap Emirlikleri'ndedir.
- [ ] Yalnızca Bosporus'u işaretle. **Beklenen:** %0 çıkar, ama üstte 50 limandan hiçbirinin buradan geçmediği ve Karadeniz limanlarının yine de kapanabileceği yazar.
- [ ] B5'te takip ettiğin bir gönderi hâlâ listedeyse ve yolu kapalı geçitten geçiyorsa **Beklenen:** "Your shipments" altında adı görünür.
- [ ] Yalnızca Strait of Hormuz işaretliyken soldaki **Save this scenario** bölümüne senaryo için bir ad yazıp **Save**'e bas. Sonra Suez Canal ile bir tane daha kaydet. **Beklenen:** ikisi de "Saved scenarios" tablosunda alt alta görünür, yüzdeleri ve ek süreleri karşılaştırılabilir.
- [ ] Tablodan bir senaryoyu aç. **Beklenen:** kaydedildiği andaki sonuçlar, kim ve ne zaman kaydettiği görünür. **Calculate again with today's shipments** aynı geçitleri kapalı olarak Impact Analysis sayfasında açar.

### B8. Bağlantı kesilirse

- [ ] İnterneti kapatıp backend'i yeniden başlat ve Route Planner'da rota hesapla. **Beklenen:** rota yine hesaplanır. Gemi trafiği daha önce bir kez yüklendiyse son veri görünür (bir günden eskiyse alındığı tarih de yazar), hiç yüklenmediyse yerine bir uyarı çıkar. Harita boş kalabilir.

## C. Yapay zekâ gerektiren adımlar

Bunlar için `backend/.env` içindeki anahtarlar ve asistan dışındaki adımlarda Elasticsearch gerekir. EVREN hafta içi 09.00-18.00 arasında iki kat kredi harcar. Deneme modunda da çalışırlar ve gerçek veritabanına yazmazlar.

```powershell
docker start crisispilot-es
```

Elasticsearch'ü sonradan açtıysan `scripts.demo` komutunu yeniden başlat. Geçmiş olaylar bu bilgisayarda hiç yüklenmediyse önce bir kez yükle:

```powershell
.\.venv\Scripts\python.exe -m scripts.load_historical_events
```

- [ ] Live Events sayfasında yukarıdaki arama kutusuna `mis` yaz. **Beklenen:** yalnızca `DEMO: Missile attack on a container ship` olayı kalır; kelimeyi bitirmek gerekmez. Sonra Dashboard'a geçip geri dön. **Beklenen:** arama kutusu yalnızca Live Events'te görünür ve geri dönünce boştur. (Bu adım yapay zekâ kullanmaz, yalnızca Elasticsearch gerektirir.)
- [ ] Live Events, **Incoming News**: `DEMO: Storm closes a port` haberinde **Analyze** düğmesine bas. **Beklenen:** iki dakika kadar sonra üç hareket tarzı, tam bir öneri ve kaynak etiketleri.
- [ ] Assistant: "Mersin'den Singapur'a Süveyş kapalıyken nasıl gideriz?" yaz. **Beklenen:** anlaşılan limanlar ve kapalı geçit yazılır, rotalar hesaplanır.
- [ ] Assistant: "Gemilerimde alarm var mı?" yaz. **Beklenen:** Shipments sayfasındaki alarmlarla aynı bilgi.
- [ ] Assistant: "Karadeniz kapalıysa ne olur?" yaz. **Beklenen:** Karadeniz kapanmasının hesaba katılamadığı söylenir ve hangi limandan hangi limana gidileceği sorulur; rakam uydurulmaz.

## D. Otomatik testler

Geliştirirken her değişiklikten sonra bunları çalıştırdık. Veritabanı, internet ve anahtar gerektirmezler.

`backend` klasöründe:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -t .
```

**Beklenen:** en sonda `OK`. Komutu kısaltma: `-s tests` olmazsa klasördeki `test_mongodb.py` de çalışır ve veritabanına bir deneme kaydı yazar.

`frontend` klasöründe:

```powershell
npx tsc --noEmit
```

```powershell
npm run lint
```

```powershell
npm run build
```

| Dosya (`backend/tests`) | Neyi sınar |
| --- | --- |
| `test_analysis.py` | Analizin biçimi, kaynak denetimi, modelin hatalı cevabı |
| `test_historical_events.py` | Geçmiş olay veri seti ve arama |
| `test_signals.py` | Haberlerin toplanması ve elenmesi |
| `test_decisions.py` | Karar kaydı, gerekçe zorunluluğu |
| `test_routes.py` | Mesafe, kapalı geçitler, geçit ağzındaki limanlar, olaya yakınlık |
| `test_traffic.py` | PortWatch verisi, kesinti ve eksik gün |
| `test_shipments.py` | Konum tahmini, alarm, rota değişikliği, gecikme ve stok hesabı |
| `test_assistant.py` | Mesajın anlaşılması, bilinmeyen liman ve geçit |
| `test_evaluation.py`, `test_rating.py` | Değerlendirme ve puanlama hesabı |
| `test_impact.py`, `test_scenarios.py` | Etki hesabı ve kaydedilen senaryolar |
| `test_auth.py` | Giriş yapmadan hiçbir veriye ulaşılamaması, şifre ve oturum |
| `test_case_study.py` | Kriz karşılaştırmasının sayımı |
| `test_incident_reports.py` | Rapor taslağında tahmin ve yapay zekâ değerlendirmesi olmaması |
| `test_demo.py` | Deneme modunun gerçek veritabanına dokunmaması |

Ayrıca her özelliği tarayıcıda örnek olaylarla denedik (B bölümü) ve birleştirmeden önce kod incelemesinden geçirdik.

## E. Makaledeki sayılar

Hepsi `backend` klasöründe çalışır.

| Ne ölçüldü | Komut | Beklenen | Gerekenler |
| --- | --- | --- | --- |
| Rota mesafeleri, yayımlanmış mesafelere göre | `.\.venv\Scripts\python.exe -m scripts.validate_routes` | Ortalama fark %1,9, en büyük fark %6,0 | yok |
| Kızıldeniz ve Hürmüz karşılaştırması | `.\.venv\Scripts\python.exe -m scripts.case_study` | 319 hat etkilenir; 227'sinde ilk öneri Ümit Burnu, 97'sinde Panama | internet, 1-2 dakika |
| Geçmiş olaylarla değerlendirme | `.\.venv\Scripts\python.exe -m scripts.run_evaluation --repeats 3 --checked-only` | 180 analiz; sayılar her çalıştırmada biraz değişebilir | anahtar, Elasticsearch, birkaç saat |
| İki kişinin puanlaması | `.\.venv\Scripts\python.exe -m scripts.rate_plans score eval_results\<klasör>` | Ortalama puanlar ve Cohen's kappa | doldurulmuş iki puan dosyası |

PortWatch eski günleri sonradan düzeltebilir; kriz karşılaştırmasındaki trafik yüzdeleri bu yüzden biraz oynayabilir.

**Puanlama bitene kadar** `key.csv`, `outputs.jsonl` ve `runs.csv` dosyalarını açmayın. Hangi cevabın hangi yöntemden geldiğini gösterirler ve puanlamayı etkilerler.

## Deneme kaydı

| Tarih | Kim | Bölüm | Sonuç | Not |
| --- | --- | --- | --- | --- |
| | | | | |
