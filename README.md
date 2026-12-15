# 한글 작업실 2.1 · HWP Agent

채팅에 한글 양식을 첨부하고 바꿀 내용을 말하세요. 에이전트가 사용 가능한 환경을 확인하고, 원본을 보존한 뒤 편집 가능한 문서와 미리보기를 채팅으로 돌려줍니다.

**[웹 작업실 열기](https://arthong1.github.io/hwp-agent/)**　·　[설치 ZIP](https://github.com/ARTHONG1/hwp-agent/archive/refs/tags/v2.1.0.zip)　·　[에이전트 지침](AGENTS.md)　·　[스킬](SKILL.md)

## 하나만 호출하세요

이 저장소에서 등록하는 스킬은 **`hwp-agent` 하나**입니다. 첨부를 보내고 원하는 작업을 적으세요.

```text
$hwp-agent 첨부한 표에서 기관을 가상학교로, 상태를 검증완료로 바꿔 줘. 한글 파일과 PDF로 보내 줘.
```

```text
$hwp-agent 다음 주 독서 모임 안내문을 한 쪽으로 만들어 줘. 일시와 장소는 첨부한 일정표를 참고해 줘.
```

처음에는 필요한 환경을 준비하고 같은 요청에서 작업을 계속합니다. 다음부터는 같은 작업실을 재사용합니다. 결과 파일과 가능한 첫 쪽 이미지는 대화에서 받습니다. 첨부만 있고 지시가 없으면 먼저 원본을 보관하고 할 일을 묻습니다.

## 처음 쓰는 에이전트에 한 번만 보내세요

> https://github.com/ARTHONG1/hwp-agent 의 루트 스킬 hwp-agent 하나를 등록하고 바로 실행해 줘. 스킬 등록을 지원하지 않으면 SKILL.md를 이번 대화에 적용해 줘. 첨부와 함께 보낸 요청까지 처리하고 결과를 여기로 보내 줘.

이 문장 뒤에 작업 요청을 붙여도 됩니다. 링크를 열지 못하면 위 ZIP을 첨부하세요. 스킬 등록 기능이 있는 에이전트는 **저장소 루트 전체**를 hwp-agent로 설치합니다. 하위 폴더를 따로 등록할 필요가 없습니다. 피클·뮤즈 등에서 이름 호출이 지원되지 않으면 링크와 요청을 함께 보내세요.

[가상 양식 내려받기](https://arthong1.github.io/hwp-agent/sample.hwpx)를 눌러 받은 파일을 첨부하고 첫 예문으로 시험할 수 있습니다. 결과 표에서 두 값이 바뀌고 나머지 칸이 유지되는지 확인하세요. 호스트가 제공하는 파일 접근과 전송 기능에 따라 자동화 범위가 달라집니다. 피클·뮤즈의 실제 계정에서 채팅 전달을 확인하지 않았습니다. 공식 플러그인이나 제휴 서비스가 아닙니다.

## 실행 환경별 기능

| 기능 | Windows x64 작업실 | 원격 VM | 웹 브라우저 |
|---|---|---|---|
| 채팅 첨부와 결과 보관 | 작업 폴더 | 세션 전용 폴더 | 파일 선택과 다운로드 |
| 새 HWPX | 공문·보고서·계획서 등 | 같은 작성 도구 또는 기본 서식 | 제목·소제목·본문 |
| 기존 HWP·HWPX | 한글·RHWP·kordoc | HWPX 문단·표 편집, RHWP로 HWP 읽기 | HWPX 문단·표 편집, HWP 가져오기 |
| PDF와 첫 쪽 | 한컴 또는 도구 렌더 | RHWP | 이미지 기반 PDF와 PNG |
| 실제 한컴 한글로 HWP 저장 | 한글과 지원 모듈 필요 | 지원하지 않음 | 지원하지 않음 |

원래 한글의 글꼴과 쪽 배치가 중요한 제출용 문서는 한컴이 설치된 Windows에서 최종 확인하세요. 원격 모드에서는 한글 COM을 사용하지 않습니다. 다른 모델의 작성 문구, 글꼴, 표 선, 쪽 나눔은 달라질 수 있습니다. 비밀번호가 걸린 문서, 보호 영역, 복잡한 누름틀이나 도형은 자동 편집을 보장하지 않습니다. 문구 수정은 개인정보 영구 삭제 기능이 아닙니다. 메타데이터와 그림에도 이전 내용이 남을 수 있습니다.

## 첨부에서 전달까지

| 시점 | 에이전트가 하는 일 |
|---|---|
| 첨부 메시지를 처리할 때 | 이번 첨부만 `input/작업ID/`에 복사하고 원본 해시를 대조합니다. 이름이 같아도 덮어쓰지 않습니다. |
| 문서 작업을 할 때 | `work/chat/작업ID/`에서 작업하고 완성본을 확인합니다. |
| 답변할 때 | 선택한 결과만 `output/작업ID/`에 보관합니다. 채팅에 파일과 가능한 첫 쪽을 표시합니다. 수정 요청은 새 작업으로 분리합니다. |

**필요한 권한**　에이전트가 첨부 원본을 읽고 작업 폴더에 파일을 쓸 수 있어야 합니다. 설치된 스킬은 에이전트가 메시지를 처리할 때 동작합니다. 대화 밖에서 업로드 이벤트를 감시하지 않습니다. 앱이 파일 첨부를 지원하지 않으면 열 수 있는 로컬 링크를 사용합니다. 웹 전용 에이전트는 PC의 폴더에 자동 저장할 수 없습니다. 앱이 지원하지 않는 파일 전달 권한을 이 스킬이 추가하지는 않습니다.

## 원격 작업실

Python 3.10 이상에서 압축을 푼 루트의 `python3 vm.py`를 실행합니다. [에이전트 실행 예시](portable/GUIDE.md)를 따르세요. 새 폴더에 환경을 구성하고 가상 문서를 시험한 뒤 JSON으로 설치 경로와 사용 가능한 기능을 반환합니다.

- Linux x86_64·aarch64 및 Windows x64에는 RHWP를 내려받습니다. Linux에는 작업실 전용 나눔고딕을 추가합니다. 네트워크와 pip가 허용되면 HWPX 작성 도구과 라이브러리를 프로젝트 안에 설치합니다. VM용 Python 의존성은 버전 범위 안에서 호환되는 바이너리 휠을 선택합니다.
- `python3 vm.py --offline`은 압축을 푼 배포본과 Python 표준 라이브러리만 사용합니다. 기본 HWPX 작성과 기존 HWPX의 일반 문단·표 편집, 첨부와 결과 보관이 가능합니다. HWP 변환, PDF, 이미지 미리보기와 고급 서식은 제외됩니다.
- VM의 input과 output은 사용자 PC와 자동 동기화되지 않습니다. 임시 세션이 끝나기 전에 결과를 내려받으세요. 새 VM이 열리면 다시 준비해야 할 수 있습니다.

## 브라우저에서 직접 작업

[웹 작업실](https://arthong1.github.io/hwp-agent/)에서 새 문서를 쓰거나 **HWP · HWPX 열기**를 선택하세요. 기존 파일의 문구나 셀을 수정한 뒤 **수정 내용 확인**으로 다시 읽은 결과를 보고 저장하세요. 원본은 바뀌지 않습니다. 파일당 16 MB, 편집 목록 1,200개, 웹 PDF 30쪽까지 지원합니다. 최신 WebAssembly와 DecompressionStream을 지원하는 브라우저가 필요합니다.

웹 작업실은 선택한 파일과 원고를 서버에 업로드하지 않습니다. 새로고침하면 작성 내용이 사라집니다. AI에 첨부하면 그 서비스가 자료를 처리하므로 민감한 문서는 기관의 처리 기준을 먼저 확인하세요.

## 검증 범위

- [Ubuntu 자동 시험](https://github.com/ARTHONG1/hwp-agent/actions/workflows/portable.yml)은 매번 빈 폴더에 설치합니다. 같은 이름의 첨부 두 개, 원문 불일치 차단, 표 수정, 재읽기, PDF와 PNG 생성, 재전달, 오프라인 경로를 점검합니다. 재현 명령은 `python3 portable/test_session.py`와 `python3 portable/test_session.py --offline`입니다.
- Windows x64 새 설치에서 두 MCP 서버와 한컴 한글 2020의 HWP 재열기 및 PDF 출력을 시험했습니다. 모바일 화면 폭의 Chrome에서 가상 HWP·HWPX 양식 편집과 새 문서 다운로드를 확인했습니다. 동일한 표를 VM용 도구와 웹에서 수정하고 한글 2020으로 열어 두 값과 한 쪽 분량을 대조했습니다. Linux ARM64와 실제 휴대폰 앱은 미검증입니다.

## 기존 Windows 1.x·2.0 작업실 전환

새 버전의 시작 도구가 기본 작업실에서 기존 설치를 발견하면 자동으로 전환합니다. 다른 위치를 지정하거나 수동으로 전환할 때에는 압축을 푼 저장소 루트에서 아래 명령을 사용합니다.

```powershell
$target = "$env:USERPROFILE\HWP-Workspace"
& "$target\tools\hwp-python.cmd" .\setup-hwp-workspace\scripts\enable_chat.py $target
```

기존 지침은 work 아래에 백업합니다. 수정하지 않은 기본 스킬 두 개는 일반 안내서로 보관하고 hwp-agent만 등록합니다. 기존 문서와 도구 경로를 유지합니다. 사용자 정의 스킬과 충돌하면 변경을 멈춥니다.


## PC에서 직접 설치하기

1. [v2.1.0 ZIP](https://github.com/ARTHONG1/hwp-agent/archive/refs/tags/v2.1.0.zip)을 내려받아 압축을 풉니다. Windows x64, 인터넷, 여유 공간 3 GiB 이상이 필요합니다.
2. 설치 내용을 검토한 뒤 `Install-Windows.cmd`를 실행하고 Y를 선택합니다. 기본 경로는 `%USERPROFILE%\HWP-Workspace`입니다. 폴더가 비어 있지 않으면 중단합니다.
3. 설치 결과에서 `core`와 `hancom`을 따로 확인합니다. `hancom: not_run`이면 한컴을 통한 출력은 확인되지 않은 상태입니다. 설치된 작업 폴더를 편집기에서 열고 **채팅에 파일을 첨부**하세요.

다른 위치에 설치하려면 압축을 푼 저장소 루트의 PowerShell에서 아래처럼 실행합니다. 대상은 새 폴더 또는 빈 폴더여야 합니다.

```powershell
.\setup-hwp-workspace\setup.cmd "$env:USERPROFILE\HWP-Workspace"
```

재검증은 설치된 폴더에서 `tools\check.cmd`를 실행합니다. 한글을 열지 않는 검증은 `tools\check.cmd --no-native`를 사용합니다. 각 결과는 `work/check-*/result.json`에 남습니다. 독립 MCP 시험과 현재 편집기의 서버 연결은 별도로 확인해야 합니다.

## 구성과 출처

- [Windows 설치 안내](setup-hwp-workspace/WINDOWS.md)과 [설치 코드](setup-hwp-workspace/scripts/install.py)에서 동작을 확인할 수 있습니다. 별도의 Python·Node.js 설치, 관리자 권한, 전역 PATH 변경 없이 프로젝트 내부에 구성합니다.
- [Python 3.12.10](https://www.nuget.org/packages/python/3.12.10)과 [Node.js 24.15.0](https://nodejs.org/dist/v24.15.0/), [kordoc 4.24.63](https://www.npmjs.com/package/kordoc/v/4.24.63), [RHWP 0.9.0](https://github.com/edwardkim/rhwp/releases/tag/v0.9.0), [jkf87/hwpx-skill](https://github.com/jkf87/hwpx-skill/tree/ba90fc5ae15f4aead8dab4f9d69d4830b9569859)을 버전 고정해 설치합니다. 설치 시 받은 압축 파일과 Python 휠은 해시를 확인하고 npm은 잠금 파일을 사용합니다.
- HWPX 작성 도구에는 PDF 덮어쓰기 방지, 기존 한글 접근 모듈 확인, PDFium 렌더를 적용합니다. 웹 문서의 기본 서식은 해당 도구로 생성한 예시에서 본문과 미리보기 그림을 제거해 구성했습니다. 각 외부 도구의 이용 조건은 원본 배포처에서 확인하세요.
- 한컴오피스·편집기·AI 앱과 인증 정보는 포함하지 않습니다. 다른 PC의 업무 문서, 사용자별 스크립트나 설정도 복제하지 않습니다.
- 웹 [RHWP WebAssembly](docs/rhwp/LICENSE)는 고정된 hwpx-skill의 scripts/vendor/rhwp에 포함된 MIT 배포본을 사용합니다. [나눔고딕](https://github.com/google/fonts/tree/main/ofl/nanumgothic)은 Linux VM 설정 시 Google Fonts에서 해시를 확인해 받습니다. 예제는 kordoc으로 만든 가상 자료입니다.
