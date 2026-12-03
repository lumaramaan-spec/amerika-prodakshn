# AMERIKA PRODAKSHN — avtomatik montaj (Amerika / Texas / Gollivud uslubi)

Siz videoni tashlaysiz → tizim kadrlarni **ko'rib** tahlil qiladi → eng zo'r joylarni tanlaydi →
Amerika uslubida rang beradi → musiqa bitiga kesadi → ovoz effektlari va subtitr qo'yadi →
**bir nechta variant** chiqaradi → siz birini **tasdiqlaysiz**.

To'liq **bepul**, internet kerak emas (o'rnatishdan keyin), sizning kompyuteringizda ishlaydi.

> **Eng oson yo'l:** [`CLAUDE_UCHUN_PROMPT.md`](CLAUDE_UCHUN_PROMPT.md) dagi 1-promptni Claude'ga
> joylang — u hammasini o'zi o'rnatadi. Keyin faqat "videolarni yukladim, montaj qil" deysiz.

## Qanday ishlaydi

| Bosqich | Nima qiladi |
|---|---|
| Tahlil | Har kadrni tiniqlik, harakat, silkinish, yorug'lik, sahna almashinuvi, ovoz bo'yicha baholaydi. HDR (S24 Ultra) ni avtomatik to'g'irlaydi. Claude uchun kadrlar varag'i yasaydi |
| Montaj | Hook (eng zo'r kadr) → jarayon (voqea tartibida) → final (qahramon kadr). Kesimlar musiqa bitiga tushadi, drop'da zarba. Bir kadr takrorlanmaydi |
| Rang | 5 ta Amerika uslubi (pastda), 3D LUT orqali, plyonka donasi, vinyetka, halation-nur, kino kadri (2.39:1) |
| Ovoz | Musiqa (sizning royalty-free kutubxonangizdan, uslubga mos), whoosh / impact / riser / hit effektlari, tabiiy ovoz, Instagram standarti -14 LUFS |
| Intervyu | Pauzalarni kesish, ovozni tozalash, musiqani nutq ostida pasaytirish, ustiga b-roll, so'zma-so'z rangli subtitr |
| Variantlar | Har uslubda alohida video + brauzerda ko'rib chiqish sahifasi |

## Uslublar

| Nomi | Qachon |
|---|---|
| `workshop_grit` — American Workshop Grit | Ustaxona, payvand, metall, mashina. Qattiq kontrast, po'lat-ko'k soyalar, tez kesim |
| `texas_golden` — Texas Golden Hour | Tashqi, quyosh, ferma, mashina. Issiq oltin nur, kino kadri |
| `hollywood_blockbuster` — Teal & Orange | Reklama, mahsulot, epik |
| `netflix_doc` — Netflix Documentary | Intervyu, hikoya |
| `vintage_kodak` — Vintage Kodak Film | Nostalgiya, 70-80-yillar Amerikasi |

## O'rnatish (Windows) — qo'lda

1. Ushbu papkani kompyuterga yuklab oling (yoki Claude'ga 1-promptni bering).
2. `ORNATISH.bat` ni ikki marta bosing. U o'zi FFmpeg, Python, kutubxonalarni o'rnatadi va ish stolida
   yorliqlar yasaydi.
3. `ish\MUSIQA\` ichidagi `energetic`, `cinematic`, `country`, `calm` papkalariga musiqa qo'ying.

## Har kungi ish

1. Videolarni `ish\01_YUKLASH\<loyiha nomi>\` ga tashlang (yoki shunchaki `01_YUKLASH` ga — o'zi papka qiladi).
2. Ish stolidagi **AMERIKA MONTAJ** ni bosing (yoki papkani unga sudrab tashlang).
3. Brauzerda variantlar ochiladi. Yoqqanini tasdiqlang → `ish\03_TASDIQLANGAN\`.

Claude bilan ishlasangiz u bundan ham yaxshiroq qiladi: kadrlarni o'zi ko'rib, hikoyani tuzib,
EDL ni qo'lda tahrirlaydi va har videoni sifat nazoratidan o'tkazadi (qoidalari `CLAUDE.md` da).

## Bepul musiqa va effektlar (mualliflik huquqi muammosiz)

| Manba | Izoh |
|---|---|
| **YouTube Audio Library** (studio.youtube.com → Audio Library) | Bepul, ko'pchiligi atribusiyasiz. "Country", "Cinematic", "Rock" janrlari |
| **Pixabay Music** (pixabay.com/music) | Bepul, tijoriy foydalanish mumkin. "Western", "Epic", "Country rock" qidiring |
| **Uppbeat** (uppbeat.io) | Bepul tarifda oyiga bir necha trek, atribusiya bilan |
| **Free Music Archive** (freemusicarchive.org) | Litsenziyani har trekda tekshiring |
| **Pixabay / Freesound SFX** | O'z effektlaringizni `ish\SFX\` ga `whoosh_…`, `impact_…`, `hit_…` nomi bilan qo'ying |

Instagram'da trend musiqani ilovaning o'zida qo'shish ham mumkin (videoni musiqasiz chiqarish uchun
`MUSIQA` papkasini bo'sh qoldiring yoki Claude'ga ayting).

## Telefon (Samsung S24 Ultra) sozlamalari

- **4K 30fps** — asosiy; **4K 60fps** — sekin harakat (qahramon kadrlar) uchun; 120fps — juda sekin.
- HDR10+ yoqilgan bo'lsa ham tizim uni avtomatik SDR ga o'tkazadi; eng toza rang uchun o'chirish tavsiya.
- Pro Video rejimi: oq balansni qo'lda (5600K kun, 3200K ichkari), kontrast/o'tkirlikni pasaytiring —
  rangni tizim beradi.
- Gorizontal (16:9) olsangiz ham tizim 9:16 ga **aqlli kesadi** (harakat qayerda bo'lsa, o'sha yer markazda).

## Boshqa bepul dasturlar (qo'lda tahrir uchun)

- **DaVinci Resolve (bepul)** — Gollivud standarti. `ish\LUTS\*.cube` LUT'larni yuklab, bir xil rang olasiz.
- **CapCut (PC)** — Filters → LUT import orqali shu `.cube` fayllarni ishlatish mumkin.

## Buyruqlar (terminal)

```bash
.venv\Scripts\python.exe -m amerika sozla
.venv\Scripts\python.exe -m amerika avto LOYIHA --format 9:16,16:9 --uslub hammasi --sarlavha "BUILT IN TEXAS"
.venv\Scripts\python.exe -m amerika avto LOYIHA --rejim intervyu --matn --til uz
.venv\Scripts\python.exe -m amerika render ish\02_VARIANTLAR\LOYIHA\edl\1_workshop_grit_9x16.json
.venv\Scripts\python.exe -m amerika tasdiq LOYIHA 2
```

## Halol eslatma

Avtomatik tizim kadrlarni tanlash, rang, bit, ovoz va formatni barqaror va bir xil sifatda qiladi.
Eng yaxshi natija — Claude bilan: u kadrlarni ko'rib hikoya tuzadi va har variantni tekshiradi.
Siz esa faqat tasdiqlaysiz yoki "hook'ni o'zgartir" kabi bitta gap aytasiz.
