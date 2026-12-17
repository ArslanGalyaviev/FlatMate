package main

import (
	"context"
	"fmt"
	"net/http"
	"os"

	"github.com/jackc/pgx/v5/pgxpool"
)

func main() {
	ctx := context.Background()
	databaseURL := os.Getenv("DATABASE_URL")

	pool, err := pgxpool.New(ctx, databaseURL)
	if err != nil {
		fmt.Println("Ошибка создания пула:", err)
		return
	}
	defer pool.Close()

	if err := pool.Ping(ctx); err != nil {
		fmt.Println("Ошибка подклчения к PostgreSQL:", err)
		return
	}

	server := &Server{db: pool}

	http.HandleFunc("/register", server.registerHandler)
	http.HandleFunc("/login", server.loginHandler)
	http.HandleFunc("/flats/search", server.searchFlatsHandler)
	http.HandleFunc("/flats", authMiddleware(server.createFlatHandler))

	fmt.Println("FlatMate API запущен на порту 8080")

	if err := http.ListenAndServe(":8080", corsMiddleware(http.DefaultServeMux)); err != nil {
		fmt.Println("Ошибка HTTP-сервера:", err)
	}
}

func corsMiddleware(next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {

		w.Header().Set("Access-Control-Allow-Origin", "http://localhost:8081")

		w.Header().Set("Access-Control-Allow-Methods", "GET, POST, OPTIONS")

		w.Header().Set("Access-Control-Allow-Headers", "Content-Type, Authorization")

		if r.Method == http.MethodOptions {
			w.WriteHeader(http.StatusNoContent)
			return
		}

		next.ServeHTTP(w, r)
	})
}
