"""Dogal dil komutu -> MissionPlan. Semaya uymayan cikti reddedilir ve hata geri bildirimiyle yeniden uretilir."""
from __future__ import annotations
import json
import re
from dataclasses import dataclass, field

from pydantic import ValidationError

from ..schema import MissionPlan
from .backends import LLMBackend

SYSTEM_PROMPT = """Sen bir IHA gorev planlayicisin. Operatorun Turkce komutunu SADECE gecerli bir JSON nesnesine cevir.
Kurallar:
- Cikti yalnizca tek bir JSON nesnesi olsun; aciklama, markdown veya baska metin yazma.
- Operator bir degeri soylemediyse o alani null birak. ASLA tahmin etme, varsayilan deger uydurma.
- task_type su degerlerden biri: harita_cikar, canli_ara, yapi_denetle, yol_kontrol, noktayi_incele.
- Orani 0-1 arasinda yaz (yuzde 75 -> 0.75). Irtifa metre, hiz m/s.
- end_behavior: rtl, hover veya land.
JSON semasi:
{schema}
"""


def build_system_prompt() -> str:
    return SYSTEM_PROMPT.format(schema=json.dumps(MissionPlan.model_json_schema(), ensure_ascii=False))


def extract_json(text: str) -> str:
    text = re.sub(r"```(?:json)?", "", text).strip()
    a, b = text.find("{"), text.rfind("}")
    if a == -1 or b <= a:
        raise ValueError("Ciktida JSON nesnesi bulunamadi")
    return text[a:b + 1]


@dataclass
class ParseResult:
    plan: MissionPlan | None
    attempts: int
    errors: list[str] = field(default_factory=list)
    raw: str = ""


def parse_command(text: str, backend: LLMBackend, max_retries: int = 3) -> ParseResult:
    system = build_system_prompt()
    user = text
    errors: list[str] = []
    raw = ""
    for attempt in range(1, max_retries + 1):
        raw = backend.generate(system, user)
        try:
            plan = MissionPlan.model_validate_json(extract_json(raw))
            return ParseResult(plan, attempt, errors, raw)
        except (ValueError, ValidationError) as e:
            msg = str(e).splitlines()[0] if isinstance(e, ValueError) and not isinstance(e, ValidationError) \
                else "; ".join(f"{'.'.join(map(str, d['loc']))}: {d['msg']}" for d in e.errors())
            errors.append(msg)
            user = f"{text}\n\nOnceki cikti gecersizdi ({msg}). Semaya uygun, yalnizca JSON dondur."
    return ParseResult(None, max_retries, errors, raw)
