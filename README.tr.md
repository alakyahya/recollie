<p align="center">
  <a href="https://alakyahya.github.io/recollie/tr/"><img src="assets/readme/banner.tr.gif" width="100%" alt="Recollie. Claude Code’a söyle, Codex bilsin. Bütün ajanlarına tek sadık dost."></a>
</p>

<h3 align="center">
  <a href="https://alakyahya.github.io/recollie/tr/">Örneği dene</a> &nbsp;·&nbsp;
  <a href="#kurulum">Kur</a> &nbsp;·&nbsp;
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

---

**Bir ajana söylediğini ötekine yeniden anlatma.**

Recollie; Claude Code, Codex, Cursor ve diğer ajanların için tek hafıza. Bilgisayarında zaten duran konuşmaları okur, yani sıfırdan değil geçmiş kararlarınla başlar.

Her kayıt, çıktığı mesajı alıntılar; ajanın tahmini senin kararın yerine geçmez. Hepsi bilgisayarındaki dosyalarda durur, hangi ajanın ne bildiğini görürsün.

Sana da bir yer açar: ajanlara söylediğin her şeyin aranabilir arşivi, her proje için bir pano ve her günü kendi çizimiyle duran bir takvim.

## Nasıl görünür

**Her ajanın gözünden bak.** Codex'e ne verildi, Claude neyi henüz bilmiyor, bu kayıt hangi mesajdan çıktı? Yanlış olanı düzelt ya da hepsine birden bir şey öğret.

<p align="center"><img src="assets/readme/memory.tr.gif" width="100%" alt="Hafıza sayfası: Codex ve Claude seçilince her birine ne verildiği görünüyor, kayıt çıktığı cümleyle açılıyor"></p>

**Yeniden bul.** Hangi ajana söylemiş olursan ol, tek arama kararlara, konuşmalara, projelere, işlere ve dosyalara bakar.

<p align="center"><img src="assets/readme/search.tr.gif" width="100%" alt="Bir kelime yazınca karar, konuşma, proje ve iş birlikte bulunuyor"></p>

**Her günün kendi çizimi olur.** Takvim o gün neyle uğraştığını ve bundan ne öğrenildiğini gösterir.

<p align="center"><img src="assets/readme/history.tr.gif" width="100%" alt="Takvim: küçük çizimli günlere tıklanıyor, sonra biri açılıyor"></p>

<p align="center"><sub>Görüntülerdeki kişi ve projeler uydurmadır. <a href="https://alakyahya.github.io/recollie/tr/">Aynı örnekte sen de dolaşabilirsin</a>; kurulum gerekmez.</sub></p>

## Ne yapar

- **Tek hafıza, çok ajan.** Ajanlar [MCP](https://modelcontextprotocol.io) ile ya da küçük bir komutla bağlanır.
- **Kısa cevaplar.** Bağlam varsayılan olarak yaklaşık 1.800 tahmini tokenı geçmez, ajanın penceresini doldurmaz.
- **Ne demek istediğini anlar.** Bilgisayarındaki küçük bir modelle, “authorization” diye sorulunca kullanıcı yetkileri hakkındaki karar da bulunur. Ollama kullanıyorsan [açabilirsin](#anlamla-arama).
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
.\.venv\Scripts\python.exe scripts\memory_cli.py context --project "proje" "görev"
```

`--project` verilmezse sorunun içinde adı geçen proje kullanılır. Hiçbiri ya da birden fazlası geçiyorsa bütün projelere bakılır.

### Anlamla arama

Kayıtlar kelimeleriyle bulunur. Bilgisayarında [Ollama](https://ollama.com) çalışıyorsa anlamlarıyla da bulunabilir:

```sh
ollama pull embeddinggemma
```

Başka bir şey yapman gerekmez; Recollie modeli (yaklaşık 620 MB) kendisi fark eder. Model ekran kartını değil işlemciyi kullanır, kayıtların ve soruların bilgisayarından çıkmaz. Model yoksa arama kelimelerle sürer. Ollama kapalıyken Recollie'nin onu başlatmasını istersen `data/settings.json` dosyasına `"meaning": true` yaz; `false` anlamla aramayı kapatır.

### İndirdiğin dosyayı doğrulamak

Kurulum, indirdiği Recollie paketini açmadan önce SHA-256 özetiyle karşılaştırır. 3.1.0 sürümünden itibaren yayın dosyaları derlendikleri yerde imzalanır da. [GitHub komut satırıyla](https://cli.github.com) bir dosyanın gerçekten bu depodan çıktığını görebilirsin:

```sh
gh attestation verify recollie.zip --repo alakyahya/recollie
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

`python demo/make.py` uydurma bir hikâyeden `release/demo` içine örneği hazırlar, `node demo/readme.mjs` bu sayfadaki görüntüleri onun içinde çeker. `pnpm start` servisi açık pencerede çalıştırır. `python scripts/package.py` yayın arşivlerini ve özetlerini hazırlar, `sh tests/from_web.sh <klasör>` onları internetten indirilmiş gibi kurar.

Recollie'nin 3. sürümden önceki adı GabiOS'tu. Eski kurulumun verileri yerinde kalır, `GABIOS_` değişkenleri çalışmaya devam eder. Obsidian için yazılan Markdown sayfalarının klasörü artık ne yazılır ne okunur; kayıtların kendisi veritabanındadır.

## Lisans

[MIT](LICENSE)
