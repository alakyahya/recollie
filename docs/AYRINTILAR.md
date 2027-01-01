# Recollie: ayrıntılar

Kurulum ve kısa tanıtım [README.tr.md](../README.tr.md) dosyasında.

## Başlatma ve durdurma

Servis arka planda çalışır, bir penceresi yoktur. Onu başlatan pencere ya da program kapanınca da çalışmaya devam eder.

- **Çalışıyor mu?** Başlat menüsündeki **Recollie** ya da `Recollie.url` arayüzü açıyorsa çalışıyordur.
- **Durdurma:** `stop.bat`. Sen `start.bat` dosyasını çalıştırana ya da Windows oturumunu yeniden açana kadar kapalı kalır.
- **Beklenmedik biçimde kapanırsa** birkaç saniye içinde kendiliğinden geri gelir; saati, çıkış kodu ve son hatası `data/service.log` dosyasına yazılır. Art arda kapanırsa aralar uzar; altıncıdan sonra yeniden denenmez ve bir ileti çıkar.
- **Ajanlar** servisi aynı yolla yeniden başlatır:

```powershell
& '.\.venv\Scripts\python.exe' 'scripts\launch.py' --stop
& '.\.venv\Scripts\python.exe' 'scripts\launch.py' --no-browser
```

## GabiOS'tan geçiş

Recollie'nin 3.0.0'dan önceki adı GabiOS'tu. Verilerin yerinde kalır; eski `GABIOS_` ortam değişkenleri de çalışır. `git pull` yapıp `install.bat` dosyasını çalıştırman yeter: ajan ayarlarındaki eski girişler yenileriyle değişir.

Markdown kasası (Obsidian klasörü) 3. sürümle kalktı: Recollie o klasörü artık ne yazar ne okur, içine de dokunmaz. Kayıtların hepsi veritabanındadır; Markdown hâllerini **Ayarlar › Kayıtların** bölümünden alabilirsin. Çalışma klasörü de şart değildir; eskiden seçtiğin klasör, dosyaları aranabilsin diye listede kalır ve ayarlardan çıkarılabilir.

## v1.1.0'dan geçiş

Verilerin yerinde kalır; yeni sürüm ilk açılışta hepsini kendi düzenine taşır. Taşınan veritabanını eski sürüm açamaz, bu yüzden önce bir kopya al.

1. Recollie'yi durdur ve `data` klasörünün bir kopyasını al. v2.0.0 ve öncesi kendi penceresi kapatılınca durur, sonraki sürümler `stop.bat` ile.
2. `git pull` yap, ardından `.\install.bat` dosyasını yeniden çalıştır. Eski cevapların hazır gelir.
3. `start.bat` ile aç. Konuşma araması ve dosya dizini ilk dakikalarda arka planda yeniden kurulur.

v2.0.0'dan güncellerken de adımlar aynıdır; aşağıdakilerden yalnız sonuncusu yenidir.

Ne değişir:

- **Projeler** klasörlerden değil, konuşmalarından çıkar. Bu iş için biri seçiliyse ve Kâhya açıksa eski konuşmaların ilk taramadan sonra kendiliğinden okunur (yaklaşık altmış konuşmaya bir çağrı); istemiyorsan önce Kâhya'yı kapat. Kimse seçili değilse eski kartların klasörleri geçerli kalır.
- **Proje kartları:** Ad verdiğin ya da arşivlediğin kartlar olduğu gibi, üzerinde çalıştıkların proje olarak kalır. Hiçbir konuşmanın sözünü etmediği öteki klasör kartları arşive gider; oradan geri alabilirsin. `data/project-aliases.json` ve `data/project-groups.json` artık okunmaz, bir projenin öteki adları kendi kartında durur.
- **Dosya dizini** `data/files.sqlite` olur. Eski `file-catalog.sqlite` ve `unified-search.sqlite` ilk tam taramadan sonra kendiliğinden silinir.
- **Çizimler** olduğu gibi kalır. Hareketli hâllerini istersen Ayarlar'dan topluca yeniden çizdirebilirsin.
- **Servis** artık penceresizdir ve `stop.bat` ile durur. Oturum açılınca başlatan eski kısayol çalışmaya devam eder; `install.bat` onu penceresiz olanla değiştirir.

## Ayar dosyaları

Hepsi `data/` altındadır ve repoya girmez.

| Dosya | Ne işe yarar |
|---|---|
| `data/settings.json` | Dil, saat dilimi, okunan ajanlar, çalışma klasörleri, hangi işi kimin yaptığı. Ayarlar ekranı bunu yazar. Anlamla aramanın ayarı (`"meaning"`) de buradadır, elle yazılır. |
| `data/automatic-backups/` | Her gün kendiliğinden alınan yedekler. Başka klasör Ayarlar'dan seçilir. |
| `data/profile.json` | `{"display_name": "..."}`: arayüzün sana hitabı. |
| `data/paths.json` | `{"home", "port"}`: ana klasör ve port. `RECOLLIE_HOME` ve `RECOLLIE_PORT` ortam değişkenleri de olur. |
| `data/lang/<kod>.json` | Bu bilgisayarda hazırlanmış bir dil. Güncellemede silinmez. |
| `data/anthropic-api-key.txt` | İsteğe bağlı API anahtarı. Ayarlar ekranından girilir. |
| `data/api-token.txt` | Yerel yazma uçlarının anahtarı. İlk açılışta kendiliğinden oluşur. |

## Arayüz

Solda üç alan, altında projelerin, en altta ayarlar durur. Geri kalan her şey bunların içindedir.

| Alan | Ne var |
|---|---|
| **Şimdi** (`/`) | Kaldığın iş ve sıradaki adım, onu bir ajanla sürdürme düğmesi, cevabını bekleyen soru (önce birbirini tutmayan kararlar, sonra belirsiz kayıtlar), son öğrenilenler, öteki projelerin. |
| **Hafıza** (`/hafiza`) | Ajanlarının bildikleri. Tek bir ajanın gözünden bakabilir, bir kaydı düzeltebilir ya da unutturabilir, hepsine yeni bir şey öğretebilirsin. Cevap bekleyen sorular, bütün kayıtlar, kendiliğinden gelenler (`/hafiza/hatirlatma`) de buradadır. |
| **Tüm işler** (`/projeler/isler`) | Bütün projelerin iş panosu: yapılacak, sürüyor, engelli, bitti. Kâhya konuşmaları okuyup panoyu kendisi doldurur ve ilerletir; her iş, söylendiği konuşmaya götürür. Elle de ekleyip taşıyabilirsin. |
| **Atlas** (`/atlas`) | Kayıtların ağı. Hangi kaydın hangisiyle neden bağlı olduğu, birkaç projede birden geçen kurallar, günü gününe büyümesi; istersen tablo olarak. |
| **Geçmiş** (`/takvim`) | Ay, her günün çizimiyle; seçilen günün konuşmaları ve notu. Haftanın özeti (`/hafta`), buradan açılır. |
| **Bütün konuşmalar**, **Dosyalar ve arşiv** | Her ajanın konuşmaları tek listede; konuşmalarda geçen dosyalar ve arşive kaldırdıkların. İkisinin de sol menüde kendi yeri vardır. |
| **Projeler** (`/projeler`) | Konuşmalarından bulunan projeler, liste ya da kapaklı kartlar olarak. Proje sayfasında ajanın bilerek başladığı şeyler, işler, geçerli kararlar ve konuşmalar durur. |
| **Ayarlar** (`/ayarlar`) | Ajanlar, arka plan işleri, gizlilik, yedek, görünüm. Ajanların durumu, Kâhya, hafıza sağlığı ve depolama **Perde arkası** sayfasındadır. |

`Ctrl K` her yerden aramayı açar.

**Proje kapakları** aynı düzendedir: resim sağ üstte, yazı sol altta. Karttaki kalemle ya da projenin menüsündeki "Kapağı düzenle" ile yazıyı değiştirebilir, çizim için seçtiğin ajana o projeye özel bir kapak çizdirebilir ya da kendi görselini yükleyebilirsin. Görsel 960 × 600 WebP'ye küçültülüp `data/project-covers` klasörüne konur, senin dosyana dokunulmaz. GIF hareketli kalır (640 × 400, en çok 20 saniye). Çizilen ya da yüklenen kapak sol menüde projenin adının arkasında da görünür. Bilgisayarında animasyonlar kapalıysa GIF durur.

Kapağına hiç dokunmadığın bir projenin kapağını kâhya seçer: önce projenin kendi klasörlerinde bir kapak, tanıtım görseli ya da logo arar (`backend/own_picture.py`; yalnız dosya adlarına ve boyutlara bakılır, hiçbir şey bilgisayardan çıkmaz), bulamazsa bir kapak çizdirir. Bir kez seçtiğin kapağa bir daha dokunmaz.

Renkler sabittir, günün çiziminden etkilenmez. Açık ve koyu tema ile köpeğin iki hâli ayarlardan seçilir; köpek seçimi tarayıcı simgesini de değiştirir. Her ajanın her yerde aynı kalan tek bir rengi vardır. Yazı tipleri: Schibsted Grotesk (arayüz), Newsreader (okuma), IBM Plex Mono (veri).

## Hafıza nasıl dolar

1. **Toplayıcı** seçtiğin ajanların geçmişini, her ajanın onu sakladığı yerden okur (`.claude`, `.codex`, `.gemini`, `.ollama`, `Documents/antigravity`, `Documents/Codex`, `AppData/Local/hermes`, `AppData/Local/Ollama`); varsa seçtiğin çalışma klasörlerine de bakar. Her ajan oturumu **tek satırda** tutulur. Oturum büyüdükçe satır güncellenir, eski sürümün kimliği `conversation_aliases` tablosunda yeni sürüme yönlenir. Bu sayede eski kaynak bağlantıları kırılmaz.
2. **Projeler** klasörlerden değil, konuşmalardan bulunur:
   - Bu iş için seçtiğin yapay zekâ senin yaptığın konuşmaları sırayla okur (`backend/project_reader.py`): hangisi hangi projeye ait, hangi proje yeni, hangisinin adı değişmiş. Klasör onun için yalnız bir ipucudur. Yeri belli olmayan yeni bir konuşma birkaç dakika içinde okunur.
   - Ajanların ve betiklerin açtığı konuşmalar kimseye sorulmadan, anında yerleşir (`backend/links.py`): onları başlatan konuşmaya, aynı klasörde yapılan konuşmalara, andıkları klasörlere ve aynı emrin daha önce gittiği yere bakılır. Hiçbiri yetmezse proje boş kalır.
   - Senin kararın (bir konuşmanın yeri, bir projenin adı, neyin proje olmadığı) her zaman geçerlidir ve okuyana da söylenir. Kendiliğinden yapılan her ad değişikliği, birleştirme ve çıkarma Kâhya günlüğünde durur ve geri alınır.
   - Bu iş için kimse seçilmediyse konuşmanın yapıldığı klasör projeye adını verir; biri seçilince hepsi okunup yeniden yerleşir.
3. **Aday çıkarımı:** Kullanıcı mesajlarındaki kalıcı görünen ifadeler (her zaman, asla, bundan sonra…) aday kayıt olur. Başka bir oturumun, bir ajanın, zamanlanmış bir görevin ya da bir betiğin yazdığı ileti senin sözün sayılmaz (`codex exec` ile verilen her emir de böyledir): ondan ne kayıt çıkar ne de senin kararın. Kayıt, çıktığı konuşmanın projesine gider ve onunla birlikte taşınır; senin ya da bir ajanın seçtiği proje değişmez. Codex'in kendi hafıza dosyasına yazdığı tercihler de kayıt olur, ama yalnız projesi belliyse: her projede geçerli olanı sen söylersin.
4. **Otomatik ayıklama** (`backend/triage.py`) her adayı gerekçesiyle değerlendirir:
   - Tek seferlik talimatları, soruları, yapıştırılmış görev tariflerini ve ajan günlüklerini arşivler.
   - Benzer ifadeleri tek kayıtta birleştirir.
   - Senin yazdığın kısa ve kalıcı kuralları onaylar.
   - Kalanları gelen kutusuna bırakır. Her karar geri alınabilir; geri aldığın kayıt bir daha otomatik değerlendirilmez.
5. **Kâhya** (`backend/steward.py`) arka planda çalışır. Sıklığı Ayarlar'da seçilir: saatte bir, 3, 6 ya da 12 saatte bir, günde bir, 3 günde bir, haftada bir ya da yalnız elle; hiç seçilmediyse üç saatte bir. Proje okuma da aynı sıklığa uyar:
   - Gelen kutusunda kalan belirsiz kayıtlara, bu iş için seçtiğin yapay zekâyla karar verir.
   - Aynı kararı tekrarlayan kayıtları birleştirir; bir projeye ancak kayıtları değiştiyse yeniden bakar.
   - Boş proje kartlarını son konuşmalardan doldurur, kendi yazdıklarını en fazla günde bir günceller.
   - Birbirini tutmayan kararları arar (`backend/contradict.py`). Yalnız yeni ya da değişen kayıtlara, en yakın komşularıyla birlikte bakar. İkisi birden geçerli olamıyorsa ve yenisi kesinse eskisi onun yerine geçmişe kalır; emin değilse Şimdi ekranında tek soru olur. Her projede geçerli bir kural hiçbir zaman kendiliğinden kaldırılmaz. “İkisi de” dediğin çift bir daha sorulmaz.
   - İş panosunu tutar (`backend/board.py`): her projenin yeni konuşmalarını okur, yeni işi ekler, süreni, bekleyeni ve biteni yerine taşır. İlk seferde son 21 güne bakar. Senin taşıdığın, geri aldığın ya da arşivlediğin iş önce gelir.
   - Atlasın bağlarını eler (`backend/atlas.py`): birbirine yakın kayıtları çift çift okur ve yalnız gerçekten ilgili olanları bırakır: aynı kural, ilgili kayıt ya da başka bir projeyi anlatan kayıt. Her bağın gerekçesi yazılıdır; senin kopardığın bağ geri gelmez.
   - Kapağı olmayan projelere kapak bulur ya da çizdirir (`backend/project_covers.py`).
   - Biten haftanın birkaç cümlesini bir kez yazar (`backend/week.py`). Sayfadaki sayılar, kararlar ve işler yapay zekâ olmadan da görünür.
   - Senin yazdığın metne dokunmaz. Her işlem Ayarlar › Perde arkası › Kâhya'da gerekçesiyle durur ve tek tıkla geri alınır.

Onaylı (`Geçerli`) kayıtlar ajan bağlamına girer; incelemedekiler girmez. Eski bir ekranın yazması 409 ile reddedilir.

## Günün çizimi

Her gün için bir çizim yapılır:

- **Plan:** Çizim için seçtiğin yapay zekâ, o günün gerçek izlerinden (çalışmalar, kararlar, biten işler, günlük notu ve ruh hâli) bir sahne planlar.
- **Çizim:** Aynı yapay zekâ bu planı hareketli bir SVG olarak çizer. Döngü sahneye uyuyorsa kurulur, zorlanmaz.
- **Film:** Çizim bir kez gizli bir tarayıcıda (Chrome, Edge ya da Brave) kısa bir filme alınır; arayüz filmi oynatır, çünkü bir film hareketli bir SVG'den daha az yorar. Kapakta film döner, takvimde açılışta bir tur ve üzerine gelince oynar. Pencere yarım dakika odak dışında kalınca ya da beş dakika dokunulmayınca durur. Hareket, çizimin yanındaki düğmeyle ya da Windows'un "animasyon efektleri" ayarıyla kapanır. Tarayıcı bulunamazsa SVG'nin kendisi oynar.
- **Yeniden çizim:** Eski modelin çizimleri Ayarlar'daki düğmeyle topluca, API'nin toplu işlem indirimiyle yarı fiyata yenilenir. Öncekiler `data/day-art-before-*.json.gz` dosyasında saklanır.
- **Güvenlik:** Çizim betik, dış bağlantı ve olay özniteliklerinden temizlenir ve resim olarak sunulur.
- **Zamanlama:** Geçmiş günler arka planda sırayla çizilir. Her gün, bittiği an (gece 00:00) otomatik çizilir ve sıranın en önüne geçer; Bugün ekranındaki düğmeyle istediğin an çizdirebilirsin.

## Arka plan işlerini kim yapar

Projeleri bulma, Kâhya ve günün çizimi için ayrı ayrı seçim yapılır (`backend/ai.py`): Claude, Codex, Antigravity, Ollama ya da hiç kimse. İstersen modeli de seçersin.

- **Codex ve Antigravity**, bilgisayarındaki programla ve oradaki oturumunla çağrılır. Çağrı boş bir klasörde, dosyalarına ve ayarlarına erişmeden yapılır.
- **Ollama**, yerel servisiyle çağrılır. Metin modelin bağlamına sığmıyorsa sessizce kesilmez, hata verir.
- **Claude** önce API anahtarıyla (varsa), yoksa Claude Code oturumuyla çağrılır. Anahtar isteğe bağlıdır: `ANTHROPIC_API_KEY` ortam değişkeni ya da Ayarlar. Kredi biterse, sınıra ulaşılırsa ya da anahtar reddedilirse bir saat dinlenir.

Seçilene ulaşılamazsa iş bekler; yerine başkası geçmez. Çağrılar sırayla yapılır. Recollie'nin kendi soruları konuşma olarak kaydedilmez.

## Depolama

| Dosya | İçerik |
|---|---|
| `data/gabios.sqlite` | Kayıtlar, oturum başına güncel konuşma (sıkıştırılmış), eski kimlik eşlemeleri, konuşmaların kelime dizini, olaylar, çizimler, Kâhya günlüğü |
| `data/automatic-backups` | Günlük yedekler: `recollie-YYYY-AA-GG.sqlite` ve resimler |
| `data/files.sqlite` | İzin verilen köklerdeki dosyalar ve hangi dosyanın hangi bölümünde hangi kelimelerin geçtiği. Metnin kopyası tutulmaz, sonuç gösterilirken dosyanın kendisinden okunur. Teknik klasörler (node_modules, .venv, .git…) hiç kaydedilmez; üretilmiş ya da 2 MB üstü metinler yalnızca adıyla durur. Türetilmiştir, silinirse yeniden kurulur. |
| `data/calendar.sqlite` | Tarihli mesajlar (türetilmiş, oturum başına güncellenir) |
| `data/service.log` | Servisin günlüğü: ne zaman başladığı, ne zaman ve neden durduğu |
| `data/conversation-copies` | Her konuşmanın veritabanı dışındaki kopyası, sıkıştırılmış JSON olarak |

Klasörler sürekli taranmaz; neyin değiştiğini Windows'un kendi değişiklik günlüğü (NTFS) söyler. Yazılan bir konuşma birkaç saniye içinde, değişen bir dosya beş dakika içinde dizine girer. Bütün klasörler yalnız günde bir kez baştan sona gezilir.

Bakım her saat kendiliğinden çalışır. Değişen konuşmaların kopyasını yeniler, eksik kopyayı tamamlar, eski tarama olaylarını budar ve SQLite günlüklerini küçültür. Ayarlar › Perde arkası › Depolama her dosyanın boyutunu gösterir.

### Günlük yedek

Servis her gün veritabanının tam bir kopyasını alır (`backend/copies.py`, SQLite `vacuum into`), sağlam olduğunu denetler ve ancak ondan sonra en eskisini siler. Varsayılan olarak son 5 yedek durur; 3, 5, 7, 14 ya da 30 seçilebilir. Diskte yer yoksa yedek alınmaz ve Ayarlar bunu söyler. Klasördeki başka dosyalara dokunulmaz.

Kopyalar parolasızdır; başka bir klasör seçersen yalnız senin açabildiğin bir yer seç. Aynı diskteki yedek, disk bozulursa kurtarmaz. Geri dönünce şimdiki hafıza önce kenara konur, servis yeniden başlar.

Bir konuşmayı unutturunca eski yedeklerde kalır; unutturma penceresindeki kutu, içinde o konuşma olmayan yeni bir yedek alıp eskileri siler.

## Ajanların işleyişi

Ajanlar MCP (`scripts/memory_mcp.py`, 10 araç) ya da komut satırıyla bağlanır. Protokol: [docs/AGENT-PROTOCOL-v2.md](AGENT-PROTOCOL-v2.md).

```powershell
& '.\.venv\Scripts\python.exe' 'scripts\memory_cli.py' context --project 'proje' 'görev'
```

Proje verilmezse sorunun içinde geçen proje adı kullanılır (“Gece Treni vagon rengi” gibi); iki proje birden geçiyorsa ya da hiçbiri geçmiyorsa bütün projelere bakılır. Cevaptaki `project` hangisinin kullanıldığını söyler.

**Hafıza kendiliğinden gelir.** `scripts/connect.py`, Claude Code'a (`.claude/settings.json`) ve Codex'e (`.codex/hooks.json`) iki kanca yazar: oturum başında genel kurallar ve projenin nerede kaldığı (amaç, sıradaki adım, açık işler, son konuşmanın sonu, son kararlar), her mesajda da yalnız açıkça uyan kayıtlar eklenir (`scripts/recall_hook.py`, `Store.recall`, `backend/standing.py`). Projenin hangisi olduğu oturumdan ya da o klasörde daha önce yapılan konuşmalardan anlaşılır; anlaşılmazsa eşik yükselir ve en çok bir kayıt gelir. Servis kapalıysa ya da gecikirse kanca sessizce çekilir, mesajın gider. Codex yeni kancaları sen `/hooks` ile onaylayınca çalıştırır. Kapatmak: Ayarlar › Hafıza kendiliğinden gelsin.

Öteki ajanlar aynı şeyi kendi biçimlerinde alır. Bu kancalar ajanların belgelerine göre yazıldı ve testlerle denendi, gerçek programların içinde henüz denenmedi:

| Ajan | Yazılan yer |
|---|---|
| Cursor | `.cursor/hooks.json` |
| Copilot | `.copilot/hooks/recollie.json` |
| Antigravity | `.gemini/config/hooks.json` |
| Hermes | `config.yaml` içinde `hooks.pre_llm_call`; kendi kancaların varsa eklenmez |
| OpenCode 1 | `.config/opencode/plugins/recollie.js`; 2. sürüm için belgelenmiş bir yol yok |

**İşe yaradı mı?** Kendiliğinden verilen her kayıt yazılır (`backend/told.py`). On dakika sonra cevaba bakılır: yalnız o kaydın getirebileceği kelimeler ya da sayılar geçiyorsa iz bırakmış sayılır. Bu bir işarettir, kanıt değildir. “İlgisizdi” dediğin kayıt için eşik 0,2 yükselir; dört kez iz bırakmadan gelen de geri tutulur; bir ayda birden fazla ilgisiz olursa eşik herkes için biraz yükselir. Ajan sorarsa kayıt yine bulunur.

Kayıtlar yalnız kelimeyle değil, anlamıyla da bulunur: bunun için bu bilgisayardaki Ollama'da küçük bir model çalışır (`ollama pull embeddinggemma`, 621 MB, ekran kartını kullanmaz). Model ya da Ollama yoksa arama kelimelerle sürer. `data/settings.json` içinde `"meaning": true` Ollama kapalıysa onu da başlatır, `false` anlam aramasını kapatır.

Bağlam en fazla 1.800 tahmini token döndürür. "Genel" altındaki kural ve tercihlerin başlıkları her cevabın başında gelir (`general_rules`); bir kuralın tamamı yalnız soru onunla ilgiliyse eklenir. Geçmiş ifadeler güncel yetki değildir; güncel kullanıcı talimatı önceliklidir. Yazma uçları `data/api-token.txt` anahtarını ister. Arayüz anahtarı yalnızca aynı kökenden sunulan sayfaya gömülü olarak alır.

## Geliştirme

```powershell
pnpm install
pnpm build                     # dist/ baştan kurulur: hash'li dosyalar, kod bölme, yerel fontlar
pnpm start                     # servisi bu pencerede açar; deneme içindir, kapanırsa geri gelmez
& '.\.venv\Scripts\python.exe' -m unittest discover -s tests -t . -p "test_*.py"
```

Ön yüz React 19 ve esbuild ile yazılı; ek kütüphane olarak yalnızca lucide-react kullanılır. Kaynak yapısı:

- `src/lib`: API, önbellek ve SSE canlı güncellemeler, yönlendirici, biçimlendirme.
- `src/ui`: Bileşenler.
- `src/shell`: Kabuk, komut paleti, inceleme paneli, oluşturma formu.
- `src/screens/*`: Alanların ekranları.
- `src/film`: Çizimi filme çeviren ve gizli tarayıcıda açılan sayfa.
- `src/styles`: Token'lar, temel, bileşen, kabuk ve ekran stilleri.

Arayüz yoklama yapmaz; servis bir değişiklik olduğunda SSE ile bildirir.

## Lisans

MIT. Ayrıntı için [LICENSE](../LICENSE).
