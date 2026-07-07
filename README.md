# BookMe AI Agent

BookMe AI Agent je Python/LangChain CLI alat koji cita BookMe Firestore podatke,
racuna poslovne metrike i generise preporuke za administratore platforme i owner
korisnike.

Agent je read-only: ne menja Firestore dokumente.

## Funkcionalnosti

- Cita kolekcije `users`, `salons`, `services`, `bookings` i `favorites`.
- Racuna metrike pre LLM poziva: prihod, confirmed/cancelled booking-e,
  cancellation rate, revenue po salonu, booking-e po salonu/usluzi,
  salone bez booking-a, salone bez aktivnih usluga i pending approval salone.
- Detektuje rizik duplih confirmed booking-a za isti salon/datum/slot.
- Podrzava OpenAI i Ollama kroz LangChain.
- Prikazuje izvestaj u terminalu i cuva Markdown/JSON u `reports/`.
- Ima `--no-llm` mod za demonstraciju bez API kljuca.

## Instalacija

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Konfiguracija

Kopirati `.env.example` u `.env`:

```bash
copy .env.example .env
```

Popuniti:

```text
LLM_PROVIDER=openai
OPENAI_API_KEY=
OPENAI_MODEL=gpt-5-nano
OLLAMA_MODEL=llama3.1
GOOGLE_APPLICATION_CREDENTIALS=./secrets/firebase-service-account.json
FIREBASE_PROJECT_ID=
REPORT_OUTPUT_DIR=reports
DEFAULT_PERIOD_DAYS=30
```

Firebase service account JSON se preuzima iz Firebase Console i stavlja lokalno u:

```text
secrets/firebase-service-account.json
```

Folder `secrets/` i `.env` su ignorisani kroz `.gitignore` i ne smeju se commitovati.

## Pokretanje

Admin izvestaj:

```bash
python main.py admin --period-days 30
```

Owner izvestaj:

```bash
python main.py owner --owner-email luna.owner@bookme.local --period-days 30
```

Custom pitanje:

```bash
python main.py ask "Koji saloni imaju najveci rizik od slabog poslovanja?"
```

Demonstracija bez LLM poziva:

```bash
python main.py --no-llm admin --period-days 30
```

Ollama provider:

```bash
python main.py --provider ollama admin --period-days 30
```

## Izlaz

Agent generise strukturisan izvestaj:

- `metadata`
- `executive_summary`
- `key_metrics`
- `insights`
- `recommendations`
- `risks`
- `next_actions`
- `limitations`

Svaka preporuka ima:

- `priority`: P0, P1 ili P2
- `audience`: admin ili owner
- `area`: booking, revenue, salon, services, risk ili data_quality
- `recommendation`
- `evidence`
- `expected_impact`
- `suggested_action`

## Testiranje

Unit testovi proveravaju metrike i rule-based preporuke:

```bash
python -m unittest discover
```

Ako je `pytest` instaliran:

```bash
pytest
```

## Napomene za odbranu

Ovaj agent ispunjava zahteve zadatka jer:

- koristi Python;
- koristi LangChain;
- podrzava OpenAI i Ollama modele;
- koristi eksterne podatke iz Firestore baze;
- ima modularnu strukturu;
- koristi `.env` za tajne podatke;
- prima korisnicki unos kroz CLI;
- generise strukturisan Markdown/JSON izlaz;
- ima README i `requirements.txt`;
- obradjuje greske konfiguracije, Firebase konekcije, nepostojeceg ownera i LLM fallback.

