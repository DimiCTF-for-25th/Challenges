FROM golang:1.22-alpine AS build
WORKDIR /src
COPY go.mod ./
COPY main.go ./
COPY static ./static
RUN go build -o /out/chall main.go

FROM alpine:3.20
RUN addgroup -S ctf && adduser -S ctf -G ctf
WORKDIR /app
COPY --from=build /out/chall /app/chall
COPY static /app/static
COPY flag.txt /app/flag.txt

RUN mkdir -p /data/uploads /opt/maze-vault/chambers /app/clues /app/config \
  && chown -R ctf:ctf /data /opt/maze-vault /app

USER ctf
EXPOSE 8080
ENV PORT=8080
CMD ["/app/chall"]

