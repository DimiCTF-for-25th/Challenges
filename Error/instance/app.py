from flask import Flask, request, render_template_string
from markupsafe import escape
import builtins
import os
import re

app = Flask(__name__)


APP_DIR = os.path.dirname(os.path.abspath(__file__))


def template_open(path, *args, **kwargs):
    normalized = os.path.normpath(path).replace("\\", "/")
    if normalized != "flag.txt":
        raise FileNotFoundError("permission denied")

    target = os.path.join(APP_DIR, normalized)
    return builtins.open(target, *args, **kwargs)


def is_valid_id(user_id: str) -> bool:
    return bool(re.fullmatch(r"[A-Za-z0-9]{4,12}", user_id))


FORM_TEMPLATE = """
<!DOCTYPE html>
<html lang="ko">
<head>
    <meta charset="UTF-8">
    <title>SSTI Signup Lab</title>
    <style>
        body { font-family: Arial, sans-serif; background:#f7f7fb; color:#222; margin:0; padding:40px; }
        .box { max-width:420px; margin:0 auto; padding:20px; background:#fff; border:1px solid #ddd; border-radius:10px; }
        h2 { margin-top:0; }
        .hint { color:#666; font-size:13px; }
        label { display:block; margin-top:10px; margin-bottom:4px; }
        input, button { width:100%; box-sizing:border-box; padding:9px; }
        button { margin-top:10px; cursor:pointer; }
        .error-msg { color:#c00; font-size:12px; margin-top:12px; }
    </style>
</head>
<body>
    <div class="box">
        <h2>HI!</h2>
        <p class="hint">아이디는 영문/숫자 4~12자만 가능합니다.</p>
        <p class="hint">아이디에 특수문자 사용은 불가합니다.</p>
        <form method="post" action="/">
            <label for="user_id">ID</label>
            <input id="user_id" name="id" type="text" required>
            <label for="password">Password</label>
            <input id="password" name="password" type="password" required>
            <button type="submit">회원가입</button>
        </form>
        {{ERROR_SLOT}}
    </div>
</body>
</html>
"""

ERROR_SLOT = "{{ERROR_SLOT}}"


@app.route("/", methods=["GET", "POST"])
def signup():
    if request.method == "GET":
        return render_template_string(FORM_TEMPLATE.replace(ERROR_SLOT, ""))

    user_id = request.form.get("id", "")

    if not is_valid_id(user_id):
        error_msg = f'<div class="error-msg">회원가입 실패: {user_id}는 잘못된 아이디 입니다.</div>'
        try:
            return render_template_string(
                FORM_TEMPLATE.replace(ERROR_SLOT, error_msg),
                open=template_open
            )
        except Exception:
            return FORM_TEMPLATE.replace(ERROR_SLOT, '<div class="error-msg">회원가입 실패: 잘못된 아이디 입니다.</div>')

    return f"Welcome, {escape(user_id)}"


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)

