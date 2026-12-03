<p align="center">
  <img src="docs/icon.png" alt="" width="128" height="128">
</p>

<h1 align="center">Magam</h1>

<p align="center">
  <b>관심 학회의 마감일과 내 일정을 한 달 캘린더로 보고, 분야별로 학회와 저널을 찾아 추가하는 앱입니다.</b><br>
  저널은 impact factor 와 JCR 분위를 함께 보여줍니다. macOS 와 Windows 에서 씁니다.
</p>

<p align="center">
  <a href="https://github.com/oxeunn/magam/releases/latest/download/Magam.dmg"><img alt="macOS 용 내려받기" src="https://img.shields.io/badge/Download-macOS-2EA44F?style=for-the-badge&logo=apple&logoColor=white"></a>
  <a href="https://github.com/oxeunn/magam/releases/latest/download/Magam-Setup.exe"><img alt="Windows 용 내려받기" src="https://img.shields.io/badge/Download-Windows-0078D4?style=for-the-badge&logo=windows&logoColor=white"></a>
</p>

<p align="center">
  <a href="https://github.com/oxeunn/magam/releases/latest"><img alt="Latest release" src="https://img.shields.io/github/v/release/oxeunn/magam?label=release"></a>
  <a href="https://github.com/oxeunn/magam/actions/workflows/build.yml"><img alt="Build" src="https://github.com/oxeunn/magam/actions/workflows/build.yml/badge.svg"></a>
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-blue"></a>
</p>

*마감*(Magam)은 deadline 이라는 뜻입니다.

## 설치

[최신 릴리스](https://github.com/oxeunn/magam/releases/latest)에서 받습니다. 필요한 것이 앱에 모두 들어 있어 따로 설치할 것이 없습니다.

### macOS

1. `Magam.dmg` 를 열고 **Magam** 을 **응용 프로그램** 폴더로 끌어 놓습니다.
2. 처음 열 때 개발자를 확인할 수 없다는 창이 뜨면 **시스템 설정 → 개인정보 보호 및 보안** 맨 아래의 **그래도 열기** 를 누릅니다. Apple 공증을 받지 않은 앱이라 한 번 묻습니다.

Apple silicon Mac(M1 이후), macOS 11 이상에서 동작합니다.

### Windows

1. `Magam-Setup.exe` 를 실행합니다. 관리자 권한 없이 내 계정에만 설치되고 시작 메뉴에 **Magam** 이 생깁니다.
2. SmartScreen 이 PC 를 보호했다고 하면 **추가 정보 → 실행** 을 누릅니다. 코드 서명이 없는 설치 파일이라 한 번 경고합니다.

64비트 Windows 10, 11 에서 동작합니다. 창은 Windows 에 들어 있는 Microsoft Edge WebView2 가 그립니다.

### 업데이트

새 버전이 나오면 앱이 뒤에서 받아 체크섬을 확인하고, 화면 위쪽에 **재시작해서 업데이트** 를 띄웁니다. 누르지 않고 계속 쓰면 앱을 끌 때 설치됩니다. 위쪽의 **업데이트 확인** 을 누르면 바로 확인합니다.

## 쓰는 법

| 하고 싶은 것 | 방법 |
| --- | --- |
| 달 넘기기 | 캘린더 위의 `‹` `오늘` `›`, 또는 키보드 `←` `→` `T` |
| 그날 일정 보기 | 날짜 칸을 누르면 오른쪽 **일정** 탭에 나옵니다 |
| 내 일정 추가 | 날짜 칸을 누르고 **일정** 탭의 `+ 이 날에 일정 추가` 를 누릅니다(키보드 `N`). 대상(예: T-RO 특집호)과 시각은 선택입니다 |
| 찾기로 바로 가기 | 키보드 `/`. `Esc` 는 상세 화면이나 입력 폼을 닫습니다 |
| 학회 찾아 추가 | **찾기** 탭 → 학회 → 분야를 고르거나 검색 → `+ 캘린더에 추가`. 그 학회의 마감일이 모두 캘린더에 올라갑니다 |
| 저널 찾아 추가 | **찾기** 탭 → 저널 → 분야를 고르거나 이름·ISSN 검색 → `+ 내 목록에 추가` |
| 학회 전체 일정 보기 | 찾기나 내 목록에서 학회 이름을 누릅니다. 회차별로 모든 날짜(미발표는 TBD), 개최지, 날짜 출처가 나옵니다. 날짜를 누르면 캘린더가 그 달로 이동합니다 |
| 저널 정보 보기 | 저널 이름을 누릅니다. IF, 분위, ISSN 과 그 저널에 연결한 내 일정이 나옵니다 |
| 학회·저널 사이트 열기 | 이름 옆의 `↗` 를 누릅니다. 기본 브라우저에서 열립니다. 저널 사이트 주소는 ISSN 으로 OpenAlex 에서 찾아 기억합니다. 못 찾으면 저널 이름 검색 결과를 엽니다 |
| 빼기 | `✓ 추가됨` 을 다시 누르거나 **내 목록** 탭에서 뺍니다 |
| 낸 학회 표시 | 학회나 그 마감 옆의 `+ 2027 제출함` 을 누릅니다. 그 회차의 리버탈, 결과 발표, camera-ready, 등록 일정이 캘린더에 나타납니다 |

모든 시각은 KST 로 환산해 보여줍니다.

등급 배지는 보라색 한 가지 색의 진하기로 순서를 나타냅니다. 진할수록 높은 등급입니다(CCF A, CORE A*, JCR Q1 이 가장 진함). 등급이 없으면 점선 테두리입니다. 저널 점수 앞의 `JIF` 는 Journal Impact Factor 입니다.

앱을 열면 범례에서 `Paper submission` 만 켜져 있어, 관심 학회의 제출 마감(초록, 논문)만 보입니다. 다른 종류는 범례를 눌러 켭니다. 제출함으로 표시한 회차는 범례와 상관없이 그 뒤 일정이 모두 보입니다. 직접 추가한 내 일정도 항상 보입니다. 초록 마감이 따로 있는 학회는 초록 마감이 지나면 논문 마감을 숨깁니다. 초록을 냈다면 제출함으로 표시하면 다시 보입니다.

날짜는 종류별로 색이 다릅니다. 캘린더 위의 범례를 누르면 그 종류를 켜거나 끕니다.

| 종류 | 색 | 뜻 |
| --- | --- | --- |
| Paper submission | 빨강 | 초록·논문 제출 마감 |
| Registration | 파랑 | 저자 등록, 사전 등록 마감 |
| Camera-ready | 주황 | 최종본 제출 마감 |
| Rebuttal, Notification | 회색 | 리버탈 마감, 결과 발표 |
| Other tracks | 청록 | 본 논문 트랙이 아닌 마감. 저널 논문 이관(journal paper transfer), late-breaking, 세션 제안 등 |
| Other | 녹색 | 그 밖의 내 일정 |

내 일정을 추가할 때도 종류를 고릅니다.

저널은 상시 접수라 마감일이 없습니다. 특집호 마감은 날짜 칸을 눌러 내 일정으로 추가합니다.


### macOS 위젯

바탕화면을 오른쪽 클릭 → **위젯 편집…** → `Magam` 으로 검색합니다. 두 가지가 있습니다.

| 위젯 | 크기 | 보여 주는 것 |
| --- | --- | --- |
| 다가오는 마감 | 소, 중, 대 | 다음 마감과 D-day |
| 마감 캘린더 | 중, 대 | 이번 달 달력에 마감 표시. 중간 크기는 달력 옆에 다음 마감 3개 |

앱 캘린더가 처음 열었을 때 보여 주는 날짜(제출 마감, 제출함으로 표시한 회차의 일정, 내 일정)를 그대로 보여 줍니다. 앱을 열 때와 목록을 바꿀 때마다 새로 받고, D-day 와 달은 앱을 열지 않아도 자정마다 넘어갑니다. macOS 14 이상에서 동작합니다.

## 데이터

관심 목록과 내 일정은 `watchlist.yaml` 한 파일에 저장됩니다. 앱을 지우거나 업데이트해도 남습니다.

| OS | 위치 |
| --- | --- |
| macOS | `~/Library/Application Support/Magam/watchlist.yaml` |
| Windows | `%APPDATA%\Magam\watchlist.yaml` |

앱이 바뀔 때마다 이 파일을 다시 쓰므로 직접 적은 주석은 남지 않습니다. 손으로 고쳐도 되고, 이름을 잘못 적으면 앱 위쪽에 경고로 표시됩니다. 같은 폴더의 `logs/magam.log` 는 문제가 생겼을 때 볼 로그입니다.

| 데이터 | 출처 | 한계 |
| --- | --- | --- |
| 학회 마감일, 분야, CCF·CORE 등급 | [ccfddl/ccf-deadlines](https://github.com/ccfddl/ccf-deadlines) (MIT). 앱을 열 때마다 새로 받습니다 | CS 학회 약 390개. 등록 마감과 camera-ready 날짜는 없습니다 |
| 로보틱스·제어 학회 27개 | [`extra_conferences.yml`](src/magam/extra_conferences.yml). 공식 페이지에서 직접 확인해 적은 파일이고, 학회마다 `source` 주소와 확인한 날(`checked`)이 있습니다 | 앱 업데이트로만 바뀝니다. 마감 연장이나 새 회차는 이 파일을 고쳐 새 버전을 내야 반영됩니다. 사이트가 시간대를 밝히지 않은 날짜는 AoE 로, 국내 학회(KRoC, ICROS)는 KST 로 넣었습니다 |
| 저널 IF, JCR 분위 | PyPI [`impact-factor`](https://pypi.org/project/impact-factor/) 1.1.4 (MIT) 에 들어 있는 SQLite | 출처를 밝히지 않은 비공식 JCR 재배포본입니다. 비교용으로만 쓰고, 논문·지원서에 적을 숫자는 JCR 원본에서 확인합니다 |
| 저널 분야 | 저널 제목의 단어 (예: 로보틱스 = robot, mechatron, humanoid, autonomous 로 시작하는 단어) | 제목에 분야가 드러나지 않는 종합지(Nature 등)는 분야 묶음에 나오지 않습니다. 이름으로 검색합니다 |
| 저널 사이트 주소 | [OpenAlex](https://openalex.org). ISSN 만 보냅니다 | 못 찾으면 저널 이름 검색 결과를 엽니다 |

인터넷이 없으면 마지막으로 받은 학회 데이터로 열고, 화면 위에 그 사실을 표시합니다. 처음 열 때 인터넷이 없으면 직접 확인한 학회 27개만 보입니다.

## 개발

[uv](https://docs.astral.sh/uv/) 가 필요합니다.

```bash
uv run magam                # 앱 창으로 실행
uv run magam --no-window    # 창 없이 주소만 출력, 브라우저로 엽니다
uv run --group dev pytest
packaging/macos/build_app.sh   # dist/Magam.app, dist/Magam.dmg (Xcode 필요)
packaging/macos/widget/render.sh OUT   # 위젯을 실제 widget.json 으로 그려 OUT 에 PNG 로 저장
```

`MAGAM_HOME` 을 주면 그 폴더를 데이터 폴더로 씁니다. 앱 서버는 `127.0.0.1` 에만 열리고, 모든 API 호출에 실행할 때마다 새로 만드는 토큰이 필요합니다. 브라우저에 열린 다른 페이지가 관심 목록을 읽거나 바꿀 수 없습니다.

`v1.2.3` 같은 태그를 올리면 GitHub Actions 가 macOS, Windows 설치 파일을 만들어 릴리스로 올립니다. 버전은 `src/magam/__init__.py` 의 `__version__` 입니다.
