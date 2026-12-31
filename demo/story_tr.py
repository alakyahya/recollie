"""Örneğin Türkçesi: story.py ile aynı biçimde, aynı sırada; kişilerin ve projelerin hepsi uydurmadır.

Bir konuşma: (kaç gün önce, saat, ajan, proje, başlık, [kişinin dediği, ajanın cevabı, ...])
"""
OWNER = 'Deniz'
HOME = 'C:\\Users\\robin\\Projeler\\'

PROJECTS = {
    'Güve Atlası': dict(purpose='Kapı lambasına gelen güvelerin adını bulmaya yardım eden bir site; fotoğrafları gönüllüler gönderiyor.', state='active',
                        next_step='Gönüllüler yanlış bir adı üye olmadan düzeltebilsin.', aliases=['güveler']),
    'Kâğıt Fenerler': dict(purpose='Gece vakti fenerleri nehirden aşağı götürdüğün sakin bir bulmaca oyunu. Godot ile yapılıyor.', state='active',
                           next_step='9-12. bölümleri oyunu hiç görmemiş biriyle dene.', aliases=['fenerler']),
    'Ekşi Maya Kulübü': dict(purpose='İki haftada bir cuma günü, 400 okura tek ekmek tarifi gönderen bir mektup.', state='active',
                             next_step='Çavdar mektubunun fotoğrafını seç ve cuma günü gönder.'),
    'Çatı Atölyesi': dict(purpose='Evin çatı katını bahara kadar küçük bir çalışma odasına çevirmek.', state='active',
                          next_step='Isıtıcının kablosu kuzey duvarından geçebilir mi, elektrikçiye sor.', blocker=''),
    'Sahil Yolu': dict(purpose='Sahildeki yolun ne zaman kuru olduğunu gösteren tek sayfalık bir site.', state='paused', next_step='Liman müdürlüğünün yeni verisini bekle.'),
}

TASKS = [
    ('Güve Atlası', 'Üye olmadan ad düzeltme', 'doing', 'high', 2, ''),
    ('Güve Atlası', 'Yavaş telefonlar için küçük fotoğraflar', 'todo', 'normal', None, ''),
    ('Güve Atlası', 'Aylara göre gözlem haritası', 'done', 'normal', None, ''),
    ('Kâğıt Fenerler', '9-12. bölümleri yeni bir oyuncuyla dene', 'todo', 'high', 1, ''),
    ('Kâğıt Fenerler', 'Önce duyulan, sonra hissedilen rüzgâr', 'doing', 'normal', None, ''),
    ('Kâğıt Fenerler', 'Süre sayacını kaldır', 'done', 'normal', None, ''),
    ('Ekşi Maya Kulübü', 'Çavdar mektubunun fotoğrafı', 'todo', 'high', 1, ''),
    ('Ekşi Maya Kulübü', 'Sert kabuk sorularını cevapla', 'done', 'normal', None, ''),
    ('Çatı Atölyesi', 'Yalıtımı sipariş et', 'blocked', 'normal', 5, 'Çatının yeniden ölçülmesi gerekiyor.'),
    ('Çatı Atölyesi', 'Eğimin altındaki rafı çiz', 'todo', 'low', None, ''),
]

PEOPLE = [('Mina', 'Oyunun fenerlerini ve nehrini çiziyor.'), ('Orhan Usta', 'Çatı katının elektrikçisi. En kolay sabahları ulaşılıyor.'),
          ('Nehir', 'Gönüllülerin Güve Atlası’na gönderdiği fotoğrafları ayıklıyor.')]

JOURNAL = [(0, 'Ağır başladı, öğleden sonra açıldı. Nehrin sesi sonunda oldu.', 'good'), (3, 'Çatıda yarım kalan çok iş var. Sırayla.', 'tired'),
           (9, 'Bir gecede kırk yeni gözlem. Ilık rüzgârdan olmalı.', 'good')]

TALKS = [
    (0, 9, 'Claude', 'Güve Atlası', 'Yanlış adı üye olmadan düzeltmek', [
        'Gönüllüler yanlış yazılmış bir güve adını düzeltebilsin. Bunun için üyelik istemeyelim, çoğu yalnız bir kez geliyor.',
        'O zaman düzeltme bir öneri olur: Nehir görür, kabul edince sayfa değişir. Eski adı fotoğrafın geçmişinde tutarım.',
        'Evet. Son sözü her zaman Nehir söyler. Bir de öneren kişi, önerisinin ulaştığını hemen görsün.',
        'Tamam: form fotoğrafın altında, öneri Nehir’i bekliyor, gönderen de “Teşekkürler, Nehir bakacak” yazısını görüyor. Üç test bunu denetliyor. Eksik kalan: tek adresten çok öneri gelirse bir sınır.',
        'Sınır olarak günde on tane yeter.',
        'Ekledim. Günün on birinci önerisine hata yerine nazik bir ileti çıkıyor.']),
    (0, 12, 'Codex', 'Kâğıt Fenerler', 'Önce duyulan rüzgâr', [
        '7. bölümde rüzgâr habersiz geliyor. Fenerleri oynatmadan yarım saniye önce sesini duymak istiyorum.',
        'Sesi esintinin başına aldım, itme gücünü 0,5 saniye geciktirdim. Sazlar da sesle aynı anda eğiliyor; duyamayan oyuncu görüyor.',
        'Sazlar çok iyi fikir. Bunu rüzgârlı her bölümde yap.',
        'Rüzgârlı beş bölümün hepsinde var artık. Kayıtlı deneme oyunları yine aynı hamle sayısıyla bitiyor.']),
    (0, 15, 'Claude', 'Ekşi Maya Kulübü', 'Çavdar mektubunu kısaltmak', [
        'Çavdar mektubu çok uzun. Hiçbir mektup telefonda bir ekranı geçmesin, insanlar bu yüzden okuyor.',
        'Şu an 610 kelime; bir ekran 180 kadar. Tarifi, herkesin çavdarda yaptığı o tek hatayı ve son cümleni bırakırım.',
        'Güzel. Son cümleme hiç dokunma.',
        'Şimdi 176 kelime. Son cümlen olduğu gibi duruyor. Fotoğraf hâlâ eksik.']),
    (1, 10, 'Codex', 'Güve Atlası', 'Fotoğraflar telefonda geç açılıyor', [
        'Güve listesi eski telefonumda dokuz saniyede açılıyor. Nedenini bul.',
        'Her fotoğraf tam boyutuyla, 4 MB olarak gidiyor ve 160 piksel genişlikte görünüyor. Küçük kopyalarla ilk sayfa 71 MB yerine 300 KB olur.',
        'Yap, ama fotoğrafların aslını sakla. Nehir benzer türleri onlarla ayırıyor.',
        'Fotoğraf gelince küçük kopyası çıkarılıyor, aslı kalıyor. Yavaş telefon denemesinde 9 yerine 1,1 saniye ölçtüm.']),
    (1, 16, 'Cursor', 'Çatı Atölyesi', 'Eğimin altındaki rafın planı', [
        'Çatı eğiminin altına bir raf için kesim listesi çıkar. 240 cm genişlik, önü 90, arkası 40 cm yükseklik.',
        'Dört tahta, 51 derece kesilmiş iki yan ve duvar için bir çıta. 250 x 125 cm iki levhaya sığıyor, 30 cm artıyor.',
        'Huş olsun. Vida da görünmesin lütfen.',
        '18 mm huş kontrplak, görünen tarafta kavela. Liste raf.md dosyasında.']),
    (2, 11, 'Claude', 'Kâğıt Fenerler', '9. bölüm ne öğretsin?', [
        '9. bölüm, 8. bölümün daha taşlı hâli gibi. Ne öğretmeli?',
        '8. bölüme kadar oyuncu fenerleri itiyor. 9, ilk kez birini tuttuğu bölüm olabilir. Bir taş eksik, bir girdap ve bekleyen son fener.',
        'Bekletmek, işte bu. Her bölüm tek bir yeni şey öğretir, asla iki değil.',
        'O zaman köprü 9’dan 11. bölüme geçiyor. Her bölümün fikrini tek satıra yazdım ki birine iki fikir saklanmasın.']),
    (3, 14, 'Claude', 'Çatı Atölyesi', 'Önce yalıtım mı, pencere mi?', [
        'Önce yalıtımı mı yapayım, pencereyi mi?',
        'Önce pencere. Yalıtımın nerede biteceğini kasası belirler, folyo da kasaya yapıştırılır.',
        'Tamam, önce pencere. Bütçe 42.000 lira, bunu yaz; artmayacak.',
        'Yazdım: toplam 42.000 lira, 13.500’ü pencerenin. Şimdiye kadarki tekliflerle 3.800 lira kalıyor.']),
    (4, 9, 'Codex', 'Güve Atlası', 'Aylara göre gözlem haritası', [
        'Her güvenin ay ay nerede görüldüğünü gösteren bir harita istiyorum.',
        'Tek harita, on iki ay için bir kaydırıcı. Yerler yaklaşık bir kilometreye yuvarlanıyor, kimsenin bahçesi bulunmuyor.',
        'Yuvarlamak önemli. Gözlemin tam yerini asla göstermeyiz, insanlar evlerinden fotoğraf gönderiyor.',
        'Tam yer artık sayfaya hiç gönderilmiyor, sunucuda yuvarlanıyor. Kaydırıcı klavyeyle de çalışıyor.']),
    (5, 17, 'Copilot', 'Sahil Yolu', 'Liman müdürlüğü verisini değiştirmiş', [
        'Saatler pazartesiden beri yanlış. Ne oldu?',
        'Liman müdürlüğü artık saatleri UTC olarak yayınlıyor, sayfa onları yerel saat sanıyor. Aradaki fark üç saat.',
        'Düzelt, sonra gelecek ay yeni biçimi yayınlayana kadar projeyi bırak.',
        'Düzelttim, gece yarısını geçen saatler için bir test ekledim. Projenin yeni biçimi beklediğini de not ettim.']),
    (6, 10, 'Claude', 'Ekşi Maya Kulübü', 'Sert kabuk soruları', [
        'On bir okur kabuğunun neden çok sert olduğunu soruyor. Hepsine tek cevap yaz.',
        'Çoğu zaman buhar eksik: kabuk erken sertleşiyor. Taslakta üç neden ve önce denenecek tek şey var, kapaklı tencere.',
        'Onlara komşuna yazar gibi yaz, ünlem kullanma.',
        'Yeniden yazdım; 90 kelime, tek ünlem yok. Bir sonraki mektuba da girecek.']),
    (7, 13, 'Codex', 'Kâğıt Fenerler', 'Süre sayacını kaldırmak', [
        'İki deneyen, sayacın onları gerdiğini söyledi. Tamamen çıkar.',
        'Sayaç bütün bölümlerden kalktı, hız yıldızları da onunla gitti. Bölüm sonunda artık nehir görünüyor.',
        'Çok daha iyi. Bu oyunda süre de yok puan da yok, karar verildi.',
        'Ayarlarını da çıkardım ki kimse yanlışlıkla geri getirmesin.']),
    (8, 20, 'Claude', 'Güve Atlası', 'Gönüllülere mektup', [
        'Gönüllülere kısa bir mektup yaz. 1.000 fotoğraf oldu, Nehir’e de teşekkür et.',
        'Üç paragraflık taslak: bininci fotoğraf, Nehir’in her akşam yaptığı iş ve bu ay yardım edebilecekleri tek şey.',
        'Harika. Bana yalnız metni ver, ben gönderirim.',
        'Düz metin olarak burada. Hiçbir şey gönderilmedi.']),
    (10, 11, 'Codex', 'Güve Atlası', 'Ilık gece, kırk gözlem', [
        'Bu gece kırk fotoğraf geldi, sayfa yavaşladı. Fotoğraflardan mı?',
        'Hayır, liste her fotoğraf için veritabanına ayrı soruyor. Hepsine tek soru yeter; sayfa 2,4 saniye yerine 80 ms istiyor artık.',
        'Güzel. Bir test ekle ki geri gelmesin.',
        'Test, veritabanına giden soruları sayıyor: bir sayfa için en çok üç.']),
    (12, 15, 'Cursor', 'Kâğıt Fenerler', 'Gece nehrinin renkleri', [
        'Mina yeni nehri gönderdi. Renklerini değiştirmeden oyuna koy.',
        'Dokuz rengin hepsi tek dosyada, su onları kullanıyor. Mavisi daha koyu olduğu için fenerler biraz az parlıyor.',
        'Parlaklık eskisi gibi kalmalı. Renklere kod değil, Mina karar verir.',
        'Eski parlaklık geri geldi, arkasında onun mavisi var.']),
    (14, 9, 'Claude', 'Çatı Atölyesi', 'Üç pencereyi karşılaştırmak', [
        'Çatı penceresi için gelen üç teklifi karşılaştır. Isıdan çok gürültü önemli.',
        'İkincisi: 32 yerine 37 dB, montajla 13.500 lira, altı hafta. İlki 2.000 lira ucuz ama yağmuru duyarsın.',
        'İkincisini al. Ben ararım.',
        'Not ettim: 37 dB pencere, montajla 13.500 lira, altı haftada teslim.']),
    (17, 16, 'Claude', 'Ekşi Maya Kulübü', 'Mektup ne zaman çıksın?', [
        'Mektup cuma sabahı mı gitsin, akşamı mı?',
        'Son sekiz mektubun: akşam yüzde 61’i açmış, sabah yüzde 44’ü. İnsanlar cumartesi pişiriyor.',
        'O zaman hep cuma 18.00’de, iki haftada bir.',
        'Ayarladım. Sıradaki cuma 18.00 için planlı.']),
    (20, 10, 'Copilot', 'Sahil Yolu', 'Tek kelime: yürü ya da bekle', [
        'Sayfayı açınca tek kelime görmek istiyorum: yürü ya da bekle.',
        'Kelime artık en üstte ve büyük, altında da ne zaman değişeceği var. Tablo ikinci sayfaya geçti.',
        'Aynen böyle. Sayfa internetsiz de çalışmalı, sahilde çekmiyor.',
        'Önümüzdeki 14 günün saatlerini saklıyor ve ne kadar eski olduklarını söylüyor.']),
    (24, 14, 'Codex', 'Kâğıt Fenerler', 'Her hamleden sonra kaydetmek', [
        'Tableti uykuya geçince kardeşimin 6. bölümü gitti. Her hamleden sonra kaydet.',
        'Artık her hamlede 2 KB kaydediyor ve tam kaldığı yerden, fenerler hareket hâlindeyken açılıyor.',
        'Süper.', 'Esintinin ortasında uygulamayı kapatarak denedim.']),
    (29, 11, 'Claude', 'Güve Atlası', 'Hangi adı gösterelim?', [
        'Latince ad mı, Türkçe ad mı? İnsanlar bunu tartışıyor.',
        'İkisi de, ama aynı boyda değil. Halk arasındaki ad insana yardım eder, Latincesi tartışmayı bitirir.',
        'Türkçe ad büyük, Latincesi altında küçük. Eklediğimiz her dilde böyle.',
        'Sayfa şablonunun kuralı oldu, yeni diller de buna uyacak.']),
    (34, 18, 'Claude', 'Çatı Atölyesi', 'Zemin masayı ve kitapları taşır mı?', [
        'Çatı katının zemini 1931’den kalma. Bir masayla 300 kitabı taşır mı?',
        'Masayı taşır. Kitaplar tek noktada 180 kilo eder. Duvar dibinde sorun olmaz, ortası için önce bir mühendise sorarım.',
        'O zaman kitaplar duvar dibine.', 'Odanın planına yazdım: raflar yalnız iki uzun duvarda.']),
    (41, 10, 'Codex', 'Sahil Yolu', 'Sahil sayfasının ilk hâli', [
        'Her sabah sahil yolundan yürüyorum, yarısında dalga yolu basmış oluyor. Bana ne zaman kuru olduğunu söyleyen bir sayfa yap.',
        'Liman müdürlüğü dalga yüksekliğini yayınlıyor. 0,6 metrenin altında yol kuru kalıyor, sayfa ikisini karşılaştırıyor. İlk hâli hazır.',
        'Çalışıyor! Bugün ayaklarım kuru kaldı.', 'Sevindim. Daha temkinli olmak istersen 0,6 metre sınırı tek yerde yazıyor.']),
]

RECORDS = [
    ('Genel', 'Tercih', 'Önce kısa cevap, ayrıntı yalnız istenince', 'Onlara komşuna yazar gibi yaz, ünlem kullanma.', 'Geçerli'),
    ('Genel', 'Kural', 'Benim adıma hiçbir şey gönderme: metni ver, ben gönderirim', 'Bana yalnız metni ver, ben gönderirim.', 'Geçerli'),
    ('Güve Atlası', 'Karar', 'Ad düzeltmelerinde son söz Nehir’in', 'Son sözü her zaman Nehir söyler.', 'Geçerli'),
    ('Güve Atlası', 'Kural', 'Gözlemin tam yeri asla gösterilmez', 'Gözlemin tam yerini asla göstermeyiz, insanlar evlerinden fotoğraf gönderiyor.', 'Geçerli'),
    ('Güve Atlası', 'Karar', 'Türkçe ad büyük, Latincesi altında küçük', 'Türkçe ad büyük, Latincesi altında küçük. Eklediğimiz her dilde böyle.', 'Geçerli'),
    ('Güve Atlası', 'Kural', 'Fotoğrafların aslı saklanır', 'fotoğrafların aslını sakla. Nehir benzer türleri onlarla ayırıyor.', 'Geçerli'),
    ('Güve Atlası', 'Karar', 'Gönüllülerden üyelik istenmez', 'Bunun için üyelik istemeyelim, çoğu yalnız bir kez geliyor.', 'Geçerli'),
    ('Güve Atlası', 'Karar', 'Bir adresten günde en çok on öneri', 'Sınır olarak günde on tane yeter.', 'Geçerli'),
    ('Kâğıt Fenerler', 'Karar', 'Süre de yok, puan da yok', 'Bu oyunda süre de yok puan da yok, karar verildi.', 'Geçerli'),
    ('Kâğıt Fenerler', 'Kural', 'Her bölüm tek bir yeni şey öğretir', 'Her bölüm tek bir yeni şey öğretir, asla iki değil.', 'Geçerli'),
    ('Kâğıt Fenerler', 'Kural', 'Renklere Mina karar verir', 'Renklere kod değil, Mina karar verir.', 'Geçerli'),
    ('Kâğıt Fenerler', 'Karar', 'Oyun her hamleden sonra kaydeder', 'Her hamleden sonra kaydet.', 'Geçerli'),
    ('Kâğıt Fenerler', 'Tercih', 'Rüzgâr önce duyulur ve görülür, sonra hissedilir', 'Fenerleri oynatmadan yarım saniye önce sesini duymak istiyorum.', 'Geçerli'),
    ('Ekşi Maya Kulübü', 'Kural', 'Hiçbir mektup telefonda bir ekranı geçmez', 'Hiçbir mektup telefonda bir ekranı geçmesin, insanlar bu yüzden okuyor.', 'Geçerli'),
    ('Ekşi Maya Kulübü', 'Karar', 'Mektup iki haftada bir, cuma 18.00’de çıkar', 'O zaman hep cuma 18.00’de, iki haftada bir.', 'Geçerli'),
    ('Ekşi Maya Kulübü', 'Tercih', 'Son cümlem yazdığım gibi kalır', 'Son cümleme hiç dokunma.', 'Geçerli'),
    ('Çatı Atölyesi', 'Karar', 'Bütçe 42.000 lira ve artmaz', 'Bütçe 42.000 lira, bunu yaz; artmayacak.', 'Geçerli'),
    ('Çatı Atölyesi', 'Karar', 'Pencere yalıtımdan önce gelir', 'Tamam, önce pencere.', 'Geçerli'),
    ('Çatı Atölyesi', 'Tercih', 'Huş ağacı, görünen vida yok', 'Huş olsun. Vida da görünmesin lütfen.', 'Geçerli'),
    ('Çatı Atölyesi', 'Karar', 'Kitaplar yalnız duvar dibinde durur', 'O zaman kitaplar duvar dibine.', 'Geçerli'),
    ('Sahil Yolu', 'Kural', 'Sayfa internetsiz de çalışır', 'Sayfa internetsiz de çalışmalı, sahilde çekmiyor.', 'Geçerli'),
    ('Sahil Yolu', 'Tercih', 'En üstte tek kelime: yürü ya da bekle', 'Sayfayı açınca tek kelime görmek istiyorum: yürü ya da bekle.', 'Geçerli'),
    ('Kâğıt Fenerler', 'Kural', 'Rüzgârlı her bölümde sazlar eğilir', 'Bunu rüzgârlı her bölümde yap.', 'İncelemede'),
    ('Güve Atlası', 'Tercih', 'Öneren kişi önerisinin ulaştığını hemen görür', 'öneren kişi, önerisinin ulaştığını hemen görsün.', 'İncelemede'),
]

STEWARD = [(1, 'inbox', 'approve', 'Fotoğrafların aslı saklanır', 'Bunu açıkça söyledin ve nedenini de yazdın.'),
           (2, 'projects', 'fill_project', 'Kâğıt Fenerler', 'Sıradaki adım en yeni konuşmalardan çıkıyor.'),
           (5, 'projects', 'fill_project', 'Sahil Yolu', 'Yeni veriyi beklediğini söyledin.')]

# (kaç gün önce, sahne, başlık, altyazı)
DRAWINGS = [
    (1, 'attic', 'Eğimin Altında Bir Raf', 'Çatı katının ilk düz çizgisi huştan oldu.'),
    (2, 'river', 'Bekleyen Fener', 'Dokuzuncu bölüm bir şeyi tutmayı öğrendi.'),
    (3, 'attic', 'Önce Pencere', 'Çatı katı her şeyden önce gökyüzü istedi.'),
    (4, 'moth', 'On İki Ay Kanat', 'Ayı bilen, bahçeleri saklayan bir harita.'),
    (5, 'sea', 'Üç Saat Şaşan Deniz', 'Deniz vaktinde geldi. Saat gelmedi.'),
    (6, 'bread', 'On Bir Sert Kabuk', 'On bir mutfağa, komşuya yazılır gibi tek cevap.'),
    (7, 'river', 'Saatsiz Nehir', 'Sayaç gitti, su akmaya devam etti.'),
    (8, 'moth', 'Bininci Fotoğraf', 'Bin küçük misafir; Nehir hepsiyle tanıştı.'),
    (10, 'moth', 'Kapı Lambasında Kırk Kanat', 'Ilık rüzgâr, sayfanın taşıyabileceğinden çok kanat getirdi.'),
    (12, 'river', 'Mina’nın Mavisi', 'Nehir koyulaştı, fenerler eskisi gibi parlıyor.'),
    (14, 'attic', 'Sessiz Cam', 'Üç pencere yağmurun sesiyle tartıldı.'),
    (17, 'bread', 'Cuma, Saat Altı', 'Mektup saatini buldu, tam hamurdan önce.'),
    (20, 'sea', 'Yürü ya da Bekle', 'Koca bir sahil tek kelimede.'),
    (24, 'river', 'Uyuyan Tablet', 'Fenerler tam bırakıldıkları yerde kaldı.'),
    (29, 'moth', 'Bir Güveye İki Ad', 'Büyük ad insanlar için, küçüğü tartışmayı bitiriyor.'),
    (34, 'attic', 'Üç Yüz Kitap', 'Eski zemine nazikçe soruldu, “duvar dibine” dedi.'),
    (41, 'sea', 'Kuru Ayaklar', 'Yolun sözünü tuttuğu ilk sabah.'),
]
