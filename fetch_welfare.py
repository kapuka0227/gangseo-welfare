import os
import re
import json
import requests

API_KEY = os.environ.get("DATA_GO_KR_KEY", "").strip()
BASE_URL = "https://api.odcloud.kr/api/gov24/v3/serviceList"


def clean_str(val):
    if not val:
        return ""
    text = str(val).strip()
    # 문장 맨 앞 및 줄바꿈 뒤의 불필요한 기호(○, *, •, - 등) 정리
    text = re.sub(r"(^|\n)\s*[○●•*\-·]+\s*", r"\1", text)
    return text.strip()


def classify_category(title, field):
    text = f"{title} {field}"
    if any(k in text for k in ["의료", "건강", "치료", "검사", "보험", "병원", "치매", "산모"]):
        return "보건·의료"
    if any(k in text for k in ["출산", "입양", "임신", "육아", "보육", "아동", "다자녀"]):
        return "임신·출산"
    if any(k in text for k in ["보호", "돌봄", "학대", "장애인", "어르신", "노인", "요양"]):
        return "보호·돌봄"
    if any(k in text for k in ["주거", "월세", "전세", "이사", "임대", "주택"]):
        return "주거·자립"
    if any(k in text for k in ["교육", "장학", "취업", "일자리", "청년", "학습"]):
        return "교육·일자리"
    return "생활안정"


def fetch_gangseo_welfare():
    if not API_KEY:
        print("오류: DATA_GO_KR_KEY 환경변수가 설정되지 않았습니다.")
        return

    print("전체 공공서비스에서 서울 강서구 복지 데이터를 검색하는 중...")
    page = 1
    per_page = 1000
    gangseo_items = []

    while True:
        params = {
            "page": page,
            "perPage": per_page,
            "serviceKey": API_KEY,
        }
        try:
            res = requests.get(BASE_URL, params=params, timeout=20)
            if res.status_code != 200:
                print(f"{page}페이지 호출 실패: {res.status_code}")
                break

            payload = res.json()
            rows = payload.get("data", [])
            if not rows:
                break

            for row in rows:
                org_name = str(row.get("소관기관명") or "")
                org_type = str(row.get("소관기관유형") or "")
                # 서울특별시 강서구 소관 사업만 정확히 필터링 (부산 강서구 제외)
                if "서울특별시 강서구" in org_name or (
                    "강서구" in org_name and "서울" in org_type
                ):
                    title = clean_str(row.get("서비스명"))
                    summary = clean_str(row.get("서비스목적요약"))
                    target = clean_str(row.get("지원대상"))
                    benefit = clean_str(row.get("지원내용"))
                    deadline = clean_str(row.get("신청기한")) or "상시신청"
                    method = clean_str(row.get("신청방법"))
                    contact = clean_str(row.get("전화문의"))
                    url = str(row.get("상세조회URL") or "https://www.gov.kr").strip()
                    field = str(row.get("서비스분야") or "")

                    gangseo_items.append({
                        "id": str(row.get("서비스ID") or f"gs_{len(gangseo_items)+1}"),
                        "title": title,
                        "category": classify_category(title, field),
                        "summary": summary,
                        "target": target,
                        "benefit": benefit,
                        "deadline": deadline,
                        "method": method,
                        "contact": contact,
                        "url": url,
                    })

            total_count = payload.get("totalCount", 0)
            if page * per_page >= total_count:
                break
            page += 1

        except Exception as e:
            print(f"{page}페이지 처리 중 예외 발생: {e}")
            break

    print(f"최종 추출 완료! 서울 강서구 복지사업 총 {len(gangseo_items)}건")

    # 안전장치: 0건일 때는 기존 data.js를 덮어쓰지 않음
    if len(gangseo_items) == 0:
        print("경고: 수집된 데이터가 0건이므로 기존 data.js를 유지합니다.")
        return

    js_content = (
        "// 자동 업데이트된 서울특별시 강서구 복지사업 데이터\n"
        f"const welfareData = {json.dumps(gangseo_items, ensure_ascii=False, indent=2)};\n"
    )

    with open("data.js", "w", encoding="utf-8") as f:
        f.write(js_content)
    print("data.js 파일 생성 완료!")


if __name__ == "__main__":
    fetch_gangseo_welfare()
