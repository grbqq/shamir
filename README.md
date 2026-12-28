# shamir

**Shamir gizli paylaşımı — sıfırdan, GF(256) üzerinde, sıfır bağımlılık.**

Bir sırrı N paya böler; herhangi K pay sırrı geri oluşturur, K-1 pay hiçbir
bilgi vermez. Örneğin 3'e 5 paylaşım: 5 paydan herhangi 3'ü sırrı açar.

## Kurulum

```bash
pip install .
# veya kurmadan:
python3 -m shamir --help
```

## Kullanım

```bash
# metin sırrı 3'e 5 paylaştır (herhangi 3 pay geri getirir)
python3 -m shamir split --secret "çok gizli" --threshold 3 --shares 5

# ikili dosyadan sır
python3 -m shamir split --file secret.bin --threshold 2 --shares 3

# paylardan sırrı geri oluştur
python3 -m shamir combine 1:9246... 3:309F...

# hex çıktı
python3 -m shamir combine 1:9246... 3:309F... --hex
```

### Örnek

```
$ python3 -m shamir split --secret "çok gizli" --threshold 2 --shares 3
1:924626D5F8104FAEB67B
2:617EFD0C8B8925C9C34D
3:309FB4B253FE031D195F
3 pay üretildi; herhangi 2 tanesi sırrı geri verir.

$ python3 -m shamir combine 1:924626D5F8104FAEB67B 3:309FB4B253FE031D195F
çok gizli
```

## Nasıl çalışır

- Hesaplamalar **GF(2^8)** (AES'in polinomu `0x11B`) üzerinde yapılır.
- Her sır baytı için `K-1` dereceli rastgele bir polinom kurulur; sabit terim
  o bayttır. Paylar, polinomun `x = 1..N` noktalarındaki değerleridir.
- Geri oluşturma, Lagrange interpolasyonuyla `x = 0`daki değeri bulur.
- Rastgele katsayılar `secrets.randbelow` ile üretilir.
- Pay biçimi: `x:HEX` (x 1–255).

## Güvenlik notu

- Bu araç öğrenme/CLI kullanımı için yazılmıştır; kriptografik denetimden
  geçmemiştir. Kritik sırlar için olgun bir kütüphane tercih edin.
- Paylar ve sır komut satırı argümanı olarak geçebilir; kabuk geçmişine dikkat.
- En az `threshold` payı ayrı yerlerde saklayın; herhangi `threshold` pay
  birleşince sır açığa çıkar.

## Test

```bash
python3 -m unittest discover -s tests -t . -v
```

18 test: GF(256) çarpma/ters (AES vektörü ve tüm sıfırdan farklı değerler),
3/5 ve 2/3 eşikli paylaşımların tüm alt kümeleriyle geri oluşturma, eşik altı
payların sırrı vermemesi, ikili sır, pay biçimi hataları, CLI.

## Sınırlar

- 255 pay sınırı (GF(256) doğası).
- Sırrı dosyaya/şifreli kasaya yazma yok; çıktıyı siz saklarsınız.
- Yanlış pay birleştirmek hata vermez; rastgele bir sonuç verir (standart
  Shamir davranışı — bütünlük doğrulaması yok).

## Lisans

MIT — [LICENSE](LICENSE)
