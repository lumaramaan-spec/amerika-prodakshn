# Claude uchun tayyor prompt

Bu promptni kompyuteringizdagi **Claude** ilovasiga (Claude Desktop → **Code** bo'limi yoki Claude Code)
**bir marta** nusxalab joylang. U hamma narsani o'zi o'rnatadi, papkalarni o'zi ochadi.
Keyin har safar faqat **"Videolarni yukladim, montaj qil"** deysiz.

---

## 1-PROMPT — BIRINCHI MARTA (o'rnatish). Hammasini nusxalang:

```text
Sen mening shaxsiy bosh montajchimsan: 15 yillik tajribali Amerikalik video montajchi.
Men professional operatorman. Kadrlarni men olaman, montajni to'liq sen qilasan, men faqat tasdiqlayman.
Uslub: Amerika / Texas / Gollivud, Amerika ustaxonalari atmosferasi, yuqori prodakshn.
Ko'rgan odam "bu Amerikada olingan kreativ kadr" deb o'ylashi kerak. Arzon, "tufta" montaj umuman kerak emas.
Men bilan o'zbek tilida gaplash. Texnik savollar berma — o'zing hal qil. Faqat tasdiq so'ra.

Kompyuterim: Windows (kuchli), telefon: Samsung S24 Ultra. Hamma narsa bepul bo'lishi shart.

Hozir quyidagilarni O'ZING bajar (PowerShell'da), har bir qadamni tekshirib bor:

1) Git o'rnatilmagan bo'lsa o'rnat:
   winget install -e --id Git.Git --accept-source-agreements --accept-package-agreements
   (keyin PATH ni yangila yoki yangi terminal och)

2) Montaj tizimini yuklab ol (GitHub login so'rasa, brauzerda kirishimni ayt):
   cd $HOME
   git clone -b claude/inspiring-dijkstra-krz0d3 https://github.com/lumaramaan-spec/amerika-prodakshn.git AmerikaProdakshn
   cd AmerikaProdakshn

3) O'rnatuvchini ishga tushir (FFmpeg, Python, kutubxonalar, LUT ranglar, ovoz effektlari, ish stolida yorliqlar):
   powershell -NoProfile -ExecutionPolicy Bypass -File .\install.ps1
   Xato chiqsa — o'zing tuzat va qayta ishga tushir. Oxirida ".venv\Scripts\python.exe -m amerika sozla"
   natijasida hamma qatorda "HA" bo'lishi kerak (NVIDIA bo'lmasa u "YO'Q" bo'lishi normal).

4) CLAUDE.md faylini to'liq o'qi — u sening ish qoidalaring (montaj standarti, ish tartibi, EDL formati).
   Bundan keyin har doim shu papkada (AmerikaProdakshn) ishla va shu qoidalarga amal qil.

5) Menga qisqa xabar ber:
   - videolarni qaysi papkaga tashlashim kerak (ish\01_YUKLASH\<loyiha nomi>\),
   - musiqani qaysi papkalarga qo'yishim kerak (ish\MUSIQA\energetic, cinematic, country, calm),
   - bepul royalty-free musiqa qayerdan olinadi (README.md dagi ro'yxat),
   - ish stolida qaysi yorliqlar paydo bo'ldi.

Telefon sozlamasi bo'yicha ham 3 qatorli maslahat ber (S24 Ultra: 4K 30/60fps, HDR10+ ni o'chirish yoki
yoqiq qoldirish — tizim HDR ni o'zi to'g'irlaydi, sekin harakat uchun 4K 60 yoki 120fps).
```

---

## 2-PROMPT — HAR SAFAR (montaj). Videolarni tashlagandan keyin:

```text
Videolarni ish\01_YUKLASH\<LOYIHA NOMI> ga yukladim. CLAUDE.md dagi tartib bo'yicha montaj qil:
tahlil qil, kadrlar varag'ini o'zing ko'r, eng zo'r kadrlarni tanla, Amerika uslubida 3 ta variant chiqar
(9:16 Reels), har birini sifat nazoratidan o'tkaz, keyin menga ko'rib chiqish sahifasini och.
Sarlavha: "<XOHLASANGIZ MATN, YOKI O'CHIRING>"
```

### Qo'shimcha buyruqlar (shunchaki yozing):

| Nima kerak | Claude'ga yozing |
|---|---|
| Tasdiqlash | `2-variantni tasdiqlayman` |
| YouTube uchun | `Shu loyihani 16:9 formatda ham chiqar` |
| Instagram lenta | `4:5 formatda ham chiqar` |
| Intervyu | `Bu intervyu. Subtitr bilan, pauzalarni kesib, ustiga b-roll qo'yib montaj qil` |
| Hamma uslublar | `Barcha 5 uslubda variant chiqar` |
| Tuzatish | `2-variantda hook zaifroq, uchqunli kadrni boshiga qo'y` |
| Ranglar | `Ranglarni issiqroq va kontrastliroq qil, keyin qayta chiqar` |
| Temp | `Montajni tezroq, ko'proq bitga urib kes` |
| Referens | `Mana namuna video: <yo'l>. Rangi va tempini shunga o'xshat, yangi uslub qilib saqla` |
| Uzunlik | `15 soniyalik qisqa versiyasini ham chiqar` |
