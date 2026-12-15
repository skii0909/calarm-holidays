# Calarm Public Holiday Feed

Calarm 앱의 법정공휴일 / 임시공휴일 **완전 자동 업데이트**용 공개 데이터 저장소입니다.

## 자동 업데이트 동작 방식
- `.github/workflows/update-holidays.yml` 워크플로우가 매일 **오전 9시 / 오후 6시 (KST)**에 자동으로 실행됩니다.
- 공공데이터포털 **한국천문연구원 특일정보 API (`getRestDeInfo`)**에서 공식 공휴일(`isHoliday = Y`, 임시공휴일·대체공휴일·선거일 포함)을 조회합니다.
- 실제 공휴일 목록이나 지원 연도에 변경이 있을 때만 `holidays.json`을 갱신하고 `version` 숫자를 자동으로 `+1` 올려 커밋합니다.
- API 장애나 빈 응답 시 기존 `holidays.json`은 그대로 유지됩니다.

## 수동 즉시 실행 방법
- GitHub 저장소의 **Actions → Update Korean Public Holidays → Run workflow** 버튼으로 언제든 즉시 실행할 수 있습니다.
