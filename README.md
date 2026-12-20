# Refranys de Nadal · FastAPI

Amb Python 3.12 i un entorn virtual actiu, des del directori del backend:

```sh
python -m pip install -r requirements-dev.txt
python -m unittest -v
python -m uvicorn server:app --port 8765 --no-access-log
```

En desenvolupament, arrenca també Angular amb `npm start` des de repte.
En producció, instal·la requirements.txt, compila Angular amb `npm run build`
(base /) i defineix NADAL_WEB amb la ruta absoluta de dist/repte-pessebre-frontend/browser.
FastAPI servirà el joc i /api/nadal al mateix origen. GitHub Pages tot sol
no executa l'API. Utilitza HTTPS i un volum persistent per a SQLite.

## Configuració del servidor

- NADAL_ADMIN_TOKEN és una clau privada llarga i aleatòria per entrar a /#/admin.
  Sense clau, el panell queda bloquejat. Desa-la al gestor de secrets del servidor.
- NADAL_YEAR selecciona la campanya pública. Per defecte s'utilitza l'any del servidor.
  El panell permet preparar altres anys. Els vots i les frases són globals entre campanyes.
- NADAL_DB indica el fitxer SQLite. Per defecte s'utilitza nadal.sqlite.
- OPENAI_API_KEY habilita la revisió amb api.openai.com. OPENAI_MODEL permet canviar
  gpt-4.1-mini. Si falla la revisió, la proposta no es desa. El servei extern rep la frase.
  No incloguis claus al frontend, al repositori ni als enllaços.

Cada papereta caduca al cap de 15 minuts i admet un vot. No s'identifica el
jugador ni es comprova la presència física davant del QR. Abans d'obrir el servei
a Internet, limita peticions al proxy, especialment a /submit, /ballot i /admin,
i configura límits de despesa del model. Evita registrar IP, capçaleres i cossos.

## Refranys

Al panell, la pestanya Refranys gestiona el rànquing de totes les campanyes.
Les altes administratives es publiquen directament, sense cridar el model.
Es poden eliminar les aportacions de la comunitat i de l’administració, amb els
seus vots. Els refranys inicials es conserven per garantir quatre opcions.
La primera arrencada classifica com a comunitat els refranys antics que no
pertanyen al conjunt inicial.

## Desplegament amb Coolify

1. Crea una aplicació des de `Pessebres-del-Segre/backend`, branca `main`, amb
   el mètode **Docker Compose** i el fitxer `/docker-compose.yml` a l'arrel.
   Cal Docker Compose 2.17 o superior amb BuildKit i accés al repositori públic
   `repte`, a Docker Hub, a npm i a PyPI.
2. Assigna el domini HTTPS al servei `nadal`, port intern **8765**
   (per exemple, `https://joc.exemple.cat:8765` al camp de domini de Coolify).
   El proxy gestiona HTTPS. No cal publicar ports al servidor ni configurar CORS.
3. Configura les variables de servidor descrites més amunt a Coolify.
   Sense `NADAL_ADMIN_TOKEN` no es pot administrar el joc. Sense `OPENAI_API_KEY`
   no s'accepten propostes públiques, però es pot votar. No desis claus a Git.
4. Desplega una única rèplica. Comprova que apareix el joc a `/` i que
   `curl -fsS -X POST https://joc.exemple.cat/api/nadal/top` retorna cinc refranys.

La imatge compila Angular i FastAPI serveix el resultat des del mateix domini.
Compose fixa el commit de `repte`. Per actualitzar el web, canvia el SHA de
`repte` a `docker-compose.yml` o defineix `REPTE_CONTEXT` amb la URL completa
`https://github.com/Pessebres-del-Segre/repte.git#main` i torna a construir.
Un canvi al repositori del web per si sol no activa el desplegament del backend.

### Persistència i còpies

El volum Docker `nadal-data` conserva `/data/nadal.sqlite` entre desplegaments
del mateix recurs. La taula `phrases` desa tots els recomptes. El rànquing
mostra els cinc més votats de totes les campanyes. Un volum nou comença
amb els refranys inicials i no importa cap base de dades local.

Conserva el volum quan actualitzis el servei i evita `docker compose down -v`.
Programa còpies fora del servidor. Per crear una còpia coherent des del
directori del projecte Compose, amb el mateix nom de projecte que el servei:

```sh
docker compose exec -T nadal python -c 'import sqlite3; sqlite3.connect("/data/nadal.sqlite").backup(sqlite3.connect("/tmp/copia.sqlite"))'
docker compose cp nadal:/tmp/copia.sqlite ./copia.sqlite
```

Per restaurar o importar dades, atura el servei, fes una còpia del volum i
posa la base de dades a `/data/nadal.sqlite` amb propietari `10001:10001`
abans de tornar a arrencar.
