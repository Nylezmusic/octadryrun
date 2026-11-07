FROM node:20 AS build
WORKDIR /app
COPY package.json yarn.lock ./
RUN yarn install --frozen-lockfile --network-timeout 600000
COPY . .
# Same-origin build: the browser calls /api on the same host, nginx proxies it to the backend
ENV REACT_APP_BACKEND_URL=""
RUN rm -f .env && yarn build

FROM nginx:1.27-alpine
COPY --from=build /app/build /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
