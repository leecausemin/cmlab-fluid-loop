# CFD owner's advice for any device: running and results (Agent 3)

This comes before [fluent-run.md](fluent-run.md) where they differ. The convergence targets and outputs of this study are in the project's `CFD_GUIDE.md` and `criteria.md`. If a run diverges, stalls or reaches its limit, Agent 3 reports that and stops; Agent 2 corrects the case with the [recovery part](../../diagnose-cfd/references/cfd-owner-recovery.md).

<!-- cfd-owner:start -->
저장할 결과:
- 각 케이스의 Fluent Case/Data (.cas.h5, .dat.h5), 격자 파일 또는 재현 가능한 메싱 설정.
- 사용된 모든 물리 조건, 단위, 격자 및 Solver 설정, 변경 기록.
- Residual history, 공력계수 및 힘의 이력(CSV).
- 결과 요약(CSV 및 Markdown): 성능 지표, 수렴 여부, 격자 수·품질, 메싱 시간, Solver 시간·반복당 시간·core-hours, 측정 가능한 RAM 및 MCP 요청 시간. 미측정 값은 표시한다.

사용자가 Fluent에서 저장된 Case/Data를 직접 열어 재검증할 수 있도록 파일 저장을 확인한다. 수렴한 결과와 미수렴 결과를 명확히 구분한다.

## 6. 비용 및 검증 원칙

- Python 코드로 로그·잔차·모니터를 자동 검사하고, 수렴 완료, 발산, 정체, 예산 초과 등 판단이 필요한 상황에서만 AI가 개입한다.
<!-- cfd-owner:end -->
