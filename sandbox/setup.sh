#!/usr/bin/env bash
# A DevOps sandbox felállítása egy paranccsal:
#   1) Gitea + Jenkins + registry indítása
#   2) Gitea admin felhasználó és a "rendeles-app" repository létrehozása
#   3) Push webhook beállítása Gitea -> Jenkins irányba
# Futtatás: Linuxon / WSL-ben / Git Bash-ben:  ./sandbox/setup.sh
set -euo pipefail
cd "$(dirname "$0")"

GITEA_URL="http://localhost:3000"
GITEA_USER="${GITEA_USER:-devops}"
GITEA_PASS="${GITEA_PASS:-DevOps123!}"
REPO="rendeles-app"
JENKINS_URL="http://localhost:8080"

wait_for() {  # wait_for <név> <url>
  echo -n "Várakozás: $1 "
  for _ in $(seq 1 90); do
    if curl -sf -o /dev/null "$2"; then echo " kész"; return 0; fi
    echo -n "."; sleep 2
  done
  echo; echo "HIBA: $1 nem indult el időben" >&2; exit 1
}

echo "== 1. Konténerek indítása"
docker compose up -d --build

wait_for "Gitea" "$GITEA_URL/api/healthz"

echo "== 2. Gitea felhasználó"
if docker exec -u git gitea gitea admin user list 2>/dev/null | awk '{print $2}' | grep -qx "$GITEA_USER"; then
  echo "már létezik: $GITEA_USER"
else
  docker exec -u git gitea gitea admin user create --admin \
    --username "$GITEA_USER" --password "$GITEA_PASS" \
    --email "$GITEA_USER@sandbox.local" --must-change-password=false >/dev/null
  echo "létrehozva: $GITEA_USER"
fi

echo "== 3. Repository"
if curl -sf -o /dev/null -u "$GITEA_USER:$GITEA_PASS" "$GITEA_URL/api/v1/repos/$GITEA_USER/$REPO"; then
  echo "már létezik: $GITEA_USER/$REPO"
else
  curl -sf -u "$GITEA_USER:$GITEA_PASS" -H "Content-Type: application/json" \
    -X POST "$GITEA_URL/api/v1/user/repos" \
    -d "{\"name\":\"$REPO\",\"private\":false,\"default_branch\":\"main\"}" >/dev/null
  echo "létrehozva: $GITEA_USER/$REPO"

  echo "== 4. Webhook (push -> Jenkins)"
  HOOK_URL="http://jenkins:8080/git/notifyCommit?url=http://gitea:3000/$GITEA_USER/$REPO.git"
  curl -sf -u "$GITEA_USER:$GITEA_PASS" -H "Content-Type: application/json" \
    -X POST "$GITEA_URL/api/v1/repos/$GITEA_USER/$REPO/hooks" \
    -d "{\"type\":\"gitea\",\"active\":true,\"events\":[\"push\"],
         \"config\":{\"url\":\"$HOOK_URL\",\"content_type\":\"json\"}}" >/dev/null
  echo "webhook: $HOOK_URL"
fi

wait_for "Jenkins" "$JENKINS_URL/login"

cat <<EOF

Sandbox kész.
  Gitea:     $GITEA_URL   (felhasználó: $GITEA_USER / $GITEA_PASS)
  Jenkins:   $JENKINS_URL   (felhasználó: admin / \${JENKINS_ADMIN_PASSWORD:-admin123})
  Registry:  http://localhost:5050/v2/_catalog
  Alkalmazás (első sikeres pipeline után): http://localhost:8000

  FIGYELEM: a Gitea és a Jenkins felhasználója különböző (devops != admin).

Következő lépés – kód feltöltése a Giteába (ez indítja a pipeline-t):

  a) Ha a projektet GitHubról klónoztad:
       git remote add gitea $GITEA_URL/$GITEA_USER/$REPO.git
       git push gitea main

  b) Ha zipből csomagoltad ki (nincs még .git mappa):
       git init -b main
       git add . && git commit -m "Első verzió"
       git remote add gitea $GITEA_URL/$GITEA_USER/$REPO.git
       git push gitea main
EOF
