# Railway — postavljanje bota 24/7

## Šta je već pripremljeno
Ovaj paket već ima:
- `requirements.txt`
- `Procfile`
- `railway.json`
- podršku za Railway `DISCORD_TOKEN`
- podršku za Railway Volume za trajno čuvanje `poeni.db`

## Najjednostavniji način

### 1. Napravi GitHub repository
1. Otvori GitHub i napravi novi repository, npr. `pogadjanje-reci-bot`.
2. Ubaci sve fajlove iz ovog foldera u repository.
3. NEMOJ ubacivati `.env` sa tokenom. `.gitignore` ga već ignoriše.

### 2. Napravi Railway projekat
1. Otvori Railway.
2. Izaberi `New Project`.
3. Izaberi `Deploy from GitHub repo`.
4. Poveži GitHub ako zatraži.
5. Izaberi repository sa botom.

Railway treba da prepozna Python projekat i start komandu `python bot.py`.

### 3. Dodaj Discord token
U Railway servisu:
1. Otvori `Variables`.
2. Dodaj:
   - Name: `DISCORD_TOKEN`
   - Value: tvoj pravi Discord Bot Token
3. Opcionalno dodaj:
   - Name: `BOT_PREFIX`
   - Value: `!`

Nemoj token pisati u javni GitHub repository.

### 4. Dodaj Volume da poeni ostanu sačuvani
Ako ne dodaš Volume, baza može nestati pri novom deploymentu.

U Railway projektu dodaj Volume i poveži ga sa servisom.
Kao mount path koristi:
`/data`

Bot automatski vidi `RAILWAY_VOLUME_MOUNT_PATH` i tada čuva bazu kao:
`/data/poeni.db`

### 5. Proveri Discord Developer Portal
Kod bota uključi:
`Bot -> Privileged Gateway Intents -> Message Content Intent`

### 6. Deploy
Nakon što dodaš token, Railway će redeployovati servis.
U `Deployments / Logs` treba da vidiš približno:

`Bot je online: ImeTvogBota`
`Pogađanje reči je spremno.`

### 7. Pokreni igru na Discordu
U kanalu gde bot ima dozvole napiši:

`!startigra`

## Važno
Botu na Discord serveru trebaju bar sledeće dozvole:
- View Channel
- Send Messages
- Embed Links
- Read Message History

Za `!startigra` i `!stopigra`, korisnik mora imati `Manage Server` dozvolu.


## Automatski kanal za igru

Bot je podešen da čim se uključi automatski pronađe kanal:

`├□〔🎮〢pogodi-rec`

i odmah u njemu pokrene novu rundu.

Ako ikada promeniš ime kanala, u Railway `Variables` promeni:

- `TARGET_CHANNEL_NAME` = novo tačno ime kanala

Pogađanja i komande igre prihvataju se samo u tom kanalu.
