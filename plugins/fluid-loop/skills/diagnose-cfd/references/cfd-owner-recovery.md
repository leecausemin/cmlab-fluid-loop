# CFD owner's guide: recovery (Agent 2)

Use when a real run diverges or stops converging.

<!-- cfd-owner:start -->
발산·수렴 정체 시:
1. 현재 로그, residual 및 모니터 이력을 저장하고 원인을 확인한다.
2. Mesh quality, 문제 영역, 단위 및 형상을 재검증한다.
3. 경계조건, 물성, 해석 설정이 사용자 요구와 일치하는지 검증한다.
4. 필요한 부분만 수정하여 재계산한다. Mesh에 문제가 없으면 기존 Mesh/Case를 재사용한다.
5. 변경 내용, 이유 및 결과를 기록한다. 물리 조건을 임의로 바꾸어 수렴시키지 않는다. 기본 수정 재시도는 최대 3회이며 사용자 예산에 따른다. 해결하지 못하면 원인과 한계를 보고한다.

지속적인 진동은 수치 문제뿐 아니라 물리적 비정상 유동 가능성도 고려한다. 사용자 승인 없이 Steady를 Transient로 변경하지 않는다. Transient 요청 시 시간간격, 물리 시간, 시간간격당 수렴 및 통계 정상성 등을 별도로 설정하며 위 Steady 종료 기준을 그대로 적용하지 않는다.
<!-- cfd-owner:end -->
