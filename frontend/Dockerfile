# ============================================================
# Image du frontend Connect4 Arena.
#
# Construction en deux étapes (multi-stage) :
#   1. « build » : compile l'application React avec Node.
#   2. finale : sert les fichiers statiques produits, via nginx.
#
# L'image finale ne contient ni Node ni les dépendances de
# développement — uniquement les fichiers compilés et un serveur
# web léger. Elle est donc bien plus petite et sûre.
# ============================================================

# ─── Étape 1 : construction ────────────────────────────────
FROM node:20-alpine AS build

WORKDIR /app

# Dépendances d'abord : couche mise en cache tant que package.json
# ne change pas.
COPY package*.json ./
RUN npm install

COPY . .
RUN npm run build

# ─── Étape 2 : service ─────────────────────────────────────
FROM nginx:alpine

# Les fichiers compilés sont copiés dans le répertoire servi par nginx.
COPY --from=build /app/dist /usr/share/nginx/html

# Configuration nginx : les routes du client (/, /play, /spectate) sont
# gérées côté navigateur ; nginx doit donc renvoyer index.html pour
# toute route inconnue, sinon un rafraîchissement sur /play donnerait 404.
COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]