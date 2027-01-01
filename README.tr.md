<p align="center">
  <a href="https://alakyahya.github.io/recollie/tr/"><img src="assets/readme/banner.tr.gif" width="100%" alt="Recollie. Claude Code’a söyle, Codex bilsin. Bütün ajanlarına tek sadık dost."></a>
</p>

<h3 align="center">
  <a href="https://alakyahya.github.io/recollie/tr/">Örneği dene</a> &nbsp;·&nbsp;
  <a href="#kurulum">Kur</a> &nbsp;·&nbsp;
  <a href="#ilk-5-dakika">İlk 5 dakika</a> &nbsp;·&nbsp;
  <a href="https://github.com/alakyahya/recollie/releases/latest">İndir</a> &nbsp;·&nbsp;
  <a href="README.md">English</a>
</h3>

<p align="center">
  <a href="https://github.com/alakyahya/recollie/releases/latest"><img alt="Son sürüm" src="https://img.shields.io/github/v/release/alakyahya/recollie?label=s%C3%BCr%C3%BCm&style=flat-square&labelColor=10201a&color=12b76a"></a>
  <img alt="Windows, macOS, Linux" src="https://img.shields.io/static/v1?label=sistem&message=Windows%20%C2%B7%20macOS%20%C2%B7%20Linux&style=flat-square&labelColor=10201a&color=12b76a">
  <a href="LICENSE"><img alt="MIT lisansı" src="https://img.shields.io/static/v1?label=lisans&message=MIT&style=flat-square&labelColor=10201a&color=12b76a"></a>
  <a href="https://glama.ai/mcp/servers/alakyahya/recollie"><img alt="Glama’da Recollie" src="https://glama.ai/mcp/servers/alakyahya/recollie/badges/score.svg"></a>
  <a href="https://www.tensorblock.co/mcp/servers/github-alakyahya-recollie-d046f7fb"><img src="https://mcp-index.tensorblock.co/v1/servers/github-alakyahya-recollie-d046f7fb/badge.svg" alt="Indexed on TensorBlock MCP Index" /></a>
</p>

<p align="center">Claude Code, Codex, Cursor, Copilot, Antigravity, OpenCode, Hermes ve Ollama için ortak, yerel hafıza.</p>

<p align="center"><img src="assets/readme/agents.tr.gif" width="100%" alt="Codex’e gönüllülerden üyelik istenmeyeceği söyleniyor, Recollie cümleyi saklıyor. Günler sonra Claude Code’a sorulunca Recollie kaydı veriyor, Claude üyelik istemeyelim diyor."></p>

<p align="center"><sub>Kişi ve Codex'e yazılan mesaj uydurmadır. Recollie'nin verdiği kayıt ve Claude'un cevabı gerçek çıktıdır: <a href="demo/agents.py">demo/agents.py</a>.</sub></p>

## İçindekiler

| Başlangıç | Sayfalar | Arka planda | Aradığını bul |
|---|---|---|---|
| [Neden Recollie?](#neden-recollie) | [Menü ve köpek](#menü-ve-köpek) | [Hafıza nasıl dolar](#hafıza-nasıl-dolar) | [Bütün ayarlar](#ayarlar) |
| [Kurulum](#kurulum) | [Şimdi](#şimdi) | [Ajana ne verilir](#ajana-ne-verilir) | [Günlük kullanım](#günlük-kullanım) |
| [İlk 5 dakika](#ilk-5-dakika) | [Tüm işler](#tüm-işler) | [Kâhya](#kâhya) | [Ajanların araçları](#ajanların-araçları) |
| [Ölçtük](#ölçtük) | [Hafıza](#hafıza) | [Günün çizimi](#günün-çizimi) | [Komut satırı](#komut-satırı) |
| [Verin sende kalır](#verin-sende-kalır) | [Atlas](#atlas) | [Yedekler](#yedekler) | [Dosyalar ve klasörler](#dosyalar-ve-klasörler) |
| [Ajanlar](#ajanlar) | [Geçmiş](#geçmiş), [Gün](#gün), [Hafta](#hafta) | [Anlamla arama](#anlamla-arama) | [Sınırlar](#sınırlar) |
| | [Projeler](#projeler), [Kapaklar](#kapaklar) | [Nasıl çalışır](#nasıl-çalışır) | [Sorun giderme](#sorun-giderme) |
| | [Konuşmalar](#bütün-konuşmalar), [Dosyalar](#dosyalar-ve-arşiv) | [Geliştirme](#geliştirme) | [Sık sorulanlar](#sık-sorulanlar) |
| | [Her yerde ara](#her-yerde-ara) | | [Dosyayı doğrulamak](#dosyayı-doğrulamak) |

## Neden Recollie?

<table>
  <tr>
    <td width="50%" valign="top">
      <img src="assets/readme/dog-source.gif" width="100%" alt="Köpek bir kart tutuyor, noktalı çizgi kartın çıktığı mesaja gidiyor">
      <h3>Kaynağını da getirir</h3>
      <p>Her kayıt, çıktığı mesajı alıntılar. Ajanın tahmini senin kararın yerine geçmez, belirsiz olan senin incelemeni bekler.</p>
    </td>
    <td width="50%" valign="top">
      <img src="assets/readme/dog-agents.gif" width="100%" alt="Köpek üç bilgisayar arasında dolaşan topu izliyor">
      <h3>Ajan değişir, o kalır</h3>
      <p>Pazartesi Codex, perşembe Claude Code, arada Cursor. Hepsi aynı hafızaya sorar, hangisinin ne bildiğini görürsün.</p>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <img src="assets/readme/dog-quiet.gif" width="100%" alt="Köpek kapalı çekmecelerin önünde uyuyor">
      <h3>Susmayı bilir</h3>
      <p>Her mesajına bakar, yalnız açıkça uyan bir kayıt varsa ajana verir. Yoksa hiçbir şey eklemez. <a href="#hangi-ajanda-ne-çalışıyor">Hangi ajanlarda</a></p>
    </td>
    <td width="50%" valign="top">
      <img src="assets/readme/dog-home.gif" width="100%" alt="Köpek, kayıtların durduğu evin kapısında oturuyor">
      <h3>Evini bekler</h3>
      <p>Kayıtlar ve konuşmalar bilgisayarındaki dosyalarda durur. Hesap yok, bizim bir bulutumuz yok. <a href="#verin-sende-kalır">Neyin nereye gittiği</a></p>
    </td>
  </tr>
</table>

Üstelik sıfırdan başlamaz: ajanlarının bu bilgisayarda zaten sakladığı konuşmaları okur, projelerini ve geçmiş kararlarını onların içinden bulur.

## Kurulum

64 bit Windows 10 ya da 11, macOS veya Linux yeter; Python, Node ve yönetici izni gerekmez. Recollie Windows'ta geliştirildi ve kullanılıyor. macOS ve Linux desteği yeni, henüz çok bilgisayarda denenmedi; çalışmayan bir şey görürsen [bildir](https://github.com/alakyahya/recollie/issues).

**Ajanına kurdur.** Claude Code, Codex ya da komut çalıştırabilen başka bir ajana şunu yaz:

```text
https://github.com/alakyahya/recollie/blob/main/AGENT-INSTALL.md dosyasını oku ve Recollie'yi bu bilgisayara kur.
```

Bilgisayarında ne olduğuna bakar, bulduklarını sayar; hangi ajanların bağlanacağını, şifre ve anahtarların saklanıp saklanmayacağını ve arka plan işlerini kimin yapacağını sorar. Dilin yoksa önce arayüzü çevirir. Seçtiğin program kurulu değilse kurmayı önerir ve giriş ekranını açar.

<details>
<summary><b>Tek komutla ya da elle kendin kur</b></summary>

**Tek komut.** Aynı soruları terminalde cevaplarsın. Windows'ta PowerShell'e yapıştır:

```powershell
irm https://github.com/alakyahya/recollie/releases/latest/download/install.ps1 | iex
```

macOS ve Linux'ta:

```sh
curl -fsSL https://github.com/alakyahya/recollie/releases/latest/download/install.sh | sh
```

**Ya da elle.** [Sürümler](https://github.com/alakyahya/recollie/releases) sayfasından `recollie.zip` dosyasını indir, aç ve `install.bat` dosyasına çift tıkla. macOS ve Linux'ta `recollie.tar.gz` dosyasını indirip `./install.sh` çalıştır.

Her şey tek klasöre, kendi kullanıcı klasöründeki `Recollie` klasörüne kurulur. Çalışma klasörü seçmen gerekmez; konuşmalar, ajanlarının onları sakladığı yerde bulunur. Kurulum, seçtiğin ajanları bağlar, servisi açar ve çalıştığını denetler. Ajan ayarları değişmeden önce yedeklenir. İlk açılışta geçmişin okunur; bu birkaç dakika sürebilir.

</details>

**Codex ve Hermes bir kez sorar.** Yeni bir kancayı ancak sen onaylayınca çalıştırırlar. Codex'te terminalde `/hooks` yaz ya da uygulamada **Settings > Hooks** bölümünü aç, Recollie'nin iki kancasını onayla; Hermes ilk mesajda kendisi sorar. Kurulum sırasında açık olan konuşmalar, yeniden başlatılınca hafızayı alır.

<a id="ilk-5-dakika"></a>

## İlk 5 dakika

| Adım | Ne yapacaksın |
|---|---|
| **Etrafa bak** | <http://127.0.0.1:8790> adresini aç. Eski konuşmaların okunuyor, projeler ve kayıtlar yavaş yavaş beliriyor. |
| **Bir ajana söyle** | “Cuma günü asla sürüm çıkarmıyoruz, hafta sonu destek verecek kimse yok. Bunu proje için hatırla.” |
| **Ötekine sor** | Aynı proje hakkında yeni bir konuşmada: “Bunu cuma çıkarabilir miyiz?” |
| **Kaynağını iste** | “Bunu nereden biliyorsun? Mesajı göster.” |
| **Onun gözünden bak** | **Hafıza** bölümünde bir ajan seç, ona ne verildiğini gör. Yanlış olanı düzelt. |

Öteki ajan bilmiyorsa “Bu projeyi Recollie'ye sor” de. O da yetmezse `setup.py --check` neyin eksik olduğunu söyler.

## Ölçtük

<p align="center"><img src="assets/readme/numbers.tr.gif" width="100%" alt="Yüzde 80: doğru kayıt ilk üçün içinde. Yüzde 94: uyan kayıt yoksa araya girmiyor. 732 kayda bakması 47 milisaniye."></p>

Soruları biz yazmadık: ajanlar için başka bir hafıza olan [avenoxbeyin](https://github.com/avenoxai/avenoxbeyin) projesinin herkese açık arama sınavından, son kümedeki 160 soru. Sınavı herkese açtığı için [Avenox](https://github.com/avenoxai)'a teşekkürler.

<details>
<summary><b>Bütün sayılar, o kadar iyi olmayanlar da</b></summary>

| | Küçük modelle | Yalnız kelimelerle |
|---|---|---|
| Doğru kayıt ilk sırada | %74 | %70 |
| Doğru kayıt ilk üçte | %80 | %79 |
| Ajan sormadan kendiliğinden geliyor | %58 | %41 |
| Gerek yokken susuyor | %94 | %96 |

- İlk iki satır, ajan sorunca aldığı cevaptır. Bu cevap her zaman en yakın kayıtları getirir, emin değilse bunu söyler.
- Son iki satır, Recollie'nin mesaja kendiliğinden eklediğidir. Susmayı yeğler; bu yüzden ajanın sorması gereken kayıtları kaçırdığı da olur.
- Eşik, sınavın öteki iki kümesiyle seçildi. Orada, hafıza gerektirmeyen mesajların %95'inde ve %72'sinde susuyor; bunlar sıradan komutlar, genel sorular ve cevabı hafızada olmayan sorular.
- Sınavda eski ve yeni karar çelişince eskisi yenisinin üstünde durabiliyor. Bu yüzden yenisi de yanında getiriliyor: sınavın değişen bilgilerle ilgili 120 sorusunda geçerli kayıt %82 oranında kendiliğinden geldi (bu olmadan %73). Günlük kullanımda Kâhya çelişkiyi arar ve çözer; sınav bunu ölçmez.
- Tek bir Windows bilgisayar, ortanca süre, Ocak 2027.

</details>

## Sayfalar

Arayüz tarayıcında, <http://127.0.0.1:8790> adresinde açılır. Görüntülerdeki kişi ve projeler uydurmadır. [Örnekte sen de dolaşabilirsin](https://alakyahya.github.io/recollie/tr/), kurulum gerekmez.

Bir kayıt, iş ya da dosya sayfanın yanındaki panelde açılır, yerini kaybetmezsin. `Esc` kapatır. Çoğu değişikliğin hemen ardından **Geri al** düğmesi çıkar.

### Menü ve köpek

<p align="center"><img src="assets/readme/play.tr.gif" width="100%" alt="Logodaki köpeğe beş kez tıklanıyor, her seferinde başka bir karşılık veriyor; topu yakalıyor, başını yana eğiyor"></p>

**Her alanın kendi yeri var.** Şimdi, Tüm işler, Hafıza, Atlas, Geçmiş, Bütün konuşmalar, Dosyalar ve arşiv. **Hafıza** yanındaki sayı, cevabını bekleyen kayıtlardır.

**Projelerin altta durur.** Son projelerden en çok dokuzu, yer oldukça görünür; menü hiç kaymaz. Kapağında görsel olan projenin adı bu görselin üstünde yazar. Açık olan proje hep oradadır. **+** yeni proje ekler, bir bağlantı da hepsine götürür.

**Köpek, bağlı ajanlarının logolarını taşıyan bir pano tutar.** Tıklayınca her birinin hafızayla ne yaptığını görürsün. Konuşmalar hâlâ okunuyorsa ya da servisle bağlantı koptuysa bu da orada yazar. Telefonda menü alt kenara iner.

**Logodaki köpek tıklayınca karşılık verir.** Zıplar, göz kırpar, silkelenir, top yakalar, başını eğer ya da sevinir; gözleri imleci izler. Art arda beş hızlı tıklamada havada tam tur atar. Tek renkli iki görünümü, **Sade koyu** ve **Beyaz çizgi**, yalnız zıplar ve döner. Tarayıcı sekmesindeki simge de aynı köpektir. Bilgisayarında hareketi azalttıysan ya da bir çizimin yanındaki **Hareketi durdur** düğmesine bastıysan köpek kıpırdamaz.

### Şimdi

<p align="center"><img src="assets/readme/question.tr.gif" width="100%" alt="Açılış sayfası: köpek, birbirini tutmayan iki karardan hangisinin geçerli olduğunu soruyor, cevap bir düğmeyle veriliyor"></p>

**Kaldığın yerden devam et.** Büyük kart en son konuştuğun projeyi, o konuşmayı ve sıradaki adımı ya da engeli gösterir. **Claude ile devam et** düğmesi, ya da başka bir ajanınki, Claude Code, Codex veya Antigravity'yi kendi penceresinde, projenin klasöründe ve konuyu bilir hâlde açar. **Başkası için kopyala** aynı metni başka bir ajan için verir.

**Köpek her seferinde tek bir şey getirir.**

- **Bunlardan hangisi geçerli?** İki karar birbirini tutmuyor ve Kâhya hangisinin geçerli olduğunu anlayamamış. *Sonraki*, *Önceki* ya da *İkisi de* dersin. *İkisi de* dediğin çift bir daha sorulmaz.
- **Ajanların bunu hatırlasın mı?** Bir cümlen kalıcı bir kural olabilir. *Yalnız bu projede*, *Her projede* ya da *Hayır* dersin.
- **Soracak bir şey yoksa** son yedi günde ajanlarına kaç kez hatırlattığını söyler. Hafta başında biten haftayı gösterir.

**Bugün hafızana girenler** yeni kayıtları sıralar, her birinin yanında **Çıkar** vardır. Altta öteki projelerin, sıradaki adımlarıyla, ve son konuşmaların durur.

**İlk açılışta** üç adımlık bir karşılama çıkar. Önce bulunan projelere bakarsın: birinin adını değiştirir, birini çıkarır ya da konuşmalarını kimin okuyacağını seçersin. Yedeğin varsa burada açarsın. Sonra en çok beş kayıt için seni doğru anlayıp anlamadığını söylersin. Sonunda deneyebileceğin bir soru ve ajan açan düğmeler durur. Açık ya da koyu görünüm her adımda üstten seçilir.

### Tüm işler

<p align="center"><img src="assets/readme/tasks.tr.gif" width="100%" alt="Yapılacak, Sürüyor, Engelli ve Bitti sütunlarıyla iş panosu; sonra bir iş açılıyor, söylendiği yere giden bağlantısı görünüyor"></p>

**Pano kendini günceller.** Kâhya yeni konuşmalardan sonra ne istediğini ve ajanın son cevabının nasıl bittiğini okur. İşleri ekler, taşır ve bitirir. Dört sütun vardır: **Yapılacak**, **Sürüyor**, **Engelli** (engeliyle birlikte) ve **Bitti**.

**Sonraya bıraktığın işler de buraya düşer.** Konuşmada ertelediğin bir iş, söylediğin cümleyle birlikte Yapılacak sütununda durur.

**Her iş nereden çıktığını bilir.** İşi aç, **Söylendiği yeri göster** de, konuşmayı oku. Bir iş en çok altı yer saklar.

**Nasıl karar verir**

- İlk bakışta 21 gün geriye gider. Sonra yalnız yeni konuşmaları okur.
- Bir projede on iki açık iş varsa yenisini eklemez.
- Bir iş ancak sen öyle dediysen yüksek öncelikli olur.
- Kâhya'nın **Sürüyor** sütununda tuttuğu bir işten iki hafta söz edilmezse iş **Yapılacak** sütununa döner.
- Kart, işten en son ne zaman söz edildiğini gösterir; kendin değiştirdiysen o anı.

**Senin elin ağır basar.** Taşıdığın iş, daha yeni bir konuşma başka bir şey söyleyene kadar yerinde kalır. Arşivlediğin iş geri gelmez. Kâhya'nın her adımı nedeniyle günlükte yazar ve **Geri al** ile geri döner. Geri aldığına bir daha dokunmaz.

**Sen ne yapabilirsin:** kartı başka sütuna sürükler ya da sütununu kartın üstünden seçersin, iş eklersin, tek bir projeye bakarsın; başlığı, projeyi, önceliği, tarihi, engeli ve notu yazarsın. **Şimdi güncelle** hemen baktırır. Sayfada en son ne zaman bakıldığı ve sıradaki bakış yazar.

Arka plan işleri için bir yapay zekâ seçmediysen pano kendiliğinden dolmaz. Kendi eklediğin işler yine çalışır.

### Hafıza

<p align="center"><img src="assets/readme/memory.tr.gif" width="100%" alt="Hafıza sayfası: Codex ve Claude seçilince her birine ne verildiği görünüyor, kayıt çıktığı cümleyle açılıyor"></p>

**Ajanlarının bildikleri, gruplar hâlinde.** Önce her projede geçerli olanlar, sonra projeler tek tek.

**Bir ajanın gözünden bak.** Codex'i ya da Claude'u seç; hangi kaydı ne zaman aldığını, hangisini henüz almadığını gör.

**Hepsine birden öğret.** Üstteki alana "Yorumlar İngilizce olsun" gibi bir cümle yaz. Her projede geçerli bir kural olur.

**Bir kaydı aç**; dayandığı cümleyi ve kimlere verildiğini gör. Oradan konuşmaya gidebilir, nerede geçerli olduğunu değiştirebilir, kaydı düzeltebilir ya da unutturabilirsin.

#### Sorular

Recollie'nin tek başına karar vermek istemediği kayıtlar burada durur, en olası olan önde. Her birini onaylar, düzenler ya da dışarıda bırakırsın; türünü seçer, bağlamında okursun. `J` ve `K` ya da oklar gezdirir, `A` onaylar, `R` dışarıda bırakır, `E` düzenler. Otomatik ayıklananlar nedeniyle birlikte listelenir ve geri alınabilir.

#### Kayıtlar

Tam liste. Arayabilir; projeye, duruma ve türe göre süzebilirsin. Türler Karar, Tercih, Kural, Plan, Sonuç, Engel ve Not. Yalnız sabitlediklerine, arşivdekilere, yerine yenisi geçenlere ya da kapsam dışı kalanlara da bakabilirsin. Sıralamayı seçersin; liste ya da tablo olarak görünür. Kendi kaydını [Her yerde ara](#her-yerde-ara) alanındaki **Yeni kayıt** ile ya da bir konuşmadaki mesajından yazarsın.

Tek bir kaydın dört sekmesi vardır:

| Sekme | İçinde ne var |
|---|---|
| **İçerik** | Metni, bağlı oldukları ve kendiliğinden geldiği son yerler; her birinin yanında iz bırakıp bırakmadığı ve **İlgisizdi** düğmesi |
| **Kanıt** | Çıktığı mesaj |
| **Bağlantılar** | Elle kurduğun bağlar: Destekler, Çelişir, Yerine geçer, Bağlıdır gibi; bir de kendiliğinden bulunanlar |
| **Sürümler** | Her değişiklik, farkıyla birlikte, ve **Bu sürüme dön**. En yeni 100 sürüm saklanır. |

Kaydı sabitleyebilir, düzenleyebilir, arşivleyebilir, onayını geri alabilir ve atlasta görebilirsin.

#### Kendiliğinden

Hafıza işe yaradı mı? Bu sayfa son yedi günü gösterir: ajanlarına kaç kez hatırlattı, kaç kayıt verdi, kaçı cevapta iz bıraktı, kaçı ilgisizdi.

- İz, kayıtta geçen ama senin mesajında geçmeyen en az iki kelimenin ya da bir sayının cevapta bulunması demektir. İşarettir, kanıt değil.
- **İlgisizdi** dediğin kaydın bir daha gelmesi için daha açık bir eşleşme gerekir. Bir ay içinde birden fazla kez dersen Recollie bütün kayıtlarda biraz daha temkinli olur.
- Dört kez gelip hiç iz bırakmayan kayıt da geri çekilir.
- Bunların hiçbiri kayıt silmez. Ajan sorarsa kaydı yine bulur.

### Atlas

<p align="center"><img src="assets/readme/atlas.tr.gif" width="100%" alt="Atlas: bir kaydın üstüne gelince komşuları aydınlanıyor, tıklayınca bağlarıyla açılıyor, sonra harita kasımdan ocağa gün gün büyüyor"></p>

**Hafızanın haritası.** Her proje adı yazan bir noktadır, kayıtları çevresinde durur. Birbirine ait kayıtları bağlar birleştirir, projeler arasında da. Böylece aynı kuralın başka bir yerde zaten yazdığını görürsün.

**Bağları bir yapay zekâ okudu.** Recollie önce birbirine benzeyen çiftleri seçer, anlamlarına ya da ortak seyrek kelimelerine göre. Sonra Kâhya her çifti okur, yalnız gerçekten birbirine ait olanları kısa bir nedenle tutar.

| Bağ | Anlamı |
|---|---|
| Kalın | Aynı kural iki yerde de yazıyor. Birinin yerine geçen kayıt da aynı renkle bağlanır. |
| İnce | İkisi birbirine ait ya da biri öteki projeden söz ediyor |
| Yeşil | Biri ötekini destekliyor |
| Kırmızı | Birbiriyle çelişiyor |
| Kesik çizgi | Benziyor, henüz kimse denetlemedi |

İçi boş noktalar onaylanmamış kayıtlardır.

**Burada neler yapabilirsin**

- Bir kaydın üstüne gel, komşuları aydınlansın. Tıkla; metnini, bağlı olduklarını ve nedenlerini oku.
- Bir projeye tıkla; kaç kaydı olduğunu ve en çok hangi projelerle ortak yanı bulunduğunu gör, istersen sayfasını aç.
- **Bu bağ yanlış** bağı kalıcı olarak kaldırır. **Geri al** geri getirir.
- Ara, `Enter` ile bulunan kayda git.
- Noktaları projeye, ajana ya da türe göre renklendir. Projeleri, onaylanmamışları ya da bağı olmayan kayıtları gizle.
- Noktaların boyunu, bağların kalınlığını ve uzunluğunu, aradaki boşluğu değiştir. **Eski hâline getir** sıfırlar.
- Noktaları sürükle, haritayı kaydır, yakınlaş. Oklar kaydırır, `+` ve `-` yakınlaştırıp uzaklaştırır, `0` hepsini gösterir.
- **Hafızanın büyümesini izle** ilk günden bugüne 14 saniyede gelir.
- **Tablo olarak göster** aynı bağları metin olarak sıralar.

Haritada en yeni 1.000 kayıt durur. Arka plan işleri için bir yapay zekâ yoksa yalnız tahminleri ve senin kurduğun bağları görürsün.

### Geçmiş

<p align="center"><img src="assets/readme/history.tr.gif" width="100%" alt="Takvim: küçük çizimli günlere tıklanıyor, sonra biri açılıyor"></p>

**Her günün kendi çizimi olur.** Ay görünümünde, çalıştığın her gün için küçük, hareketli bir çizim durur; bunun için [çizecek](#günün-çizimi) bir yapay zekâ seçmiş olman gerekir. Ay açılınca bir kez, üstüne gelince yeniden oynar. Ayın yanında seçtiğin gün, konuşmaları ve öğrenilenlerle birlikte durur. Tek bir projeye bakabilir, yılın istediğin ayına geçebilirsin.

#### Gün

- **Çizim**; adı, havası, renkleri ve kimin çizdiği yazar. **Yeniden çiz** yenisini yaptırır, **Hareketi durdur** onu sabit tutar. Tam ekranda ok tuşları günden güne geçer.
- **Ne üzerinde çalışıldı**, proje proje.
- O günün **kararları**, her biri kaynağıyla.
- **Mesaj akışı**: senin ve ajanların mesajları, sırayla. Her biri konuşmasına götürür.
- **İşler**: açık olanlar, o gün bitenler, bir de yenisini ekleyeceğin alan.
- **Günün notu**, istersen ruh hâlinle. `Ctrl Enter` kaydeder.
- **Kendi kapağın**, PNG, JPEG ya da WebP olarak en çok 8 MB'lık bir fotoğraf ya da ekran görüntüsü.

#### Hafta

<p align="center"><img src="assets/readme/week.tr.gif" width="100%" alt="Haftanın sayfası: yedi günün çizimleri, sayılar ve her projede yapılanlar, karar verilenler, yarım kalanlar"></p>

Yedi çizim, sayılar ve her projede yapılanlar, karar verilenler, yarım kalanlar ve engeller tek sayfada. Sayılar konuşmalarından, kayıtlarından ve işlerinden çıkar, yapay zekâ gerekmez. Biten işler, senin ya da Kâhya'nın o hafta **Bitti** sütununa taşıdıklarıdır; panoya baştan bitmiş olarak yazılanlar sayılmaz. Hafızanın kaç kez kendiliğinden geldiği de yazar. Hafta bitince Kâhya bir kez, bütün hafta için bir cümle ve en çok on proje için birkaç cümle yazar. **Cümlelerle özetle** bunu beklemeden yaptırır.

### Projeler

<p align="center"><img src="assets/readme/projects.tr.webp" width="100%" alt="Kapaklarıyla kart olarak beş proje; üçünde sıradaki adım ve açık iş, kayıt, konuşma sayıları görünüyor"></p>

**Recollie onları konuşmalarında bulur.** Seçtiğin yapay zekâ konuşmanın ne hakkında olduğunu okur. Klasör yalnız bir ipucudur, bu yüzden aynı klasördeki iki proje birbirine karışmaz. Kimseyi seçmezsen konuşma yaptığın her klasör bir proje sayılır.

Listede arama yapılır, projelerin öteki adlarıyla da. Liste ya da kart olarak görünür. Sabitlediklerin önde, gerisi en son ne zaman çalıştığına göre durur.

**Projenin sayfasında** şunlar vardır:

- ne işe yaradığı ve ne durumda olduğu, bir ajanla devam etme düğmeleriyle
- **Ajanın bunu bilerek başlar**: amaç, sıradaki adım ve engel, yanında **Düzelt**. **Tamamını göster**, bu projeyle devam ettiğinde ajana verilen metnin hepsini açar.
- işleri, bu projede geçerli olanlar ve son konuşmaları
- **Neler değişti**: kartın önceki hâlleri

**Yanlış bir şey varsa** çaresi projenin menüsündedir. Kartı düzenle (ad, amaç, durum, sıradaki adım, engel, diğer adlar), başka projeyle birleştir, arşivle, en üstte tut ya da **Bu bir proje değil** de. Birleştirme, arşivleme ve çıkarma geri alınır. Yanlış projedeki bir konuşmayı tek başına ya da aynı türden olanlarla birlikte taşıyabilirsin.

Kâhya kartta yalnız boş alanları ya da kendi yazdıklarını doldurur. Yazdığını geri alırsan o karta bir daha dokunmaz.

#### Kapaklar

Her projenin bir kapağı vardır. Normal kapak, adından ve amacından yapılan bir afiştir; aynı proje için hep aynıdır.

**Kâhya daha iyisini arar.** Projenin klasörlerinde onu göstermek için yapılmış bir görsele bakar: sosyal medya kartı, ana görsel, kapak, afiş, logo ya da ekran görüntüsü. Yalnız adlara ve boyutlara bakar; bu arama dışarıya hiçbir şey göndermez, dosyaların olduğu gibi kalır. Bulamazsa ve projenin amacı belliyse günlerini çizen yapay zekâ bir kapak çizer, bir çalışmada en çok iki tane.

**Kararı sen verirsin.** **Kapağı düzenle** şunları sunar:

- en çok 60 harflik kendi yazın, istersen çizimin ya da görselin üstünde
- kendi cümlenle tarif ettiğin bir çizim
- kendi görselin: PNG, JPEG, WebP ya da GIF, en çok 30 MB. GIF ve hareketli WebP hareketli kalır, ilk 20 saniyesi alınır.
- **Normal kapağa dön**

Kâhya senin seçtiğin kapağa dokunmaz.

### Bütün konuşmalar

<p align="center"><img src="assets/readme/conversations.tr.webp" width="100%" alt="Bütün konuşmaların gün gün listesi, üstünde arama alanı ve her ajan için bir düğme"></p>

Recollie'nin okuduğu her konuşma, kelimesi kelimesine. Başlığa, projeye ya da klasöre göre ararsın, tek bir ajanı seçersin. **Senin konuşmaların** bir betiğin ya da başka bir ajanın başlattıklarını gizler.

**Konuşmanın içinde** arayabilir, metni kopyalayabilir, bir mesajdan hafıza kaydı oluşturabilir ya da bir ajanla oradan devam edebilirsin. Kayıt yalnız senin mesajlarından yapılır, ajanınkilerden yapılmaz. Hafızaya giren cümleler işaretlidir. Yanda bu konuşmadan çıkanlar durur. **Projesini değiştir** konuşmayı taşır ve neden orada durduğunu söyler.

**Hafızadan tamamen çıkar** konuşmayı kopyalarıyla, başlattığı yardımcıların konuşmalarıyla ve başka dayanağı olmayan kayıtlarla birlikte siler. Otomatik yedeklerin de yenilenip yenilenmeyeceğini sen seçersin. Ajanın kendi dosyasına dokunulmaz. **Ayarlar** bölümünde izin vermedikçe Recollie bu konuşmayı bir daha okumaz.

### Dosyalar ve arşiv

**Dosyalar**, adını verdiğin çalışma klasörlerindeki ve ajanlarının klasörlerindeki belgeleri listeler. Bu sayfadaki alan adlarda ve yollarda arar. [Her yerde ara](#her-yerde-ara) içlerinde yazanı da bulur: metin, PDF, Word, Excel ve PowerPoint. 2 MB'tan büyük metin dosyaları yalnız adıyla listelenir. Hafıza için buna gerek yoktur. `.env` gibi genelde anahtar taşıyan dosyalar hiç açılmaz.

**Arşivlenenler**, kaldırdığın kayıtları, projeleri ve işleri tutar, hepsi geri gelir. Proje sayılmayan adlar da buradadır; **Proje say** ile proje olurlar.

### Her yerde ara

<p align="center"><img src="assets/readme/search.tr.gif" width="100%" alt="Bir kelime yazınca karar, konuşma, proje ve iş birlikte bulunuyor"></p>

`Ctrl K` (Mac'te `Cmd K`) tek bir alan açar; kayıtlar, projeler, işler, konuşmalar, notlar ve dosyalar birlikte aranır, hangi ajana söylediğin fark etmez. Kelimenin başı yeter; "sarki" yazınca "Şarkı" da bulunur. Bir konuşma tek satırda, en uygun yeriyle çıkar.

Aynı alan iş de görür: yeni kayıt, yeni iş, yeni proje, bugüne not ya da sayfaların çoğuna geçiş.

### Ayarlar

<p align="center"><img src="assets/readme/settings.tr.webp" width="100%" alt="Ayarlar: her birinin anahtarıyla dört ajan, Hafıza kendiliğinden gelsin anahtarı, altında hangi arka plan işini kimin yaptığı"></p>

| Bölüm | Ne seçersin | Başta |
|---|---|---|
| **Ajanların** | Hangi ajanlar okunsun ve hafızayı alsın, her biri için bir anahtar | kurulumda seçilir |
| | **Hafıza kendiliğinden gelsin**, her mesajında | açık |
| | Hafızayı Claude Desktop gibi başka uygulamalara da vermek | kapalı |
| **Arka plandaki işler** | Projelerini kim bulsun, hafızayı kim düzenlesin, günlerini kim çizsin: Claude, Codex, Antigravity, Ollama ya da hiç kimse | kurulumda seçilir |
| | Her biri için model, oturum açma, Anthropic API anahtarı | alışılmış model, anahtar yok |
| | Kâhya ne sıklıkla çalışsın: 1, 3, 6 ya da 12 saatte bir, her gün, 3 günde bir, haftada bir ya da yalnızca elle. Günde bir ve daha seyrekse saati de. | 3 saatte bir |
| | Eski günleri başka bir modelle yeniden çizdirmek. Önce çizim sayısı ve tahmini tutar görünür. Anthropic API anahtarın varsa toplu iş olarak yarı fiyatına yapılır. | |
| **Gizlilik** | Dışarıda kalacak projeler ve klasörler, istersen okunmuş olanları da çıkararak | yok |
| | **Parola ve anahtarları hafızaya hiç alma** | açık |
| | Çıkardığın konuşmalar, yeniden okunup okunmayacakları | |
| **Görünüm** | Dil | sisteminin dili |
| | Tema: bilgisayarım gibi, açık ya da koyu | bilgisayarım gibi |
| | Logodaki köpeğin dört görünümü, adın, rahat ya da sıkı yerleşim | renkli, rahat |
| **Verin** | Şifreli yedek almak, yedekten açmak | |
| | Günlük yedek: açık ya da kapalı, kaç tane (3, 5, 7, 14 veya 30) ve nerede; ya da **Şimdi bir tane al** | açık, 5 |
| | Kayıtları Markdown olarak almak | |
| | Dosyaları da bulunacak çalışma klasörleri | yok |
| **Bu program** | **Yeni sürüm çıkınca haber ver** | açık |
| | **Anlama göre de ara** | kurulumda sorulur |
| | **Bir sorun mu var?** ve **Önceki sürüme dön** kopyalayacağın bir komut gösterir | |

Tema, köpek, ad ve yoğunluk tarayıcıda saklanır; sabitlenen projeler, liste ya da kart görünümü, hareket ve atlasın görünümü de öyle. Gerisi veri klasöründedir.

### Perde arkası

Buraya **Ayarlar** bölümünden ya da köpeğin panosundan gelinir. Her şeyi tam görmek isteyenler içindir.

| Sayfa | Ne gösterir |
|---|---|
| **Ajanlar** | Her ajanın konuşmaları, soruları, yazdığı kayıtlar, son sorduğu an ve ona ne verildiği |
| **Kâhya** | Ne yaptı ve neden; **Geri al** ve **Şimdi çalıştır** ile |
| **Hafıza sağlığı** | Durumlarına göre kayıtlar, kaynağı olmayanlar, çelişkiler |
| **Depolama** | Yeri ne kaplıyor. **Bakım yap** hemen toparlar, yoksa her saat kendiliğinden olur. |
| **Kaynaklar** | Nereler okunuyor, ne okunamadı |

## Hafıza nasıl dolar

1. **Okur.** Ajanlarının bu bilgisayarda sakladığı geçmişi okur, değiştirmez. Claude Code çalışırken yazdıkların da okunur, yanına resim eklemiş olsan bile. Windows'ta yeni mesajı çoğunlukla birkaç saniyede görür, başka sistemlerde en geç iki dakikada.
2. **Bulur.** Karar, tercih ya da kural gibi duran cümlelerini seçer. Bir betiğin, zamanlanmış bir işin ya da başka bir ajanın yazdığı senin sözün sayılmaz. Araç çıktıları atlanır.
3. **Ayıklar.** Tek seferlik istekler, sorular ve yapıştırılmış metinler kenara ayrılır. Kısa, açık ve kalıcı cümleler onaylanır, tekrarlar birleşir. Belirsiz kalan Kâhya'yı ya da seni bekler.
4. **Kaydeder.** Ajan da karar kaydedebilir ama dayandığı mesajı birebir göstermesi gerekir. O mesaj senin açık bir sözün değilse kayıt incelemeyi bekler. Bir konuşmanın daha eski mesajları sonradan bulunursa alıntı yine kendi mesajına götürür.

Bilinen biçimlerdeki parolalar ve anahtarlar kaydedilmeden önce çıkarılır. Recollie onları biçiminden tanır, alışılmadık biri gözden kaçabilir.

## Ajana ne verilir

**Oturum başında** ve bağlam temizlenince ya da özetlenince: projenin amacı, sıradaki adım, engel, en çok beş açık iş, son konuşmanın nasıl bittiği ve son kararlar. Bir de her projede geçerli en çok 20 kuralın başlığı. Hangi proje olduğu klasörden anlaşılmazsa yalnız kurallar gelir.

**Her mesajında:** en çok üç kayıt; ama yalnız açıkça uyuyorlarsa ve her biri oturumda bir kez; konuşma özetlenince yeniden gelebilir. Proje belli değilse en çok bir kayıt gelir. Eski bir karar tek başına gelmez: neredeyse aynı konuda daha yeni bir kayıt varsa o da yanında gelir, ikisinin de tarihi yazar. Uyan yoksa hiçbir şey eklenmez. `/` ile başlayan mesajlara bir şey verilmez. Recollie'ye ulaşılamazsa ajanın işine devam eder.

**Sorduğunda:** en yakın kayıtlar, tarihi ve kaynağıyla; eşleşmenin kesin olup olmadığı da yazar. Cevap yaklaşık 1.800 tahmini tokenı geçmez. Ajan 200 ile 4.000 arasında isteyebilir.

İlk ikisi için bir kanca gerekir, bu her ajanda yoktur. Hangisinde olduğu [Ajanlar](#ajanlar) bölümünde yazar.

## Kâhya

Kâhya arka planda hafızayı düzenler. Yalnız onun için bir yapay zekâ seçersen çalışır, başta üç saatte bir.

| İş | Ne yapar |
|---|---|
| **Sorular** | Metin yetiyorsa belirsiz kayıtlara karar verir, gerisini sana bırakır |
| **Proje kartları** | Amacı, durumu ve sıradaki adımı yazar, bir proje için en çok günde bir |
| **Tekrarlar** | Aynı şeyi söyleyen kayıtları birleştirir, her çalışmada bir projede |
| **Çelişkiler** | Açıksa yeni karar eskisinin yerini alır, değilse sana sorar. Senin yazdığın, onayladığın ya da sabitlediğin kayıtlarda ve her projede geçerli kurallarda bunu kendi başına yapmaz. |
| **İşler** | [Panoyu](#tüm-işler) günceller |
| **Hafta** | Biten haftanın cümlelerini yazar |
| **Bağlar** | [Atlas](#atlas) için çiftleri okur |
| **Kapaklar** | [Kapakları](#kapaklar) bulur ya da çizdirir |

Kayıtlarda, projelerde, işlerde ve kapaklarda yaptıkları nedeniyle birlikte günlükte yazar ve **Geri al** ile geri döner. Yanlış bir bağı atlasın içinden kaldırırsın. Senin yazdığın metni değiştirmez. Bilgisayar o saatte kapalıysa kaçanı açılınca bir kez yapar.

## Günün çizimi

Gece yarısından sonra seçtiğin yapay zekâ güne bakar: neyle ne kadar uğraştın, neye karar verdin, ne bitti, günün notu ve havası. Bir sahne tasarlar ve onu hareketli bir SVG olarak çizer. Kendini tekrarlamamak için son çizimlerini de görür. **Bugünü şimdi çiz** gece yarısını beklemez. Hiç çalışmadığın güne çizim yapılmaz.

**Eski günler de çizilir.** Bu iş için birini seçince Recollie eski konuşmalarının günlerini sırayla çizdirir, en yenisinden başlayarak. Geçmişin uzunsa bu, yapay zekâ aboneliğinden epey harcar. Durdurmak için **Hiç kimse** seçeneğini seç.

Bilgisayarında Chrome, Edge, Brave ya da Chromium varsa her çizim bir kez filme alınır, takvim böylece akıcı oynar. Hiçbiri yoksa çizimin kendisi oynar.

## Yedekler

**Her gün kendiliğinden bir yedek alınır**, denetlenir ve önceki dördünün yanına konur. **Ayarlar → Verin** ile birine dönersin. Şimdiki hafıza önce kenara konur. Bu yedekler şifreli değildir.

**Başka bilgisayar için yedek** tek bir dosyadır, parolası en az sekiz karakterdir. Şifrelidir; kayıtları, konuşmaları ve görselleri taşır, API anahtarlarını taşımaz. Parola olmadan kimse açamaz, biz de yardım edemeyiz.

**Markdown** kayıtlarını okunabilir dosyalar olarak verir, her projeye bir sayfa.

## Ajanlar

### Hangi ajanda ne çalışıyor

| Ajan | Konuşmaları okunur | Sorunca cevap alır | Kendiliğinden gelir | Denendi mi |
|---|---|---|---|---|
| <img src="assets/readme/agent-claude.svg" width="26" align="top" alt="">&nbsp; Claude Code | evet | evet | evet | gerçek kullanımda |
| <img src="assets/readme/agent-codex.svg" width="26" align="top" alt="">&nbsp; Codex, uygulama ve komut satırı | evet | evet | evet, `/hooks` ile onaylayınca | kanca yalnız testlerde |
| <img src="assets/readme/agent-cursor.svg" width="26" align="top" alt="">&nbsp; Cursor | evet | evet | evet | kanca yalnız testlerde |
| <img src="assets/readme/agent-copilot.svg" width="26" align="top" alt="">&nbsp; Copilot, VS Code ve komut satırı | evet | evet | evet | kanca yalnız testlerde |
| <img src="assets/readme/agent-antigravity.svg" width="26" align="top" alt="">&nbsp; Antigravity ve Gemini CLI | evet | evet | evet | kanca yalnız testlerde |
| <img src="assets/readme/agent-hermes.svg" width="26" align="top" alt="">&nbsp; Hermes | evet | evet | evet, onaylayınca; kendi kancaların varsa onlar kalır, bizimki eklenmez | kanca yalnız testlerde |
| <img src="assets/readme/agent-opencode.svg" width="26" align="top" alt="">&nbsp; OpenCode | evet | evet | evet, 1. sürümde; OpenCode 2'de bunun belgelenmiş bir yolu henüz yok | eklenti yalnız testlerde |
| <img src="assets/readme/agent-ollama.svg" width="26" align="top" alt="">&nbsp; Ollama | evet | [Recollie'nin kendi sohbetinde](#yerel-modelle-konuşmak) | evet, Recollie'nin kendi sohbetinde; Ollama'nın uygulamasında hayır | |

Denenmemiş olanlar, ajanların kendi belgelerine göre yazıldı. Biri sende çalışmazsa [bildir](https://github.com/alakyahya/recollie/issues). Hepsi **Ayarlar → Hafıza kendiliğinden gelsin** ile kapanır.

**Hafızayı alabilen ama konuşmaları okunmayanlar:** Claude Desktop, Windsurf, Cline, Roo Code, Kiro, Qwen Code ve LM Studio.

**Komut çalıştırabilen her ajan** [komut satırıyla](#komut-satırı) sorabilir.

Logolar [@lobehub/icons-static-svg](https://www.npmjs.com/package/@lobehub/icons-static-svg) paketinden gelir (MIT), sahiplerine aittir.

### Yerel modelle konuşmak

`ollama-chat.bat`, bilgisayarındaki bir modelle konuşma açar. Model her soruda hafızayı alır, konuşma da saklanır. İstersen model ve proje adı verirsin: `ollama-chat.bat qwen3:8b "Güve Atlası"`. `/bye` bitirir. macOS ve Linux'ta bunun yerine `.venv/bin/python scripts/ollama_chat.py` çalıştır.

Ollama'nın sohbet arayüzünü (`/api/chat`) kullanan programlar adres olarak `http://127.0.0.1:8790` kullanırsa aynısını alır. Bu, yalnız bu bilgisayarda çalışan modellerle olur, bulut modelleriyle olmaz.

## Verin sende kalır

Konuşmalar, kayıtlar ve dizinler bilgisayarındaki SQLite dosyalarında durur; servis yalnızca bu bilgisayardan gelen isteklere cevap verir. Günde bir kez GitHub'a en yeni sürümün numarası sorulur; seninle ilgili hiçbir şey gitmez, kendiliğinden bir şey kurulmaz, **Ayarlar** bölümünden kapatabilirsin.

Üç arka plan işi isteğe bağlıdır: projelerini bulmak, hafızayı düzenli tutmak ([Kâhya](#kâhya)) ve günlerini çizmek. Her birini kimin yapacağını sen seçersin; konuşmalarından alıntılar yalnızca seçtiğine gider:

| Kim | Nasıl ulaşılır | Sözlerin nereye gider |
|---|---|---|
| Claude | Claude Code oturumun ya da API anahtarı; anahtar varsa önce o kullanılır | Anthropic |
| Codex | Codex oturumun | OpenAI |
| Antigravity | Antigravity oturumun | Google |
| Ollama | Bilgisayarındaki bir model | Hiçbir yere; bulut modellerinden birini seçmediğin sürece |
| Hiç kimse | | Hafıza bunlar olmadan da çalışır |

- Ne gittiği işe göre değişir: konuşmalardan bölümler ve başlıkları, kayıtlar, işler. Çizim için günün notu ve ruh hâlin de gider. Proje kartı için Kâhya, projenin README dosyasının başını ve klasörünün en üstündeki en çok 40 dosya ve klasör adını da ekler.
- Seçtiğine ulaşılamazsa iş bekler, yerine başkası geçmez.
- Tanıdığı parolalar ve anahtarlar bu alıntılardan her durumda çıkarılır, hafızada saklamayı seçmiş olsan bile.
- Bu işler yapay zekâ aboneliğinden biraz harcar. Küçük yerel modeller daha zayıf ayıklar, çizimi ise pek beceremez.
- Recollie'nin bir ajana verdiği, o ajan mesajlarını nereye gönderiyorsa oraya gider; tıpkı ona yazdıkların gibi.

## Günlük kullanım

Komutlar Windows içindir ve Recollie klasöründe çalışır. macOS ve Linux'ta `.\.venv\Scripts\python.exe` yerine `.venv/bin/python`, `\` yerine `/` yaz.

| Ne istiyorsun | Nasıl |
|---|---|
| Açmak | Başlat menüsünde ya da programlarının arasında **Recollie** ya da <http://127.0.0.1:8790> |
| Güncellemek | Kurulum komutunu yeniden çalıştır. Kayıtlar, ayarlar ve bağlantılar kalır. Yeni sürüm çıkınca Recollie haber verir. |
| Önceki sürüme dönmek | `.\.venv\Scripts\python.exe scripts\setup.py --back`. Bir daha çalıştırırsan yeni sürüm geri gelir. |
| Cevapları değiştirmek | **Ayarlar** ya da `install.bat` |
| Eski bir güne dönmek | **Ayarlar → Verin**: günlük yedeklerden birini seç |
| Haftanı görmek | **Geçmiş → Haftanın özeti** |
| İlgisiz bir kaydı susturmak | **Hafıza → Kendiliğinden** |
| Bütün ajanlara bir şey öğretmek | **Hafıza** sayfasının üstündeki alan |
| Bir projeyi ya da klasörü dışarıda bırakmak | **Ayarlar → Gizlilik** |
| Her şeyi başka bilgisayara taşımak | **Ayarlar → Verin → Yedek al** |
| Dil eklemek | [docs/LANGUAGES.md](docs/LANGUAGES.md). Türkçe ve İngilizce hazır gelir; başka bir dil, ajanının yazabileceği tek bir dosyadır. |
| Başlatmak, durdurmak | `start.bat`, `stop.bat`; macOS ve Linux'ta `./start.sh`, `./stop.sh` |
| Çalışıyor mu diye bakmak | `.\.venv\Scripts\python.exe scripts\setup.py --check` |
| Ajanları bağlamak, ayırmak | `.\.venv\Scripts\python.exe scripts\connect.py`, ayırmak için `--remove`. `claude,codex` gibi adlar yazarsan yalnız onlar için yapılır. |
| Kaldırmak | `uninstall.bat` ya da `./uninstall.sh`. Klasörü sen silene kadar kayıtların durur. |

## Anlamla arama

Kayıtlar kelimeleriyle bulunur. Bilgisayarında [Ollama](https://ollama.com) varsa anlamlarıyla da bulunabilir: "authorization" diye sorulunca kullanıcı yetkileri hakkındaki karar da çıkar. Kurulum bunu önerir, sonradan **Ayarlar → Anlama göre de ara** modeli tek tıkla indirir (`embeddinggemma`, yaklaşık 620 MB).

Model ekran kartını değil işlemciyi kullanır, kayıtların ve soruların bilgisayarından çıkmaz. Model yoksa arama kelimelerle sürer.

## Ajanların araçları

Ajanlar [MCP](https://modelcontextprotocol.io) ile bağlanır.

| Araç | Ne işe yarar |
|---|---|
| `memory_context` | Bir iş için ilgili kayıtlar |
| `memory_session_open`, `memory_session_close` | Aynısı, bir oturuma bağlı ve açık işlerle birlikte |
| `memory_note` | Kaynağıyla tek kayıt |
| `memory_find_evidence` | Bir alıntının birebir geçtiği mesajı bulur |
| `memory_record` | Kararı kanıtıyla kaydeder |
| `memory_source` | Bir kaynağın çevresindeki birkaç mesaj |
| `memory_history_search` | Eski konuşmalarda arama |
| `memory_status`, `memory_refresh` | Toplayıcının durumu, ya da yeniden bakmasını istemek |

Ayrıntıları [docs/AGENT-PROTOCOL-v2.md](docs/AGENT-PROTOCOL-v2.md) anlatır. Recollie'nin içi hakkında daha fazlası [docs/AYRINTILAR.md](docs/AYRINTILAR.md) dosyasındadır.

## Komut satırı

```powershell
.\.venv\Scripts\python.exe scripts\memory_cli.py context --project "Güve Atlası" "Haritayı nasıl gösteriyoruz?"
```

`--project` verilmezse sorunun içinde adı geçen proje kullanılır. Hiçbiri ya da birden fazlası geçiyorsa bütün projelere bakılır.

| `memory_cli.py` komutu | Ne işe yarar |
|---|---|
| `context [--project "proje"] "soru"` | Bir iş için kayıtlar |
| `session-open <id> <proje> <soru>`, `session-close <id>` | Aynısı, bir oturuma bağlı |
| `health` | Servis cevap veriyor mu |
| `scan` | Yeni konuşmalara şimdi bakar |
| `sources` | Nereler okunuyor |

<details>
<summary><b>Kurulumun seçenekleri</b></summary>

Seçenek vermezsen `setup.py` sorar. `--yes` ile alışılmış cevapları alır; her cevabı baştan da verebilirsin.

| `setup.py` seçeneği | Ne işe yarar |
|---|---|
| `--who` | Bu bilgisayarda ne olduğunu gösterir |
| `--agents`, `--others` | Okunup bağlanacak ajanlar, yalnız hafızayı alacak uygulamalar |
| `--ai` | Arka plan işlerini kim yapsın: tek bir ad ya da `projects=`, `steward=`, `drawing=` |
| `--secrets hide` ya da `keep` | Parolalar ve anahtarlar |
| `--meaning yes` ya da `no` | Anlamla arama |
| `--language`, `--name` | Dil ve Recollie'nin sana nasıl sesleneceği |
| `--folders` | Dosyaları da bulunacak çalışma klasörleri |
| `--port` | 8790 yerine başka bir port |
| `--autostart yes` ya da `no` | Bilgisayarda oturum açınca başlasın mı |
| `--no-start`, `--no-browser` | Servisi başlatma, tarayıcıyı açma |
| `--install`, `--sign-in` | Eksik programı kurar, oturum açma penceresini açar |
| `--check`, `--back`, `--uninstall` | Denetler, önceki sürüme döner, kaldırır |

</details>

## Dosyalar ve klasörler

Her şey tek klasörde, kullanıcı klasöründeki `Recollie` içindedir.

| Yer | İçinde ne var |
|---|---|
| `data/gabios.sqlite` | Kayıtlar, konuşmalar, çizimler ve günlük |
| `data/files.sqlite`, `data/calendar.sqlite` | Dosya aramasının ve takvimin listeleri; yeniden oluşturulabilir |
| `data/conversation-copies/` | Her konuşmanın veritabanı dışındaki kopyası |
| `data/automatic-backups/` | Günlük yedekler, başka klasör seçmediysen |
| `data/before-restore-…/` | Bir yedeğe dönmeden ya da yedek açmadan önceki hafızan |
| `data/day-art/`, `data/day-covers/`, `data/project-covers/` | Filmler ve görseller |
| `data/settings.json` | Cevapların |
| `data/service.log` | Servisin yazdıkları |
| `data/anthropic-api-key.txt` | Verdiysen API anahtarın |
| `backups/` | Ajan ayarlarının değişmeden önceki hâli ve programın önceki sürümleri |

Güncelleme `data/` ve `backups/` klasörlerinin yerine yenisini koymaz. `RECOLLIE_HOME` ve `RECOLLIE_PORT` başka bir veri klasörü ve port belirler.

## Sınırlar

- **Tek kişi, tek bilgisayar.** Hesap, ekip ya da eşitleme yoktur. Yedek dosyası her şeyi taşır ama iki hafızayı birleştirmez: açınca şimdikinin yerine geçer, şimdiki kenara konur.
- **Kendi programlarından korumaz.** Veritabanı şifreli değildir. Kullanıcı hesabına giren okuyabilir.
- **Önce Windows.** macOS ve Linux pek denenmedi.
- **Kancaların çoğu yalnız testlerde çalıştı**, gerçek kullanımda değil: Codex, Cursor, Copilot, Antigravity, Hermes ve OpenCode.
- **Kaçırdığı olur.** Sınavda uyan kayıt %58 oranında kendiliğinden geldi; hafıza gerektirmeyen mesajların %6'sında da araya girdi.
- **Yapay zekâ yanılabilir.** Kâhya'nın yaptıklarının çoğu günlükte yazar ve geri alınır ama her yanlış göze çarpmaz.
- **Ajanın bu bilgisayarda saklamadığı konuşmalar** okunamaz, örneğin bir web sitesindeki sohbetler.
- **Görseller okunmaz.** PDF'ten yalnız metin alınır.

## Sorun giderme

| Ne görüyorsun | Ne işe yarar |
|---|---|
| Sayfa açılmıyor | `start.bat`, sonra `setup.py --check`. Nedeni `data/service.log` içinde yazar. |
| Ajan hiçbir şey bilmiyor | Yeni bir konuşma aç, "Bu projeyi Recollie'ye sor" de. Sonra **Ayarlar → Ajanların** bölümüne bak. |
| Codex'e kendiliğinden gelmiyor | `/hooks` yaz, Recollie'nin iki kancasını onayla |
| Proje, iş ya da çizim yok | **Ayarlar → Arka plandaki işler** bölümünde birini seç. Oturumun kapandıysa orada yazar. |
| Yeni bir konuşma görünmüyor | İki dakika bekle, sonra **Perde arkası → Kaynaklar** sayfasına bak |
| Konuşma yanlış projede | Konuşmayı aç, projesini değiştir |
| Bir kayıt gereksiz yere geliyor | **Hafıza → Kendiliğinden → İlgisizdi** |
| Güncellemeden sonra bir şey bozuldu | `setup.py --back` |
| Kâhya yanlış yaptı | **Perde arkası → Kâhya → Geri al** |

Bunlar yetmezse [bize yaz](https://github.com/alakyahya/recollie/issues). Günlükten özel bir şey paylaşma.

## Sık sorulanlar

**Ücretli mi?** Hayır. Recollie ücretsiz ve MIT lisanslı. Arka plan işleri zaten olan yapay zekâ aboneliğini ya da bilgisayarındaki bir modeli kullanır.

**Yapay zekâ seçmeden çalışır mı?** Evet. Okuma, kayıtlar, arama ve ajanlara verme sürer. O zaman projeler, konuşma yaptığın klasörlerden çıkar; Kâhya ve çizim olmaz.

**Hafızayı benim mi doldurmam gerekir?** Hayır. Bilgisayarında zaten duran konuşmalarla başlar. Kural ve iş eklemek istersen her zaman ekleyebilirsin.

**Bir ajan uydurma bir şey yazabilir mi?** Birebir alıntı göstermeden kayıt yazamaz. Açıkça senin kararın olmayan, incelemeni bekler.

**Bir şeyi nasıl geri çıkarırım?** Kaydı **Unut** ile, konuşmayı **Hafızadan tamamen çıkar** ile, bütün bir projeyi ya da klasörü **Ayarlar → Gizlilik** bölümünden.

**Ajanımı yavaşlatır mı?** Ölçümümüzde 732 kayda bakması 47 milisaniye sürdü. Servis zamanında cevap vermezse ajan onsuz devam eder.

**Bırakmak istersem?** Kayıtlarını Markdown olarak al, `connect.py --remove` ile ajanları ayır, klasörü sil.

## Dosyayı doğrulamak

Kurulum, indirdiği Recollie paketini açmadan önce SHA-256 özetiyle karşılaştırır. 3.1.0 sürümünden itibaren yayın dosyaları derlendikleri yerde imzalanır da. [GitHub komut satırıyla](https://cli.github.com) bir dosyanın gerçekten bu depodan çıktığını görebilirsin:

```sh
gh attestation verify recollie.zip --repo alakyahya/recollie
```

## Nasıl çalışır

```text
ajan geçmişleri  ->  toplayıcı  ->  arşiv ve arama dizini
                                          |
                                 mesajlarından çıkan adaylar
                                          |
                                 ayıklama, belirsizse senin incelemen
                                          |
her ajan  <-  MCP ya da komut satırı  <-  onaylı kayıtlar
```

Servis Python ile yazılı (FastAPI, tam metin aramalı SQLite). Arayüz React 19 kullanır, esbuild ile derlenir.

## Geliştirme

Kaynak koddan kurulumda arayüz orada derlenir; bunun için [Node.js 20+](https://nodejs.org/) gerekir. Gerisini `install.bat` yapar.

```powershell
pnpm install
pnpm build
.\.venv\Scripts\python.exe -m unittest discover -s tests -t . -p "test_*.py"
```

`python demo/make.py` uydurma bir hikâyeden `release/demo` içine örneği hazırlar, `node demo/readme.mjs` bu sayfadaki görüntüleri onun içinde çeker. `pnpm start` servisi açık pencerede çalıştırır. `python scripts/package.py` yayın arşivlerini ve özetlerini hazırlar, `sh tests/from_web.sh <klasör>` onları internetten indirilmiş gibi kurar.

Recollie'nin 3. sürümden önceki adı GabiOS'tu. Eski kurulumun verileri yerinde kalır, `GABIOS_` değişkenleri çalışmaya devam eder. Obsidian için yazılan Markdown sayfalarının klasörü artık ne yazılır ne okunur; kayıtların kendisi veritabanındadır.

## Teşekkürler

[avenoxbeyin](https://github.com/avenoxai/avenoxbeyin) projesinin arama sınavını herkese açık paylaşan (MIT) [Avenox](https://github.com/avenoxai)'a teşekkür ederiz. Recollie'nin zayıf yanlarını o sorularla gördük; [Ölçtük](#ölçtük) bölümünde doğru kaydı bulmayla ilgili bütün sayılar o sorulardan çıktı.

## Lisans

[MIT](LICENSE)

`assets/agents` içindeki ajan logoları bunun dışındadır. [@lobehub/icons-static-svg](https://www.npmjs.com/package/@lobehub/icons-static-svg) 1.107.0 paketinden gelirler (MIT) ve sahiplerine aittir.
