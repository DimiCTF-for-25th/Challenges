# Challenges for "DimiCTF for 25th"

문제 출제자님께서는 문제 이름으로 된 브랜치를 만들어 문제를 올려주시기 바랍니다.

## 문제 디렉토리 구조

```
Challenge/
	session-basic/
		exploit/
			.venv/
			ex.md
			ex.py
		instance/
			.challignore
			Dockerfile
			src/
				.env
				flag.txt
				app.js
				package.json
				package-lock.json
		chall.json
```
- `chall.json`은 문제에 대한 정보를 담고 있는 파일입니다. 형식은 다음과 같으며, 주석은 꼭 지워주셔야 합니다.
- ignore이 없다면 `[]`로, flagFile이 없다면 `null`로 표기해주시기 바랍니다.
```json
{
	"title": "Example Chall", // Same as directory listing
	"publishTime": "2025-12-26 15:30 KST", // Always in KST
	"isPrivate": false, // If true, only admins can see the challenge
	"category": "PWN",
	"score": 100, // Score of the challenge: real score will be calculated during the contest
	"description": "Can you solve this example challenge?",
	"isBlackbox": false, // If true, source code won't be provided. Syncs with "flagfile" and "ignore" field.
	"flagFile": "flag.txt", // Replaces with DIMI{example_flag} when source code is provided
	"ignore": ["main.c"], // Deletes the file when source code is provided
	"flag": ["DIMI{haha_you_solved_this_challenge!}", "DIMI{HAHA_YOU_SOLVED_THIS_CHALLENGE!}"] // Multiple flags are supported
}
```
- `instance/` 디렉토리는 사용자에게 제공되면서 서버에서 새로운 docker instance를 만들었을 때 돌아가는 코드입니다.
	+ `instance/` 내의 내용은 자동으로 압축파일로 제공됩니다.
	+ 사용자에게 제공되면 안되는 파일은 `.challignore`에 `.gitignore` 형식으로 추가합니다.
	+ `Dockerfile`과 `.challignore`가 존재하면 instance를 만들 수 있게 되고, 둘 중 하나라도 없을 시 코드만 제공됩니다.
	+ 용량이 큰 포렌식 문제의 경우 `chall.json`에 구글 드라이브를 연결하여 출제 부탁드립니다.
- `exploit/` 디렉토리는 사용자에게 제공되지 않습니다. PoC 또는 실제 풀이 코드 등 자유롭게 작성해 주시면 됩니다.

## Git 사용법

```sh
git clone https://github.com/DimiCTF-for-25th/Challenges  # repo 로컬에 클론하기
cd Challenges  # repo 디렉토리에 들어가기
git checkout -b "문제이름"  # 브랜치 생성/변경하기
```
이 상태에서 문제를 만들어 주시면 되겠습니다.

branch 이름, 문제 이름 규칙은 다음과 같습니다.

**문제 이름**
문제 이름은 자유롭게 지을 수 있지만, 슬래시(`/`)와 백스래시(`\`), 원화기호(`₩`)를 사용하시면 안됩니다.
- `Tka@1Qhd? ㅋ`
- `로그인 우회 (101)`

**브랜치 이름**
브랜치 이름은 문제 이름 중 alphanum만을 하이픈(`-`)으로 연결해 만들어야 합니다.
- `Tka-1Qhd`
- `login-bypass-101`
브랜치 이름은 다음을 포함하면 안됩니다.
- 공백
- 대문자
- 언더스코어(`_`)
- 점 등 하이픈을 제외한 특수문자

> [!Warning]
> main 브랜치가 아닌 자신의 브랜치에서 변경할 수 있도록 특히 주의해주시기 바랍니다.
> main 브랜치에서 커밋한 내용은 사라질 수 있습니다.
> `git status`를 사용하여 현재 브랜치를 확인할 수 있습니다.

문제를 다 만드시고 commit과 push를 하시면 해당 github 브랜치에 변경사항이 반영됩니다.

```sh
git status  # 자신의 브랜치인지 확인[중요!]
git add .
git commit -m "커밋메시지"
git push
git push -u origin "브랜치"  # 만약 push를 처음 하는 경우 이 명령어를 사용합니다.
```

커밋메시지는 알아볼 수 있도록 적당히 적으시면 됩니다.
예시는 다음과 같습니다.

- add: 파일 이름 / 기능 이름
- fix: 로직 요약
- update: 문제 설명에 힌트 추가

- 만약 잘못된 브랜치에 변경을 했다면 [잘못된 브랜치](https://github.com/DimiCTF-for-25th/Challenges?tab=readme-ov-file#%EC%9E%98%EB%AA%BB%EB%90%9C-%EB%B8%8C%EB%9E%9C%EC%B9%98)를 참고하십시오.
- 만약 push를 하는 도중 오류가 발생했다면 [Github PAT](https://github.com/DimiCTF-for-25th/Challenges?tab=readme-ov-file#github-pat)를 참고하십시오.

## GitHub 사용법

git push까지 완료하셨다면 수정내용을 main에 반영할 차례입니다. 
이것을 위해서는 PR이라는 것을 때려야 하는데요,

- GitHub에서 Pull requests -> New pull request를 선택
- base를 main으로, compare를 자신의 브랜치로 선택하시고 변경사항을 확인하신 후 Create pull request 선택 [만약 conflict 등 오류가 발생했다면 디코에 말씀해 주세요!]

이후 Merge는 검토 후 관리자가 승인합니다. 
만약 피드백이 날라왔다면 compare하는 브랜치에 바로 push하시면 pr에도 변경사항 반영됩니다. 

### 잘못된 브랜치

잘못된 브랜치에 문제를 만들고, 아직 커밋을 하지 않은 상태라면 다음과 같이 문제를 해결할 수 있습니다. 
```sh
git status  # 잘못된 브랜치인지 확인
git stash  # 변경사항 임시저장
git branch  # 정확한 브랜치가 있는지 확인
```
만약 정확한 브랜치가 **있다면**:
```sh
git checkout "정확한 브랜치명"
git stash apply
```
만약 정확한 브랜치가 **없다면**:
```sh
git checkout main
git pull
git checkout -b "브랜치명"
git stash apply
```
이후 평소처럼 commit과 push를 진행하시면 되겠습니다.

### Github PAT

만약 push를 하는 도중 오류가 발생했다면 Github 인증 오류일 가능성이 높습니다.
```sh
[lanzarote@lanzarotelinux Challenges]$ git commit -m "fix: Dockerfile"
[dev c9cff737] fix: Dockerfile
 1 file changed, 1 insertion(+), 2 deletions(-)
[lanzarote@lanzarotelinux Challenges]$ git push
Username for 'https://github.com': lanzarote0tr
Password for 'https://lanzarote0tr@github.com':
remote: Invalid username or token. Password authentication is not supported for Git operations.
fatal: Authentication failed for 'https://github.com/DimiCTF-for-25th/Challenges'
```
다음과 같이 PAT(Personal Access Token)를 생성하여 문제를 해결할 수 있습니다.

- https://github.com/settings/tokens로 이동합니다. 
	+ 프로필 이미지 > Settings > Developer settings > Personal access tokens > Tokens (classic)
- 오른쪽 위의 Generate new token (classic)을 선택합니다.
- 2FA를 진행합니다.
- 적당한 expiration date와 repo 권한을 enable한 후, Generate token을 합니다. 
- 다시 `git push`를 시도하는데, 이번에는 Password 대신에 PAT를 입력합니다.
- PAT가 시스템에 잘 저장되었는지 확인하고 브라우저 창을 닫습니다.
