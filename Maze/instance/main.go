package main

import (
	"archive/zip"
	"crypto/rand"
	"crypto/sha1"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"log"
	"net/http"
	"os"
	"path/filepath"
	"sort"
	"strings"
	"time"
)

const (
	appRoot     = "/app"
	uploadRoot  = "/data/uploads"
	vaultRoot   = "/opt/maze-vault/chambers"
	flagPath    = "/app/flag.txt"
	maxUploadMB = 8
)

type fileEntry struct {
	Name  string `json:"name"`
	IsDir bool   `json:"is_dir"`
}

type uploadResp struct {
	UID     string `json:"uid"`
	Message string `json:"message"`
}

type errorResp struct {
	Error string `json:"error"`
}

func main() {
	teamName := envOrDefault("TEAM_NAME", "desert-fox")
	salt := envOrDefault("MAZE_SALT", "shifting-sands-2026")
	port := envOrDefault("PORT", "8080")
	flag, err := readFlag(flagPath)
	if err != nil {
		log.Fatalf("read flag: %v", err)
	}

	if err := os.MkdirAll(uploadRoot, 0o755); err != nil {
		log.Fatalf("mkdir upload root: %v", err)
	}
	if err := setupMaze(flag, teamName, salt); err != nil {
		log.Fatalf("setup maze: %v", err)
	}

	mux := http.NewServeMux()
	mux.Handle("/", http.FileServer(http.Dir(filepath.Join(appRoot, "static"))))
	mux.HandleFunc("/api/info", infoHandler(teamName))
	mux.HandleFunc("/api/upload", uploadHandler)
	mux.HandleFunc("/api/tree", treeHandler)
	mux.HandleFunc("/api/download", downloadHandler)

	server := &http.Server{
		Addr:              ":" + port,
		Handler:           withSecurityHeaders(withRequestLog(mux)),
		ReadHeaderTimeout: 5 * time.Second,
	}

	log.Printf("maze archive listening on :%s", port)
	if err := server.ListenAndServe(); err != nil && !errors.Is(err, http.ErrServerClosed) {
		log.Fatalf("listen: %v", err)
	}
}

func infoHandler(teamName string) http.HandlerFunc {
	return func(w http.ResponseWriter, _ *http.Request) {
		writeJSON(w, http.StatusOK, map[string]string{"team_name": teamName})
	}
}

func uploadHandler(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodPost {
		writeJSON(w, http.StatusMethodNotAllowed, errorResp{Error: "method not allowed"})
		return
	}
	if err := r.ParseMultipartForm(maxUploadMB << 20); err != nil {
		writeJSON(w, http.StatusBadRequest, errorResp{Error: "bad multipart form"})
		return
	}

	file, header, err := r.FormFile("archive")
	if err != nil {
		writeJSON(w, http.StatusBadRequest, errorResp{Error: "archive field is required"})
		return
	}
	defer file.Close()

	if !strings.HasSuffix(strings.ToLower(header.Filename), ".zip") {
		writeJSON(w, http.StatusBadRequest, errorResp{Error: "only .zip archives are accepted"})
		return
	}

	uid, err := randomHex(6)
	if err != nil {
		writeJSON(w, http.StatusInternalServerError, errorResp{Error: "failed to allocate uid"})
		return
	}

	base := filepath.Join(uploadRoot, uid)
	if err := os.MkdirAll(base, 0o755); err != nil {
		writeJSON(w, http.StatusInternalServerError, errorResp{Error: "failed to create upload dir"})
		return
	}

	tmpZip := filepath.Join(base, "__upload.zip")
	dst, err := os.Create(tmpZip)
	if err != nil {
		writeJSON(w, http.StatusInternalServerError, errorResp{Error: "failed to store zip"})
		return
	}
	if _, err := io.Copy(dst, io.LimitReader(file, maxUploadMB<<20)); err != nil {
		dst.Close()
		writeJSON(w, http.StatusBadRequest, errorResp{Error: "failed to read archive"})
		return
	}
	dst.Close()

	if err := extractZipSafe(tmpZip, base); err != nil {
		_ = os.RemoveAll(base)
		writeJSON(w, http.StatusBadRequest, errorResp{Error: "upload failed!"})
		return
	}
	_ = os.Remove(tmpZip)

	writeJSON(w, http.StatusOK, uploadResp{
		UID:     uid,
		Message: "uploaded",
	})
}

func treeHandler(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodGet {
		writeJSON(w, http.StatusMethodNotAllowed, errorResp{Error: "method not allowed"})
		return
	}

	uid := strings.TrimSpace(r.URL.Query().Get("uid"))
	reqPath := strings.TrimSpace(r.URL.Query().Get("path"))
	if uid == "" {
		writeJSON(w, http.StatusBadRequest, errorResp{Error: "uid is required"})
		return
	}

	base := filepath.Join(uploadRoot, uid)
	safePath, err := securePath(base, reqPath)
	if err != nil {
		writeJSON(w, http.StatusForbidden, errorResp{Error: "path blocked"})
		return
	}

	entries, err := os.ReadDir(safePath)
	if err != nil {
		writeJSON(w, http.StatusBadRequest, errorResp{Error: "cannot list path"})
		return
	}

	out := make([]fileEntry, 0, len(entries))
	for _, e := range entries {
		out = append(out, fileEntry{Name: e.Name(), IsDir: e.IsDir()})
	}
	sort.Slice(out, func(i, j int) bool { return out[i].Name < out[j].Name })
	writeJSON(w, http.StatusOK, out)
}

func downloadHandler(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodGet {
		writeJSON(w, http.StatusMethodNotAllowed, errorResp{Error: "method not allowed"})
		return
	}

	uid := strings.TrimSpace(r.URL.Query().Get("uid"))
	reqPath := strings.TrimSpace(r.URL.Query().Get("path"))
	if uid == "" {
		writeJSON(w, http.StatusBadRequest, errorResp{Error: "uid is required"})
		return
	}

	base := filepath.Join(uploadRoot, uid)

	// Intentional vulnerability: lexical prefix check only.
	candidate := filepath.Clean(filepath.Join(base, reqPath))
	if !strings.HasPrefix(candidate, filepath.Clean(base)) {
		writeJSON(w, http.StatusForbidden, errorResp{Error: "blocked"})
		return
	}

	info, err := os.Stat(candidate)
	if err != nil {
		writeJSON(w, http.StatusNotFound, errorResp{Error: "file not found"})
		return
	}
	if info.IsDir() {
		writeJSON(w, http.StatusBadRequest, errorResp{Error: "path is directory"})
		return
	}

	w.Header().Set("Content-Type", "text/plain; charset=utf-8")
	http.ServeFile(w, r, candidate)
}

func securePath(base, reqPath string) (string, error) {
	baseClean := filepath.Clean(base)
	target := filepath.Clean(filepath.Join(baseClean, reqPath))
	if !pathWithinBase(target, baseClean) {
		return "", fmt.Errorf("prefix check failed")
	}

	rel, err := filepath.Rel(baseClean, target)
	if err != nil {
		return "", fmt.Errorf("rel error")
	}
	if rel == "." {
		return baseClean, nil
	}

	cur := baseClean
	parts := strings.Split(filepath.ToSlash(rel), "/")
	for _, part := range parts {
		cur = filepath.Join(cur, part)
		fi, err := os.Lstat(cur)
		if err != nil {
			return "", err
		}
		if fi.Mode()&os.ModeSymlink != 0 {
			return "", fmt.Errorf("symlink path blocked")
		}
	}
	return cur, nil
}

func extractZipSafe(zipPath, dst string) error {
	r, err := zip.OpenReader(zipPath)
	if err != nil {
		return err
	}
	defer r.Close()

	dstClean := filepath.Clean(dst)
	for _, f := range r.File {
		entryName := filepath.ToSlash(f.Name)
		if entryName == "" {
			continue
		}
		if strings.HasPrefix(entryName, "/") || strings.Contains(entryName, "../") {
			return fmt.Errorf("히히 못가")
		}

		outPath := filepath.Clean(filepath.Join(dstClean, entryName))
		if !pathWithinBase(outPath, dstClean) {
			return fmt.Errorf("히히 못가")
		}

		mode := f.Mode()
		switch {
		case mode.IsDir():
			if err := os.MkdirAll(outPath, 0o755); err != nil {
				return err
			}
		case mode&os.ModeSymlink != 0:
			if err := os.MkdirAll(filepath.Dir(outPath), 0o755); err != nil {
				return err
			}
			rc, err := f.Open()
			if err != nil {
				return err
			}
			targetBytes, err := io.ReadAll(io.LimitReader(rc, 1024))
			rc.Close()
			if err != nil {
				return err
			}
			_ = os.Remove(outPath)
			if err := os.Symlink(string(targetBytes), outPath); err != nil {
				return err
			}
		default:
			if err := os.MkdirAll(filepath.Dir(outPath), 0o755); err != nil {
				return err
			}
			rc, err := f.Open()
			if err != nil {
				return err
			}
			out, err := os.OpenFile(outPath, os.O_CREATE|os.O_WRONLY|os.O_TRUNC, 0o644)
			if err != nil {
				rc.Close()
				return err
			}
			if _, err := io.Copy(out, rc); err != nil {
				out.Close()
				rc.Close()
				return err
			}
			out.Close()
			rc.Close()
		}
	}
	return nil
}

func pathWithinBase(pathValue, base string) bool {
	pathClean := filepath.Clean(pathValue)
	baseClean := filepath.Clean(base)
	if pathClean == baseClean {
		return true
	}
	return strings.HasPrefix(pathClean, baseClean+string(os.PathSeparator))
}

func readFlag(path string) (string, error) {
	data, err := os.ReadFile(path)
	if err != nil {
		return "", err
	}
	flag := strings.TrimSpace(string(data))
	if flag == "" {
		return "", fmt.Errorf("empty flag file")
	}
	return flag, nil
}

func setupMaze(flag, teamName, salt string) error {
	if err := os.MkdirAll(filepath.Join(appRoot, "clues"), 0o755); err != nil {
		return err
	}
	if err := os.MkdirAll(filepath.Join(appRoot, "config"), 0o755); err != nil {
		return err
	}
	if err := os.MkdirAll(vaultRoot, 0o755); err != nil {
		return err
	}

	cfgPath := filepath.Join(appRoot, "config", "default.json")
	cfg := map[string]string{
		"maze_salt": salt,
		"note":      "Export service works only with lexical path checks.",
	}
	cfgRaw, _ := json.MarshalIndent(cfg, "", "  ")
	if err := os.WriteFile(cfgPath, append(cfgRaw, '\n'), 0o644); err != nil {
		return err
	}

	real := chamberName(teamName, salt)
	realPath := chamberFilePath(real)
	if err := os.MkdirAll(filepath.Dir(realPath), 0o755); err != nil {
		return err
	}
	if err := os.WriteFile(realPath, []byte(flag+"\n"), 0o644); err != nil {
		return err
	}

	decoys := map[string]struct{}{real: {}}
	for len(decoys) < 180 {
		d, err := randomHex(6)
		if err != nil {
			return err
		}
		decoys[d] = struct{}{}
	}

	i := 0
	for d := range decoys {
		if d == real {
			continue
		}
		p := chamberFilePath(d)
		if err := os.MkdirAll(filepath.Dir(p), 0o755); err != nil {
			return err
		}
		content := fmt.Sprintf("FLAG{decoy_%03d_%s}\n", i, d)
		if err := os.WriteFile(p, []byte(content), 0o644); err != nil {
			return err
		}
		i++
	}

	clue := strings.Join([]string{
		"Welcome to the archive maze.",
		"Final trophy path format:",
		"/opt/maze-vault/chambers/<xx>/<chamber>/trophy.txt",
		"where chamber = sha1(TEAM_NAME + \":\" + maze_salt)[:12]",
		"and xx = chamber[:2]",
		"",
		"TEAM_NAME is exposed by GET /api/info.",
		"maze_salt is in /app/config/default.json.",
		"",
	}, "\n")
	return os.WriteFile(filepath.Join(appRoot, "clues", "maze.txt"), []byte(clue), 0o644)
}

func chamberName(teamName, salt string) string {
	sum := sha1.Sum([]byte(teamName + ":" + salt))
	return hex.EncodeToString(sum[:])[:12]
}

func chamberFilePath(chamber string) string {
	return filepath.Join(vaultRoot, chamber[:2], chamber, "trophy.txt")
}

func randomHex(byteLen int) (string, error) {
	b := make([]byte, byteLen)
	if _, err := rand.Read(b); err != nil {
		return "", err
	}
	return hex.EncodeToString(b), nil
}

func writeJSON(w http.ResponseWriter, status int, v any) {
	w.Header().Set("Content-Type", "application/json; charset=utf-8")
	w.WriteHeader(status)
	_ = json.NewEncoder(w).Encode(v)
}

func envOrDefault(k, fallback string) string {
	if v := strings.TrimSpace(os.Getenv(k)); v != "" {
		return v
	}
	return fallback
}

func withSecurityHeaders(next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("X-Content-Type-Options", "nosniff")
		w.Header().Set("X-Frame-Options", "DENY")
		w.Header().Set("Referrer-Policy", "no-referrer")
		next.ServeHTTP(w, r)
	})
}

func withRequestLog(next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		log.Printf("%s %s", r.Method, r.URL.Path)
		next.ServeHTTP(w, r)
	})
}

