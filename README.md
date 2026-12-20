# Refranys de Nadal · FastAPI

Amb Python 3.12 i un entorn virtual actiu, des del directori del backend:

```sh
python -m pip install -r requirements-dev.txt
python -m unittest -v
python -m uvicorn server:app --port 8765 --no-access-log
```

En desenvolupament, arrenca també Angular amb `npm start` des de repte.
En producció, GitHub Pages serveix Angular a /repte/#/ i Coolify serveix
només l'API FastAPI amb SQLite persistent.

## Configuració del servidor

- NADAL_ADMIN_TOKEN és una clau privada llarga i aleatòria per entrar a /#/admin.
  Sense clau, el panell queda bloquejat. Desa-la al gestor de secrets del servidor.
- NADAL_YEAR selecciona la campanya pública. Per defecte s'utilitza l'any del servidor.
  El panell permet preparar altres anys. Els vots i les frases són globals entre campanyes.
- NADAL_DB indica el fitxer SQLite. Per defecte s'utilitza nadal.sqlite.
- OPENAI_API_KEY habilita la revisió amb api.openai.com. OPENAI_MODEL permet canviar
  gpt-4.1-mini. Les propostes que no superen la revisió queden pendents al panell d’administració. El servei extern rep la frase.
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

1. Crea una aplicació Docker Compose des de `Pessebres-del-Segre/backend`,
   branca `main`, fitxer `/docker-compose.yml`.
2. Al servei `nadal`, tria HTTPS, domini `innwater.eurecatprojects.com`,
   port intern `8765` i Path `/water-governance`. Exposa només aquest prefix.
   El servidor accepta també rutes internes sense prefix si el proxy el retira.
3. Configura `NADAL_ORIGIN` amb l'origen exacte d'Angular, sense ruta ni barra
   final. El valor per defecte és `https://pessebres-del-segre.github.io`.
   Configura les claus opcionals descrites més amunt i desplega una rèplica.
4. Comprova l'estat i el rànquing amb aquestes ordres.

```sh
curl -fsS https://innwater.eurecatprojects.com/water-governance/
curl -fsS -X POST https://innwater.eurecatprojects.com/water-governance/top
```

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
