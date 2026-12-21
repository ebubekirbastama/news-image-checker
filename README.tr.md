# News Image Checker — Türkçe kullanım rehberi

Haber siteleri, bloglar ve diğer içerik sitelerindeki eksik, bozuk ve erişilemeyen kapak görsellerini sitemap üzerinden denetleyen masaüstü uygulaması.

## Kurulum

Python 3.12 yüklü bir sistemde proje klasöründe:

```bash
python -m venv .venv
```

Windows PowerShell: `.venv\Scripts\Activate.ps1`
macOS / Linux: `source .venv/bin/activate`

```bash
python -m pip install -r app/requirements.txt
python app/launch.py
```

Windows için hazırlanan taşınabilir ZIP yayımlandığında [Releases](https://github.com/ebubekirbastama/news-image-checker/releases) bölümünden indirilebilir. ZIP dosyasını tamamen çıkararak `NewsImageChecker.exe` dosyasını açın.

## Kullanım

1. Kendi sitenizin sitemap adresini girin.
2. Otomatik görsel tespiti için seçiciyi boş bırakın veya haber temanıza uygun bir CSS seçici girin.
3. Eş zamanlı işçi sayısını, zaman aşımı süresini ve tarama limitini ayarlayın.
4. **Start scan** düğmesine basın. **All** filtresi tüm sonuçları gösterir.
5. **Export CSV** veya **Export Excel** ile görüntülenen sonuçları kaydedin.

| Durum | Anlamı |
| --- | --- |
| Valid | Geçerli görsel |
| Missing image | Görsel bulunamadı |
| Broken image | Bozuk görsel |
| Unverified | Kontrol edilemedi |

Yalnızca denetleme yetkiniz olan sitelerde kullanın; yoğun istek göndermemek için tarama ayarlarını dikkatli seçin. Araç robots.txt kurallarını otomatik uygulamaz, JavaScript çalıştırmaz ve sayfa başına bir görsel adayı denetler.

Ayrıntılı İngilizce açıklama: [README.md](README.md).
