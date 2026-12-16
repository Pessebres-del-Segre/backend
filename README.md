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
