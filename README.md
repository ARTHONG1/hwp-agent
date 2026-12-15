# 한글 작업실 · HWP Agent

**채팅에 원본을 첨부하고 원하는 작업을 말하세요.** 설치한 작업실에서 에이전트가 첨부를 받아 원본을 보관하고, 완성 파일과 첫 장 미리보기를 대화로 돌려줍니다.

**[브라우저에서 한글 문서 만들기](https://arthong1.github.io/hwp-agent/)**　·　[Windows 설치 ZIP](https://github.com/ARTHONG1/hwp-agent/archive/refs/tags/v1.1.0.zip)　·　[AI 에이전트 지침](AGENTS.md)

## 처음 한 번 설정하기

> https://github.com/ARTHONG1/hwp-agent 의 AGENTS.md에 따라 내 PC에 한글 작업실과 채팅 자동 처리를 설치해 줘. 기존 작업실이 있으면 채팅 기능만 추가해 줘. 이후 첨부는 자동으로 보관하고 결과 파일과 미리보기를 이 채팅에 보내 줘.

## 설치한 뒤에는

설치된 작업 폴더에서 AI 채팅을 열고 원본을 첨부한 다음 아래처럼 요청하세요.

> 이 안내문에서 행사일을 5월 12일로 바꿔 줘. 표는 유지하고 한글과 PDF로 보내 줘.

| 시점 | 에이전트가 하는 일 |
|---|---|
| 첨부 메시지를 처리할 때 | 이번 첨부만 `input/작업ID/`에 복사하고 원본 해시를 대조합니다. 이름이 같아도 덮어쓰지 않습니다. |
| 문서 작업을 할 때 | `work/chat/작업ID/`에서 작업하고 완성본을 확인합니다. |
| 답변할 때 | 선택한 결과만 `output/작업ID/`에 보관합니다. 채팅에 파일과 가능한 첫 쪽을 표시합니다. 수정 요청은 새 작업으로 분리합니다. |

**필요한 권한**　에이전트가 첨부 원본을 읽고 작업 폴더에 파일을 쓸 수 있어야 합니다. 설치된 스킬은 에이전트가 메시지를 처리할 때 동작합니다. 대화 밖에서 업로드 이벤트를 감시하지 않습니다. 앱이 파일 첨부를 지원하지 않으면 열 수 있는 로컬 링크를 사용합니다. 웹 전용 에이전트는 PC의 폴더에 자동 저장할 수 없습니다. 앱이 지원하지 않는 파일 전달 권한을 이 스킬이 추가하지는 않습니다.

### 기존 1.0 작업실에 추가하기

위 설치 요청을 에이전트에 한 번 보내거나, 새 버전 압축을 푼 저장소 루트에서 다음 명령을 실행합니다. 기존 위치를 사용하세요.

```powershell
$target = "$env:USERPROFILE\HWP-Workspace"
& "$target\tools\hwp-python.cmd" .\setup-hwp-workspace\scripts\enable_chat.py $target
```

기존 AGENTS.md는 work 아래에 백업하고 새 규칙을 추가합니다. 도구와 설정을 다시 설치하지 않습니다. 반영 후 기존 작업 폴더에서 새 대화를 열어 주세요.


**피클·메타 뮤즈 등 브라우저를 쓰는 AI에게 문서를 맡길 때**

> https://arthong1.github.io/hwp-agent/ 를 열고 독서 모임 안내문을 작성해 줘. 제목과 본문을 입력하고 HWPX 다운로드를 눌러서 파일을 전달해 줘. 파일 전달이 안 되면 붙여 넣을 제목과 본문을 줘.

에이전트가 사용하는 원격 브라우저와 사용자의 PC는 서로 다릅니다. 피클과 뮤즈의 특정 계정에서 로컬 설치, 파일 다운로드 및 대화창 첨부를 보장하지 않습니다. 공식 플러그인이나 제휴 서비스가 아닙니다.

## 무엇을 쓸 수 있나요?

| 작업 | 브라우저 | Windows x64 |
|---|---|---|
| 제목·소제목·본문이 있는 새 HWPX 작성 | 가능 | 가능 |
| 기존 HWP·HWPX 읽기, 표 편집, 재검증 | 지원하지 않음 | kordoc과 RHWP |
| 실제 한글로 HWP 저장 및 PDF 출력 | 지원하지 않음 | 한글 COM과 등록된 지원 모듈 필요 |
| Codex·VS Code 프로젝트 MCP 설정 | 해당 없음 | 자동 생성 |

웹 작성기는 입력한 원고를 서버에 저장하거나 전송하지 않습니다. 페이지를 닫기 전 파일을 내려받으세요. AI 서비스에 입력한 내용은 그 서비스에서 처리됩니다. 민감한 문서에는 기관의 데이터 처리 기준을 따르세요.

## PC에서 직접 설치하기

1. [v1.1.0 ZIP](https://github.com/ARTHONG1/hwp-agent/archive/refs/tags/v1.1.0.zip)을 내려받아 압축을 풉니다. Windows x64, 인터넷, 여유 공간 3 GiB 이상이 필요합니다.
2. 설치 내용을 검토한 뒤 `Install-Windows.cmd`를 실행하고 Y를 선택합니다. 기본 경로는 `%USERPROFILE%\HWP-Workspace`입니다. 폴더가 비어 있지 않으면 중단합니다.
3. 설치 결과에서 `core`와 `hancom`을 따로 확인합니다. `hancom: not_run`이면 한컴을 통한 출력은 확인되지 않은 상태입니다. 설치된 작업 폴더를 편집기에서 열고 **채팅에 파일을 첨부**하세요.

다른 위치에 설치하려면 압축을 푼 저장소 루트의 PowerShell에서 아래처럼 실행합니다. 대상은 새 폴더 또는 빈 폴더여야 합니다.

```powershell
.\setup-hwp-workspace\setup.cmd "$env:USERPROFILE\HWP-Workspace"
```

재검증은 설치된 폴더에서 `tools\check.cmd`를 실행합니다. 한글을 열지 않는 검증은 `tools\check.cmd --no-native`를 사용합니다. 각 결과는 `work/check-*/result.json`에 남습니다. 독립 MCP 시험과 현재 편집기의 서버 연결은 별도로 확인해야 합니다.

## 구성과 출처

- [설치 스킬](setup-hwp-workspace/SKILL.md)과 [설치 코드](setup-hwp-workspace/scripts/install.py)에서 동작을 확인할 수 있습니다. 별도의 Python·Node.js 설치, 관리자 권한, 전역 PATH 변경 없이 프로젝트 내부에 구성합니다.
- [Python 3.12.10](https://www.nuget.org/packages/python/3.12.10)과 [Node.js 24.15.0](https://nodejs.org/dist/v24.15.0/), [kordoc 4.24.63](https://www.npmjs.com/package/kordoc/v/4.24.63), [RHWP 0.9.0](https://github.com/edwardkim/rhwp/releases/tag/v0.9.0), [jkf87/hwpx-skill](https://github.com/jkf87/hwpx-skill/tree/ba90fc5ae15f4aead8dab4f9d69d4830b9569859)을 버전 고정해 설치합니다. 설치 시 받은 압축 파일과 Python 휠은 해시를 확인하고 npm은 잠금 파일을 사용합니다.
- HWPX 스킬에는 PDF 덮어쓰기 방지, 기존 한글 접근 모듈 확인, PDFium 렌더를 적용합니다. 웹 문서의 기본 서식은 해당 스킬로 생성한 예시에서 본문과 미리보기 그림을 제거해 구성했습니다. 각 외부 도구의 이용 조건은 원본 배포처에서 확인하세요.
- 한컴오피스·편집기·AI 앱과 인증 정보는 포함하지 않습니다. 다른 PC의 업무 문서, 사용자별 스크립트나 설정도 복제하지 않습니다.
