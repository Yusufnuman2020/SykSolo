"""Uctan uca: komut -> LLM -> sema -> (eksik bilgi sorusu) -> rota -> kural motoru."""
from __future__ import annotations
from dataclasses import dataclass, field, replace

from .llm.backends import LLMBackend
from .llm.parser import parse_command
from .planner.coverage import Camera, CoveragePlan, plan_coverage
from .rules.engine import FlightContext, RuleConfig, validate
from .schema import MissionPlan, TaskType

# canli_ara icin operatorden ortusme istenmez; planlayicinin ic varsayilani (kullaniciya sorulmaz)
LIVE_SEARCH_OVERLAP = 0.2
COVERAGE_TASKS = {TaskType.harita_cikar, TaskType.yapi_denetle, TaskType.canli_ara}


@dataclass
class PipelineResult:
    status: str                      # ok | needs_info | rejected | invalid
    plan: MissionPlan | None = None
    questions: list[str] = field(default_factory=list)
    violations: list[str] = field(default_factory=list)
    coverage: CoveragePlan | None = None
    attempts: int = 0
    errors: list[str] = field(default_factory=list)


def process_command(text: str, backend: LLMBackend, cfg: RuleConfig,
                    ctx: FlightContext | None = None, camera: Camera | None = None) -> PipelineResult:
    ctx = ctx or FlightContext()
    pr = parse_command(text, backend)
    if pr.plan is None:
        return PipelineResult("invalid", attempts=pr.attempts, errors=pr.errors)
    plan = pr.plan

    first = validate(plan, cfg, ctx)
    if first.questions:   # eksik bilgi: varsayim yapma, sor
        return PipelineResult("needs_info", plan, first.questions, first.violations, attempts=pr.attempts)

    coverage = None
    if plan.task_type in COVERAGE_TASKS and plan.area is not None:
        of = plan.overlap_front if plan.overlap_front is not None else LIVE_SEARCH_OVERLAP
        os_ = plan.overlap_side if plan.overlap_side is not None else LIVE_SEARCH_OVERLAP
        coverage = plan_coverage(plan.area, plan.altitude_m, of, os_, plan.speed_mps, camera,
                                 origin=cfg.geofence_center)
        ctx = replace(ctx, est_flight_s=coverage.est_time_s)

    final = validate(plan, cfg, ctx)
    return PipelineResult("ok" if final.ok else "rejected", plan, final.questions, final.violations,
                          coverage, pr.attempts)
