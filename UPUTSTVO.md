# Discord bot — Pogađanje reči

## Pravila igre
- Bot bira reč iz `reci.txt`.
- Na početku je prikazano samo jedno nasumično slovo.
- Igrači pogađaju tako što napišu celu reč direktno u chat.
- Prvi koji pogodi dobija +1 poen.
- Nakon pogotka automatski kreće nova reč.
- `!slovo` košta 10 poena igrača i otkriva jedno dodatno slovo svima.
- Poeni se trajno čuvaju u `poeni.db`.

## Komande
- `!startigra` — pokretanje igre (admin)
- `!stopigra` — zaustavljanje igre (admin)
- `!slovo` — kupovina jednog dodatnog slova za 10 poena
- `!bodovi` — tvoji poeni
- `!bodovi @korisnik` — poeni drugog igrača
- `!top` — TOP 10
- `!rec` — ponovo prikazuje trenutnu skrivenu reč
- `!pomoc` — pomoć

## Prvo pokretanje na Windowsu

1. Instaliraj Python 3.10 ili noviji i uključi opciju **Add Python to PATH**.
2. Pokreni `INSTALIRAJ.bat`.
3. Kopiraj `.env.example` i nazovi kopiju `.env`.
4. U `.env` upiši token:
   `DISCORD_TOKEN=tvoj_token`
5. U Discord Developer Portalu za bota uključi:
   **Bot -> Privileged Gateway Intents -> Message Content Intent**
6. Pokreni `POKRENI_BOTA.bat`.
7. U željenom Discord kanalu admin napiše `!startigra`.

## Dodavanje reči
Otvori `reci.txt` i dodaj reči, svaku u novi red. Podržana su srpska slova:
č ć š ž đ

Nemoj objavljivati ili slati svoj Discord token drugim ljudima.
