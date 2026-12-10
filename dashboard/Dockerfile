FROM node:22-alpine
WORKDIR /app
COPY package.json .
RUN npm install
COPY . .
ENV API_INTERNAL_URL=http://api:8000
RUN npm run build
USER node
CMD ["npm","start"]
