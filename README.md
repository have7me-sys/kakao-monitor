# kakao-monitor — Arizona ESS KakaoTalk NG Monitor

전용 윈도우 PC에서 카카오톡 PC를 10~30초마다 읽고, 키워드 v2로 필터링해서 구글 시트 NG Tracker에 기록하는 프로그램.

대상 방 3개:
- [LSE] Link Support
- [LS] AZ Encl 라인 이슈
- 구매공정 80명방 (창 제목은 PC에서 `kakao_list_open_rooms`로 확인)

> ⚠️ USE AT YOUR OWN RISK
> 카카오 공식 API가 아니다. 카카오톡 PC를 Win32 API로 읽는 비공식 방식이다.
> 카카오톡 운영정책 위반 소지가 있고, 계정이 제한·정지될 수 있다.
> 본인이 속한 방만, 본인 계정으로만, 읽기 위주로 써라. 자동 전송은 기본 꺼짐이다.
> 카카오톡 업데이트로 언제든 깨질 수 있다.

## 구조

```
윈도우 PC (상시 켜둠)
카카오톡 PC 로그인, 대상 방 3개 별도 창 열어둠
  ↓ 20초마다 폴링 (config.json: polling_interval_seconds)
kakaotalk-mcp (Win32 API, kakao_read_messages / kakao_start_monitor)
  ↓ 새 메시지만, 사진 제외, 텍스트+링크만
filter.py — 키워드 v2
  Tier1 단독 알람: NG, 불량, OQC, IQC, LQC, 정지, Hold, 긴급, Critical, 재발
  Tier2 조합: missing, cable/케이블, door/도어, paint/페인트, water/누수, EOL 등
  제외: not NG, 불량이 아니에요, 패스했습니다 단독
  ↓
1) C:\kakao_share\ng_new.csv 에 한 줄씩 추가 (Google Drive 동기화 폴더)
2) Google Sheets NG Tracker에 추가 (credentials.json 필요, 절대 커밋 금지)
3) 사진만 메시지는 5분 안에 설명 없으면 별도 기록
```

알람 시간대: 07:00~23:00 KST만 알람. 밤에는 기록만 한다.
Muse 쪽에서 시트를 1시간마다 확인해서 새 Tier1을 채팅에 알람한다.

## 설치 (사용자 PC에서만)

1. Windows 10/11, Python 3.11, 카카오톡 PC 로그인
2. 이 레포의 Releases에서 `KakaoMonitor-Setup.exe` 또는 `kakao-monitor.exe` 다운로드
   - 소스에서 실행: `pip install -r requirements.txt` 후 `python -m kakao_monitor`
3. `config.example.json`을 복사해서 `config.json` 만들기. 방 이름 3개를 정확한 창 제목으로 채우기.
4. 구글 시트 연동을 쓸 때만 `credentials.json`(서비스 계정)을 같은 폴더에 두기. 이 파일은 절대 GitHub에 올리지 않는다.
5. 카카오톡 PC에서 대상 방 3개를 별도 창으로 열어두고, 절전을 끄고 실행:
```
kakao-monitor.exe --config config.json
```

## 설정

`config.example.json` 참조. 주요 항목:
- `rooms`: 방 이름 3개
- `polling_interval_seconds`: 20 (권장 10~30)
- `spreadsheet_id`: `1TzMRdXDtrE6FyuWPs6mo8wP7jT94D4HsPRQh_R_i4Rg`
- `share_dir`: `C:/kakao_share`
- `alarm_hours`: `07:00-23:00`
- `auto_send`: `false` (기본값. 자동 질문 전송은 끄고, 승인 모드로만)

## 빌드

GitHub Actions가 `windows-latest`에서 exe를 빌드해서 artifact로 올린다.
`.github/workflows/build-windows.yml` 참조. 태그를 찍으면 Release도 만든다.

로컬 빌드:
```
pip install pyinstaller
pyinstaller kakao-monitor.spec
```

## 테스트

```
pytest
```

방 1개(구매공정방)로 1일 시범 운영 → 오탐/누락 확인 → 3개 방 확대.
테스트 결과는 이슈에 방 이름, 오탐/누락 예시, 에러 메시지 그대로 적기.

## 파일 목록

- `src/kakao_monitor/__main__.py` — 진입점, 폴링 루프
- `src/kakao_monitor/filter.py` — 키워드 v2 필터 (순수 함수, 테스트 가능)
- `src/kakao_monitor/sheets.py` — 구글 시트 추가 (credentials.json 필요)
- `src/kakao_monitor/state.py` — 마지막으로 본 메시지 해시 저장 (state.json)
- `config.example.json` — 설정 예시
- `keywords_v2.json` — 키워드 v2 원본
