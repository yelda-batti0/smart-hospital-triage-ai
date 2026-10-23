# Katkı Kuralları

## Dal (branch) adları
`feature/<konu>-rol<no>` — örnek: `feature/bfs-rol3`, `feature/fuzzy-rol9`

## Günlük akış
```
git checkout main
git pull
git checkout -b feature/<konu>-rol<no>     # ilk seferde
# ... çalış ...
git add <dosyalar>
git commit -m "Anlamlı bir mesaj"
git push -u origin feature/<konu>-rol<no>
```
Sonra GitHub'da **Compare & pull request** ile PR aç, "Reviewers" kısmına koordinatörü ekle.

## Kurallar
1. `main`'e doğrudan push yok.
2. Her commit kendi hesabınla atılır. Başkasının kodunu sen commit'leme.
3. Commit'ler sık ve küçük olsun (en az haftada birkaç kez). Son güne toplu yükleme yok.
4. Commit mesajı ne yaptığını anlatır. Örnek: "UCS için kuyruk yapısı eklendi". Kötü örnek: "update", "deneme".
5. Git e-postan GitHub hesabındaki doğrulanmış e-postalardan biri olmalı:
   `git config --global user.email "github-e-postan"`
6. Klasör sahipliğine uy: başkasının klasöründeki dosyayı o kişiye haber vermeden değiştirme.
7. Ortak veri formatları `docs/ARAYUZ_SOZLESMELERI.md` dosyasındadır. Değiştirmek istersen önce koordinatöre yaz.
8. Yazdığın kodu savunmada satır satır açıklayacaksın. Anlamadığın kodu projeye koyma.
9. Algoritma çekirdekleri sıfırdan yazılır. Sadece GUI, grafik ve test için kütüphane kullanılabilir.
