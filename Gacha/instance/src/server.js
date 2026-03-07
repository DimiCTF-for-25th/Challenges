const express = require("express");
const session = require("express-session");

const app = express();
app.use(express.json());
app.use(express.urlencoded({ extended: true }));

app.use(
  session({
    secret: "replace-this-secret",
    resave: false,
    saveUninitialized: true,
    cookie: { httpOnly: true },
  }),
);

const fs = require("fs");
const path = require("path");
const FLAG = fs.readFileSync(path.join(__dirname, "flag.txt"), "utf8").trim();
const FLAG_PARTS = splitInto5(FLAG);

const MAX_ROUNDS = 10;

function splitInto5(s) {
  const n = s.length;
  const base = Math.floor(n / 5);
  const rem = n % 5;
  const parts = [];
  let idx = 0;
  for (let i = 0; i < 5; i++) {
    const len = base + (i < rem ? 1 : 0);
    parts.push(s.slice(idx, idx + len));
    idx += len;
  }
  return parts;
}

function u01FromMathRandom() {
  return Math.random();
}

function nextRoll01Str() {
  const x = u01FromMathRandom();
  return x.toString();
}

const THRESH_S = 1 / 256;
const THRESH_A = 1 / 64;

function gradeFromDiff(diff) {
  if (diff <= THRESH_S) return "S";
  if (diff <= THRESH_A) return "A";
  return "B";
}

const ITEMS = {
  S: ["[S] 어느 한 선생님의 눈물", "[S] 힌트줄까요?", "[S] 수학"],
  A: ["[A] DlMI{wow!_fakeflag!!}", "[A] Crypto", "[A] 당근"],
  B: ["[B] 똥", "[B] DIMI{fake_flag}", "[B] 플래그 일부: '_'"],
};

function answerToU53Big(answerNum) {
  const v = Math.floor(answerNum * 2 ** 53);
  return BigInt(v);
}

function pickItem(grade, answerNum) {
  const arr = ITEMS[grade] || ["(unknown item)"];
  const a = answerToU53Big(answerNum);

  const mix = a ^ (a >> 33n) ^ (a << 11n);

  const idx = Number((mix & ((1n << 53n) - 1n)) % BigInt(arr.length));
  return arr[idx];
}

function ensureState(req) {
  if (!req.session.state) {
    req.session.state = {
      round: 1,
      hits: 0,
      currentAnswerStr: null,
      history: [],
    };
  }

  const st = req.session.state;

  if (st.currentAnswerStr === null && st.round <= MAX_ROUNDS && st.hits < 5) {
    st.currentAnswerStr = nextRoll01Str();
  }
  return st;
}

app.get("/", (req, res) => {
  const st = ensureState(req);
  res.type("html").send(renderHTML(st));
});

app.post("/submit", (req, res) => {
  const st = ensureState(req);

  if (st.round > MAX_ROUNDS)
    return res.status(400).json({ error: `Game over (${MAX_ROUNDS} rounds).` });
  if (st.hits >= 5) return res.status(400).json({ error: "Already cleared." });
  if (st.currentAnswerStr === null)
    return res.status(400).json({ error: "No active round." });

  const guessStr = String(req.body.guess ?? "").trim();
  const guessNum = Number(guessStr);

  if (!Number.isFinite(guessNum))
    return res
      .status(400)
      .json({ error: "Guess must be a number (0 <= x < 1)." });
  if (guessNum < 0 || guessNum >= 1)
    return res.status(400).json({ error: "Guess must satisfy 0 <= x < 1." });

  const answerStr = st.currentAnswerStr;
  const answerNum = Number(answerStr);
  if (!Number.isFinite(answerNum))
    return res.status(500).json({ error: "Internal error: invalid answer." });

  const correct = Object.is(guessNum, answerNum);

  const diff = Math.abs(guessNum - answerNum);

  const grade = correct ? "SSS" : gradeFromDiff(diff);
  const item = pickItem(grade, answerNum);

  let reward = null;
  let cleared = false;

  if (correct) {
    st.hits += 1;
    reward = FLAG_PARTS[st.hits - 1];
    if (st.hits >= 5) cleared = true;
  }

  st.history.unshift({
    round: st.round,
    guess: guessStr,
    answer: answerStr,
    correct,
    grade,
    item,
    reward,
    ts: Date.now(),
  });
  st.history = st.history.slice(0, 200);

  st.round += 1;
  st.currentAnswerStr = null;
  if (st.round <= MAX_ROUNDS && st.hits < 5) {
    st.currentAnswerStr = nextRoll01Str();
  }

  res.json({
    ok: true,
    correct,
    grade,
    item,
    answer: grade === "SSS" ? null : answerStr,
    reward,
    hits: st.hits,
    cleared,
    nextRound: st.round,
    gameOver: st.round > MAX_ROUNDS,
  });
});

app.post("/reset", (req, res) => {
  req.session.destroy(() => res.json({ ok: true }));
});

function renderHTML(st) {
  return `<!doctype html>
<html lang="ko">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width,initial-scale=1" />
  <title>GACHA-67</title>
  <style>
    body { font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif; margin: 24px; }
    .row { display:flex; gap:12px; flex-wrap:wrap; align-items:center; }
    button { padding:10px 12px; cursor:pointer; }
    input { padding:10px 12px; width: 420px; max-width: 100%; }
    .card { border:1px solid #ddd; border-radius:12px; padding:12px; margin:12px 0; }
    .muted { color:#666; }
    .hist { font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; }
    code { background:#f5f5f5; padding:2px 6px; border-radius:6px; }
  </style>
</head>
<body>
  <h1>DIMI-FLAG-67</h1>
  <p class="muted">
    Round: <b id="roundNow">${st.round}</b> / ${MAX_ROUNDS} · Hits: <b id="hitsNow">${st.hits}</b> / 5
  </p>

  <div class="row">
    <input id="guessInput" placeholder="0 ≤ x < 1 실수를 입력하세요 (예: 0.1234)" />
    <button id="submitBtn">Submit</button>
    <button id="resetBtn">Reset</button>
  </div>

  <div class="card">
    <div><b>결과</b></div>
    <div class="muted" id="resultText">-</div>
  </div>

  <div class="card">
    <div><b>기록</b></div>
    <div id="hist" class="hist"></div>
  </div>

<script>
  const st = ${JSON.stringify({
    round: st.round,
    hits: st.hits,
    history: st.history.slice(0, 20),
  })};

  function renderHistory() {
    const el = document.getElementById('hist');
    if (!st.history.length) { el.textContent = '(empty)'; return; }
    el.innerHTML = st.history.map(h => {
      const status = h.correct ? 'O' : 'X';
      const reward = h.reward ? ' reward=' + h.reward : '';
      return \`#\${h.round} \${status} item=<code>\${h.item}</code> guess=<code>\${h.guess}</code> answer=<code>\${h.correct ? '***' : h.answer}</code>\${reward}\`;
    }).join('<br/>');
  }
  renderHistory();

  function setResult(html) {
    document.getElementById('resultText').innerHTML = html;
  }

  async function post(url, body) {
    const r = await fetch(url, {
      method:'POST',
      headers:{'Content-Type':'application/json'},
      body: JSON.stringify(body||{})
    });
    const j = await r.json().catch(()=> ({}));
    if (!r.ok) throw new Error(j.error || 'request failed');
    return j;
  }

  document.getElementById('submitBtn').onclick = async () => {
    try {
      const guess = document.getElementById('guessInput').value.trim();
      const j = await post('/submit', { guess });
      document.getElementById('roundNow').textContent = String(j.nextRound);
      document.getElementById('hitsNow').textContent = String(j.hits);

      let msg = \`제출: <code>\${guess||'(empty)'}</code> → \${j.correct ? '<b>O</b>' : '<b>X</b>'}<br/>\`;
      msg += \`아이템: <b>\${j.item}</b><br/>\`;
      if (j.grade !== "SSS") msg += \`정답 실수: <code>\${j.answer}</code><br/>\`;
      if (j.reward) msg += \`플래그(일부): <code>\${j.reward}</code><br/>\`;

      setResult(msg);
      if (j.cleared) alert('Nice!!!');

      st.history.unshift({
        round: j.nextRound - 1,
        guess,
        answer: j.grade === "SSS" ? "***" : j.answer,
        correct: j.correct,
        grade: j.grade,
        item: j.item,
        reward: j.reward
      });
      st.history = st.history.slice(0, 20);
      renderHistory();
    } catch (e) {
      setResult('Error: ' + e.message);
    }
  };

  document.getElementById('resetBtn').onclick = async () => {
    await post('/reset');
    location.reload();
  };
</script>
</body>
</html>`;
}

app.listen(31337, () => console.log("http://localhost:31337"));

