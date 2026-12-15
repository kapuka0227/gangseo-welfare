import os
import json
import requests

SERVICE_KEY = os.environ.get("DATA_GO_KR_KEY", "")
URL = "https://api.odcloud.kr/api/gov24/v3/serviceList"

gangseo_items = []
page = 1
per_page = 1000

print("전체 공공서비스에서 서울 강서구 복지 데이터를 검색하는 중...")

while True:
    params = {
        "page": page,
        "perPage": per_page,
        "serviceKey": SERVICE_KEY,
    }
    response = requests.get(URL, params=params)

    if response.status_code != 200:
        print(f"{page}페이지 호출 실패:", response.status_code)
        break

    result = response.json()
    raw_data = result.get("data", [])

    if not raw_data:
        break

    for item in raw_data:
        org_name = item.get("소관기관명", "") or ""
        service_name = item.get("서비스명", "") or ""
        purpose = item.get("서비스목적요약", "") or ""

        if "서울특별시 강서구" in org_name or (
            "강서구" in org_name and "부산" not in org_name
        ):
            gangseo_items.append({
                "id": item.get("서비스ID", ""),
                "category": item.get("서비스분야", "기타"),
                "title": service_name,
                "desc": purpose,
                "target": item.get("지원대상", "상세 공고 참조"),
                "benefit": item.get("지원내용", "상세 공고 참조"),
                "periodText": item.get("신청기한", "상시신청"),
                "org": org_name,
                "link": item.get(
                    "상세조회URL", "https://www.gov.kr/portal/rcvfvrSvc/main"
                ),
            })

    print(
        f"{page}페이지 조회 완료 (누적 강서구 사업: {len(gangseo_items)}건)..."
    )
    page += 1

print(f"\n최종 추출 완료! 서울 강서구 복지사업 총 {len(gangseo_items)}건")

with open("gangseo_data.json", "w", encoding="utf-8") as f:
    json.dump(gangseo_items, f, ensure_ascii=False, indent=2)

formatted_items = []
for item in gangseo_items:
    formatted_items.append({
        "id": item["id"],
        "category": item["category"],
        "title": item["title"],
        "desc": item["desc"],
        "target": item["target"],
        "benefit": item["benefit"],
        "startDate": "2026-01-01",
        "endDate": "2026-12-31",
        "periodText": item["periodText"],
        "progressType": "기간 진행률",
        "customProgress": 85,
        "link": item["link"],
    })

with open("data.js", "w", encoding="utf-8") as f:
    f.write(
        "const realWelfareData = "
        + json.dumps(formatted_items, ensure_ascii=False, indent=2)
        + ";"
    )

print("data.js 파일 생성 완료!")