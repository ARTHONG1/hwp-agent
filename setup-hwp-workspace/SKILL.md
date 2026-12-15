---
name: setup-hwp-workspace
description: 새 Windows x64 PC에서 한글 HWP·HWPX 문서 작업 환경을 설치하거나 설치 상태를 진단한다. 전용 Python·Node.js, kordoc·RHWP, HWPX 작성 스킬, Codex·VS Code MCP를 구성하고 가상 문서로 검증한다. 채팅 첨부 자동 접수와 완성본 반환 기능을 설치하거나 기존 한글 작업실에 추가할 때도 사용한다.
---

# 한글 문서 작업 환경 설치

사용자가 설치를 요청하면 직접 환경을 점검하고 설치와 검증까지 진행한다. 설치 방법만 물으면 일단 방법을 설명한다. 이 파일이 있는 폴더를 키트로 사용한다. 설치 후에는 작업공간의 AGENTS.md와 .agents/skills/hwp-chat/SKILL.md를 직접 읽고 첨부 접수부터 완료 답변까지 처리한다. 설치 요청에 실제 첨부와 작업 지시가 포함돼 있으면 설치만 보고 끝내지 않는다.

## 대상 결정

- 설치할 폴더를 명시했다면 그 경로를 사용한다. 명시하지 않으면 현재 열어 둔 빈 작업 폴더를 우선하고, 파일이 있으면 문서 폴더 아래 새 '한글작업실' 폴더를 사용한다. 키트와 같은 폴더를 설치 대상으로 삼지 않는다.
- 대상에 .hwp-tools/setup.json과 tools/check.cmd가 이미 있으면 출처와 경로를 확인한 뒤 아래 채팅 기능 추가 절차를 적용하고 점검한다. 다른 파일이 있으면 유지하고 지정한 폴더의 비어 있는 하위 폴더를 사용한다. 기존 한글 프로젝트, .git, .codex, .vscode를 덮어쓰지 않는다.
- Windows x64, 인터넷 연결, 일반 사용자 쓰기 권한과 여유 공간 3 GiB 이상을 확인한다. 짧은 로컬 경로를 권장한다. 대상 절대 경로는 최대 92자다. 지원하지 않는 OS에서는 실행하지 않는다.

## 실행

PowerShell에서 $kit과 $target을 확인한 절대 경로로 지정한다. 별도 Python이나 Node, 관리자 권한은 필요하지 않다.

```powershell
& (Join-Path $kit 'setup.cmd') $target
$code = $LASTEXITCODE
```

초기 설치는 NuGet의 Python 3.12.10, Node.js 24.15.0, RHWP 0.9.0과 jkf87/hwpx-skill 고정 커밋을 내려받아 SHA-256을 확인한다. PyPI 휠 36개는 해시 목록으로 설치하고 kordoc 4.24.63은 npm 잠금 파일을 사용한다. 프로젝트 내부 전용 실행 파일, .codex/config.toml, .vscode/mcp.json, 폴더, 지침과 미리보기 화면을 만든다. 기존 한글의 등록된 파일 접근 모듈이 있으면 독립 COM 인스턴스에서 가상 문서를 출력한다. 관리자 권한, 전역 PATH·실행 정책 변경, 인증·모델 변경, 타사 DLL 등록, 한컴오피스나 편집기 자동 설치는 수행하지 않는다.

## 기존 작업실의 채팅 기능 추가

설치 또는 기능 추가를 요청받았고 대상이 신뢰할 수 있는 기존 한글 작업실이면 새로 설치하지 않는다. 대상의 전용 Python으로 키트의 아래 명령을 실행한다.

```powershell
& (Join-Path $target 'tools\hwp-python.cmd') (Join-Path $kit 'scripts\enable_chat.py') $target
```

이 명령은 tools/chat.py와 .agents/skills/hwp-chat/SKILL.md를 추가하고 AGENTS.md를 work에 백업한 뒤 채팅 지침을 덧붙인다. 기존 사용자 파일이 충돌하면 덮어쓰지 않는다. 같은 버전에서 반복 실행해도 지침은 중복되지 않는다. 이전 버전의 check.cmd에는 chat_files 결과가 없을 수 있다. 가상 텍스트로 begin, finish, status를 점검한다. 실사용 파일을 시험 자료로 쓰지 않는다.

## 검증 및 실패 처리

설치가 끝나면 출력된 evidence 폴더의 result.json을 읽는다. 재검증은 아래 명령을 사용한다.

```powershell
& (Join-Path $target 'tools\check.cmd')
```

- core가 passed일 때 두 MCP의 독립 연결과 가상 HWPX 생성·문구 및 표 수정·재읽기, 원본 해시, PNG, 작성 스킬을 확인한 것이다. kordoc.png와 rhwp 폴더의 PNG를 직접 열어 한글과 표를 확인한다.
- hancom이 passed이면 native/page-0001.png도 직접 확인한다. not_run이면 native_note를 설명하고 HWPX 작성과 로컬 도구 사용 가능 범위를 안내한다. 한글 설치나 조직이 승인한 접근 모듈 구성이 완료된 뒤 재검증한다. failed이면 정확한 오류를 전달한다. 한글을 실행하지 않는 진단만 원할 때는 check.cmd --no-native를 사용한다.
- 설치 후 오류가 발생해도 대상의 기존 파일을 삭제하지 않는다. 프로젝트가 게시돼 있으면 재설치 전 check.cmd로 먼저 진단한다. 네트워크 오류는 접근 가능 여부를 확인하고 빈 경로에서 한 번 재시도한다. 체크섬 불일치 시 검증을 끄거나 기대값을 임의 변경하지 않는다.
- 최종 안내에 실제 설치 위치, 가상 문서 시험 결과, 한글 연동 상태, 육안 점검 결과, 미확인 사항을 포함한다. 편집기에서 대상 폴더를 열어 새 세션의 도구 노출을 확인한다. 편집기 신뢰나 로그인은 사용자가 직접 처리한다. 편집기에서 확인할 수 없으면 독립 MCP 시험으로 구분하고 tools/kordoc.cmd와 tools/rhwp.cmd를 대안으로 안내한다.

새 설치에서 chat_files가 passed이면 파일을 받아 저장하고 반환 경로를 준비하는 시험이 성공한 것이다. 실제 앱의 첨부 전송을 시험한 결과와 구분한다. 사용자는 작업 폴더의 채팅창에 파일을 첨부하고 요청하면 된다. 에이전트가 자동으로 input에 원본을 복사하고 output에 결과를 저장한 뒤 답변에 첨부한다. 앱의 제약이 있으면 가능한 범위로 처리하고 제한을 알린다. 설치된 작업실을 다른 PC로 옮길 때는 새로 설치한다.
