# Rendeléskezelő – CI/CD pipeline beadandó

Egyszerű rendeléskezelő webalkalmazás (Python/Flask) teljes, automatikus CI/CD folyamattal
egy lokális, Docker Compose-zal indítható DevOps sandboxban.

```
fejlesztő --git push--> Gitea --webhook--> Jenkins
                                            |- Lint (flake8)
                                            |- Unit tesztek (pytest, 20 db)
                                            |- Build: Docker image (artifact)
                                            |- Publish: lokális registry (localhost:5050)
                                            |- Deploy: docker compose -> rendeles-prod konténer
                                            '- Füstteszt: /health + üzleti funkciók (DoD)
```

## Gyors indítás

Előfeltétel: Docker (Desktop) + Compose, git, bash (Linux / WSL / Git Bash).

```bash
./sandbox/setup.sh          # Gitea + Jenkins + registry, repo és webhook létrehozása

git init -b main
git add . && git commit -m "Első verzió"
git remote add origin http://localhost:3000/devops/rendeles-app.git
git push -u origin main     # -> automatikusan elindul a pipeline
```

| Szolgáltatás | URL | Belépés |
|---|---|---|
| Gitea | http://localhost:3000 | devops / DevOps123! |
| Jenkins | http://localhost:8080 | admin / admin123 |
| Registry | http://localhost:5050/v2/_catalog | – |
| Alkalmazás | http://localhost:8000 | – |

## Könyvtárszerkezet

| Útvonal | Tartalom |
|---|---|
| `app/` | Flask alkalmazás (`logic.py` üzleti logika, `db.py` SQLite, `templates/` UI) |
| `tests/` | pytest unit és API tesztek |
| `Dockerfile` | az artifact (konténer image) leírása |
| `Jenkinsfile` | a pipeline definíció |
| `deploy/docker-compose.prod.yml` | a célkörnyezet leírása |
| `deploy/smoke_test.py` | telepítés utáni ellenőrzés (Definition of Done) |
| `sandbox/` | a DevOps sandbox (Gitea, Jenkins CasC, registry) és a `setup.sh` |

## API

| Metódus | Útvonal | Leírás |
|---|---|---|
| GET | `/health` | állapot + futó verzió |
| GET | `/api/products` | termékkatalógus |
| POST | `/api/orders` | rendelés felvétele (validálás, kedvezmény, szállítási díj) |
| GET | `/api/orders`, `/api/orders/<id>` | rendelések lekérdezése |
| PATCH | `/api/orders/<id>/status` | státuszváltás (uj → elkeszites → kiszallitas → kezbesitve) |

## Lokális fejlesztés

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
pytest && flake8 app tests wsgi.py
DB_PATH=./dev.db flask --app wsgi run
```

## Leállítás / takarítás

```bash
docker compose -f deploy/docker-compose.prod.yml down
cd sandbox && docker compose down        # -v kapcsolóval az adatok is törlődnek
```
