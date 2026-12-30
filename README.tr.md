<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo-on-dark.svg">
    <img src="assets/logo.svg" alt="Recollie" width="440">
  </picture>
</p>

<p align="center"><strong>Bütün ajanlarına tek sadık dost.</strong></p>

<p align="center">
  Claude Code, Codex, Cursor, Copilot, Antigravity, OpenCode, Hermes ve Ollama için ortak, yerel hafıza.<br>
  Birine söyle, hepsi bilsin.
</p>

<p align="center"><a href="https://alakyahya.github.io/recollie/"><strong>Örneğe göz at</strong></a>, kurulum gerekmez (İngilizce)</p>

<p align="center"><a href="README.md">English</a> · Türkçe</p>

---

Bir kararını Claude Code'a anlatırsın, bir saat sonra Codex aynı şeyi yeniden sorar. Recollie bunu çözer.

Ajanlarının bilgisayarında zaten tuttuğu konuşma geçmişini okur; kalıcı kararları, kuralları ve tercihleri ayıklar, işe hangi ajan başlarsa ona ilgili olanları verir. Her kayıt, çıktığı mesaja bağlıdır.

Sana da bir yer açar: ajanlara söylediğin her şeyin aranabilir arşivi, her proje için bir pano ve her günü kendi çizimiyle duran bir takvim.

## Ne yapar

- **Tek hafıza, çok ajan.** Ajanlar [MCP](https://modelcontextprotocol.io) ile ya da küçük bir komutla bağlanır.
- **Kısa cevaplar.** Bağlam varsayılan olarak yaklaşık 1.800 tahmini tokenı geçmez, ajanın penceresini doldurmaz.
- **Tahmin değil, kanıt.** Ajan, dayandığı mesajı birebir göstermeden kayıt yazamaz. Belirsiz olanlar incelemeyi bekler.
- **Senin sözün geçer.** Bir betiğin, zamanlanmış bir işin ya da başka bir ajanın yazdığı şey senin kararın sayılmaz.
- **Projelerini bulur.** Konuşmalar, yapıldıkları klasöre göre değil, ne hakkında olduklarına göre projelere ayrılır. Her projenin bir kapağı vardır: hazır olanı, kendi yazın, projeye özel bir çizim ya da kendi görselin veya GIF'in.
- **Hangi ajan ne biliyor, görürsün.** Hafızaya tek bir ajanın gözünden bakar, yanlış olanı düzeltirsin.
- **İstemediğin dışarıda kalır.** Bir proje, klasör ya da tek bir konuşma hiç okunmayabilir. Şifreler ve anahtarlar, sen aksini seçmedikçe kaydedilmeden önce çıkarılır.
- **Seninle taşınır.** Şifreli tek bir yedek dosyası her şeyi başka bir bilgisayara götürür.
- **Geri alınır.** Kendiliğinden verilen her karar görülebilir ve geri alınabilir.
- **Senin dilin.** Arayüz Türkçe ve İngilizce gelir. Başka her dil tek bir dosyadır; ajanın kurulum sırasında yazabilir.
- **Bağlamaz.** Kayıtlarını istediğin an, her projeye bir sayfa olacak şekilde Markdown olarak alabilirsin.

## Verin sende kalır

Konuşmalar, kayıtlar ve dizinler bilgisayarındaki SQLite dosyalarında durur; servis yalnızca bu bilgisayardan gelen isteklere cevap verir.

Üç arka plan işi isteğe bağlıdır: projelerini bulmak, kayıtları düzenlemek (Kâhya) ve günün çizimi. Her birini kimin yapacağını sen seçersin; konuşmalarından alıntılar yalnızca seçtiğine gider:

| Kim | Nasıl ulaşılır | Sözlerin nereye gider |
|---|---|---|
| Claude | Claude Code oturumun; ek seçenek olarak API anahtarı | Anthropic |
| Codex | Codex oturumun | OpenAI |
| Antigravity | Antigravity oturumun | Google |
| Ollama | Bilgisayarındaki bir model | Hiçbir yere; bulut modellerinden birini seçmediğin sürece |
| Hiç kimse | | Hafıza bunlar olmadan da çalışır |

Seçtiğine ulaşılamazsa iş bekler, yerine başkası geçmez. Seçimini **Ayarlar** bölümünden istediğin an değiştirebilirsin. Küçük yerel modeller daha zayıf ayıklar, çizimi ise pek beceremez.

## Kurulum

64 bit Windows 10 ya da 11, macOS veya Linux yeter; Python, Node ve yönetici izni gerekmez. Recollie Windows'ta geliştirildi ve kullanılıyor. macOS ve Linux desteği yeni, henüz çok bilgisayarda denenmedi; çalışmayan bir şey görürsen [bildir](https://github.com/alakyahya/recollie/issues).

**Ajanına kurdur.** Claude Code, Codex ya da komut çalıştırabilen başka bir ajana şunu yaz:

```text
https://github.com/alakyahya/recollie/blob/main/AGENT-INSTALL.md dosyasını oku ve Recollie'yi bu bilgisayara kur.
```

Bilgisayarında ne olduğuna bakar, bulduklarını sayar; hangi ajanların bağlanacağını, şifre ve anahtarların saklanıp saklanmayacağını ve arka plan işlerini kimin yapacağını sorar. Dilin yoksa önce arayüzü çevirir. Seçtiğin program kurulu değilse kurmayı önerir ve giriş ekranını açar.

**Ya da tek komut.** Aynı soruları terminalde cevaplarsın. Windows'ta PowerShell'e yapıştır:

```powershell
irm https://github.com/alakyahya/recollie/releases/latest/download/install.ps1 | iex
```

macOS ve Linux'ta:

```sh
curl -fsSL https://github.com/alakyahya/recollie/releases/latest/download/install.sh | sh
```

**Ya da elle.** [Sürümler](https://github.com/alakyahya/recollie/releases) sayfasından `recollie.zip` dosyasını indir, aç ve `install.bat` dosyasına çift tıkla. macOS ve Linux'ta `recollie.tar.gz` dosyasını indirip `./install.sh` çalıştır.

Her şey tek klasöre, kendi kullanıcı klasöründeki `Recollie` klasörüne kurulur. Çalışma klasörü seçmen gerekmez; konuşmalar, ajanlarının onları sakladığı yerde bulunur. Kurulum, seçtiğin ajanları bağlar, servisi açar ve çalıştığını denetler. Ajan ayarları değişmeden önce yedeklenir. İlk açılışta geçmişin okunur; bu birkaç dakika sürebilir.

| Ne istiyorsun | Nasıl |
|---|---|
| Açmak | Başlat menüsünde ya da programlarının arasında **Recollie** ya da <http://127.0.0.1:8790> |
| Güncellemek | Aynı komutu yeniden çalıştır. Kayıtlar, ayarlar ve bağlantılar kalır. |
| Cevapları değiştirmek | **Ayarlar** ya da `install.bat` |
| Her şeyi başka bilgisayara taşımak | **Ayarlar** içindeki şifreli yedek |
| Dil eklemek | [docs/LANGUAGES.md](docs/LANGUAGES.md) |
| Başlatmak, durdurmak | `start.bat`, `stop.bat`; macOS ve Linux'ta `./start.sh`, `./stop.sh` |
| Çalışıyor mu diye bakmak | `.\.venv\Scripts\python.exe scripts\setup.py --check` |
| Ajanları bağlamak, ayırmak | `.\.venv\Scripts\python.exe scripts\connect.py`, ayırmak için `--remove` |
| Kaldırmak | `uninstall.bat` ya da `./uninstall.sh`. Klasörü sen silene kadar kayıtların durur. |

Ollama konuşmaları da toplanır. Komut çalıştırabilen her ajan bağlam isteyebilir:

```powershell
.\.venv\Scripts\python.exe scripts\memory_cli.py context "proje ve görev"
```

### Ajanların araçları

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

Servis Python ile yazılı (FastAPI, tam metin aramalı SQLite). Arayüz React 19 kullanır, esbuild ile derlenir. Ayrıntılar: [docs/AYRINTILAR.md](docs/AYRINTILAR.md).

## Geliştirme

Kaynak koddan kurulumda arayüz orada derlenir; bunun için [Node.js 20+](https://nodejs.org/) gerekir. Gerisini `install.bat` yapar.

```powershell
pnpm install
pnpm build
.\.venv\Scripts\python.exe -m unittest discover -s tests -t . -p "test_*.py"
```

`python demo/make.py` uydurma bir hikâyeden `release/demo` içine örneği hazırlar. `pnpm start` servisi açık pencerede çalıştırır. `python scripts/package.py` yayın arşivini hazırlar.

Recollie'nin 3. sürümden önceki adı GabiOS'tu. Eski kurulumun verileri yerinde kalır, `GABIOS_` değişkenleri çalışmaya devam eder. Obsidian için yazılan Markdown sayfalarının klasörü artık ne yazılır ne okunur; kayıtların kendisi veritabanındadır.

## Lisans

[MIT](LICENSE)
