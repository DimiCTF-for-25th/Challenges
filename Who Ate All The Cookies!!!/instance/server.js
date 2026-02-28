import express from "express";
import cookieParser from "cookie-parser";
import path from "path";
import { fileURLToPath } from "url";

const app = express();
app.use(cookieParser());

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

const PORT = process.env.PORT || 3000;

const REAL_FLAG =
  process.env.REAL_FLAG || "DIMI{Jerry??_Did_you_ate_all_the_cookies???}";
const FAKE_FLAGS = ["dIMI{Not_me!}", "D1mi{idk}", "dimi{Hmm}"];

app.use("/static", express.static(path.join(__dirname, "public")));

function isBrowser(req) {
  const hasSecFetch = Boolean(
    req.headers["sec-fetch-mode"] || req.headers["sec-fetch-site"],
  );
  const ua = (req.headers["user-agent"] || "").toLowerCase();
  const looksLikeBrowserUA =
    ua.includes("mozilla") ||
    ua.includes("chrome") ||
    ua.includes("safari") ||
    ua.includes("firefox");
  return hasSecFetch || looksLikeBrowserUA;
}

app.get("/", (req, res) => {
  res.cookie("Alice", FAKE_FLAGS[0], {
    httpOnly: false,
    sameSite: "Lax",
    path: "/",
  });
  res.cookie("Tom", FAKE_FLAGS[1], {
    httpOnly: false,
    sameSite: "Lax",
    path: "/",
  });
  res.cookie("Curl", FAKE_FLAGS[2], {
    httpOnly: false,
    sameSite: "Lax",
    path: "/",
  });

  if (!isBrowser(req)) {
    res.cookie("Jerry", REAL_FLAG, {
      httpOnly: true,
      sameSite: "Lax",
      path: "/",
    });
  }

  res.sendFile(path.join(__dirname, "public", "index.html"));
});

app.listen(PORT);

