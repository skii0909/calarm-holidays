# Calarm Public Holiday Feed

Calarm 앱의 법정공휴일 / 임시공휴일 자동 업데이트용 공개 데이터 저장소입니다.

## 공휴일 추가 방법
1. `holidays.json`의 `holidays` 배열에 새 날짜(`YYYY-MM-DD`)와 공휴일 이름을 추가합니다.
2. `version` 숫자를 1 증가시킵니다 (예: `1` -> `2`).
3. 2032년 이후 공휴일을 추가하는 경우 `lastYear`도 함께 올립니다.
4. `updatedAt`을 수정 날짜로 갱신한 뒤 커밋·푸시하면 앱에서 자동으로 반영됩니다.
