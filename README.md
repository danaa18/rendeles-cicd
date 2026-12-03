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

**Előfeltétel:** Docker Desktop (vagy Docker Engine + Compose), git, bash.
Windowson a bash a Git for Windows része (Git Bash), PowerShellből így hívható:
`& "C:\Program Files\Git\bin\bash.exe" ./sandbox/setup.sh`

**1. A sandbox elindítása** (a projekt gyökeréből; az első futás 3–8 perc):

```bash
./sandbox/setup.sh     # Gitea + Jenkins + registry, felhasználó, repo és webhook létrehozása
```

A szkript végén megjelenik a „Sandbox kész.” üzenet.

**2. A kód feltöltése a sandbox Giteájába** – ez indítja el automatikusan a pipeline-t.

Ha a projektet **GitHubról klónoztad** (az `origin` itt már a GitHub, ezért a Gitea neve `gitea`):

```bash
git remote add gitea http://localhost:3000/devops/rendeles-app.git
git push gitea main
```

Ha **zipből csomagoltad ki** (nincs `.git` mappa):

```bash
git init -b main
git add . && git commit -m "Első verzió"
git remote add gitea http://localhost:3000/devops/rendeles-app.git
git push gitea main
```

A push kéri a **Gitea** belépési adatait (`devops` / `DevOps123!`). Windowson a Git Credential
Manager ehhez a böngészőben nyitja meg a Gitea belépő oldalát – ott kell belépni, majd az
„Authorize” gombra kattintani; addig a terminál várakozik.

**3. Ellenőrzés:** a Jenkinsben (http://localhost:8080) magától elindul a `rendeles-app` job
első buildje; sikeres futás után az alkalmazás a http://localhost:8000 címen érhető el.

### Belépési adatok

> **Figyelem:** a Gitea és a Jenkins két külön rendszer, **különböző felhasználóval**.

| Szolgáltatás | URL | Felhasználó | Jelszó |
|---|---|---|---|
| Gitea (git szerver) | http://localhost:3000 | `devops` | `DevOps123!` |
| Jenkins (CI/CD) | http://localhost:8080 | `admin` | `admin123` |
| Registry | http://localhost:5050/v2/_catalog | – | – |
| Alkalmazás | http://localhost:8000 | – | – |

Ezek a lokális sandbox alapértelmezett, gyakorló jelszavai; a `GITEA_PASS` és
`JENKINS_ADMIN_PASSWORD` környezeti változóval felülírhatók.

### Az artifact (Docker image) közvetlen futtatása

A #3-as sikeres buildből készült image a GitHub Release-ben érhető el:
https://github.com/danaa18/rendeles-cicd/releases/tag/v1.0.0

```bash
docker load -i rendeles-app_3-c3391a8.tar
docker run -p 8000:5000 localhost:5050/rendeles-app:3-c3391a8
```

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
