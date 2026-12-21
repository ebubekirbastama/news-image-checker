# News Image Checker

<p align="center">
  <strong>Haber siteleri, bloglar ve içerik platformlarındaki kapak görsellerini XML sitemap üzerinden denetleyin.</strong>
</p>

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.12%2B-3776AB?style=for-the-badge&logo=python&logoColor=white">
  <img alt="PySide6" src="https://img.shields.io/badge/Arayüz-PySide6-41CD52?style=for-the-badge&logo=qt&logoColor=white">
  <img alt="Async HTTP" src="https://img.shields.io/badge/HTTP-httpx%20%2F%20asyncio-2563EB?style=for-the-badge">
  <img alt="Lisans" src="https://img.shields.io/badge/Lisans-MIT-green?style=for-the-badge">
</p>

[🇬🇧 English documentation](README.md) · [Releases](https://github.com/ebubekirbastama/news-image-checker/releases) · [Hata bildir](https://github.com/ebubekirbastama/news-image-checker/issues)

## Proje hakkında

**News Image Checker**, haber siteleri, bloglar ve diğer içerik platformlarında eksik, bozuk veya erişilemeyen kapak görsellerini tespit etmek için geliştirilmiş çok platformlu bir masaüstü uygulamasıdır. XML sitemap dosyalarından makale adreslerini toplar, sayfalardaki görsel meta verilerini ve HTML etiketlerini inceler, bulunan görsel kaynağını doğrular ve sonuçları filtrelenebilir bir tabloda gösterir.

Editörler, gazeteciler, yayıncılar, web yöneticileri ve SEO ekipleri için tasarlanmıştır. Tarama ve sonuç işleme yerel bilgisayarda yapılır; hesap veya API anahtarı gerekmez.

## 🧰 Teknoloji kartları

| Teknoloji | Projedeki görevi |
| --- | --- |
| **Python 3.12+** | Uygulamanın ana programlama dili |
| **PySide6 / Qt** | Masaüstü kullanıcı arayüzü |
| **asyncio** | Eş zamanlı tarama ve iptal yönetimi |
| **httpx** | Asenkron HTTP istekleri, yönlendirmeler ve timeout |
| **Beautiful Soup 4** | HTML ayrıştırma ve görsel meta verisi bulma |
| **SoupSieve** | CSS seçicilerini doğrulama ve uygulama |
| **Pillow** | Raster görsel doğrulama |
| **ElementTree** | XML sitemap ve SVG ayrıştırma |
| **openpyxl** | XLSX dışa aktarma |
| **csv** | UTF-8 CSV dışa aktarma |

## ✨ Özellikler

- **Sitemap tarama:** XML sitemap index, iç içe sitemap, URL seti ve gzip sıkıştırılmış sitemap desteği.
- **Tekrarlı URL kontrolü:** Aynı sitemap ve makale adreslerinin tekrar taranmasını önleme.
- **Otomatik görsel tespiti:** Open Graph, Twitter Card, `image_src`, schema image metaverisi ve article/main görsel etiketlerini inceleme.
- **Özel CSS seçici:** Belirli bir CMS veya tema için otomatik tespit yerine özel seçici kullanma (ör. `.post-image img`).
- **Lazy-load desteği:** `data-src`, `data-lazy-src`, `data-original`, `data-srcset` ve `srcset` gibi yaygın alanları okuma.
- **Görsel doğrulama:** İndirilen raster görsel verisini ve SVG XML yanıtlarını kontrol etme.
- **Dört sonuç durumu:** `Valid`, `Missing image`, `Broken image`, `Unverified`.
- **Canlı masaüstü sonuçları:** Eş zamanlı işçiler, ilerleme göstergesi, sayaçlar, sıralama ve durum filtreleri.
- **Güvenli iptal:** Devam eden işlemleri durdururken tamamlanmış sonuçları koruma.
- **Dışa aktarma:** O anda görüntülenen filtrelenmiş satırları CSV (UTF-8 BOM) veya Excel (XLSX) olarak kaydetme.
- **Yerel tercihler:** Tarama ayarlarını Qt ayar deposunda saklama.
- **Tanılama kayıtları:** Başlangıç ve uygulama hataları için yerel log dosyası.

## 📁 Proje yapısı

```text
news-image-checker/
├── app/
│   ├── app.py              # PySide6 masaüstü arayüzü, modeller ve thread'ler
│   ├── scanner.py          # Asenkron sitemap tarama ve görsel doğrulama
│   ├── exports.py          # CSV/XLSX dışa aktarma yardımcıları
│   ├── launch.py           # Başlatma noktası ve yerel hata kayıtları
│   ├── requirements.txt    # Python bağımlılıkları
│   └── tests/
│       ├── test_app.py     # Tarayıcı ve dışa aktarma testleri
│       └── test_ui.py      # Masaüstü arayüz testleri
├── .gitignore
├── CHANGELOG.md
├── LICENSE
├── README.md
└── README.tr.md
```

## Gereksinimler

- Python **3.12 veya üzeri**
- Windows, macOS veya Linux
- Denetlenecek sitemap, makale sayfaları ve görsel sunucularına internet erişimi
- PySide6 arayüzü için grafik masaüstü oturumu

Linux üzerinde Qt için dağıtıma özgü ekran ve grafik kütüphaneleri gerekebilir.

## 🚀 Kurulum

### 1. Depoyu klonlayın

```bash
git clone https://github.com/ebubekirbastama/news-image-checker.git
cd news-image-checker
```

### 2. Sanal ortam oluşturun ve etkinleştirin

**Windows PowerShell**

```powershell
python -m venv .venv
.venv\\Scripts\\Activate.ps1
```

**macOS / Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Bağımlılıkları yükleyin

```bash
python -m pip install --upgrade pip
python -m pip install -r app/requirements.txt
```

### 4. Uygulamayı başlatın

```bash
python app/launch.py
```

macOS/Linux ortamınızda Python 3 komutu `python3` ise komutlarda onu kullanın.

### Windows taşınabilir sürüm

Taşınabilir Windows paketi yayımlandığında [Releases](https://github.com/ebubekirbastama/news-image-checker/releases) sayfasındaki ZIP dosyasını indirin, arşivin **tamamını** çıkarın ve `NewsImageChecker.exe` dosyasını çalıştırın. Paketteki diğer dosyaları EXE'den ayırmayın. Paketlenmiş sürüm için ayrıca Python kurulumu gerekmez.

EXE dijital olarak imzalanmış değildir. İndirilen çalıştırılabilir dosyaları açmadan önce kaynağı ve yayıncıyı doğrulayın; çalıştırmak için Windows güvenlik ayarlarını devre dışı bırakmayın.

## ▶️ Kullanım

1. Uygulamayı `python app/launch.py` komutuyla başlatın.
2. `https://example.com/sitemap.xml` gibi tam sitemap adresini girin.
3. Otomatik görsel tespiti için **Image selector** alanını boş bırakın veya sitenin kapak görseline uygun CSS seçiciyi yazın.
4. Maksimum sayfa sayısını, eş zamanlı işçi sayısını, istek gecikmesini ve zaman aşımını ayarlayın.
5. Tanımadığınız bir siteyi denetlerken düşük sayfa limiti ve kontrollü eş zamanlılıkla başlayın.
6. **Start scan** düğmesine basın. Sayfalar kontrol edildikçe sonuçlar tabloya eklenir.
7. Durum filtresinden eksik/bozuk görselleri, doğrulanamayan sayfaları, geçerli görselleri veya tüm sonuçları seçin.
8. Makale ya da görsel URL'sini çift tıklayarak açın. Sağ tıklama menüsünden URL veya hücreyi açabilir/kopyalayabilirsiniz.
9. Görüntülenen filtrelenmiş sonuçları **Export CSV** veya **Export Excel** ile kaydedin.

### Tarama ayarları

| Ayar | Açıklama |
| --- | --- |
| Sitemap URL | Başlangıç XML sitemap veya sitemap index adresi |
| Concurrent workers | Sayfa işçisi sayısı; arayüzde 1–50 arası |
| Request delay | Her HTTP isteğinden önce uygulanan gecikme |
| Request timeout | HTTP yanıtı için beklenecek en uzun süre |
| Maximum pages | Makale URL sınırı; `0` sınırsız anlamına gelir |
| Image selector | Otomatik seçici listesinin yerine kullanılan isteğe bağlı CSS seçici |

### Sonuç durumları

| Durum | Anlamı |
| --- | --- |
| **Valid** | Seçilen HTTP(S) kaynağı raster görsel veya SVG doğrulamasından geçti. |
| **Missing image** | Tespit kurallarına uyan kullanılabilir HTTP(S) görsel adresi bulunamadı. |
| **Broken image** | Görsel adresi 404/410 döndürdü veya yanıt geçerli görsel verisi içermedi. |
| **Unverified** | Erişim engeli, zaman aşımı veya sunucu hatası gibi nedenlerle sayfa/görsel güvenilir biçimde kontrol edilemedi. |

## 🔍 Çalışma akışı

```text
Sitemap adresi
    |
    v
XML / gzip sitemap dosyasını oku
    |
    +--> İç içe sitemap index dosyalarını takip et
    |
    v
Makale adreslerini topla ve tekrarları ayıkla
    |
    v
Makale HTML sayfalarını eş zamanlı indir
    |
    v
Görsel adayını bul
(Open Graph / Twitter / HTML / özel CSS)
    |
    v
Görseli indir ve doğrula
(raster veri / SVG XML)
    |
    v
Sonucu sınıflandır ve arayüze aktar
    |
    +--> Filtrele / sırala / URL aç
    |
    +--> Görünen satırları CSV veya XLSX'e aktar
```

Tarama motoru masaüstü arayüzünden ayrı tutulmuştur. Böylece asenkron tarama mantığı sahte HTTP yanıtlarıyla test edilebilir. Aynı tarama sırasında aynı görsel URL'sine yapılan başvurular tek doğrulama görevini paylaşır.

## Geliştirme ve testler

Bağımlılıkları yükledikten sonra testleri depo kök dizininden çalıştırın:

```bash
python -m unittest discover -s app/tests -v
```

Testler canlı web sitelerini taramak yerine kontrollü/sahte HTTP yanıtları ve yerel test verileri kullanır.

## Loglar ve sorun giderme

Uygulama tanılama kayıtlarını yerel diske yazar:

| Platform | Log konumu |
| --- | --- |
| Windows | `%LOCALAPPDATA%\\NewsImageChecker\\desktop.log` |
| macOS | `~/Library/Logs/NewsImageChecker/desktop.log` |
| Linux | `$XDG_STATE_HOME/news-image-checker/desktop.log` veya `~/.local/state/news-image-checker/desktop.log` |

Sorun bildirirken uygulama sürümünü, işletim sistemini, tekrar oluşturma adımlarını ve hassas bilgilerden arındırılmış logları ekleyin. Özel URL, token, parola ve benzeri bilgileri paylaşmayın.

## ⚠️ Teknik sınırlamalar

- Uygulama JavaScript çalıştırmaz. Yalnızca istemci tarafında oluşturulan görseller tespit edilemeyebilir.
- Makale başına tek bir görsel adayı seçer; görsel karşılaştırma veya tüm görselleri envanterleme aracı değildir.
- Open Graph görseli, temada ziyaretçiye gösterilen kapak görselinden farklı olabilir.
- Kimlik doğrulama isteyen sayfalar, bot korumaları, alışılmadık CMS HTML yapıları, placeholder görseller ve nadir formatlar yanlış veya **Unverified** sonuç üretebilir.
- `robots.txt` otomatik uygulanmaz. Operatör site politikalarını incelemeli, istek hızını ve eş zamanlılığı sorumlu biçimde ayarlamalıdır.
- SVG için `Valid` sonucu, yanıtın SVG XML olarak ayrıştırılabildiğini belirtir; SVG içindeki harici kaynakların görüntüleneceğini garanti etmez.
- Ağ ve uzak sunucu koşulları sonucu etkileyebilir. Rapor, her tarayıcıdaki görüntünün kesin kanıtı değil, denetim yardımcısıdır.

## 🔐 Güvenli kullanım

- Yalnızca sahibi olduğunuz veya denetlemek için açık izniniz bulunan siteleri tarayın.
- Tarama öncesinde hedef sitenin kullanım koşullarını, bot politikalarını ve `robots.txt` dosyasını inceleyin.
- Düşük eş zamanlılık ve makul gecikmeyle başlayın. Sunucuda yük veya hız sınırı belirtisi görürseniz taramayı durdurun.
- Uygulama sitemap, bulunan makale adresleri ve seçilen görsel adreslerine istek gönderir. Bunlar üçüncü taraf görsel sunucularını da içerebilir.
- Sonuçlar yerel olarak işlenir; log ve dışa aktarma dosyaları makale/görsel URL'leri içerebilir. Bu dosyaları uygun şekilde saklayın ve paylaşın.
- Hata raporlarına özel URL, kimlik doğrulama verisi veya kişisel bilgi eklemeyin.

## 🛠️ Modernizasyon önerileri

Gelecekte değerlendirilebilecek geliştirmeler:

- JavaScript ile oluşturulan sayfalar için isteğe bağlı tarayıcı tabanlı inceleme
- Daha fazla CMS'e özel görsel tespit profili
- Ek görsel formatı ve Content-Type doğrulamaları
- Alan adı bazlı hız sınırı ve robots.txt desteği
- Yeniden deneme politikaları ve daha ayrıntılı ağ hatası sınıflandırması
- Tarama profilleri ve kaldığı yerden devam edebilme
- Ek dışa aktarma formatları ve özet raporlar
- Genişletilmiş otomatik testler ve sürüm otomasyonu

Bunlar gelecek geliştirme önerileridir; mevcut özellik olarak değerlendirilmemelidir.

## Lisans

Bu proje **MIT Lisansı** ile dağıtılır. Koşulların tamamı için [LICENSE](LICENSE) dosyasını inceleyin.

## Geliştirici

**Ebubekir Bastama**  
GitHub: [@ebubekirbastama](https://github.com/ebubekirbastama)

## Katkıda bulunma

Hata bildirimleri, özellik önerileri ve çeviri katkıları [GitHub Issues](https://github.com/ebubekirbastama/news-image-checker/issues) üzerinden iletilebilir. Lütfen açık tekrar oluşturma adımları ekleyin ve log/örneklerdeki hassas bilgileri temizleyin.
