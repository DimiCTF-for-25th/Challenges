const express = require('express');
const path = require('path');
const fs = require('fs');
const session = require('express-session');
const sqlite3 = require('sqlite3').verbose();

const app = express();
const PORT = 31337;
const DB_PATH = path.join(__dirname, 'data', 'company.db');
const BOARD_SEED_POSTS = [
  {
    title: '운영 공지',
    body: '이 게시판은 CTF 시나리오용 화면으로 표시됩니다.',
    author: 'DIMICTF Staff',
    createdAt: '2026-03-01 09:30'
  },
  {
    title: '피드백 안내',
    body: '출제 관련 피드백은 운영 채널로 전달해주세요.',
    author: 'Challenge Ops',
    createdAt: '2026-03-02 14:10'
  }
];

fs.mkdirSync(path.dirname(DB_PATH), { recursive: true });
const db = new sqlite3.Database(DB_PATH);

function run(sql, params = []) {
  return new Promise((resolve, reject) => {
    db.run(sql, params, function onRun(err) {
      if (err) {
        reject(err);
        return;
      }
      resolve(this);
    });
  });
}

function get(sql, params = []) {
  return new Promise((resolve, reject) => {
    db.get(sql, params, (err, row) => {
      if (err) {
        reject(err);
        return;
      }
      resolve(row);
    });
  });
}

function all(sql, params = []) {
  return new Promise((resolve, reject) => {
    db.all(sql, params, (err, rows) => {
      if (err) {
        reject(err);
        return;
      }
      resolve(rows);
    });
  });
}

async function initDb() {
  await run(`
    CREATE TABLE IF NOT EXISTS users (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      username TEXT UNIQUE NOT NULL,
      password TEXT NOT NULL,
      role TEXT NOT NULL,
      display_name TEXT NOT NULL
    )
  `);

  await run(`
    CREATE TABLE IF NOT EXISTS news (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      title TEXT NOT NULL,
      body TEXT NOT NULL
    )
  `);

  await run(`
    CREATE TABLE IF NOT EXISTS internal_docs (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      title TEXT NOT NULL,
      content TEXT NOT NULL
    )
  `);

  const userCount = await get('SELECT COUNT(*) AS count FROM users');
  if (!userCount || userCount.count === 0) {
    await run(
      `INSERT INTO users (username, password, role, display_name) VALUES (?, ?, ?, ?), (?, ?, ?, ?)` ,
      [
        'ceo',
        'Q4Vision2026!',
        'admin',
        'Han Min-Jun',
        'partner',
        'welcome123',
        'partner',
        'Partner Liaison'
      ]
    );
  }

  const newsCount = await get('SELECT COUNT(*) AS count FROM news');
  if (!newsCount || newsCount.count === 0) {
    await run(
      `INSERT INTO news (title, body) VALUES (?, ?), (?, ?), (?, ?)` ,
      [
        'DIMICTF, Smart Factory MOU 체결',
        '국내 5개 제조 거점에 예지보전 솔루션을 공급하기 위한 전략 협약을 체결했습니다.',
        '해외 파트너십 확대',
        '싱가포르와 독일 리전으로 산업 데이터 플랫폼 서비스를 확장했습니다.',
        'ESG 성과 보고서 공개',
        '전력 사용량 18% 절감과 Scope-2 배출량 감소 성과를 발표했습니다.'
      ]
    );
  }

  // Keep branding consistent even when an old DB already exists.
  await run(`UPDATE news SET title = REPLACE(title, 'Asterion Dynamics', 'DIMICTF')`);

  const docCount = await get('SELECT COUNT(*) AS count FROM internal_docs');
  if (!docCount || docCount.count === 0) {
    await run(
      `INSERT INTO internal_docs (title, content) VALUES (?, ?)` ,
      ['Restricted Brief', 'FLAG{최선을_다하고_있으니_출제자를_응원해주세요_여러분도_화이팅입니다!!}']
    );
  }
}

function requireAuth(req, res, next) {
  if (!req.session.user) {
    res.redirect('/login');
    return;
  }
  next();
}

function hasBlockedSqlKeyword(input) {
  return SQL_KEYWORD_FILTER.some((pattern) => pattern.test(input));
}

function getBoardPosts(req) {
  const fakePosts = Array.isArray(req.session.fakeBoardPosts)
    ? req.session.fakeBoardPosts
    : [];
  return [...fakePosts, ...BOARD_SEED_POSTS];
}

app.set('view engine', 'ejs');
app.set('views', path.join(__dirname, 'views'));

app.use(express.urlencoded({ extended: false }));
app.use(express.static(path.join(__dirname, 'public')));
app.use(
  session({
    secret: '3d2309jsdlkvn3PQE9K9s9akjd',
    resave: false,
    saveUninitialized: false,
    cookie: {
      httpOnly: true,
      sameSite: 'lax',
      maxAge: 1000 * 60 * 30
    }
  })
);

app.use((req, res, next) => {
  res.locals.user = req.session.user || null;
  next();
});

app.get('/', (req, res) => {
  res.render('home');
});

app.get('/login', (req, res) => {
  if (req.session.user) {
    res.redirect('/portal');
    return;
  }

  res.render('login', { error: null });
});

app.post('/login', async (req, res, next) => {
  const username = (req.body.username || '').trim();
  const password = (req.body.password || '').trim();

  if (!username || !password) {
    res.status(400).render('login', { error: '아이디와 비밀번호를 입력하세요.' });
    return;
  }

  try {
    // CTF intentionally vulnerable query: SQL injection is possible here.
    const vulnerableQuery = `
      SELECT id, username, role, display_name
      FROM users
      WHERE username = '${username}' AND password = '${password}'
      LIMIT 1
    `;

    const account = await get(vulnerableQuery);

    if (!account) {
      res.status(401).render('login', { error: '로그인 정보가 일치하지 않습니다.' });
      return;
    }

    req.session.user = account;
    res.redirect('/portal');
  } catch (err) {
    next(err);
  }
});

app.get('/portal', requireAuth, async (req, res, next) => {
  try {
    let internalDoc = null;

    if (req.session.user.role === 'admin') {
      internalDoc = await get(
        'SELECT title, content FROM internal_docs ORDER BY id DESC LIMIT 1'
      );
    }

    res.render('portal', { internalDoc });
  } catch (err) {
    next(err);
  }
});

app.get('/board', requireAuth, (req, res) => {
  const notice = req.session.boardNotice || null;
  req.session.boardNotice = null;

  res.render('board', { notice, posts: getBoardPosts(req) });
});

app.post('/board', requireAuth, (req, res) => {
  const title = (req.body.title || '').trim();
  const body = (req.body.body || '').trim();

  if (!title || !body) {
    res.status(400).render('board', {
      notice: '제목과 내용을 입력하세요.',
      posts: getBoardPosts(req)
    });
    return;
  }

  if (!Array.isArray(req.session.fakeBoardPosts)) {
    req.session.fakeBoardPosts = [];
  }

  // Intentionally not persisted to DB (CTF disguise behavior).
  req.session.fakeBoardPosts.unshift({
    title,
    body,
    author: req.session.user.display_name,
    createdAt: new Date().toLocaleString('ko-KR')
  });
  req.session.fakeBoardPosts = req.session.fakeBoardPosts.slice(0, 10);
  req.session.boardNotice = '게시글이 등록되었습니다.';
  res.redirect('/board');
});

app.post('/logout', (req, res, next) => {
  req.session.destroy((err) => {
    if (err) {
      next(err);
      return;
    }
    res.redirect('/');
  });
});

app.use((err, req, res, next) => {
  console.error(err);
  res.status(500).send('Internal Server Error');
});

if (require.main === module) {
  initDb()
    .then(() => {
      app.listen(PORT, () => {
        console.log(`Server is running at http://localhost:${PORT}`);
      });
    })
    .catch((err) => {
      console.error('Failed to initialize database:', err);
      process.exit(1);
    });
}

module.exports = {
  app,
  initDb,
  db
};
