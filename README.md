# 한글 작업실 · HWP Agent

AI 에이전트에게 이 저장소 주소와 원하는 작업을 함께 보내세요. 본인 Windows PC의 터미널을 쓸 수 있는 에이전트는 한글 작업 환경을 설치할 수 있습니다. 웹 브라우저만 있으면 간단한 HWPX 문서를 직접 만들 수 있습니다.

**[브라우저에서 한글 문서 만들기](https://arthong1.github.io/hwp-agent/)**　·　[Windows 설치 ZIP](https://github.com/ARTHONG1/hwp-agent/archive/refs/tags/v1.0.0.zip)　·　[AI 에이전트 지침](AGENTS.md)

## 복사해서 보내기

**내 Windows PC에 설치할 때**

> https://github.com/ARTHONG1/hwp-agent 의 AGENTS.md를 읽고 내 Windows PC에 한글 작업 환경을 설치해 줘. 기존 파일은 보존하고 가상 문서로 작성·편집·검증까지 해 줘. 내 PC를 직접 조작할 수 없으면 Windows 설치 링크와 실행 방법을 알려 줘.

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

1. [v1.0.0 ZIP](https://github.com/ARTHONG1/hwp-agent/archive/refs/tags/v1.0.0.zip)을 내려받아 압축을 풉니다. Windows x64, 인터넷, 여유 공간 3 GiB 이상이 필요합니다.
2. 설치 내용을 검토한 뒤 `Install-Windows.cmd`를 실행하고 Y를 선택합니다. 기본 경로는 `%USERPROFILE%\HWP-Workspace`입니다. 폴더가 비어 있지 않으면 중단합니다.
3. 설치 결과에서 `core`와 `hancom`을 따로 확인합니다. `hancom: not_run`이면 한컴을 통한 출력은 확인되지 않은 상태입니다. 설치된 작업 폴더를 편집기에서 열고 `input`에 원본을 넣으세요. 새 문서는 `output`에 저장하도록 요청하세요.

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

