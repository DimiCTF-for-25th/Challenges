<?php
declare(strict_types=1);

use Twig\Environment;
use Twig\Extension\SandboxExtension;
use Twig\Loader\ArrayLoader;
use Twig\Sandbox\SecurityPolicy;

require dirname(__DIR__) . '/vendor/autoload.php';

error_reporting(0);
ini_set('display_errors', '0');
ini_set('display_startup_errors', '0');

const DB_PATH = __DIR__ . '/../var/app.db';
const FLAG_HINT_PATH = '/opt/flag/flag.txt';
const MAX_SNIPPET_BYTES = 1800;

const BANNED_TOKENS = [
    'system',
    'exec',
    'passthru',
    'shell_exec',
    'proc_open',
    'popen',
    'call_user_func',
    'call_user_func_array',
    'ob_start',
    'ob_end_flush',
    'ini_set',
    'display_errors',
    'error_reporting',
    'flag',
    'cat',
    'tac',
    'less',
    'more',
    'head',
    'tail',
    'base64',
    'file_get_contents',
    'fopen',
    'readfile',
    'include',
    'source',
];

function h(string $value): string
{
    return htmlspecialchars($value, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
}

function db(): PDO
{
    static $pdo = null;
    if ($pdo instanceof PDO) {
        return $pdo;
    }

    $dir = dirname(DB_PATH);
    if (!is_dir($dir)) {
        mkdir($dir, 0775, true);
    }

    $pdo = new PDO('sqlite:' . DB_PATH, null, null, [
        PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
        PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
    ]);

    $pdo->exec(
        'CREATE TABLE IF NOT EXISTS previews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            snippet TEXT NOT NULL,
            digest TEXT NOT NULL,
            created_at TEXT NOT NULL
        )'
    );

    return $pdo;
}

function recentPreviews(int $limit = 8): array
{
    $stmt = db()->prepare('SELECT id, name, digest, created_at FROM previews ORDER BY id DESC LIMIT :limit');
    $stmt->bindValue(':limit', $limit, PDO::PARAM_INT);
    $stmt->execute();

    return $stmt->fetchAll();
}

function savePreview(string $name, string $snippet, string $digest): void
{
    $stmt = db()->prepare('INSERT INTO previews (name, snippet, digest, created_at) VALUES (?, ?, ?, datetime("now"))');
    $stmt->execute([$name, $snippet, $digest]);
}

function blockedToken(string $snippet): ?string
{
    foreach (BANNED_TOKENS as $token) {
        if (stripos($snippet, $token) !== false) {
            return $token;
        }
    }

    return null;
}

function makeTwig(): Environment
{
    $loader = new ArrayLoader();
    $policy = new SecurityPolicy(
        ['if', 'for', 'set', 'apply'],
        ['escape', 'e', 'upper', 'lower', 'length', 'join', 'first', 'last', 'default', 'trim', 'slice', 'sort', 'keys', 'split', 'merge', 'replace'],
        [],
        [],
        []
    );

    $twig = new Environment($loader, [
        'debug' => false,
        'cache' => false,
        'autoescape' => 'html',
        'strict_variables' => false,
    ]);
    $twig->addExtension(new SandboxExtension($policy, true));

    return $twig;
}

function wrapSnippet(string $snippet): string
{
    return <<<TWIG
<section class="preview-card">
  <header>
    <div>
      <p class="eyebrow">Digest-only preview</p>
      <h2>{{ project_name }}</h2>
    </div>
    <div class="meta">
      <span>{{ build_label }}</span>
      <span>{{ user.name|e }}</span>
    </div>
  </header>

  <div class="preview-body">
$snippet
  </div>

  <footer>
    <span>{{ motd|e }}</span>
    <span>{{ products|length }} catalog items</span>
  </footer>
</section>
TWIG;
}

function baseContext(string $name): array
{
    return [
        'project_name' => 'Basilica Mail Studio',
        'build_label' => getenv('APP_BUILD') ?: 'twig-3.3.7-lab',
        'motd' => 'Production mode hides raw previews and errors.',
        'user' => [
            'name' => $name !== '' ? $name : 'guest',
            'tier' => 'trial',
            'id' => 413,
        ],
        'products' => [
            ['sku' => 'MAIL-001', 'name' => 'Digest preview', 'price' => 49],
            ['sku' => 'MAIL-002', 'name' => 'Variant testing', 'price' => 99],
            ['sku' => 'MAIL-003', 'name' => 'Queued rollouts', 'price' => 129],
        ],
    ];
}

function page(string $body, string $title = 'Basilica Mail Studio'): void
{
    header('Content-Type: text/html; charset=utf-8');
    echo '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">';
    echo '<title>' . h($title) . '</title>';
    echo '<style>
        :root{color-scheme:dark;--bg:#0b1020;--panel:#111936;--muted:#8fa1d1;--text:#f3f7ff;--edge:#283663;--accent:#83a9ff;--danger:#ff8f8f;}
        *{box-sizing:border-box}body{margin:0;font-family:ui-sans-serif,system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;background:radial-gradient(circle at top,#15214b 0,#0b1020 55%);color:var(--text)}
        a{color:var(--accent)} main{max-width:1100px;margin:0 auto;padding:32px 20px 56px}
        .panel{background:rgba(17,25,54,.92);border:1px solid var(--edge);border-radius:18px;padding:22px;box-shadow:0 22px 70px rgba(0,0,0,.28)}
        h1,h2,h3,p{margin-top:0} h1{font-size:32px;margin-bottom:10px} h2{font-size:22px;margin-bottom:10px} h3{font-size:16px;margin-bottom:8px;color:var(--muted);text-transform:uppercase;letter-spacing:.08em}
        p,li,code,pre,textarea,input,button{font-size:14px;line-height:1.55} .muted{color:var(--muted)} .danger{color:var(--danger)} .success{color:#b7f0b7}
        label{display:block;margin-bottom:8px;font-weight:600} input,textarea{width:100%;border-radius:12px;border:1px solid var(--edge);background:#0a1229;color:var(--text);padding:12px 14px}
        textarea{min-height:320px;resize:vertical;font-family:ui-monospace,SFMono-Regular,Menlo,monospace} button{appearance:none;border:none;border-radius:12px;background:#7fa4ff;color:#081127;padding:12px 16px;font-weight:700;cursor:pointer}
        button:hover{filter:brightness(1.05)} .stack>*+*{margin-top:14px} .note{padding:14px 16px;border-radius:14px;background:#0d1530;border:1px solid var(--edge)}
        table{width:100%;border-collapse:collapse} th,td{padding:10px 8px;border-top:1px solid var(--edge);text-align:left;font-size:13px;vertical-align:top} th{color:var(--muted);font-weight:600}
        .result{padding:16px;border-radius:14px;background:#0c1731;border:1px solid #34519d} .digest{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;word-break:break-all}
        ul{padding-left:18px;margin-bottom:0} .eyebrow{margin:0 0 8px;color:var(--muted);text-transform:uppercase;letter-spacing:.1em;font-size:12px}
        .small{font-size:12px} .kbd{padding:2px 6px;border:1px solid var(--edge);border-radius:8px;background:#0a1229;font-family:ui-monospace,SFMono-Regular,Menlo,monospace}
        .preview-card{border:1px dashed #4a63aa;padding:14px;border-radius:12px;background:rgba(255,255,255,.02)}
        .preview-card header,.preview-card footer{display:flex;justify-content:space-between;gap:12px;align-items:flex-start}.preview-body{padding:14px 0}.meta{display:flex;flex-direction:column;text-align:right;color:#9eb4ef}
    </style></head><body><main>';
    echo $body;
    echo '</main></body></html>';
}

function renderHome(?string $flash = null, bool $error = false): void
{
    ob_start();
    ?>
    <section class="panel stack" style="max-width: 820px; margin: 0 auto;">
      <div>
        <h1>Twig</h1>
        <p class="muted">어디 한 번 뚫어보시지</p>
      </div>

      <?php if ($flash !== null): ?>
        <div class="note <?= $error ? 'danger' : 'success' ?>"><?= h($flash) ?></div>
      <?php endif; ?>

      <form method="post" action="/preview" class="stack">
        <div>
          <label for="snippet">Twig fragment</label>
          <textarea id="snippet" name="snippet" spellcheck="false">{{ user.name|e }}</textarea>
        </div>
        <button type="submit">Render digest</button>
      </form>
    </section>
    <?php
    page((string) ob_get_clean());
}

$path = parse_url($_SERVER['REQUEST_URI'] ?? '/', PHP_URL_PATH) ?: '/';
$method = strtoupper($_SERVER['REQUEST_METHOD'] ?? 'GET');

if ($path === '/healthz') {
    header('Content-Type: text/plain; charset=utf-8');
    echo "ok\n";
    exit;
}

if ($path === '/' && $method === 'GET') {
    renderHome();
    exit;
}

if ($path === '/preview' && $method === 'POST') {
    $name = 'guest';
    $snippet = trim((string) ($_POST['snippet'] ?? ''));

    if ($snippet === '') {
        renderHome('Empty templates are not accepted.', true);
        exit;
    }

    if (strlen($snippet) > MAX_SNIPPET_BYTES) {
        renderHome('Snippet too large. Limit: ' . MAX_SNIPPET_BYTES . ' bytes.', true);
        exit;
    }

    $blocked = blockedToken($snippet);
    if ($blocked !== null) {
        http_response_code(400);
        renderHome('Legacy scrubber rejected raw token: ' . $blocked, true);
        exit;
    }

    $twig = makeTwig();
    $source = wrapSnippet($snippet);
    $context = baseContext($name);

    ob_start();
    $rendered = $twig->createTemplate($source)->render($context);
    ob_get_clean();

    $digest = hash('sha256', $rendered);
    savePreview($name, $snippet, $digest);

    $rows = recentPreviews();
    ob_start();
    ?>
    <div style="max-width: 900px; margin: 0 auto;" class="stack">
      <section class="panel stack">
        <div>
          <p class="eyebrow">Render complete</p>
          <h1>Digest only</h1>
          <p class="muted">The HTML body is not reflected back. Only the deterministic digest of the rendered result is shown.</p>
        </div>

        <div class="result stack">
          <div>
            <strong>sha256(rendered_html)</strong>
            <div class="digest"><?= h($digest) ?></div>
          </div>
          <div class="small muted">Rendered length: <?= strlen($rendered) ?> bytes</div>
          <div class="small muted">Submission stored in local history for realism.</div>
        </div>

        <div class="note small">
          Successful render note: any direct command output sent to STDOUT during a non-crashing render is discarded before the response is finalized.
        </div>

        <p><a href="/">← back to editor</a></p>
      </section>

      <section class="panel stack">
        <div>
          <h2>Recent preview digests</h2>
          <table>
            <thead><tr><th>ID</th><th>Name</th><th>Digest</th><th>UTC</th></tr></thead>
            <tbody>
            <?php foreach ($rows as $row): ?>
              <tr>
                <td><?= (int) $row['id'] ?></td>
                <td><?= h($row['name']) ?></td>
                <td class="small"><code><?= h(substr($row['digest'], 0, 18)) ?>…</code></td>
                <td><?= h($row['created_at']) ?></td>
              </tr>
            <?php endforeach; ?>
            </tbody>
          </table>
        </div>

        <div class="note small">
          Production reminder: runtime configuration is still process-local if you find a way to reach it from inside the template engine.
        </div>
      </section>
    </div>
    <?php
    page((string) ob_get_clean(), 'Digest ready');
    exit;
}

http_response_code(404);
page('<section class="panel"><h1>404</h1><p class="muted">Route not found.</p><p><a href="/">Back</a></p></section>', 'Not found');