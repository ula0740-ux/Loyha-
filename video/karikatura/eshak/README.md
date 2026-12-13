# Eshakvoy: doʻppili eshak (karikatura qahramoni)

Illumination uslubidagi stilizatsiyalangan 3D karikatura qahramoni. Foydalanuvchi tasdiqlagan (2026-12-13).

## Tashqi koʻrinish (har bir promptda saqlanadi)
- Kulrang jun, juda katta pushti tumshuq, katta oldingi tishlar, boʻrtib chiqqan koʻzlar.
- Juda uzun ingichka boʻyin, uzun quloqlar.
- Qora oʻzbek doʻppisi, oq bodom (qalampir) naqshli.
- Rangli ikat yopinchiq (egar ustida).
- Namuna rasmlar (Magnific): asosiy `9ZxWTVUNYZ`; pozalar: sakrash `eIZCFBedqL`, tumshuq kameraga `rgvyNlgxtc`, shubha `SyF3AOFUb8`, kulish `1lhO9l0r4r`, hayrat `yikzc3vPW9`, raqs `rgvyNUWxtc`.

## Ovoz (doimiy, foydalanuvchi quloq bilan tanlagan, 2026-12-13)
- ElevenLabs ovozi **Callum** (`N2lVS1w4EtoT3dr4eOWO`), `eleven_v4` + `language_code: uz`.
- Matn har doim `prepareUzbek` orqali (x→kh, sonlar, lugʻat); qoʻshni gaplar `previous_text`/`next_text` sifatida.
- Bola-eshak tembri: jimlik kesiladi, keyin `rubberband=pitch=1.30:formant=shifted` (≈ +4.5 yarim ton).
- Xarakter matnda: undovlar ("Hoy-hoy!", "Hmm...", "Voy-boʻ!"), "?!" bilan ajablanish. Soʻz harflari oʻzgarmaydi.
- Har bir gap STT bilan tekshiriladi.
- Hikoyachi (narration) uchun asosiy ovoz Sarah boʻlib qoladi. Callum faqat Eshakvoy uchun.

## Ish tartibi
1. Video: Higgsfield Seedance 2.5 (`omni_reference`), namuna sifatida asosiy rasm va poza rasmlari. Promptda harakat soniyama-soniya yoziladi.
2. Seedance oʻzining oʻzbekcha nutqini yaratadi, lekin u sof emas. Uning faqat lab harakati va vaqti olinadi: STT bilan soʻzlarning boshlanish vaqtlari topiladi.
3. Callum ovozida har bir gap alohida yoziladi (`build/lines.mts`), tembr baland qilinadi va shu vaqtga joylanadi. Joyiga sigʻmasa, `atempo` ≤ 1.1.
4. Fon: ElevenLabs SFX (musiqa, vuush, hayrat, kulgi, boing) kadrlar boʻyicha joylanadi. Kulgi ogʻiz ochilgan kadrdan boshlanadi va gap bilan bir xil balandlikda boʻladi.
5. Aralash: `loudnorm I=-15 TP=-1.5`; video Higgsfield bergandek (720p) qoladi.

## Tayyor ishlar
- `Eshak_salom_bolajonlar.mp4`: "Hoy-hoy! Salom, bolajonlar! Hmm... qoʻlingizdagi nima? Telefonmi?! Voy-boʻ! Telefonni yigʻishtiring hamda darsingizni tayyorlang!" (15 s, Callum ovozi).
