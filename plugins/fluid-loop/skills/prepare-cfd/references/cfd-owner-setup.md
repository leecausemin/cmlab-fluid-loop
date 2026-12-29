# CFD owner's advice for any device: setup (Agent 2)

This comes before [fluent-setup.md](fluent-setup.md) where they differ. Values for one kind of device, such as domain size, mesh size and convergence targets, are in the project's `CFD_GUIDE.md`. The other parts are [running and results](../../optimize-design/references/cfd-owner-run.md) and [recovery](../../diagnose-cfd/references/cfd-owner-recovery.md).

<!-- cfd-owner:start -->
**사용자 입력**

- STEP 파일 (길이 단위는 mm를 기본 약속으로 하되 실제 STEP 단위를 확인한다).

- 해석 목표, 경계조건, 유입 속도 및 받음각.
- Steady/Transient, 물성, 난류 모델, CPU 코어 수, 계산 예산 등은 사용자가 변경할 수 있다.
- 성능 개선율이 필요하면 기준 형상 또는 기준 데이터를 사용한다. 실제 비행 성능이나 안정성 평가에 필요한 질량·무게중심 등은 해당 평가를 요청한 경우에만 입력받는다.

필수 물리 조건이 누락되거나 모호한 경우에만 질문한다. 사용자가 지정한 형상, 물리 조건 및 제한은 임의로 변경하지 않는다.

날개 솔리드를 공기 영역에서 제외하고, 유체 영역 및 날개 경계를 확인한다. 받음각을 형상 회전과 유입 벡터에 중복 적용하지 않는다.

경계조건과 물성은 사용자 조건을 우선한다. 난류 모델을 변경하는 경우 이유를 기록한다.

메싱 후 유체 영역, 경계 이름, 단위 및 크기, 음의 체적, 격자 품질을 검사한다. 앞전·뒷전 및 중요한 국소 형상이 충분히 해상되지 않으면 해당 부분만 세분화한다. 원본 형상과 무관한 전역 세분화는 지양한다.

## 6. 비용 및 검증 원칙

- 검증된 기본값으로 시작하고 불필요한 파라미터 탐색, 반복 재메싱 및 재계산을 금지한다.

- 수렴 검증과 격자 독립성 검증은 구분한다. 새로운 형상에서 격자 독립성이 필요하면 필요한 국소 세분화를 수행한다.

- 사용자 계산 예산을 준수하고 설정 및 결과를 기록한다. 실제 검증하지 않은 항목은 검증 완료로 표시하지 않는다.
<!-- cfd-owner:end -->
