# 🎬 서울·경기 영화관 지도

서울·경기 지역 **CGV · 메가박스 · 롯데시네마** 180개 지점의 위치와 **특별관 보유 현황**을 한 장의 지도에 표시한다.

👉 **[지도 열기](https://naryeo628.github.io/cinema-map/)**

| 브랜드 | 지점 수 |
|--------|--------|
| CGV | 77 |
| 롯데시네마 | 57 |
| 메가박스 | 46 |
| **합계** | **180** (서울 65 / 경기 115) |

## 기능

- 브랜드별 색상 마커 + 클러스터링
- 브랜드 필터 / 특별관 필터(복수 선택 시 OR) / 지점명 검색
- 특별관 칩은 선택하면 줄 맨 앞으로 간다. 해제하면 아직 선택된 칩들 바로 뒤로 물러나
  선택된 것끼리 항상 앞에 모인다. 그 순서를 localStorage에 기억해서 다음 방문에도
  자주 쓰는 필터가 앞에 온다 (공유 링크에는 섞이지 않는다)
- 마커 클릭 → 보유 특별관 뱃지, 주소, 카카오맵·네이버지도 바로가기
- 🚇 **수도권 전철 노선 토글** — 25개 노선을 실제 노선색으로 겹쳐 보기 (최초 토글 시 지연 로딩)
- 특별관 칩을 가리키거나(PC) 누르면(모바일) 칩 줄 아래에 **각 브랜드 공식 소개 문구**가 뜬다
- **주소 파라미터 동기화** — 필터·검색어·지하철·지도 위치가 주소에 담겨, 즐겨찾기하거나
  링크를 공유하면 같은 화면이 그대로 열린다
- **홈 화면에 추가하면 웹앱**으로 실행 (PWA: standalone, 전용 아이콘)
- 모바일 대응, 다크모드 자동(타일은 CSS 필터로 반전)

### GA 이벤트

`filter_brand` / `filter_special` (`filter_value`, `selected`), `subway_toggle` (`selected`),
`search` (`search_term`), `reset_filters`.
주소 파라미터로 복원되는 건 사용자가 누른 게 아니라 집계하지 않는다.
`filter_value`·`selected` 는 GA4 `관리 → 맞춤 정의`에서 맞춤 측정기준으로 등록해야 보고서에 뜬다.

### 주소 파라미터

| 키 | 뜻 | 예 |
|----|-----|-----|
| `b` | 브랜드 필터 | `b=CGV,메가박스` |
| `s` | 특별관 필터 | `s=IMAX,4DX` |
| `q` | 지점명 검색어 | `q=강남` |
| `subway` | 지하철 레이어 | `subway=1` |
| `c` | 지도 중심 | `c=37.53000,126.96000` |
| `z` | 줌 | `z=12` |

## 구조

빌드 단계 없음. 정적 파일 몇 개가 전부다.

```
index.html           # 지도 + 필터 UI (GA4는 상단 GA_ID 상수로 켜고 끈다)
manifest.webmanifest # PWA 설정
icon-*.png           # 앱 아이콘 (tools/make_icons.py 로 생성)
data/theaters.json   # 지점 데이터 (180건)
data/subway.geojson  # 수도권 전철 25개 노선 (210KB)
tools/               # 데이터 갱신용 스크립트와 원본 목록
```

- **Leaflet 1.9.4** + **Leaflet.markercluster 1.5.3** (cdnjs, SRI 적용)
- 타일: **OpenStreetMap 표준 타일** — API 키 불필요

## 데이터 형식

```json
{
  "brand": "CGV",
  "name": "CGV 영등포타임스퀘어",
  "region": "서울",
  "addr": "서울특별시 영등포구 영중로 15",
  "specials": ["4DX", "Dolby Atmos", "GOLD CLASS", "IMAX", "SCREENX", "프리미엄관"],
  "lat": 37.5172,
  "lng": 126.9033
}
```

`"approx": true`가 붙은 6건은 정확한 좌표를 못 찾아 **동 단위로 근사**한 지점이다(팝업에 "위치 근사" 표기).

### 출처

| 항목 | 출처 |
|------|------|
| CGV 지점·주소·특별관 | cgv.co.kr `CGV찾기` + 예매 극장선택 `특별관` 탭 |
| 메가박스 지점·특별관 | megabox.co.kr `전체극장` / `특별관` 페이지 |
| 메가박스 주소·좌표 | megabox.co.kr 지점 정보 응답 |
| 롯데시네마 지점·특별관·좌표 | 롯데시네마 예매 데이터 API |
| CGV 좌표 | OpenStreetMap Nominatim 주소 지오코딩 |
| 롯데시네마 행정구역 판별 | Nominatim 역지오코딩 |
| 지하철 노선 | OpenStreetMap Overpass API (`route=subway/light_rail/train` 릴레이션) |
| 특별관 설명 | 각 브랜드 공식 특별관 소개 페이지 문구 (CGV `cnm/specialCnm`, 메가박스 `specialtheater/list`, 롯데시네마 `Cinema/SpecialIndex`) |

### 범위 메모

- 휴관·폐점 지점(CGV 건대입구·광교상현·산본·판교, 메가박스 픽쳐하우스·수원호매실) 제외.
- 인천은 제외. 롯데시네마는 `경기/인천` 한 덩어리로 내려와 역지오코딩으로 걸러냈다.
- 메가박스 **COMFORT by MEGA**는 좌석 사양이고 보유 지점이 60곳 이상이라 특별관 태그에서 뺐다.
  그 외 브랜드가 자사 "특별관"으로 분류한 항목은 좌석 등급(리클라이너·씨네커플 등)도 그대로 넣었다.
- 좌표는 OSM/브랜드 제공값 기준이라 건물 입구 단위 오차가 있을 수 있다.
- 지하철 노선은 OSM 선로 형상을 약 20m 허용오차로 단순화해 담았다. KTX·일반철도(경부선, 중부내륙선 등)는 제외.
- 아트하우스·자동차극장은 현재 CGV 공식 소개 페이지가 없어 설명 툴팁을 넣지 않았다.

## 갱신

CGV·메가박스는 봇 차단이 걸려 있어 **지점·특별관 목록은 수동 갱신**이 필요하다.

1. `tools/cgv_find.txt` — CGV찾기 페이지의 `지역|지점|특별관|주소`
2. `tools/cgv_raw.txt` — CGV 예매 `특별관` 탭의 유형별 지점 목록
3. `tools/mega_raw.txt` — 메가박스 전체극장 / 특별관 페이지 목록
4. `tools/mega_fetch.py` — 메가박스 지점 주소·좌표 수집 (curl 통과)
5. `tools/manual_coords.json` — 지오코딩 실패 지점의 수동 좌표

롯데시네마는 API에서 바로 받는다. 위 파일을 갱신한 뒤:

```bash
python3 tools/mega_fetch.py && python3 tools/build.py
```

`tools/geo_cache.json`에 지오코딩 결과가 캐시되므로 재실행은 빠르다.

지하철 노선은 따로 돌린다. `subway_fetch.py`가 노선 목록(ref·색상)을 모으고,
`subway_build.py`가 노선별 선로 형상을 받아 단순화한 뒤 `data/subway.geojson`을 만든다.
제외할 노선은 `tools/subway_skip.json`에 ref를 적는다.

```bash
python3 tools/subway_fetch.py && python3 tools/subway_build.py
```

Overpass 공개 미러는 레이트리밋이 잦아 스크립트에 백오프 재시도가 들어 있다.
